"""Indexing script for Claude Code chat sessions."""

import chromadb
from chromadb.config import Settings
from pathlib import Path
from typing import Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from sentence_transformers import SentenceTransformer

from .parser import HistoryParser

console = Console()


class SessionIndexer:
    """Indexes Claude Code chat sessions into ChromaDB."""

    def __init__(
        self,
        db_path: Optional[Path] = None,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    ):
        """Initialize the indexer.

        Args:
            db_path: Path to ChromaDB database directory. Defaults to ./chroma_db
            model_name: Name of the sentence-transformer model to use
        """
        if db_path is None:
            db_path = Path.cwd() / "chroma_db"

        self.db_path = Path(db_path)
        self.model_name = model_name

        console.print(f"[cyan]Initializing ChromaDB at:[/cyan] {self.db_path}")
        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(anonymized_telemetry=False)
        )

        console.print(f"[cyan]Loading embedding model:[/cyan] {self.model_name}")
        self.model = SentenceTransformer(self.model_name)

        # Get or create collection with cosine similarity
        self.collection = self.client.get_or_create_collection(
            name="claude_sessions",
            metadata={
                "description": "Claude Code chat session history",
                "hnsw:space": "cosine"
            }
        )

    def index(self, history_path: Optional[Path] = None, batch_size: int = 100):
        """Index all chat entries from history file.

        Args:
            history_path: Path to history.jsonl file
            batch_size: Number of entries to process in each batch
        """
        parser = HistoryParser(history_path)
        entries = parser.parse()

        console.print(f"\n[green]Found {len(entries)} chat entries to index[/green]\n")

        # Check if already indexed
        existing_count = self.collection.count()
        if existing_count > 0:
            console.print(f"[yellow]Collection already contains {existing_count} entries[/yellow]")
            if not console.input("[yellow]Clear and re-index? (y/N):[/yellow] ").lower().startswith('y'):
                console.print("[red]Indexing cancelled[/red]")
                return

            console.print("[cyan]Clearing existing collection...[/cyan]")
            self.client.delete_collection("claude_sessions")
            self.collection = self.client.get_or_create_collection(
                name="claude_sessions",
                metadata={
                    "description": "Claude Code chat session history",
                    "hnsw:space": "cosine"
                }
            )

        # Process in batches
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("[cyan]Indexing entries...", total=len(entries))

            for i in range(0, len(entries), batch_size):
                batch = entries[i:i + batch_size]

                # Prepare batch data
                texts = [entry.display for entry in batch]
                ids = [f"entry_{i + j}" for j in range(len(batch))]
                metadatas = [
                    {
                        "timestamp": entry.timestamp,
                        "date": entry.date_str,
                        "project": entry.project or "unknown",
                        "session_id": entry.session_id or "unknown"
                    }
                    for entry in batch
                ]

                # Generate embeddings
                embeddings = self.model.encode(texts, convert_to_numpy=True).tolist()

                # Add to collection
                self.collection.add(
                    ids=ids,
                    documents=texts,
                    embeddings=embeddings,
                    metadatas=metadatas
                )

                progress.update(task, advance=len(batch))

        final_count = self.collection.count()
        console.print(f"\n[green]✓ Successfully indexed {final_count} entries![/green]")
        console.print(f"[cyan]Database location:[/cyan] {self.db_path}")

    def get_stats(self):
        """Print statistics about the indexed data."""
        count = self.collection.count()
        console.print(f"\n[cyan]Collection Statistics:[/cyan]")
        console.print(f"  Total entries: {count}")

        if count > 0:
            # Get sample to show date range
            results = self.collection.get(limit=count, include=["metadatas"])
            if results and results["metadatas"]:
                timestamps = [m["timestamp"] for m in results["metadatas"] if "timestamp" in m]
                if timestamps:
                    from datetime import datetime
                    dates = [datetime.fromtimestamp(ts / 1000) for ts in timestamps]
                    console.print(f"  Date range: {min(dates).date()} to {max(dates).date()}")

                projects = {m.get("project", "unknown") for m in results["metadatas"]}
                console.print(f"  Unique projects: {len(projects)}")


def main():
    """Main CLI entry point for indexing."""
    import argparse

    parser = argparse.ArgumentParser(description="Index Claude Code chat sessions")
    parser.add_argument(
        "--history",
        type=Path,
        help="Path to history.jsonl file (default: ~/.claude/history.jsonl)"
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path.cwd() / "chroma_db",
        help="Path to ChromaDB directory (default: ./chroma_db)"
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show statistics only"
    )

    args = parser.parse_args()

    indexer = SessionIndexer(db_path=args.db)

    if args.stats:
        indexer.get_stats()
    else:
        indexer.index(history_path=args.history)
        indexer.get_stats()


if __name__ == "__main__":
    main()
