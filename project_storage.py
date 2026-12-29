from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable


PROJECT_FOLDERS = ("research", "chapters", "diagrams", "reviews", "references")


def create_project_dir(workspace: Path, title: str, slugger: Callable[[str], str]) -> Path:
    """Create the project directory and all folders used by workflow artifacts."""
    workspace.mkdir(parents=True, exist_ok=True)
    project_dir = workspace / slugger(title)
    if project_dir.exists():
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        project_dir = workspace / f"{project_dir.name}-{stamp}"
    for folder in PROJECT_FOLDERS:
        (project_dir / folder).mkdir(parents=True, exist_ok=True)
    return project_dir
