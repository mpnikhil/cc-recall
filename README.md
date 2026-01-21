# cc-recall

Recall your Claude Code conversations instantly with semantic search.

## Features

- 🔍 **Semantic Search**: Find relevant conversations using natural language queries
- 📚 **Auto-Indexing**: Automatically indexes new conversations when Claude Code sessions end
- 🏠 **Local & Private**: All embeddings and data stay on your machine
- ⚡ **Fast**: Vector search powered by ChromaDB
- 🎯 **Accurate**: Uses state-of-the-art sentence-transformers model
- 💬 **Slash Command**: Search directly within Claude Code using `/search-history`

## Installation

### Prerequisites

- Python 3.10+
- [uv](https://github.com/astral-sh/uv) package manager

### Install uv (if not already installed)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Clone and Install

```bash
git clone <your-repo-url>
cd cc-recall
chmod +x install.sh
./install.sh
```

This will:
- Install dependencies with `uv`
- Index your existing chat history
- Install the `/search-history` slash command
- Configure auto-indexing on session end

**Manual Installation:**
```bash
git clone <your-repo-url>
cd cc-recall
uv sync
uv run index-sessions
cp commands/search-history.md ~/.claude/commands/
# Then configure the hook in ~/.claude/settings.local.json (see Hook Configuration section)
```

## Quick Start

### 1. Initial Setup

First, do a one-time full index of your existing chat history:

```bash
cd ~/cc-recall
uv run index-sessions
```

This will:
- Read your chat history from `~/.claude/history.jsonl`
- Generate embeddings using the sentence-transformer model
- Store vectors in a local ChromaDB database (`./chroma_db`)

### 2. Enable Auto-Indexing (Recommended)

The SessionEnd hook is already configured in `.claude/settings.local.json`. It will automatically index new conversations when your Claude Code sessions end.

To verify it's working, check after your next session:
```bash
uv run index-sessions --stats
```

### 3. Search Your History

**From Command Line:**
```bash
uv run search-sessions "how to use git hooks"
```

**Inside Claude Code:**
```
/search-history embedding models and vector databases
```

### Advanced Search Options

```bash
# Get more results
uv run search-sessions "debugging python" --results 20

# Filter by project
uv run search-sessions "API endpoints" --project "/path/to/project"

# Filter by date
uv run search-sessions "authentication" --date "2025-01-15"

# Get JSON output
uv run search-sessions "docker setup" --json
```

## Usage Examples

```bash
# Find conversations about embeddings
uv run search-sessions "embedding models and vector search"

# Find debugging sessions
uv run search-sessions "fix bug in authentication flow"

# Find setup/configuration topics
uv run search-sessions "environment setup configuration"

# View database statistics
uv run index-sessions --stats
```

## Architecture

### Components

- **Parser** (`parser.py`): Parses `~/.claude/history.jsonl` into structured entries
- **Indexer** (`index.py`): Generates embeddings and stores in ChromaDB (full re-index)
- **Incremental Indexer** (`incremental_index.py`): Adds only new entries since last index
- **Search** (`search.py`): Semantic search interface with rich CLI output
- **SessionEnd Hook** (`hooks/session-end-index.sh`): Auto-indexes new entries on session exit
- **Slash Command** (`~/.claude/commands/search-history.md`): Search from within Claude Code

### Technology Stack

- **Embedding Model**: `sentence-transformers/all-MiniLM-L6-v2`
  - 384-dimensional embeddings
  - Optimized for semantic similarity
  - Works well with technical/code content
- **Vector Database**: ChromaDB
  - Local persistent storage
  - Fast similarity search
  - No external dependencies
- **Data Source**: `~/.claude/history.jsonl`
  - Claude Code's native chat history format

## Project Structure

```
cc-recall/
├── src/
│   └── claude_memory/
│       ├── __init__.py
│       ├── parser.py              # History file parser
│       ├── index.py               # Full indexing
│       ├── incremental_index.py   # Incremental indexing
│       └── search.py              # Search interface
├── hooks/
│   └── session-end-index.sh       # Auto-index hook
├── commands/
│   └── search-history.md          # Slash command
├── install.sh                     # One-command installer
├── pyproject.toml                 # Project configuration
├── README.md
└── .gitignore
```

### How Auto-Indexing Works

1. **SessionEnd Hook**: When a Claude Code session ends, the `SessionEnd` hook triggers
2. **Incremental Index**: The hook runs `uv run index-new --silent` which:
   - Checks the current number of indexed entries
   - Parses the history file to get all entries
   - Only indexes entries beyond the last indexed count
3. **No Duplicates**: The incremental indexer is idempotent - running it multiple times won't create duplicates
4. **Silent Mode**: Runs silently in the background, doesn't interrupt your workflow

### Hook Configuration

The hook is configured in `.claude/settings.local.json`:

```json
{
  "hooks": {
    "SessionEnd": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "~/cc-recall/hooks/session-end-index.sh",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

## Development

### Install for Development

```bash
uv sync
```

### Run Tests

```bash
# Test the parser
uv run python -m claude_memory.parser

# View indexing stats
uv run index-sessions --stats
```

## Embedding Model Options

The default model (`all-MiniLM-L6-v2`) is fast and works well for most cases. You can experiment with other models by modifying the `model_name` parameter:

### Alternative Models

- `BAAI/bge-small-en-v1.5` - Better quality, slightly slower
- `sentence-transformers/all-mpnet-base-v2` - Higher quality, larger model
- Any HuggingFace sentence-transformer model

## Troubleshooting

### Database Not Found

If you see "Database not found", run the indexer first:

```bash
uv run index-sessions
```

### History File Not Found

Make sure you have Claude Code installed and have used it at least once. The history file should be at `~/.claude/history.jsonl`.

### Re-indexing

To re-index (e.g., after many new conversations):

```bash
uv run index-sessions
# Answer 'y' when prompted to clear and re-index
```

## License

MIT

## Contributing

Contributions welcome! Please feel free to submit a Pull Request.
