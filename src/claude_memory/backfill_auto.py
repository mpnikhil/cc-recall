#!/usr/bin/env python3
"""
Automated backfill using Claude Code CLI with Haiku.

Processes all conversation history in batches using the Claude CLI
with --model haiku for fast, cheap synthesis.
"""

import subprocess
import sys
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from .parser import HistoryParser


INSIGHTS_DIR = Path.home() / ".claude" / "cc-recall" / "insights"
INDEX_FILE = INSIGHTS_DIR / "index.md"
BATCH_SIZE = 100

console = Console()


def get_total_entries() -> int:
    """Get total number of conversation entries."""
    parser = HistoryParser()
    entries = parser.parse()
    return len(entries)


def get_history_chunk(start: int, end: int) -> str:
    """Get a chunk of conversation history."""
    parser = HistoryParser()
    entries = parser.parse()
    chunk = entries[start:end]

    formatted = []
    for entry in chunk:
        display = entry.display
        date_str = entry.date_str

        if len(display) > 3000:
            display = display[:3000] + "...[truncated]"

        formatted.append(f"**[{date_str}]**\n{display}\n")

    return "\n".join(formatted)


def read_insights() -> str:
    """Read current insights."""
    if not INDEX_FILE.exists():
        return "No insights exist yet."
    return INDEX_FILE.read_text()


def synthesize_batch_with_haiku(batch_num: int, total_batches: int, chunk: str, current_insights: str) -> str:
    """
    Synthesize insights from a batch using Claude Code CLI with Haiku.

    Args:
        batch_num: Current batch number
        total_batches: Total number of batches
        chunk: Conversation chunk
        current_insights: Current insights

    Returns:
        Synthesized insights
    """
    prompt = f"""# Backfill Synthesis - Batch {batch_num}/{total_batches}

You are updating coding insights from conversation history.

## Current Insights

{current_insights}

## New Conversations (Batch {batch_num})

{chunk}

## Task

Extract and merge insights in these categories:

1. **Architectural Patterns** - Code structure preferences, design patterns
2. **Problem-Solutions** - Recurring issues and their fixes
3. **Decisions** - Technical choices with rationale
4. **Learning** - Concepts being explored

## Output Format

Return ONLY the updated insights in this exact structure:

```markdown
# Coding Insights Index

Last updated: [current date]

## Architectural Patterns

[List patterns with: summary, projects, last updated]

## Problem-Solutions

[List problems with: summary, occurrences, last updated]

## Decisions

[List decisions with: summary, rationale, last updated]

## Learning

[List learning topics with: status, current focus]
```

## Rules

- Merge with existing insights (don't replace)
- Be specific: include project names, dates
- Update "Last updated" dates
- If no new insights: return current insights unchanged
- Keep summaries concise (1-2 sentences)
"""

    # Call Claude Code CLI with Haiku model
    try:
        result = subprocess.run(
            [
                "claude",
                "--model", "haiku",
                "--print",  # Non-interactive mode
                prompt
            ],
            capture_output=True,
            text=True,
            timeout=60
        )

        if result.returncode != 0:
            console.print(f"[red]Error in batch {batch_num}:[/red]")
            console.print(result.stderr)
            return current_insights  # Return unchanged on error

        return result.stdout.strip()

    except subprocess.TimeoutExpired:
        console.print(f"[yellow]Batch {batch_num} timed out, skipping...[/yellow]")
        return current_insights
    except Exception as e:
        console.print(f"[red]Error in batch {batch_num}: {e}[/red]")
        return current_insights


def run_backfill(start_from: int = 0):
    """
    Run automated backfill of all conversation history.

    Args:
        start_from: Batch number to start from (for resuming)
    """
    total_entries = get_total_entries()
    num_batches = (total_entries // BATCH_SIZE) + 1

    console.print(f"\n[bold]Backfill Configuration:[/bold]")
    console.print(f"  Total entries: {total_entries}")
    console.print(f"  Batch size: {BATCH_SIZE}")
    console.print(f"  Number of batches: {num_batches}")
    console.print(f"  Model: Haiku (fast)")
    console.print(f"  Estimated time: ~{num_batches * 5} seconds (~{num_batches * 5 / 60:.1f} minutes)\n")

    if start_from > 0:
        console.print(f"[yellow]Resuming from batch {start_from + 1}[/yellow]\n")

    # Read initial insights
    current_insights = read_insights()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Processing batches...", total=num_batches)

        for i in range(start_from, num_batches):
            start = i * BATCH_SIZE
            end = min((i + 1) * BATCH_SIZE, total_entries)

            progress.update(task, description=f"[cyan]Batch {i+1}/{num_batches} (entries {start}-{end})")

            # Get chunk
            chunk = get_history_chunk(start, end)

            # Synthesize with Haiku
            updated_insights = synthesize_batch_with_haiku(
                batch_num=i + 1,
                total_batches=num_batches,
                chunk=chunk,
                current_insights=current_insights
            )

            # Save incrementally
            INDEX_FILE.write_text(updated_insights)
            current_insights = updated_insights

            progress.advance(task)

    console.print(f"\n[bold green]✅ Backfill complete![/bold green]")
    console.print(f"Processed all {total_entries} entries.")
    console.print(f"Insights saved to: {INDEX_FILE}")


def main():
    """Main entry point."""
    if "--auto" in sys.argv:
        start_from = 0
        if "--resume" in sys.argv:
            try:
                idx = sys.argv.index("--resume")
                start_from = int(sys.argv[idx + 1])
            except (ValueError, IndexError):
                console.print("[red]Invalid --resume argument. Usage: --resume <batch_number>[/red]")
                sys.exit(1)

        run_backfill(start_from=start_from)
    else:
        console.print("\n[bold]Automated Backfill with Haiku[/bold]\n")
        console.print("This will process all 4,894 conversation entries using Claude Code CLI with Haiku.\n")
        console.print("[bold]Usage:[/bold]")
        console.print("  uv run backfill-auto --auto              # Process all batches")
        console.print("  uv run backfill-auto --auto --resume 25  # Resume from batch 25\n")


if __name__ == "__main__":
    main()
