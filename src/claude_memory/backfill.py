#!/usr/bin/env python3
"""
Backfill insights from full conversation history.

Processes all 4,894 entries in batches using Haiku for speed.
"""

from pathlib import Path

from .parser import HistoryParser


INSIGHTS_DIR = Path.home() / ".claude" / "cc-recall" / "insights"
INDEX_FILE = INSIGHTS_DIR / "index.md"
BATCH_SIZE = 100


def get_total_entries() -> int:
    """Get total number of conversation entries."""
    parser = HistoryParser()
    entries = parser.parse()
    return len(entries)


def get_history_chunk(start: int, end: int) -> str:
    """
    Get a chunk of conversation history.

    Args:
        start: Start index
        end: End index

    Returns:
        Formatted conversation text for this chunk
    """
    parser = HistoryParser()
    entries = parser.parse()

    chunk = entries[start:end]

    # Format as conversation
    formatted = []
    for entry in chunk:
        display = entry.display
        date_str = entry.date_str

        # Truncate very long content
        if len(display) > 3000:
            display = display[:3000] + "...[truncated]"

        formatted.append(f"**[{date_str}]**\n{display}\n")

    return "\n".join(formatted)


def read_current_insights() -> str:
    """Read all current insights for context."""
    if not INDEX_FILE.exists():
        return "No insights exist yet."

    return INDEX_FILE.read_text()


def generate_backfill_prompts(output_dir: Path):
    """
    Generate synthesis prompts for all batches.

    User can then process these with Haiku in Claude Code.

    Args:
        output_dir: Directory to save batch prompts
    """
    total = get_total_entries()
    num_batches = (total // BATCH_SIZE) + 1

    print(f"Total entries: {total}")
    print(f"Batch size: {BATCH_SIZE}")
    print(f"Number of batches: {num_batches}")
    print(f"Output directory: {output_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)

    for i in range(num_batches):
        start = i * BATCH_SIZE
        end = min((i + 1) * BATCH_SIZE, total)

        print(f"Generating batch {i+1}/{num_batches} (entries {start}-{end})...")

        # Get this chunk
        chunk = get_history_chunk(start, end)

        # Get current insights (or use from previous batch)
        if i == 0:
            current_insights = read_current_insights()
        else:
            # For subsequent batches, reference the previous batch output
            current_insights = f"[Read from batch-{i:02d}-output.md]"

        # Generate prompt
        prompt = f"""# Backfill Synthesis - Batch {i+1}/{num_batches}

**Processing entries {start}-{end} of {total}**

## Task

Update coding insights with this batch of conversations.

## Current Insights

{current_insights if i == 0 else f"Previous batch output: batch-{i:02d}-output.md"}

## New Conversations (Batch {i+1})

{chunk}

## Instructions

Extract and update insights:

1. **Architectural Patterns**
   - How does this developer structure code?
   - Consistent patterns across conversations?

2. **Problem-Solutions**
   - What problems recur?
   - What solutions work?

3. **Decisions**
   - What technical choices are made?
   - What's the rationale?

4. **Learning**
   - What concepts are being explored?

## Output Format

Provide:

1. **Updated index.md** (full content)
2. **New/updated category files** (full content for each)

Example:
```markdown
## Updated Index

[Full index.md content here]

## Updated Files

### insights/architectural/api-patterns.md
[Full file content]

### insights/problems/async-errors.md
[Full file content]
```

## Important

- Merge with existing insights (update, don't replace)
- Use cross-references to avoid duplication
- Be specific: include project names, dates, examples
- If no new insights, just say "No updates for this batch"

---

**Save your output to: batch-{i+1:02d}-output.md**
**Then load it when processing batch {i+2} for continuity.**
"""

        # Save prompt
        prompt_file = output_dir / f"batch-{i+1:02d}-prompt.md"
        prompt_file.write_text(prompt)

    print(f"\n✅ Generated {num_batches} batch prompts in {output_dir}")
    print(f"\nNext steps:")
    print(f"1. Switch Claude Code to Haiku model")
    print(f"2. Process each batch prompt in order")
    print(f"3. Save output as batch-XX-output.md")
    print(f"4. Use output as input for next batch")
    print(f"\nEstimated time with Haiku: ~{num_batches * 5} seconds (~{num_batches * 5 / 60:.1f} minutes)")


def main():
    """Main entry point."""
    import sys

    if "--generate-prompts" in sys.argv:
        output_dir = Path("/tmp/cc-recall-backfill")
        generate_backfill_prompts(output_dir)
    else:
        print("Usage: uv run backfill-insights --generate-prompts")
        print("\nThis generates batch prompts for processing with Haiku.")


if __name__ == "__main__":
    main()
