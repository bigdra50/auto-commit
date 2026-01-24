"""Claude Code SDK integration."""

import json
import re

from claude_code_sdk import AssistantMessage, ClaudeCodeOptions, TextBlock, query

from .config import load_config
from .git import StagedChanges, get_recent_commits
from .models import AnalysisResult, AutoCommitConfig, CommitProposal, CommitType, EmojiFormat


def build_analysis_prompt(changes: StagedChanges, config: AutoCommitConfig) -> str:
    """Build the prompt for analyzing staged changes."""
    recent_commits = get_recent_commits(10)

    prefix_map = config.prefix.model_dump()
    prefix_examples = "\n".join(f"  - {k}: {v}" for k, v in prefix_map.items())

    language_instruction = (
        "Write commit messages in Japanese."
        if config.commit.language == "ja"
        else "Write commit messages in English."
    )

    return f"""Analyze the following staged git changes and propose commit(s).

## Staged Changes

### Files
{chr(10).join(f"- {f}" for f in changes.files)}

### Diff
```
{changes.diff}
```

### Recent Commits (for style reference)
{recent_commits}

## Instructions

1. Analyze the changes to identify distinct concerns (features, fixes, docs, etc.)
2. If multiple concerns exist, propose separate commits for each
3. {language_instruction}
4. Use these prefixes for commit types:
{prefix_examples}

## Response Format

Respond with a JSON object:
```json
{{
  "proposals": [
    {{
      "type": "feat|fix|docs|style|refactor|perf|test|chore|revert|wip",
      "message": "Commit message without prefix",
      "files": ["file1.py", "file2.py"],
      "reasoning": "Brief explanation of why these changes belong together"
    }}
  ],
  "has_multiple_concerns": true|false
}}
```

IMPORTANT:
- Each proposal should contain files that belong to a single logical change
- The "message" field should NOT include the prefix/emoji - it will be added automatically
- Order proposals logically (e.g., refactor before feat, feat before docs)
- You MUST respond with ONLY the JSON object, no other text or explanation
- Do NOT use any tools, just analyze the diff and respond with JSON
"""


def parse_analysis_response(response: str) -> AnalysisResult:
    """Parse the agent's analysis response."""
    # Extract JSON from response
    json_match = re.search(r"```json\s*(.*?)\s*```", response, re.DOTALL)
    if json_match:
        json_str = json_match.group(1)
    else:
        # Try to find raw JSON
        json_match = re.search(r"\{.*\}", response, re.DOTALL)
        if json_match:
            json_str = json_match.group(0)
        else:
            # Include response preview in error for debugging
            preview = response[:500] if response else "(empty)"
            raise ValueError(f"No JSON found in response. Preview: {preview}")

    data = json.loads(json_str)

    proposals = []
    for p in data.get("proposals", []):
        try:
            commit_type = CommitType(p["type"])
        except ValueError:
            commit_type = CommitType.CHORE

        proposals.append(
            CommitProposal(
                type=commit_type,
                message=p["message"],
                files=p["files"],
                reasoning=p.get("reasoning", ""),
            )
        )

    return AnalysisResult(
        proposals=proposals,
        has_multiple_concerns=data.get("has_multiple_concerns", len(proposals) > 1),
    )


def format_commit_message(proposal: CommitProposal, config: AutoCommitConfig) -> str:
    """Format the final commit message with prefix."""
    prefix_map = config.prefix.model_dump()
    prefix = prefix_map.get(proposal.type.value, "")

    if not config.gitmoji.enabled:
        # Use conventional commit format without emoji
        return f"{proposal.type.value}: {proposal.message}"

    if config.gitmoji.format == EmojiFormat.EMOJI:
        # Convert shortcode to emoji
        emoji_map = {
            ":sparkles:": "✨",
            ":bug:": "🐛",
            ":memo:": "📝",
            ":art:": "🎨",
            ":recycle:": "♻️",
            ":zap:": "⚡",
            ":white_check_mark:": "✅",
            ":wrench:": "🔧",
            ":rewind:": "⏪",
            ":construction:": "🚧",
        }
        prefix = emoji_map.get(prefix, prefix)

    return f"{prefix} {proposal.type.value}: {proposal.message}"


async def analyze_changes(changes: StagedChanges) -> AnalysisResult:
    """Analyze staged changes using Claude Code SDK."""
    config = load_config()
    prompt = build_analysis_prompt(changes, config)

    full_response = ""
    async for message in query(
        prompt=prompt,
        options=ClaudeCodeOptions(
            model=config.agent.model,
            max_turns=1,
            allowed_tools=[],  # Disable tools for pure text response
        ),
    ):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    full_response += block.text

    if not full_response.strip():
        raise ValueError("Empty response from Claude Code SDK")

    return parse_analysis_response(full_response)
