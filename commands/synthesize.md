# /synthesize - Capture insights from current session

## Purpose
Synthesize insights from the current conversation and update your persistent memory.

## What It Does
1. Reads the current session conversation
2. Extracts patterns, decisions, problems solved, and learning
3. Updates `~/memory-projects/cc-recall/insights/index.md`
4. Maintains your coding knowledge base

## When to Use
- After solving a complex problem
- After making important decisions
- After completing a feature
- When you want to capture what you learned

## How It Works

```bash
# Run synthesis on current session
cd ~/memory-projects/cc-recall
uv run synthesize-insights --incremental
```

## Process

You will:
1. Read the last ~50 conversation entries
2. Read current insights from `~/.claude/cc-recall/insights/index.md`
3. Generate synthesis prompt
4. Extract new insights in these categories:
   - **Architectural Patterns** - Code structure, design decisions
   - **Problem-Solutions** - Bugs encountered and fixes
   - **Decisions** - Technical choices with rationale
   - **Learning** - Topics being explored
5. Update the insights file with merged content

## Output Format

Provide the updated insights as a complete markdown file in this structure:

```markdown
# Coding Insights Index

Last updated: [current date]

## Architectural Patterns

[patterns with: summary, projects, last updated]

## Problem-Solutions

[problems with: summary, occurrences, last updated]

## Decisions

[decisions with: rationale, trade-offs, last updated]

## Learning

[learning topics with: status, current focus]

---

💡 **Usage:** Load this index at session start...
```

## Important Notes

- Merge with existing insights (don't replace)
- Be specific: include project names, dates, evidence
- Update "Last updated" timestamps
- If no new insights, return existing content unchanged
- Keep summaries concise (1-2 sentences each)

---

**After synthesis completes, let the user know:**
- How many new insights were added
- What categories were updated
- Path to the insights file
