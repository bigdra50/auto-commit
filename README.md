# auto-commit

Git auto-commit CLI using Claude Agent SDK with gitmoji support.

## Features

- AI-powered commit message generation
- Automatic detection and splitting of multiple concerns
- Gitmoji support (shortcode or emoji format)
- Respects existing `.gitmojirc.json` settings
- Global and project-level configuration
- OAuth-first authentication with API key fallback

## Installation

```bash
# Using uvx (recommended)
uvx auto-commit

# Or install with pip
pip install auto-commit
```

## Usage

```bash
# Auto-commit staged changes
auto-commit

# Preview without committing
auto-commit --dry-run

# Provide a hint for the commit message
auto-commit -m "fix login issue"

# Initialize configuration
auto-commit init           # Global config
auto-commit init --local   # Project config

# Show current configuration
auto-commit config
```

## Configuration

### Configuration Files

Configuration is loaded in the following priority order:

1. `.auto-commit.toml` (project local) - highest priority
2. `~/.config/auto-commit/config.toml` (global)
3. `.gitmojirc.json` (gitmoji-cli compatibility)
4. Default values

### Example Configuration

```toml
# ~/.config/auto-commit/config.toml

[auth]
prefer_oauth = true  # Use OAuth if available, fallback to API key

[commit]
language = "ja"      # Commit message language: "ja" or "en"
auto_split = true    # Automatically split multiple concerns

[gitmoji]
enabled = true
format = "shortcode"  # "shortcode" (:sparkles:) or "emoji" (✨) or "none"

[prefix]
feat = ":sparkles:"
fix = ":bug:"
docs = ":memo:"
style = ":art:"
refactor = ":recycle:"
perf = ":zap:"
test = ":white_check_mark:"
chore = ":wrench:"

[agent]
model = "claude-sonnet-4-20250514"
max_turns = 10
```

### Project-Specific Configuration

Create `.auto-commit.toml` in your project root to override global settings:

```toml
# .auto-commit.toml

[commit]
language = "en"  # This project uses English

[gitmoji]
enabled = false  # Disable gitmoji for this project

[prefix]
feat = "feat:"
fix = "fix:"
```

## How It Works

1. Analyzes staged changes using Claude AI
2. Identifies distinct concerns (features, fixes, docs, etc.)
3. If multiple concerns detected, automatically splits into separate commits
4. Generates appropriate commit messages with gitmoji prefixes
5. Executes commits

## Authentication

Authentication is handled by the Claude Code SDK:

1. **OAuth** (default, if available): Uses Claude Code OAuth token
2. **API Key** (fallback): Uses `ANTHROPIC_API_KEY` environment variable

Set `prefer_oauth = false` in config to prefer API key authentication.

## License

MIT
