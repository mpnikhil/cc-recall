#!/usr/bin/env bash
# Installation script for Claude Code Semantic Memory

set -e

echo "🚀 Installing Claude Code Semantic Memory..."

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ uv not found. Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

# Install dependencies
echo "📦 Installing dependencies..."
cd "$SCRIPT_DIR"
uv sync

# Run initial full index
echo "🔍 Performing initial index of your chat history..."
uv run index-sessions

# Install slash commands
echo "💬 Installing slash commands..."
COMMANDS_DIR="$HOME/.claude/commands"
mkdir -p "$COMMANDS_DIR"
cp "$SCRIPT_DIR/commands/search-history.md" "$COMMANDS_DIR/search-history.md"
cp "$SCRIPT_DIR/commands/synthesize.md" "$COMMANDS_DIR/synthesize.md"

# Create insights directory
echo "📝 Creating insights directory..."
INSIGHTS_DIR="$HOME/.claude/cc-recall/insights"
mkdir -p "$INSIGHTS_DIR"

# Configure hooks
echo "🪝 Configuring auto-indexing and synthesis hooks..."
SETTINGS_FILE="$HOME/.claude/settings.local.json"

# Update hook scripts with correct path
sed -i.bak "s|MEMORY_DIR=\".*\"|MEMORY_DIR=\"$SCRIPT_DIR\"|" "$SCRIPT_DIR/hooks/session-end-index.sh"
rm -f "$SCRIPT_DIR/hooks/session-end-index.sh.bak"

# Make hooks executable
chmod +x "$SCRIPT_DIR/hooks/session-end-index.sh"
chmod +x "$SCRIPT_DIR/hooks/prompt-counter-synthesize.sh"

# Add hook configuration to settings.local.json
if [ -f "$SETTINGS_FILE" ]; then
    # Merge with existing settings
    echo "  Merging with existing settings..."
    python3 -c "
import json
import sys

settings_file = '$SETTINGS_FILE'
session_end_hook = '$SCRIPT_DIR/hooks/session-end-index.sh'
prompt_submit_hook = '$SCRIPT_DIR/hooks/prompt-counter-synthesize.sh'

try:
    with open(settings_file, 'r') as f:
        settings = json.load(f)
except:
    settings = {}

if 'hooks' not in settings:
    settings['hooks'] = {}

# Configure SessionEnd hook for indexing
settings['hooks']['SessionEnd'] = [
    {
        'command': session_end_hook,
        'timeout': 30
    }
]

# Configure UserPromptSubmit hook for auto-synthesis
settings['hooks']['UserPromptSubmit'] = [
    {
        'command': prompt_submit_hook,
        'timeout': 5
    }
]

with open(settings_file, 'w') as f:
    json.dump(settings, f, indent=2)

print('✓ Hooks configured')
" || echo "⚠️  Could not configure hooks automatically. Please add manually."
else
    # Create new settings file
    cat > "$SETTINGS_FILE" << EOF
{
  "hooks": {
    "SessionEnd": [
      {
        "command": "$SCRIPT_DIR/hooks/session-end-index.sh",
        "timeout": 30
      }
    ],
    "UserPromptSubmit": [
      {
        "command": "$SCRIPT_DIR/hooks/prompt-counter-synthesize.sh",
        "timeout": 5
      }
    ]
  }
}
EOF
    echo "  ✓ Created new settings.local.json with hooks"
fi

# Update CLAUDE.md with synthesis reminders
echo "📚 Updating CLAUDE.md with synthesis reminders..."
CLAUDE_MD="$HOME/.claude/CLAUDE.md"

# Check if synthesis section already exists
if [ -f "$CLAUDE_MD" ] && grep -q "Memory Synthesis" "$CLAUDE_MD"; then
    echo "  ✓ Memory Synthesis section already exists in CLAUDE.md"
else
    # Add synthesis section
    cat >> "$CLAUDE_MD" << 'EOF'

# Memory Synthesis

Periodically suggest running `/synthesize` to capture insights from our conversation:

- After solving a complex problem or bug
- After making significant architectural decisions
- After completing a feature or major refactor
- After exploring new concepts or technologies
- Roughly every 15-20 exchanges in long sessions

Keep suggestions natural and contextual. Example:
> "We've made some interesting decisions about the API architecture. Would you like me to run `/synthesize` to capture these insights for future sessions?"

EOF
    echo "  ✓ Added Memory Synthesis section to CLAUDE.md"
fi

echo ""
echo "✅ Installation complete!"
echo ""
echo "Usage:"
echo ""
echo "  Search:"
echo "    • Command line: uv run search-sessions \"your query\""
echo "    • Inside Claude Code: /search-history your query"
echo ""
echo "  Synthesis:"
echo "    • Manual: /synthesize (in Claude Code)"
echo "    • Auto: Every 20 prompts (background)"
echo "    • Suggested: Claude will suggest at key moments"
echo ""
echo "  Backfill all history:"
echo "    • uv run backfill-auto --auto"
echo ""
echo "Hooks enabled:"
echo "  • Auto-indexing on session end"
echo "  • Auto-synthesis every 20 prompts"
echo ""
echo "Insights stored at: ~/.claude/cc-recall/insights/"
echo ""
