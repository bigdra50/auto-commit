"""CLI interface for auto-commit."""

import asyncio
import sys

import click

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


def echo_error(message: str) -> None:
    """Print error message to stderr."""
    click.secho(f"Error: {message}", fg="red", err=True)


def echo_success(message: str) -> None:
    """Print success message."""
    click.secho(message, fg="green")


def echo_info(message: str) -> None:
    """Print info message."""
    click.secho(message, fg="blue")


def echo_warning(message: str) -> None:
    """Print warning message."""
    click.secho(message, fg="yellow")


@click.group(invoke_without_command=True)
@click.option("--version", is_flag=True, help="Show version")
@click.option("--dry-run", is_flag=True, help="Preview without committing")
@click.option("-m", "--message", help="Hint for commit message")
@click.pass_context
def main(ctx: click.Context, version: bool, dry_run: bool, message: str | None) -> None:
    """Git auto-commit with AI-powered message generation."""
    if version:
        click.echo(f"auto-commit {__version__}")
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
    echo_success(f"Configuration initialized: {path}")


@main.command()
def config() -> None:
    """Show current configuration."""
    cfg = load_config()
    click.echo("Current configuration:")
    click.echo(f"  Auth: prefer_oauth={cfg.auth.prefer_oauth}")
    click.echo(f"  Commit: language={cfg.commit.language}, auto_split={cfg.commit.auto_split}")
    click.echo(f"  Gitmoji: enabled={cfg.gitmoji.enabled}, format={cfg.gitmoji.format.value}")
    click.echo(f"  Agent: model={cfg.agent.model}")


async def run_auto_commit(dry_run: bool = False, hint: str | None = None) -> None:
    """Run the auto-commit process."""
    # Check if in git repo
    if not is_git_repo():
        echo_error("Not a git repository")
        sys.exit(1)

    # Get staged changes
    try:
        changes = get_staged_changes()
    except GitError as e:
        echo_error(str(e))
        sys.exit(1)

    if changes.is_empty:
        echo_warning("No staged changes found. Stage some files first.")
        sys.exit(0)

    echo_info(f"Analyzing {len(changes.files)} staged file(s)...")

    # Analyze changes
    try:
        result = await analyze_changes(changes)
    except Exception as e:
        echo_error(f"Analysis failed: {e}")
        sys.exit(1)

    config = load_config()

    if dry_run:
        echo_info("[DRY RUN] Would create the following commit(s):")
        for i, proposal in enumerate(result.proposals, 1):
            msg = format_commit_message(proposal, config)
            click.echo(f"\n{i}. {msg}")
            click.echo(f"   Files: {', '.join(proposal.files)}")
            click.echo(f"   Reason: {proposal.reasoning}")
        return

    # Execute commits
    if result.has_multiple_concerns and config.commit.auto_split:
        echo_info(f"Splitting into {len(result.proposals)} commit(s)...")

        # Reset staging to re-stage per commit
        reset_staged()

        for i, proposal in enumerate(result.proposals, 1):
            stage_files(proposal.files)
            msg = format_commit_message(proposal, config)

            try:
                output = commit(msg)
                echo_success(f"[{i}/{len(result.proposals)}] {msg}")
            except GitError as e:
                echo_error(f"Commit failed: {e}")
                sys.exit(1)
    else:
        # Single commit
        proposal = result.proposals[0] if result.proposals else None
        if not proposal:
            echo_warning("No commit proposal generated")
            sys.exit(1)

        msg = format_commit_message(proposal, config)

        try:
            commit(msg)
            echo_success(msg)
        except GitError as e:
            echo_error(f"Commit failed: {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()
