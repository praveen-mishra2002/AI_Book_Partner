import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from diagram_renderer import ensure_mermaid_cli, render_mermaid


class DiagramRendererTests(unittest.TestCase):
    @patch("diagram_renderer.shutil.which", return_value=None)
    def test_missing_cli_has_install_instructions(self, _which):
        with self.assertRaisesRegex(RuntimeError, "npm install -g @mermaid-js/mermaid-cli"):
            ensure_mermaid_cli()

    @patch("diagram_renderer.shutil.which", return_value="mmdc")
    @patch("diagram_renderer.subprocess.run")
    def test_render_writes_png_using_mermaid_cli(self, run, _which):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "chapter-01.mmd"
            output = root / "chapter-01.png"
            source.write_text("flowchart TD\n A --> B\n", encoding="utf-8")

            def create_png(command, **_kwargs):
                Path(command[command.index("-o") + 1]).write_bytes(b"PNG bytes")
                return subprocess.CompletedProcess(command, 0, "", "")

            run.side_effect = create_png
            rendered = render_mermaid(source, output)
            rendered_bytes = output.read_bytes()

        self.assertEqual(rendered, output)
        self.assertEqual(rendered_bytes, b"PNG bytes")
        self.assertEqual(run.call_args.args[0][0], "mmdc")


if __name__ == "__main__":
    unittest.main()
