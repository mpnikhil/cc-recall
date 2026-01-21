"""Parser for Claude Code session files."""

import json
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ChatEntry:
    """Represents a single chat entry from history."""

    display: str
    timestamp: int
    project: Optional[str] = None
    session_id: Optional[str] = None

    @property
    def datetime(self) -> datetime:
        """Convert timestamp to datetime object."""
        return datetime.fromtimestamp(self.timestamp / 1000)

    @property
    def date_str(self) -> str:
        """Human-readable date string."""
        return self.datetime.strftime("%Y-%m-%d %H:%M:%S")


class HistoryParser:
    """Parser for Claude Code history.jsonl file."""

    def __init__(self, history_path: Optional[Path] = None):
        """Initialize parser with path to history file.

        Args:
            history_path: Path to history.jsonl file. Defaults to ~/.claude/history.jsonl
        """
        if history_path is None:
            history_path = Path.home() / ".claude" / "history.jsonl"
        self.history_path = Path(history_path)

        if not self.history_path.exists():
            raise FileNotFoundError(f"History file not found: {self.history_path}")

    def parse(self) -> List[ChatEntry]:
        """Parse the history file and return list of chat entries.

        Returns:
            List of ChatEntry objects
        """
        entries = []

        with open(self.history_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue

                try:
                    data = json.loads(line)
                    entry = ChatEntry(
                        display=data.get('display', ''),
                        timestamp=data.get('timestamp', 0),
                        project=data.get('project'),
                        session_id=data.get('sessionId')
                    )
                    entries.append(entry)
                except json.JSONDecodeError as e:
                    print(f"Warning: Failed to parse line {line_num}: {e}")
                    continue
                except Exception as e:
                    print(f"Warning: Error processing line {line_num}: {e}")
                    continue

        return entries

    def get_unique_projects(self) -> List[str]:
        """Get list of unique projects from history.

        Returns:
            Sorted list of unique project paths
        """
        entries = self.parse()
        projects = {e.project for e in entries if e.project}
        return sorted(projects)

    def filter_by_project(self, project: str) -> List[ChatEntry]:
        """Filter entries by project.

        Args:
            project: Project path to filter by

        Returns:
            List of ChatEntry objects for the specified project
        """
        entries = self.parse()
        return [e for e in entries if e.project == project]

    def filter_by_date_range(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[ChatEntry]:
        """Filter entries by date range.

        Args:
            start_date: Start date (inclusive). None for no start limit.
            end_date: End date (inclusive). None for no end limit.

        Returns:
            List of ChatEntry objects within the date range
        """
        entries = self.parse()
        filtered = []

        for entry in entries:
            if start_date and entry.datetime < start_date:
                continue
            if end_date and entry.datetime > end_date:
                continue
            filtered.append(entry)

        return filtered


def main():
    """Test the parser."""
    parser = HistoryParser()
    entries = parser.parse()

    print(f"Total entries: {len(entries)}")
    print(f"\nUnique projects: {len(parser.get_unique_projects())}")

    if entries:
        print(f"\nSample entries:")
        for entry in entries[:5]:
            print(f"  [{entry.date_str}] {entry.display[:60]}...")
            print(f"    Project: {entry.project}")
            print()


if __name__ == "__main__":
    main()
