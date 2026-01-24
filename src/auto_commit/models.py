"""Data models for auto-commit."""

from enum import Enum
from typing import Annotated

from pydantic import BaseModel, Field


class CommitType(str, Enum):
    """Commit types with gitmoji mapping."""

    FEAT = "feat"
    FIX = "fix"
    DOCS = "docs"
    STYLE = "style"
    REFACTOR = "refactor"
    PERF = "perf"
    TEST = "test"
    CHORE = "chore"
    REVERT = "revert"
    WIP = "wip"


class EmojiFormat(str, Enum):
    """Emoji format options."""

    SHORTCODE = "shortcode"  # :sparkles:
    EMOJI = "emoji"  # ✨
    NONE = "none"  # No emoji


class AuthConfig(BaseModel):
    """Authentication configuration."""

    prefer_oauth: bool = True


class CommitConfig(BaseModel):
    """Commit behavior configuration."""

    language: str = "ja"
    auto_split: bool = True
    require_confirmation: bool = False


class GitmojiConfig(BaseModel):
    """Gitmoji configuration."""

    enabled: bool = True
    format: EmojiFormat = EmojiFormat.SHORTCODE


class PrefixConfig(BaseModel):
    """Custom prefix configuration."""

    feat: str = ":sparkles:"
    fix: str = ":bug:"
    docs: str = ":memo:"
    style: str = ":art:"
    refactor: str = ":recycle:"
    perf: str = ":zap:"
    test: str = ":white_check_mark:"
    chore: str = ":wrench:"
    revert: str = ":rewind:"
    wip: str = ":construction:"


class AgentConfig(BaseModel):
    """Agent configuration."""

    model: str = "claude-sonnet-4-20250514"
    max_turns: Annotated[int, Field(ge=1, le=20)] = 10


class AutoCommitConfig(BaseModel):
    """Complete auto-commit configuration."""

    auth: AuthConfig = Field(default_factory=AuthConfig)
    commit: CommitConfig = Field(default_factory=CommitConfig)
    gitmoji: GitmojiConfig = Field(default_factory=GitmojiConfig)
    prefix: PrefixConfig = Field(default_factory=PrefixConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)


class CommitProposal(BaseModel):
    """A proposed commit."""

    type: CommitType
    message: str
    files: list[str]
    reasoning: str


class AnalysisResult(BaseModel):
    """Result of staged changes analysis."""

    proposals: list[CommitProposal]
    has_multiple_concerns: bool
