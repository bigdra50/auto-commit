"""Tests for agent module."""

import pytest

from auto_commit.agent import format_commit_message, parse_analysis_response
from auto_commit.models import (
    AutoCommitConfig,
    CommitProposal,
    CommitType,
    EmojiFormat,
)


class TestParseAnalysisResponse:
    def test_parse_json_in_code_block(self) -> None:
        response = '''```json
{
  "proposals": [
    {
      "type": "feat",
      "message": "add new feature",
      "files": ["src/main.py"],
      "reasoning": "New functionality"
    }
  ],
  "has_multiple_concerns": false
}
```'''
        result = parse_analysis_response(response)
        assert len(result.proposals) == 1
        assert result.proposals[0].type == CommitType.FEAT
        assert result.proposals[0].message == "add new feature"
        assert result.has_multiple_concerns is False

    def test_parse_raw_json(self) -> None:
        response = '''{
  "proposals": [
    {
      "type": "fix",
      "message": "fix bug",
      "files": ["src/bug.py"],
      "reasoning": "Bug fix"
    }
  ],
  "has_multiple_concerns": false
}'''
        result = parse_analysis_response(response)
        assert len(result.proposals) == 1
        assert result.proposals[0].type == CommitType.FIX

    def test_parse_multiple_proposals(self) -> None:
        response = '''```json
{
  "proposals": [
    {"type": "refactor", "message": "refactor code", "files": ["a.py"], "reasoning": "Clean up"},
    {"type": "feat", "message": "add feature", "files": ["b.py"], "reasoning": "New"}
  ],
  "has_multiple_concerns": true
}
```'''
        result = parse_analysis_response(response)
        assert len(result.proposals) == 2
        assert result.has_multiple_concerns is True

    def test_parse_unknown_type_defaults_to_chore(self) -> None:
        response = """{
            "proposals": [{"type": "unknown", "message": "test", "files": [], "reasoning": ""}],
            "has_multiple_concerns": false
        }"""
        result = parse_analysis_response(response)
        assert result.proposals[0].type == CommitType.CHORE

    def test_parse_no_json_raises_error(self) -> None:
        with pytest.raises(ValueError, match="No JSON found"):
            parse_analysis_response("This is not JSON")


class TestFormatCommitMessage:
    def test_format_with_shortcode(self) -> None:
        config = AutoCommitConfig()
        proposal = CommitProposal(
            type=CommitType.FEAT,
            message="add new feature",
            files=["main.py"],
            reasoning="test",
        )
        result = format_commit_message(proposal, config)
        assert result == ":sparkles: feat: add new feature"

    def test_format_with_emoji(self) -> None:
        config = AutoCommitConfig()
        config.gitmoji.format = EmojiFormat.EMOJI
        proposal = CommitProposal(
            type=CommitType.FIX,
            message="fix bug",
            files=["bug.py"],
            reasoning="test",
        )
        result = format_commit_message(proposal, config)
        assert "fix: fix bug" in result
        # Should contain actual emoji, not shortcode
        assert ":bug:" not in result

    def test_format_without_gitmoji(self) -> None:
        config = AutoCommitConfig()
        config.gitmoji.enabled = False
        proposal = CommitProposal(
            type=CommitType.DOCS,
            message="update readme",
            files=["README.md"],
            reasoning="test",
        )
        result = format_commit_message(proposal, config)
        assert result == "docs: update readme"

    def test_format_all_types(self) -> None:
        config = AutoCommitConfig()
        for commit_type in CommitType:
            proposal = CommitProposal(
                type=commit_type,
                message="test message",
                files=["test.py"],
                reasoning="test",
            )
            result = format_commit_message(proposal, config)
            assert f"{commit_type.value}: test message" in result
