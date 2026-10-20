"""终端: python run.py 17；Notebook: from run import run_lesson。"""
import argparse
import json

from original_course import run_lesson


def main():
    parser = argparse.ArgumentParser(description="连续课程的同一个 GPT 实验台")
    parser.add_argument("lesson", type=int, choices=range(1, 27), help="课程编号 1–26")
    parser.add_argument("--artifact-dir", help="独立实验目录；默认 ./artifacts")
    args = parser.parse_args()
    print(json.dumps(run_lesson(args.lesson, artifact_dir=args.artifact_dir), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
