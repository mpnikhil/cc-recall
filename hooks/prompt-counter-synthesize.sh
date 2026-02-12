#!/bin/bash
#
# UserPromptSubmit Hook: Auto-synthesize insights every 20 prompts
#
# This hook fires on every user prompt and tracks a counter.
# Every 20th prompt, it triggers background synthesis.
#

set -e

# State file to track prompt count
STATE_DIR="$HOME/.cc-recall"
STATE_FILE="$STATE_DIR/prompt-count.json"
SYNTHESIS_LOG="$STATE_DIR/synthesis.log"

# Ensure state directory exists
mkdir -p "$STATE_DIR"

# Initialize or read current state
if [ -f "$STATE_FILE" ]; then
    CURRENT_COUNT=$(jq -r '.prompt_count // 0' "$STATE_FILE" 2>/dev/null || echo "0")
    LAST_SYNTHESIS=$(jq -r '.last_synthesis_prompt // 0' "$STATE_FILE" 2>/dev/null || echo "0")
else
    CURRENT_COUNT=0
    LAST_SYNTHESIS=0
fi

# Increment counter
NEW_COUNT=$((CURRENT_COUNT + 1))

# Save updated count
cat > "$STATE_FILE" <<EOF
{
  "prompt_count": $NEW_COUNT,
  "last_synthesis_prompt": $LAST_SYNTHESIS,
  "last_updated": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
}
EOF

# Check if we should synthesize (every 20 prompts)
PROMPTS_SINCE_SYNTHESIS=$((NEW_COUNT - LAST_SYNTHESIS))

if [ $PROMPTS_SINCE_SYNTHESIS -ge 20 ]; then
    # Log synthesis trigger
    echo "[$(date)] Synthesis triggered at prompt $NEW_COUNT (20 prompts since last synthesis)" >> "$SYNTHESIS_LOG"

    # Update last synthesis count
    cat > "$STATE_FILE" <<EOF
{
  "prompt_count": $NEW_COUNT,
  "last_synthesis_prompt": $NEW_COUNT,
  "last_updated": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
}
EOF

    # Run synthesis in background (non-blocking)
    cd "$HOME/memory-projects/cc-recall" && \
        uv run synthesize-insights --incremental >> "$SYNTHESIS_LOG" 2>&1 &

    # Log background process
    echo "[$(date)] Synthesis started in background (PID: $!)" >> "$SYNTHESIS_LOG"
fi

# Exit successfully (non-blocking)
exit 0
