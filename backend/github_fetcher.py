"""从 GitHub 仓库获取书籍内容

支持：
1. 仓库 URL → clone, 选择目录, 扫描 Markdown
2. 文件 URL → 直接下载单个文件
3. 带子路径的 URL → 直接定位到指定目录
"""

import os
import re
import subprocess
import tempfile
import shutil


def fetch_from_github(url: str) -> dict:
    """
    从 GitHub URL 获取书籍内容

    Returns:
        {"type": "markdown", "files": [...], "repo_name": "..."}
    """
    url = url.strip().rstrip("/")

    if _is_file_url(url):
        return _fetch_single_file(url)

    return _fetch_repo(url)


def _is_file_url(url: str) -> bool:
    return "/blob/" in url or "raw.githubusercontent.com" in url


def _fetch_single_file(url: str) -> dict:
    raw_url = url
    if "/blob/" in url:
        raw_url = url.replace("github.com", "raw.githubusercontent.com").replace("/blob/", "/")

    filename = raw_url.split("/")[-1]
    tmp_dir = tempfile.mkdtemp(prefix="topdown_")
    local_path = os.path.join(tmp_dir, filename)

    print(f"  下载: {filename}")
    subprocess.run(["curl", "-L", "-o", local_path, raw_url], check=True, capture_output=True)

    if not os.path.exists(local_path) or os.path.getsize(local_path) == 0:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise RuntimeError(f"下载失败: {raw_url}")

    with open(local_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    shutil.rmtree(tmp_dir, ignore_errors=True)
    return {"type": "markdown", "files": [{"path": filename, "content": content}], "repo_name": os.path.splitext(filename)[0]}


def _parse_repo_url(url: str) -> tuple:
    match = re.match(r'(https?://github\.com/[^/]+/[^/]+)(?:/tree/[^/]+/(.+))?', url)
    if not match:
        raise ValueError(f"无法解析 GitHub URL: {url}")
    return match.group(1), match.group(2)


def _fetch_repo(url: str) -> dict:
    repo_url, url_sub_path = _parse_repo_url(url)
    repo_name = repo_url.rstrip("/").split("/")[-1].rstrip(".git")

    tmp_dir = tempfile.mkdtemp(prefix="topdown_")
    clone_path = os.path.join(tmp_dir, repo_name)

    print(f"  正在克隆仓库: {repo_url.split('github.com/')[-1]}")
    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, clone_path],
            check=True, capture_output=True, text=True,
        )
    except subprocess.CalledProcessError as e:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise RuntimeError(f"克隆失败: {e.stderr}")

    if url_sub_path:
        scan_root = os.path.join(clone_path, url_sub_path)
        if not os.path.exists(scan_root):
            shutil.rmtree(tmp_dir, ignore_errors=True)
            raise RuntimeError(f"路径不存在: {url_sub_path}")
        print(f"  使用 URL 中指定的路径: {url_sub_path}")
    else:
        scan_root = _let_user_choose_path(clone_path)

    print(f"  扫描: {os.path.relpath(scan_root, clone_path) if scan_root != clone_path else '(根目录)'}")
    result = _scan_for_markdown(scan_root, repo_name)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    return result


def _let_user_choose_path(clone_path: str) -> str:
    dirs_info = []
    _collect_dirs(clone_path, clone_path, depth=0, max_depth=2, result=dirs_info)

    print("\n  仓库目录结构:")
    print(f"  0. . (根目录)")
    for i, info in enumerate(dirs_info, 1):
        indent = "  " * (info["depth"] + 1)
        stats = _dir_stats(info["full_path"])
        print(f"  {i}. {indent}{info['name']}/  {stats}")

    choice = input("\n选择要解析的目录 (输入序号, 默认 0 根目录): ").strip()

    if not choice or choice == "0":
        return clone_path

    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(dirs_info):
            chosen = dirs_info[idx]["full_path"]
            print(f"  选择: {os.path.relpath(chosen, clone_path)}")
            return chosen

    manual_path = os.path.join(clone_path, choice)
    if os.path.isdir(manual_path):
        return manual_path

    print("  无效选择，使用根目录")
    return clone_path


def _collect_dirs(base_path, current_path, depth, max_depth, result):
    if depth >= max_depth:
        return
    try:
        entries = sorted(os.listdir(current_path))
    except PermissionError:
        return

    for entry in entries:
        full = os.path.join(current_path, entry)
        if not os.path.isdir(full):
            continue
        if entry.startswith(".") or entry in ("__pycache__", "node_modules", ".git", "venv"):
            continue
        rel = os.path.relpath(full, base_path)
        result.append({"name": rel, "full_path": full, "depth": depth})
        _collect_dirs(base_path, full, depth + 1, max_depth, result)


def _dir_stats(dir_path: str) -> str:
    counts = {"md": 0, "ipynb": 0}
    for root, _, files in os.walk(dir_path):
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in (".md", ".markdown"):
                counts["md"] += 1
            elif ext == ".ipynb":
                counts["ipynb"] += 1
    parts = []
    if counts["md"]:
        parts.append(f"{counts['md']} MD")
    if counts["ipynb"]:
        parts.append(f"{counts['ipynb']} Notebook")
    return f"({', '.join(parts)})" if parts else ""


def _scan_for_markdown(scan_path: str, repo_name: str) -> dict:
    markdowns = []

    for root, dirs, files in os.walk(scan_path):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules")]
        for f in files:
            full_path = os.path.join(root, f)
            rel_path = os.path.relpath(full_path, scan_path)

            if f.lower().endswith((".md", ".markdown")):
                markdowns.append({"path": full_path, "rel_path": rel_path})

    print(f"  找到: {len(markdowns)} 个 Markdown 文件")

    if not markdowns:
        raise RuntimeError("选定路径中没有找到 Markdown 文件")

    markdowns.sort(key=lambda x: x["rel_path"])
    content_files = []
    for md in markdowns:
        name = os.path.basename(md["rel_path"]).lower()
        if name in ("readme.md", "license.md", "contributing.md", "changelog.md"):
            continue
        with open(md["path"], "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        if len(content) > 100:
            content_files.append({"path": md["rel_path"], "content": content})

    if not content_files:
        raise RuntimeError("没有找到有效的 Markdown 内容文件")

    return {"type": "markdown", "files": content_files, "repo_name": repo_name}
