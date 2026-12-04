from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def ensure_mermaid_cli() -> str:
    """Return the Mermaid CLI executable or raise an actionable setup error."""
    executable = shutil.which("mmdc")
    if executable is None:
        raise RuntimeError(
            "Mermaid CLI was not found. Install Node.js and Mermaid CLI "
            "(npm install -g @mermaid-js/mermaid-cli), then restart the app."
        )
    return executable


def render_mermaid(source_path: Path, output_path: Path) -> Path:
    """Render a Mermaid source file to a PNG using Mermaid CLI (mmdc)."""
    executable = ensure_mermaid_cli()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [executable, "-i", str(source_path), "-o", str(output_path), "-b", "white"],
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    if result.returncode != 0 or not output_path.is_file() or output_path.stat().st_size == 0:
        detail = (result.stderr or result.stdout or "Mermaid CLI returned no diagnostic.").strip()
        raise RuntimeError(f"Could not render Mermaid diagram: {detail}")
    return output_path
