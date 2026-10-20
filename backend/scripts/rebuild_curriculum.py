"""Preserve original lessons and sidebar; install validated content refinements."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.curriculum import DATA_DIR
from services.course_refinement import load_original, load_refinements, install_refinements, validate_refinements


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="更新原课程正文，保留原课时、小节、右侧资料及学习记录")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()
    if args.validate_only:
        course = load_original(args.data_dir)
        book = json.loads((args.data_dir / "books" / f"{course['book_id']}.json").read_text())
        validate_refinements(course, load_refinements(args.data_dir), {c['id'] for c in book['chunks']})
        print(f"原课程验证通过：{len(course['steps'])}课，{sum(len(d['action_steps']) for d in course['lessons'].values())}个原小节")
    else:
        print(json.dumps(install_refinements(args.data_dir, args.refresh), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
