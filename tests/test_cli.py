"""Tests for CLI interface."""

import json

from click.testing import CliRunner

from auto_commit import __version__
from auto_commit.cli import main


class TestCLI:
    def test_version_flag(self) -> None:
        runner = CliRunner()
        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output

    def test_version_json(self) -> None:
        runner = CliRunner()
        result = runner.invoke(main, ["--version", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["version"] == __version__

    def test_help(self) -> None:
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "Git auto-commit" in result.output
        assert "--dry-run" in result.output
        assert "--quiet" in result.output
        assert "--verbose" in result.output
        assert "--json" in result.output

    def test_init_help(self) -> None:
        runner = CliRunner()
        result = runner.invoke(main, ["init", "--help"])
        assert result.exit_code == 0
        assert "--local" in result.output

    def test_config_help(self) -> None:
        runner = CliRunner()
        result = runner.invoke(main, ["config", "--help"])
        assert result.exit_code == 0
        assert "--json" in result.output

    def test_completion_help(self) -> None:
        runner = CliRunner()
        result = runner.invoke(main, ["completion", "--help"])
        assert result.exit_code == 0
        assert "bash" in result.output
        assert "zsh" in result.output
        assert "fish" in result.output

    def test_not_git_repo(self) -> None:
        runner = CliRunner()
        with runner.isolated_filesystem():
            result = runner.invoke(main, [])
            assert result.exit_code == 1
            assert "Not a git repository" in result.output

    def test_not_git_repo_json(self) -> None:
        runner = CliRunner()
        with runner.isolated_filesystem():
            result = runner.invoke(main, ["--json"])
            assert result.exit_code == 1
            data = json.loads(result.output)
            assert "error" in data
