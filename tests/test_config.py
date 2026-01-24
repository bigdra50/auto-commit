"""Tests for configuration management."""

import tempfile
from pathlib import Path

import pytest

from auto_commit.config import load_toml_config, _deep_merge
from auto_commit.models import AutoCommitConfig, EmojiFormat


def test_default_config():
    """Test default configuration values."""
    config = AutoCommitConfig()

    assert config.auth.prefer_oauth is True
    assert config.commit.language == "ja"
    assert config.commit.auto_split is True
    assert config.gitmoji.enabled is True
    assert config.gitmoji.format == EmojiFormat.SHORTCODE


def test_deep_merge():
    """Test deep merge of dictionaries."""
    base = {"a": 1, "b": {"c": 2, "d": 3}}
    override = {"b": {"c": 10}, "e": 5}

    _deep_merge(base, override)

    assert base == {"a": 1, "b": {"c": 10, "d": 3}, "e": 5}


def test_load_toml_config_nonexistent():
    """Test loading non-existent config file."""
    result = load_toml_config(Path("/nonexistent/path.toml"))
    assert result == {}


def test_load_toml_config():
    """Test loading TOML config file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
        f.write("""
[commit]
language = "en"
auto_split = false

[gitmoji]
enabled = false
""")
        f.flush()

        result = load_toml_config(Path(f.name))

        assert result["commit"]["language"] == "en"
        assert result["commit"]["auto_split"] is False
        assert result["gitmoji"]["enabled"] is False


def test_prefix_config():
    """Test custom prefix configuration."""
    config = AutoCommitConfig()

    assert config.prefix.feat == ":sparkles:"
    assert config.prefix.fix == ":bug:"
    assert config.prefix.docs == ":memo:"
