"""把每个小节的原书引用补成「可读的原文区块」。

目标（用户反馈）：
- 「原书出处」不只是链接，要有一个明显区块，把原文相关内容放进来；
- 想看得更细的人再点链接去书里。

做法：按小节各自对应的 chunk 取真实原文，去掉图片/HTML 噪声，
截取到可读长度（≤ 40 行、≤ 1200 字），并补上章节标题。
"""

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
CACHE = BASE / "data/cache/steps/build-a-large-language-model-cn__从零构建一个大语言模型-d0f7b127/step_17.json"
BOOK = BASE / "data/books/build-a-large-language-model-cn.json"

MAX_LINES = 40
MAX_CHARS = 1200

# 每节引用的 chunk：优先保留原引用，缺的补上，撞车的换一个更贴切的
QUOTES = {
    1: "chunk_076",   # 5.1.3 为什么选小额语料
    2: "chunk_071",   # GPT_CONFIG_124M 配置
    3: "chunk_075",   # logits 形状与展平
    4: "chunk_074",   # 输入-目标对与右移一位
    5: "chunk_077",   # Listing 5.2 损失计算函数
    6: "chunk_073",   # 5.1.2 文本生成损失
    7: "chunk_078",   # 5.2 训练 LLM（优化器）
    8: "chunk_076",   # 训练/验证集划分
    9: "chunk_077",
    10: "chunk_079",  # Listing 5.3 主训练函数
    11: "chunk_079",
    12: "chunk_072",  # Listing 5.1 生成工具函数
    13: "chunk_085",  # 5.4 保存与加载
    14: "chunk_086",  # 5.5 验证结果
}


def clean(text: str) -> str:
    """去掉图片标签、HTML 片段与多余空行，保留正文与代码。"""
    text = re.sub(r"<img[^>]*>", "", text)
    text = re.sub(r"<div[^>]*>|</div>", "", text)
    text = re.sub(r"<p[^>]*>|</p>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def excerpt(content: str) -> str:
    text = clean(content)
    lines = text.splitlines()
    out, total = [], 0
    for line in lines:
        if len(out) >= MAX_LINES or total + len(line) > MAX_CHARS:
            out.append("…")
            break
        out.append(line)
        total += len(line) + 1
    return "\n".join(out).strip()


def main() -> None:
    book = json.loads(BOOK.read_text(encoding="utf-8"))
    chunks = {c["id"]: c for c in book["chunks"]}
    data = json.loads(CACHE.read_text(encoding="utf-8"))
    sections = data["stepDetail"]["step_v4"]["sections"]

    used: dict[str, int] = {}
    for section in sections:
        cid = QUOTES.get(section["order"])
        if not cid or cid not in chunks:
            continue
        # 保证同一 step 内 chunk 不重复
        if cid in used and used[cid] != section["order"]:
            continue
        used[cid] = section["order"]
        chunk = chunks[cid]
        quote = section.get("quote") or {}
        section["quote"] = {
            "chunk_id": cid,
            "title": chunk.get("heading", ""),
            "line_range": quote.get("line_range"),
            "text": excerpt(chunk.get("content", "")),
        }

    CACHE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    for section in sections:
        q = section.get("quote") or {}
        print(section["order"], q.get("chunk_id"), "|", len(q.get("text", "")), "字 |", q.get("title", "")[:30])


if __name__ == "__main__":
    main()
