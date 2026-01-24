# auto-commit

Git auto-commit CLI using Claude Code SDK with gitmoji support.

## Features

- AI-powered commit message generation
- Automatic detection and splitting of multiple concerns
- Gitmoji support (shortcode or emoji format)
- Respects existing `.gitmojirc.json` and `.gitmessage` templates
- Global and project-level configuration
- OAuth-first authentication with API key fallback
- JSON output for scripting
- Shell completion (bash/zsh/fish)

## Requirements

- Python 3.12+

## Installation

```bash
# Using uv (recommended)
uv tool install auto-commit

# Or run directly from GitHub
uvx --from git+https://github.com/bigdra50/auto-commit auto-commit

# Or install with pip
pip install auto-commit
```

## Usage

```bash
# Auto-commit staged changes
acm                    # Short alias
auto-commit            # Full name

# Preview without committing
acm --dry-run

# Provide a hint for the commit message
acm -m "fix login issue"

# Output options
acm -q               # Quiet mode (errors only)
acm -v               # Verbose mode
acm --json           # JSON output for scripting

# Initialize configuration
acm init             # Global config
acm init --local     # Project config

# Show current configuration
acm config
acm config --json    # JSON format
```

## Shell Completion

Enable tab completion for your shell:

```bash
# Bash (~/.bashrc)
eval "$(acm completion bash)"

# Zsh (~/.zshrc)
eval "$(acm completion zsh)"

# Fish (~/.config/fish/config.fish)
acm completion fish | source
```

## Configuration

### Configuration Files

Configuration is loaded in the following priority order:

1. `.auto-commit.toml` (project local) - highest priority
2. `~/.config/auto-commit/config.toml` (global)
3. `.gitmessage` (commit template, project or global)
4. `.gitmojirc.json` (gitmoji-cli compatibility)
5. Default values

### Example Configuration

```toml
# ~/.config/auto-commit/config.toml

[auth]
prefer_oauth = true  # Use OAuth if available, fallback to API key

[commit]
language = "ja"              # Commit message language: "ja" or "en"
auto_split = true            # Automatically split multiple concerns
require_confirmation = false # Require user confirmation before committing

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
revert = ":rewind:"
wip = ":construction:"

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

### .gitmessage Template Support

If a `.gitmessage` file exists (project-level or `~/.gitmessage`), auto-commit uses it as a reference for commit message style. Emoji mappings in comments are automatically parsed:

```
# ✨ feat: 新機能
# 🐛 fix: バグ修正
# 📝 docs: ドキュメント

<type>: <subject>

<body>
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

## Development

```bash
# Clone and setup
git clone https://github.com/bigdra50/auto-commit.git
cd auto-commit
uv sync

# Run tests
uv run pytest

# Lint
uv run ruff check .
uv run mypy src

# Run CLI locally
uv run acm --help
```

## License

MIT
