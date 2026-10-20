"""Export exact referenced book sections and runnable project; stdlib only."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.curriculum import get_source
from services.course_refinement import load_original, load_refinements
from services.workbench_export import workbench_archive


def export_assets(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    course = load_original()
    refinements = load_refinements()
    ids = {ref["chunk_id"] for lesson in refinements.values() for ref in lesson.get("source_refs", [])}
    ids.update(ref["chunk_id"] for lesson in refinements.values() for action in lesson["actions"] for ref in action["source_refs"])
    sources = {course["book_id"]: {cid: get_source(course["book_id"], cid) for cid in sorted(ids)}}
    (output / "sources.json").write_text(json.dumps(sources, ensure_ascii=False), encoding="utf-8")
    (output / "learning-workbench.zip").write_bytes(workbench_archive())
    print(f"[offline-export] {len(ids)} original book sections + learning-workbench.zip")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    export_assets(parser.parse_args().output)
