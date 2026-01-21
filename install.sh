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

# Install slash command
echo "💬 Installing /search-history slash command..."
COMMANDS_DIR="$HOME/.claude/commands"
mkdir -p "$COMMANDS_DIR"
cp "$SCRIPT_DIR/commands/search-history.md" "$COMMANDS_DIR/search-history.md"

# Configure SessionEnd hook
echo "🪝 Configuring auto-indexing hook..."
SETTINGS_FILE="$HOME/.claude/settings.local.json"

# Update the hook script with correct path
sed -i.bak "s|MEMORY_DIR=\".*\"|MEMORY_DIR=\"$SCRIPT_DIR\"|" "$SCRIPT_DIR/hooks/session-end-index.sh"
rm -f "$SCRIPT_DIR/hooks/session-end-index.sh.bak"

# Make hook executable
chmod +x "$SCRIPT_DIR/hooks/session-end-index.sh"

# Add hook configuration to settings.local.json
if [ -f "$SETTINGS_FILE" ]; then
    # Merge with existing settings
    echo "  Merging with existing settings..."
    python3 -c "
import json
import sys

settings_file = '$SETTINGS_FILE'
hook_path = '$SCRIPT_DIR/hooks/session-end-index.sh'

try:
    with open(settings_file, 'r') as f:
        settings = json.load(f)
except:
    settings = {}

if 'hooks' not in settings:
    settings['hooks'] = {}

settings['hooks']['SessionEnd'] = [
    {
        'hooks': [
            {
                'type': 'command',
                'command': hook_path,
                'timeout': 30
            }
        ]
    }
]

with open(settings_file, 'w') as f:
    json.dump(settings, f, indent=2)

print('✓ Hook configured')
" || echo "⚠️  Could not configure hook automatically. Please add manually."
else
    # Create new settings file
    cat > "$SETTINGS_FILE" << EOF
{
  "hooks": {
    "SessionEnd": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "$SCRIPT_DIR/hooks/session-end-index.sh",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
EOF
    echo "  ✓ Created new settings.local.json with hook"
fi

echo ""
echo "✅ Installation complete!"
echo ""
echo "Usage:"
echo "  • Command line: uv run search-sessions \"your query\""
echo "  • Inside Claude Code: /search-history your query"
echo ""
echo "Auto-indexing is enabled. New conversations will be indexed when sessions end."
echo ""
