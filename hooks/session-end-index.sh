#!/usr/bin/env bash
# Auto-index new chat entries when Claude Code session ends

# Path to cc-recall project (update this to your installation path)
MEMORY_DIR="/Users/nikhilpujari/memory-projects/cc-recall"

# Change to the memory directory and run incremental indexing
cd "$MEMORY_DIR" && uv run index-new --silent 2>/dev/null

# Always exit 0 - don't block session end if indexing fails
exit 0
