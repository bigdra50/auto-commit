"""CLI interface for auto-commit."""

import asyncio
import json
import sys
from enum import Enum

import click
from rich.console import Console

from . import __version__
from .agent import analyze_changes, format_commit_message
from .config import init_config, load_config
from .git import (
    GitError,
    commit,
    get_staged_changes,
    is_git_repo,
    reset_staged,
    stage_files,
)

# Global console instance
console = Console()
error_console = Console(stderr=True)


class Verbosity(Enum):
    """Output verbosity levels."""

    QUIET = 0
    NORMAL = 1
    VERBOSE = 2


# Global verbosity level
_verbosity = Verbosity.NORMAL
_json_output = False


def set_output_mode(quiet: bool, verbose: bool, json_mode: bool) -> None:
    """Set global output mode."""
    global _verbosity, _json_output
    _json_output = json_mode

    if json_mode or quiet:
        _verbosity = Verbosity.QUIET
    elif verbose:
        _verbosity = Verbosity.VERBOSE
    else:
        _verbosity = Verbosity.NORMAL


def echo_error(message: str) -> None:
    """Print error message to stderr."""
    if _json_output:
        return
    error_console.print(f"[red]Error:[/red] {message}")


def echo_success(message: str) -> None:
    """Print success message."""
    if _verbosity == Verbosity.QUIET:
        return
    console.print(f"[green]{message}[/green]")


def echo_info(message: str) -> None:
    """Print info message."""
    if _verbosity == Verbosity.QUIET:
        return
    console.print(f"[blue]{message}[/blue]")


def echo_warning(message: str) -> None:
    """Print warning message."""
    if _verbosity == Verbosity.QUIET:
        return
    console.print(f"[yellow]{message}[/yellow]")


def echo_verbose(message: str) -> None:
    """Print verbose message (only in verbose mode)."""
    if _verbosity != Verbosity.VERBOSE:
        return
    console.print(f"[dim]{message}[/dim]")


def output_json(data: dict) -> None:
    """Output JSON data."""
    console.print_json(json.dumps(data))


@click.group(invoke_without_command=True)
@click.option("--version", is_flag=True, help="Show version")
@click.option("--dry-run", is_flag=True, help="Preview without committing")
@click.option("-m", "--message", help="Hint for commit message")
@click.option("-q", "--quiet", is_flag=True, help="Suppress output except errors")
@click.option("-v", "--verbose", is_flag=True, help="Show verbose output")
@click.option("--json", "json_mode", is_flag=True, help="Output in JSON format")
@click.pass_context
def main(
    ctx: click.Context,
    version: bool,
    dry_run: bool,
    message: str | None,
    quiet: bool,
    verbose: bool,
    json_mode: bool,
) -> None:
    """Git auto-commit with AI-powered message generation."""
    set_output_mode(quiet, verbose, json_mode)

    if version:
        if json_mode:
            output_json({"version": __version__})
        else:
            console.print(f"auto-commit {__version__}")
        return

    if ctx.invoked_subcommand is not None:
        return

    # Default action: run auto-commit
    asyncio.run(run_auto_commit(dry_run=dry_run, hint=message))


@main.command()
@click.option("--local", is_flag=True, help="Initialize local config instead of global")
def init(local: bool) -> None:
    """Initialize configuration file."""
    path = init_config(local=local)
    if _json_output:
        output_json({"path": str(path), "scope": "local" if local else "global"})
    else:
        echo_success(f"Configuration initialized: {path}")


@main.command()
@click.option("--json", "json_mode", is_flag=True, help="Output in JSON format")
def config(json_mode: bool) -> None:
    """Show current configuration."""
    cfg = load_config()

    if json_mode or _json_output:
        output_json(cfg.model_dump())
    else:
        console.print("[bold]Current configuration:[/bold]")
        console.print(f"  Auth: prefer_oauth={cfg.auth.prefer_oauth}")
        console.print(
            f"  Commit: language={cfg.commit.language}, auto_split={cfg.commit.auto_split}"
        )
        console.print(
            f"  Gitmoji: enabled={cfg.gitmoji.enabled}, format={cfg.gitmoji.format.value}"
        )
        console.print(f"  Agent: model={cfg.agent.model}")


@main.command()
@click.argument("shell", type=click.Choice(["bash", "zsh", "fish"]))
def completion(shell: str) -> None:
    """Generate shell completion script.

    To enable completion, add the following to your shell config:

    \b
    Bash (~/.bashrc):
      eval "$(acm completion bash)"

    \b
    Zsh (~/.zshrc):
      eval "$(acm completion zsh)"

    \b
    Fish (~/.config/fish/config.fish):
      acm completion fish | source
    """
    import subprocess

    env_var = "_ACM_COMPLETE"
    source_type = f"{shell}_source"

    result = subprocess.run(
        ["acm"],
        env={env_var: source_type},
        capture_output=True,
        text=True,
    )
    click.echo(result.stdout)


async def run_auto_commit(dry_run: bool = False, hint: str | None = None) -> None:
    """Run the auto-commit process."""
    # Check if in git repo
    if not is_git_repo():
        echo_error("Not a git repository")
        if _json_output:
            output_json({"error": "Not a git repository"})
        sys.exit(1)

    # Get staged changes
    try:
        changes = get_staged_changes()
    except GitError as e:
        echo_error(str(e))
        if _json_output:
            output_json({"error": str(e)})
        sys.exit(1)

    if changes.is_empty:
        echo_warning("No staged changes found. Stage some files first.")
        if _json_output:
            output_json({"error": "No staged changes", "suggestion": "git add <files>"})
        sys.exit(0)

    echo_verbose(f"Found {len(changes.files)} staged file(s): {', '.join(changes.files)}")

    # Analyze changes with spinner
    try:
        if _verbosity != Verbosity.QUIET and not _json_output:
            with console.status(
                f"[bold blue]Analyzing {len(changes.files)} staged file(s)...",
                spinner="dots",
            ):
                result = await analyze_changes(changes)
        else:
            result = await analyze_changes(changes)
    except Exception as e:
        echo_error(f"Analysis failed: {e}")
        if _json_output:
            output_json({"error": f"Analysis failed: {e}"})
        sys.exit(1)

    cfg = load_config()

    if dry_run:
        proposals_data = []
        echo_info("[DRY RUN] Would create the following commit(s):")

        for i, proposal in enumerate(result.proposals, 1):
            msg = format_commit_message(proposal, cfg)
            if not _json_output:
                console.print(f"\n[bold]{i}.[/bold] {msg}")
                console.print(f"   [dim]Files:[/dim] {', '.join(proposal.files)}")
                console.print(f"   [dim]Reason:[/dim] {proposal.reasoning}")

            proposals_data.append({
                "message": msg,
                "type": proposal.type.value,
                "files": proposal.files,
                "reasoning": proposal.reasoning,
            })

        if _json_output:
            output_json({"dry_run": True, "proposals": proposals_data})
        return

    # Execute commits
    commits_made = []

    if result.has_multiple_concerns and cfg.commit.auto_split:
        echo_info(f"Splitting into {len(result.proposals)} commit(s)...")

        # Reset staging to re-stage per commit
        reset_staged()

        for i, proposal in enumerate(result.proposals, 1):
            stage_files(proposal.files)
            msg = format_commit_message(proposal, cfg)

            try:
                commit(msg)
                echo_success(f"[{i}/{len(result.proposals)}] {msg}")
                commits_made.append({"message": msg, "files": proposal.files})
            except GitError as e:
                echo_error(f"Commit failed: {e}")
                if _json_output:
                    output_json({"error": str(e), "commits_made": commits_made})
                sys.exit(1)
    else:
        # Single commit
        proposal = result.proposals[0] if result.proposals else None
        if not proposal:
            echo_warning("No commit proposal generated")
            if _json_output:
                output_json({"error": "No commit proposal generated"})
            sys.exit(1)

        msg = format_commit_message(proposal, cfg)

        try:
            commit(msg)
            echo_success(msg)
            commits_made.append({"message": msg, "files": proposal.files})
        except GitError as e:
            echo_error(f"Commit failed: {e}")
            if _json_output:
                output_json({"error": str(e)})
            sys.exit(1)

    if _json_output:
        output_json({"success": True, "commits": commits_made})


if __name__ == "__main__":
    main()
