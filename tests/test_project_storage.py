import tempfile
import unittest
from pathlib import Path

from project_storage import PROJECT_FOLDERS, create_project_dir


class ProjectStorageTests(unittest.TestCase):
    def test_project_creation_includes_references_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            project_dir = create_project_dir(Path(directory), "My manuscript project", lambda _: "my-project")

            self.assertTrue(project_dir.is_dir())
            self.assertEqual(set(PROJECT_FOLDERS), {path.name for path in project_dir.iterdir() if path.is_dir()})
            self.assertTrue((project_dir / "references").is_dir())


if __name__ == "__main__":
    unittest.main()
