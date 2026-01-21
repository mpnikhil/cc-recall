"""Search interface for Claude Code chat sessions."""

import chromadb
from chromadb.config import Settings
from pathlib import Path
from typing import Optional, List, Dict, Any
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
from sentence_transformers import SentenceTransformer

console = Console()


class SessionSearch:
    """Search interface for Claude Code chat sessions."""

    def __init__(
        self,
        db_path: Optional[Path] = None,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    ):
        """Initialize the search interface.

        Args:
            db_path: Path to ChromaDB database directory. Defaults to ./chroma_db
            model_name: Name of the sentence-transformer model to use
        """
        if db_path is None:
            db_path = Path.cwd() / "chroma_db"

        self.db_path = Path(db_path)

        if not self.db_path.exists():
            console.print(f"[red]Error: Database not found at {self.db_path}[/red]")
            console.print("[yellow]Please run 'index-sessions' first to index your chat history[/yellow]")
            raise FileNotFoundError(f"Database not found: {self.db_path}")

        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(anonymized_telemetry=False)
        )

        try:
            self.collection = self.client.get_collection("claude_sessions")
        except Exception:
            console.print("[red]Error: Collection 'claude_sessions' not found[/red]")
            console.print("[yellow]Please run 'index-sessions' first to index your chat history[/yellow]")
            raise

        console.print(f"[cyan]Loading embedding model:[/cyan] {model_name}")
        self.model = SentenceTransformer(model_name)

    def search(
        self,
        query: str,
        n_results: int = 10,
        project_filter: Optional[str] = None,
        date_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Search for relevant chat entries.

        Args:
            query: Search query text
            n_results: Number of results to return
            project_filter: Optional project path to filter results
            date_filter: Optional date to filter results (YYYY-MM-DD format)

        Returns:
            List of search results with documents, metadata, and distances
        """
        # Generate query embedding
        query_embedding = self.model.encode(query, convert_to_numpy=True).tolist()

        # Build where clause for filtering
        where = None
        if project_filter or date_filter:
            where = {}
            if project_filter:
                where["project"] = project_filter
            if date_filter:
                where["date"] = {"$gte": date_filter}

        # Search
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"]
        )

        # Format results
        formatted_results = []
        if results and results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                formatted_results.append({
                    "document": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 0.0,
                    "similarity": 1 - results["distances"][0][i] if results["distances"] else 1.0
                })

        return formatted_results

    def display_results(self, results: List[Dict[str, Any]], query: str):
        """Display search results in a rich format.

        Args:
            results: List of search results
            query: Original search query
        """
        console.print()
        console.print(Panel(
            f"[bold cyan]Search Query:[/bold cyan] {query}\n"
            f"[bold green]Found {len(results)} results[/bold green]",
            title="Search Results"
        ))
        console.print()

        for i, result in enumerate(results, 1):
            metadata = result["metadata"]
            similarity = result["similarity"]

            # Color code similarity
            if similarity > 0.7:
                sim_color = "green"
            elif similarity > 0.5:
                sim_color = "yellow"
            else:
                sim_color = "red"

            # Create info string instead of table
            info = (
                f"[cyan]Similarity:[/cyan] [{sim_color}]{similarity:.2%}[/{sim_color}]\n"
                f"[cyan]Date:[/cyan] {metadata.get('date', 'unknown')}\n"
                f"[cyan]Project:[/cyan] {metadata.get('project', 'unknown')}\n\n"
                f"[bold]Query:[/bold]\n{result['document']}"
            )

            console.print(Panel(
                info,
                title=f"Result #{i}",
                border_style="blue"
            ))

        console.print()


def main():
    """Main CLI entry point for searching."""
    import argparse

    parser = argparse.ArgumentParser(description="Search Claude Code chat sessions")
    parser.add_argument(
        "query",
        type=str,
        help="Search query"
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path.cwd() / "chroma_db",
        help="Path to ChromaDB directory (default: ./chroma_db)"
    )
    parser.add_argument(
        "-n", "--results",
        type=int,
        default=10,
        help="Number of results to return (default: 10)"
    )
    parser.add_argument(
        "--project",
        type=str,
        help="Filter by project path"
    )
    parser.add_argument(
        "--date",
        type=str,
        help="Filter by date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON"
    )

    args = parser.parse_args()

    try:
        searcher = SessionSearch(db_path=args.db)
        results = searcher.search(
            query=args.query,
            n_results=args.results,
            project_filter=args.project,
            date_filter=args.date
        )

        if args.json:
            import json
            print(json.dumps(results, indent=2))
        else:
            searcher.display_results(results, args.query)

    except FileNotFoundError:
        console.print("\n[red]Please index your chat sessions first:[/red]")
        console.print("[cyan]  index-sessions[/cyan]\n")
        exit(1)
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]\n")
        exit(1)


if __name__ == "__main__":
    main()
