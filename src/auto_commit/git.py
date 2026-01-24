"""Git operations."""

import subprocess
from dataclasses import dataclass
from pathlib import Path


class GitError(Exception):
    """Git operation error."""


@dataclass
class StagedChanges:
    """Staged changes information."""

    status: str
    diff: str
    files: list[str]
    branch: str

    @property
    def is_empty(self) -> bool:
        """Check if there are no staged changes."""
        return not self.files


def run_git(*args: str, check: bool = True) -> str:
    """Run a git command and return output."""
    try:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            check=check,
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        raise GitError(f"Git command failed: {e.stderr}") from e


def is_git_repo() -> bool:
    """Check if current directory is a git repository."""
    try:
        run_git("rev-parse", "--git-dir")
        return True
    except GitError:
        return False


def get_staged_changes() -> StagedChanges:
    """Get information about staged changes."""
    status = run_git("status", "--short")
    diff = run_git("diff", "--staged")
    branch = run_git("branch", "--show-current")

    # Parse staged files from status
    files = []
    for line in status.splitlines():
        if len(line) >= 3:
            # First character is index status, second is worktree status
            index_status = line[0]
            if index_status in ("M", "A", "D", "R", "C"):
                # Extract filename (after the status characters and space)
                filename = line[3:].strip()
                # Handle renamed files (old -> new format)
                if " -> " in filename:
                    filename = filename.split(" -> ")[1]
                files.append(filename)

    return StagedChanges(
        status=status,
        diff=diff,
        files=files,
        branch=branch,
    )


def get_recent_commits(count: int = 10) -> str:
    """Get recent commit messages for style reference."""
    return run_git("log", f"--oneline", f"-{count}")


def reset_staged() -> None:
    """Unstage all staged changes."""
    run_git("reset")


def stage_files(files: list[str]) -> None:
    """Stage specific files."""
    if not files:
        return
    run_git("add", *files)


def commit(message: str) -> str:
    """Create a commit with the given message."""
    return run_git("commit", "-m", message)


def get_repo_root() -> Path:
    """Get the root directory of the git repository."""
    root = run_git("rev-parse", "--show-toplevel")
    return Path(root)
