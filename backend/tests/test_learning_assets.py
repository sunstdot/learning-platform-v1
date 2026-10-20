import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from services.workbench_export import workbench_archive


class LearningAssetTests(unittest.TestCase):
    def test_download_has_code_and_instructions_but_no_runtime_data(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("run.py", "README.md", "requirements.txt", "course.ipynb", "data/corpus.txt", "artifacts/private.json", ".env", "__pycache__/run.py"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture")
            with zipfile.ZipFile(io.BytesIO(workbench_archive(root))) as archive:
                names = set(archive.namelist())
                self.assertEqual(names, {f"learning_workbench/{name}" for name in ("run.py", "README.md", "requirements.txt", "course.ipynb", "data/corpus.txt")})


if __name__ == "__main__":
    unittest.main()
