"""Incremental indexing for new chat entries only."""

import chromadb
from chromadb.config import Settings
from pathlib import Path
from typing import Optional
from sentence_transformers import SentenceTransformer
import sys

from .parser import HistoryParser


class IncrementalIndexer:
    """Incrementally indexes only new chat entries."""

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

        # Create db directory if it doesn't exist
        self.db_path.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(anonymized_telemetry=False)
        )

        self.model = SentenceTransformer(model_name)

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="claude_sessions",
            metadata={"description": "Claude Code chat session history"}
        )

    def index_new_entries(self, history_path: Optional[Path] = None, silent: bool = False) -> int:
        """Index only new entries that haven't been indexed yet.

        Args:
            history_path: Path to history.jsonl file
            silent: If True, suppress output

        Returns:
            Number of new entries indexed
        """
        parser = HistoryParser(history_path)
        all_entries = parser.parse()

        # Get currently indexed count
        existing_count = self.collection.count()

        # Only index entries beyond what we already have
        if len(all_entries) <= existing_count:
            if not silent:
                print(f"✓ Up to date: {existing_count} entries already indexed")
            return 0

        new_entries = all_entries[existing_count:]

        if not silent:
            print(f"Indexing {len(new_entries)} new entries...")

        # Prepare batch data
        texts = [entry.display for entry in new_entries]
        ids = [f"entry_{existing_count + j}" for j in range(len(new_entries))]
        metadatas = [
            {
                "timestamp": entry.timestamp,
                "date": entry.date_str,
                "project": entry.project or "unknown",
                "session_id": entry.session_id or "unknown"
            }
            for entry in new_entries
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

        if not silent:
            print(f"✓ Indexed {len(new_entries)} new entries (total: {self.collection.count()})")

        return len(new_entries)


def main():
    """Main CLI entry point for incremental indexing."""
    import argparse

    parser = argparse.ArgumentParser(description="Incrementally index new Claude Code chat entries")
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
        "--silent",
        action="store_true",
        help="Suppress output"
    )

    args = parser.parse_args()

    try:
        indexer = IncrementalIndexer(db_path=args.db)
        new_count = indexer.index_new_entries(history_path=args.history, silent=args.silent)
        sys.exit(0 if new_count >= 0 else 1)
    except Exception as e:
        if not args.silent:
            print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
