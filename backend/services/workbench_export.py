"""Package the same learning project for online and offline downloads."""
import io
import zipfile
from pathlib import Path

WORKBENCH_DIR = Path(__file__).resolve().parents[2] / "learning_workbench"


def workbench_archive(directory=WORKBENCH_DIR):
    directory = Path(directory)
    if not (directory / "run.py").is_file():
        raise FileNotFoundError("共用代码工程尚未安装")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(directory.rglob("*")):
            relative = path.relative_to(directory)
            if any(part.startswith(".") or part in {"__pycache__", "artifacts", "venv", "node_modules"} for part in relative.parts):
                continue
            if path.is_file() and path.suffix in {".py", ".ipynb", ".md", ".txt", ".json", ".csv"}:
                archive.write(path, Path("learning_workbench") / relative)
    return buffer.getvalue()
