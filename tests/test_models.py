"""Tests for data models."""

import pytest
from pydantic import ValidationError

from auto_commit.models import (
    AgentConfig,
    AnalysisResult,
    CommitProposal,
    CommitType,
    EmojiFormat,
)


def test_commit_type_enum():
    """Test CommitType enum values."""
    assert CommitType.FEAT.value == "feat"
    assert CommitType.FIX.value == "fix"
    assert CommitType.DOCS.value == "docs"


def test_emoji_format_enum():
    """Test EmojiFormat enum values."""
    assert EmojiFormat.SHORTCODE.value == "shortcode"
    assert EmojiFormat.EMOJI.value == "emoji"
    assert EmojiFormat.NONE.value == "none"


def test_commit_proposal():
    """Test CommitProposal model."""
    proposal = CommitProposal(
        type=CommitType.FEAT,
        message="Add new feature",
        files=["src/main.py", "tests/test_main.py"],
        reasoning="New feature implementation",
    )

    assert proposal.type == CommitType.FEAT
    assert proposal.message == "Add new feature"
    assert len(proposal.files) == 2


def test_analysis_result():
    """Test AnalysisResult model."""
    result = AnalysisResult(
        proposals=[
            CommitProposal(
                type=CommitType.FEAT,
                message="Feature",
                files=["a.py"],
                reasoning="",
            ),
            CommitProposal(
                type=CommitType.DOCS,
                message="Docs",
                files=["README.md"],
                reasoning="",
            ),
        ],
        has_multiple_concerns=True,
    )

    assert len(result.proposals) == 2
    assert result.has_multiple_concerns is True


def test_agent_config_validation():
    """Test AgentConfig validation."""
    # Valid config
    config = AgentConfig(max_turns=5)
    assert config.max_turns == 5

    # Invalid max_turns (too high)
    with pytest.raises(ValidationError):
        AgentConfig(max_turns=100)

    # Invalid max_turns (too low)
    with pytest.raises(ValidationError):
        AgentConfig(max_turns=0)
