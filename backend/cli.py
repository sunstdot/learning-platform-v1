"""TopDown Learning Platform - CLI 命令行工具

支持通过命令行管理书籍：
  - github: 从 GitHub URL 获取并解析书籍
  - books:  查看已有书籍列表
  - parse:  解析本地 Markdown 文件
  - server: 启动后端服务
"""

import json
import os
import sys

# Ensure the backend directory is in the Python path
sys.path.insert(0, os.path.dirname(__file__))

DATA_DIR = os.path.join(os.path.dirname(__file__), "data", "books")


def cmd_github():
    """从 GitHub 仓库获取并解析书籍"""
    from github_fetcher import fetch_from_github
    from services.book_parser import split_markdown, annotate_chunks, _slugify

    url = input("\n请输入 GitHub URL（仓库地址或文件地址）:\n> ").strip()
    if not url:
        print("请输入一个 URL。")
        return

    print()
    result = fetch_from_github(url)

    files = result["files"]
    repo_name = result["repo_name"]
    print(f"\n  获取到 {len(files)} 个内容文件")

    # Merge all markdown files into one content string
    all_content = ""
    for f in files:
        all_content += f"\n# {f['path']}\n\n{f['content']}\n"

    # Parse
    print("  正在解析内容...")
    chunks = split_markdown(all_content)
    print(f"  拆分为 {len(chunks)} 个内容块")

    # Annotate with LLM
    do_annotate = input("\n是否用 AI 标注内容类型？(y/n, 默认 y): ").strip().lower()
    if do_annotate in ("", "y", "yes"):
        print("  正在标注内容类型...\n")
        chunks = annotate_chunks(chunks)

    # Save
    book_id = _slugify(repo_name)
    book_data = {
        "book_id": book_id,
        "title": repo_name,
        "chunks": chunks,
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    output_path = os.path.join(DATA_DIR, f"{book_id}.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(book_data, f, indent=2, ensure_ascii=False)

    print(f"  已保存: {output_path}")
    print(f"  书籍 ID: {book_id}")
    print(f"  内容块数: {len(chunks)}")
    print(f"\n  可以在前端选择《{repo_name}》开始学习了！")


def cmd_books():
    """查看已有书籍列表"""
    if not os.path.isdir(DATA_DIR):
        print("\n  还没有书籍，用 github 命令从 GitHub 获取一本")
        return

    books = []
    for filename in sorted(os.listdir(DATA_DIR)):
        if not filename.endswith(".json"):
            continue
        filepath = os.path.join(DATA_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            books.append({
                "book_id": data.get("book_id", filename[:-5]),
                "title": data.get("title", ""),
                "chunks": len(data.get("chunks", [])),
            })
        except (json.JSONDecodeError, OSError):
            continue

    if not books:
        print("\n  还没有书籍，用 github 命令从 GitHub 获取一本")
        return

    print(f"\n  已有 {len(books)} 本书籍:")
    for i, b in enumerate(books, 1):
        print(f"  {i}. {b['title']}  (ID: {b['book_id']}, {b['chunks']} 块)")


def cmd_parse():
    """解析本地 Markdown 文件"""
    from services.book_parser import parse_book

    path = input("\n请输入 Markdown 文件路径:\n> ").strip().strip("'\"")

    if not os.path.exists(path):
        print(f"  文件不存在: {path}")
        return

    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    name = input("书籍名称 (默认使用文件名): ").strip()
    if not name:
        name = os.path.splitext(os.path.basename(path))[0]

    print(f"\n  正在解析《{name}》...")
    result = parse_book(name, content)
    print(f"  已保存，共 {len(result['chunks'])} 个内容块")
    print(f"  书籍 ID: {result['book_id']}")


def cmd_server():
    """启动后端 API 服务"""
    import uvicorn
    print("  启动后端服务 http://localhost:8000")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


def main():
    print("=" * 50)
    print("  TopDown Learning Platform CLI")
    print("  任务驱动的学习平台")
    print("=" * 50)

    # Show existing books
    cmd_books()

    commands = {
        "github": ("从 GitHub 获取书籍", cmd_github),
        "books": ("查看已有书籍", cmd_books),
        "parse": ("解析本地 Markdown", cmd_parse),
        "server": ("启动后端服务", cmd_server),
        "quit": ("退出", None),
    }

    while True:
        print("\n可用命令:")
        for cmd, (desc, _) in commands.items():
            print(f"  {cmd:8s} - {desc}")

        choice = input("\n> ").strip().lower()

        if choice == "quit":
            print("再见！")
            break
        elif choice in commands and commands[choice][1]:
            try:
                commands[choice][1]()
            except KeyboardInterrupt:
                print("\n已取消。")
            except Exception as e:
                print(f"\n  出错: {e}")
        else:
            print("未知命令，请重新输入。")


# Support direct GitHub URL as argument: python cli.py github <url>
if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "github":
        # Direct mode: python cli.py github <url>
        from github_fetcher import fetch_from_github
        from services.book_parser import split_markdown, annotate_chunks, _slugify

        url = sys.argv[2]
        print(f"  从 GitHub 获取: {url}\n")
        result = fetch_from_github(url)
        files = result["files"]
        repo_name = result["repo_name"]
        print(f"\n  获取到 {len(files)} 个内容文件")

        all_content = ""
        for f in files:
            all_content += f"\n# {f['path']}\n\n{f['content']}\n"

        chunks = split_markdown(all_content)
        print(f"  拆分为 {len(chunks)} 个内容块")
        print("  正在标注内容类型...")
        chunks = annotate_chunks(chunks)

        book_id = _slugify(repo_name)
        book_data = {"book_id": book_id, "title": repo_name, "chunks": chunks}

        os.makedirs(DATA_DIR, exist_ok=True)
        output_path = os.path.join(DATA_DIR, f"{book_id}.json")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(book_data, f, indent=2, ensure_ascii=False)

        print(f"\n  已保存: {output_path}")
        print(f"  书籍《{repo_name}》({len(chunks)} 块) 准备就绪！")
    elif len(sys.argv) >= 2 and sys.argv[1] == "server":
        cmd_server()
    else:
        main()
