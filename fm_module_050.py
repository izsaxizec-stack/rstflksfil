"""OpenFileManager Python Module #050."""
from pathlib import Path


def describe_module() -> dict:
    return {
        "id": 50,
        "language": "python",
        "role": "file-manager-extension",
    }


def list_entries(directory: str) -> list[str]:
    target = Path(directory)
    if not target.exists() or not target.is_dir():
        return []
    return sorted(p.name for p in target.iterdir())
