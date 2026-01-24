"""Configuration file management."""

import json
import tomllib
from pathlib import Path
from typing import Any

import tomli_w
from pydantic import ValidationError

from .models import AutoCommitConfig, EmojiFormat


def get_xdg_config_home() -> Path:
    """Get XDG_CONFIG_HOME directory."""
    import os

    xdg_config = os.environ.get("XDG_CONFIG_HOME")
    if xdg_config:
        return Path(xdg_config)
    return Path.home() / ".config"


def get_global_config_path() -> Path:
    """Get global configuration file path."""
    return get_xdg_config_home() / "auto-commit" / "config.toml"


def get_local_config_path() -> Path:
    """Get local (project) configuration file path."""
    return Path.cwd() / ".auto-commit.toml"


def get_gitmojirc_path() -> Path:
    """Get .gitmojirc.json path in current directory."""
    return Path.cwd() / ".gitmojirc.json"


def get_gitmessage_paths() -> list[Path]:
    """Get .gitmessage paths in priority order.

    Priority (highest to lowest):
    1. .gitmessage (project local)
    2. ~/.gitmessage (global)
    """
    return [
        Path.cwd() / ".gitmessage",
        Path.home() / ".gitmessage",
    ]


def load_gitmessage() -> str | None:
    """Load .gitmessage template if exists.

    Returns the template content, or None if not found.
    """
    for path in get_gitmessage_paths():
        if path.exists():
            try:
                content = path.read_text(encoding="utf-8")
                # Filter out comment lines for the actual template
                return content
            except OSError:
                continue
    return None


def parse_gitmessage_rules(content: str) -> dict[str, Any]:
    """Parse .gitmessage to extract rules from comments.

    Comments starting with # are parsed for:
    - Type definitions (e.g., "feat: 新機能")
    - Emoji mappings (e.g., "✨ feat")
    """
    rules: dict[str, Any] = {
        "types": [],
        "emoji_map": {},
        "template_text": "",
    }

    lines = content.split("\n")
    non_comment_lines = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            # Parse comment for type/emoji definitions
            comment = stripped[1:].strip()
            # Match patterns like "✨ feat: 説明" or "feat: 説明"
            import re

            emoji_type_match = re.match(r"^([\U0001F300-\U0001F9FF])\s*(\w+):", comment)
            if emoji_type_match:
                emoji, type_name = emoji_type_match.groups()
                rules["emoji_map"][type_name] = emoji
                if type_name not in rules["types"]:
                    rules["types"].append(type_name)
        else:
            non_comment_lines.append(line)

    rules["template_text"] = "\n".join(non_comment_lines).strip()
    return rules


def load_gitmojirc() -> dict[str, Any] | None:
    """Load .gitmojirc.json if exists."""
    path = get_gitmojirc_path()
    if not path.exists():
        return None
    try:
        with path.open() as f:
            result: dict[str, Any] = json.load(f)
            return result
    except (json.JSONDecodeError, OSError):
        return None


def merge_gitmojirc(config: AutoCommitConfig) -> AutoCommitConfig:
    """Merge .gitmojirc.json settings into config."""
    gitmojirc = load_gitmojirc()
    if not gitmojirc:
        return config

    # Map gitmoji-cli settings to our config
    if "emojiFormat" in gitmojirc:
        fmt = gitmojirc["emojiFormat"]
        if fmt == "emoji":
            config.gitmoji.format = EmojiFormat.EMOJI
        elif fmt == "code":
            config.gitmoji.format = EmojiFormat.SHORTCODE

    return config


def load_toml_config(path: Path) -> dict[str, Any]:
    """Load TOML configuration file."""
    if not path.exists():
        return {}
    with path.open("rb") as f:
        return tomllib.load(f)


def find_config_files() -> list[Path]:
    """Find all configuration files in priority order.

    Returns files in order of increasing priority (later overrides earlier):
    1. Global config (~/.config/auto-commit/config.toml)
    2. Local config (./.auto-commit.toml)
    """
    candidates = [
        get_global_config_path(),
        get_local_config_path(),
    ]
    return [p for p in candidates if p.exists()]


def load_config() -> AutoCommitConfig:
    """Load configuration from all sources.

    Priority (highest to lowest):
    1. .auto-commit.toml (project local)
    2. ~/.config/auto-commit/config.toml (global)
    3. .gitmojirc.json (gitmoji-cli compat)
    4. Defaults
    """
    merged: dict[str, Any] = {}

    # Load configs in priority order (global first, then local overrides)
    for path in find_config_files():
        file_config = load_toml_config(path)
        _deep_merge(merged, file_config)

    try:
        config = AutoCommitConfig.model_validate(merged)
    except ValidationError:
        config = AutoCommitConfig()

    # Apply .gitmojirc.json settings
    config = merge_gitmojirc(config)

    return config


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> None:
    """Deep merge override into base."""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value


def save_global_config(config: AutoCommitConfig) -> Path:
    """Save configuration to global config file."""
    path = get_global_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("wb") as f:
        tomli_w.dump(config.model_dump(), f)

    return path


def init_config(local: bool = False) -> Path:
    """Initialize a new configuration file with defaults."""
    config = AutoCommitConfig()
    path = get_local_config_path() if local else get_global_config_path()

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("wb") as f:
        tomli_w.dump(config.model_dump(), f)

    return path
