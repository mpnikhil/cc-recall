#!/usr/bin/env python3
"""
Synthesize insights from coding sessions into structured markdown files.

After each Claude Code session, this extracts:
- Architectural patterns
- Problem-solutions
- Decisions
- Learning progression

Stores in markdown files for progressive disclosure.
"""

from pathlib import Path
from typing import Optional

from .parser import HistoryParser


INSIGHTS_DIR = Path.home() / ".claude" / "cc-recall" / "insights"
INDEX_FILE = INSIGHTS_DIR / "index.md"


def get_last_session(limit: int = 50) -> str:
    """
    Get the last N entries from history as context for synthesis.

    Args:
        limit: Number of recent entries to include

    Returns:
        Formatted conversation text
    """
    parser = HistoryParser()
    entries = parser.parse()

    if not entries:
        return "No conversation history found."

    # Get last N entries
    recent = entries[-limit:] if len(entries) > limit else entries

    # Format as conversation
    formatted = []
    for entry in recent:
        # ChatEntry has display and timestamp
        display = entry.display
        date_str = entry.date_str

        # Truncate very long content
        if len(display) > 5000:
            display = display[:5000] + "...[truncated]"

        formatted.append(f"**[{date_str}]**\n{display}\n")

    return "\n".join(formatted)


def read_index() -> str:
    """Read the current insights index."""
    if not INDEX_FILE.exists():
        return "No index exists yet."

    return INDEX_FILE.read_text()


def synthesize_insights(session_text: str, current_index: str) -> dict:
    """
    Synthesize insights from a session.

    This function will be called by Claude Code itself.
    For now, it returns a template that Claude should fill in.

    Args:
        session_text: The recent conversation
        current_index: Current insights index

    Returns:
        Dict with updates to make
    """

    # This is a placeholder - in practice, Claude Code will read this file
    # and synthesize the insights interactively

    synthesis_prompt = f"""
# Synthesis Task

You are updating a coding agent's persistent memory based on a recent session.

## Current Insights Index
{current_index}

## Recent Session (last ~50 entries)
{session_text}

## Your Task

Analyze the session and extract insights in these categories:

### 1. Architectural Patterns
- How does this developer structure code?
- What architectural choices do they make?
- Are there consistent patterns across projects?

### 2. Problem-Solutions
- What problems did they encounter?
- What solutions worked?
- Are there recurring issues?

### 3. Decisions
- What technical decisions were made?
- What was the rationale?
- What trade-offs were accepted?

### 4. Learning
- What is the developer learning?
- What concepts are they exploring?
- What's their current level?

## Output Format

Provide updates as:

```markdown
## UPDATES

### Index Updates
[Updated index.md content - include all existing insights + new ones]

### New/Updated Files

#### insights/architectural/[filename].md
[Full file content]

#### insights/problems/[filename].md
[Full file content]

[etc.]
```

## Rules

1. **Check for duplicates**: If insight exists, UPDATE it, don't create new
2. **Use cross-references**: Link related insights, don't duplicate content
3. **Be specific**: Include project names, dates, evidence
4. **Keep summaries short**: Index entries should be 1-2 sentences
5. **Detail in files**: Full details go in category files, not index
6. **If nothing new**: Just say "No new insights" and return current index

## Important

- Only extract insights with clear evidence from the session
- Don't infer or speculate - stick to what's explicitly discussed
- Update "Last updated" dates
- Maintain markdown formatting
"""

    return {
        "prompt": synthesis_prompt,
        "session_text": session_text,
        "current_index": current_index
    }


def write_synthesis_prompt(output_file: Optional[Path] = None):
    """
    Generate synthesis prompt and either save to file or print.

    This is meant to be run manually or via hook, and Claude Code
    will read this file to perform the synthesis.
    """
    session = get_last_session(limit=50)
    index = read_index()

    result = synthesize_insights(session, index)

    prompt = result["prompt"]

    if output_file:
        output_file.write_text(prompt)
        print(f"Synthesis prompt written to: {output_file}")
    else:
        print(prompt)


def main():
    """Main entry point for synthesis."""
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--write-prompt":
        output = Path("/tmp/synthesis-prompt.md")
        write_synthesis_prompt(output)
        print(f"\nNext step: Open this file in Claude Code and ask Claude to execute the synthesis")
    else:
        # Just print the prompt for Claude Code to use
        write_synthesis_prompt()


if __name__ == "__main__":
    main()
