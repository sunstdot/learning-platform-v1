"""修复 step_1 里 quote.text 丢失代码围栏的问题。

背景：书里 chunk_188 等正文本身带 ``` 围栏，但生成时把围栏剥掉了，
结果是裸代码被 Markdown 当段落渲染、首行被并进上一行。
修法：内容看起来是纯代码/终端输出时，整段补上围栏。
"""

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
CACHE = BASE / "data/cache/steps/build-a-large-language-model-cn__从零构建一个大语言模型-d0f7b127/step_1.json"

CODE_HINTS = re.compile(
    r"(^\s*(def |class |for |if |while |import |from |return |with |@|#).*)|"
    r"(\w+\(.*\)\s*$)|(=\s*[^=].*$)|(^\s*#\s*[A-Z]\s*$)|(:\s*$)",
    re.MULTILINE,
)


def looks_like_code(text: str) -> bool:
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        return False
    hits = sum(1 for line in lines if CODE_HINTS.search(line))
    return hits / len(lines) >= 0.5


def main() -> None:
    data = json.loads(CACHE.read_text(encoding="utf-8"))
    sections = data["stepDetail"]["step_v4"]["sections"]
    fixed = 0

    for section in sections:
        quote = section.get("quote")
        if not isinstance(quote, dict):
            continue
        text = quote.get("text") or ""
        if not text.strip() or "```" in text:
            continue
        if looks_like_code(text):
            quote["text"] = "```\n" + text.rstrip() + "\n```"
            fixed += 1
            print(f"小节 {section['order']} 补上围栏（{len(text)} 字）")

    CACHE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("fixed", fixed)


if __name__ == "__main__":
    main()
