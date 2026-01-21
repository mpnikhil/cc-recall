---
allowed-tools: Bash(cd ~/cc-recall && uv run search-sessions *)
description: Search your Claude Code chat history using semantic search
---

# Search Chat History

Performs semantic search across your entire Claude Code chat history to find relevant past conversations.

## Purpose

This command uses vector embeddings and semantic search to help you find relevant past conversations from your Claude Code history. It's useful when you want to recall:
- What you discussed about a specific topic
- How you solved a similar problem before
- Past conversations about a particular project or technology

## Instructions

1. Parse the user's query from their message after `/search-history`
2. Run the search command: `Bash(cd ~/cc-recall && uv run search-sessions "query" -n 5)`
3. Present the results in a clear, organized format
4. Highlight the most relevant matches based on similarity scores

## Parameters

- **query** (required): The search query - can be a question, topic, or keywords
- **-n**: Number of results (default: 5, can be adjusted based on user request)
- **--project**: Filter by project path (optional)
- **--date**: Filter by date YYYY-MM-DD (optional)

## Examples

### Example 1: Basic Search
User: `/search-history embedding models`

You should:
1. Execute: `Bash(cd ~/cc-recall && uv run search-sessions "embedding models" -n 5)`
2. Parse and format the results
3. Show the most relevant conversations with dates and similarity scores

### Example 2: Search with More Results
User: `/search-history debugging issues -n 10`

You should:
1. Execute: `Bash(cd ~/cc-recall && uv run search-sessions "debugging issues" -n 10)`
2. Display top 10 results

### Example 3: Project-Specific Search
User: `/search-history API endpoints --project /path/to/project`

You should:
1. Execute: `Bash(cd ~/cc-recall && uv run search-sessions "API endpoints" --project "/path/to/project" -n 5)`
2. Show only results from that project

## Notes

- The search uses sentence-transformers embeddings for semantic similarity
- Results include similarity scores (higher = more relevant)
- The database must be indexed first with `uv run index-sessions`
- If you get an error about missing database, tell the user to run: `cd ~/cc-recall && uv run index-sessions`
