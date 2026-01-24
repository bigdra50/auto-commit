"""Tests for git operations."""

from auto_commit.git import StagedChanges


class TestStagedChanges:
    def test_is_empty_when_no_files(self) -> None:
        changes = StagedChanges(
            status="",
            diff="",
            files=[],
            branch="main",
        )
        assert changes.is_empty is True

    def test_is_empty_when_has_files(self) -> None:
        changes = StagedChanges(
            status="M  src/main.py",
            diff="diff --git a/src/main.py",
            files=["src/main.py"],
            branch="main",
        )
        assert changes.is_empty is False

    def test_multiple_files(self) -> None:
        changes = StagedChanges(
            status="M  src/main.py\nA  src/new.py",
            diff="diff content",
            files=["src/main.py", "src/new.py"],
            branch="feature",
        )
        assert len(changes.files) == 2
        assert changes.branch == "feature"
