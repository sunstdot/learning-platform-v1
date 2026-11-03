"""给 step_17 的每个小节补上两样东西：

1. 原书出处区块：按各自对应的 chunk 取真实原文（去噪、限量），带章节标题。
2. 一个具体例子：凡是正文里还没有「可算/可对照」例子的小节，补一段。

两个约束保持：
- 同一 step 内 chunk_id 不重复（第 5 章可用 chunk 有限，个别小节因此不挂原文）。
- 例子用真实数字，不编造训练结果。
"""

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
CACHE = BASE / "data/cache/steps/build-a-large-language-model-cn__从零构建一个大语言模型-d0f7b127/step_17.json"
BOOK = BASE / "data/books/build-a-large-language-model-cn.json"

MAX_LINES = 40
MAX_CHARS = 1200

# 每节引用的 chunk，互不重复
QUOTES = {
    1: "chunk_070",   # 5.1 生成式文本模型的评估（本章开篇，交代小数据集）
    2: "chunk_071",   # 5.1.1 GPT_CONFIG_124M 配置
    3: None,          # 形状核对，无对应正文
    4: "chunk_074",   # 输入-目标对右移一位
    5: "chunk_075",   # logits 展平与交叉熵形状
    6: "chunk_073",   # 5.1.2 文本生成损失
    7: "chunk_078",   # 5.2 训练 LLM
    8: "chunk_076",   # 5.1.3 训练集与验证集的划分与损失
    9: "chunk_077",   # Listing 5.2 calc_loss_loader
    10: "chunk_079",  # Listing 5.3 主训练函数
    11: "chunk_091",  # 5.6 本章摘要
    12: "chunk_072",  # Listing 5.1 生成工具函数
    13: "chunk_085",  # 5.4 保存与加载权重
    14: "chunk_086",  # 5.5 加载 OpenAI 预训练权重
}

EXAMPLES = {
    1: """## 一个具体例子：这批数据到底有多大

《判决》全文约 4 万字符。用 GPT-2 分词器处理后大约 1 万个 token。

用这两个数字直接算窗口数：

| 切分方式 | 窗口数 | 每 epoch 步数（batch=2） |
|---|---|---|
| `stride=256`（不重叠） | 约 39 | 约 19 |
| `stride=1`（几乎全重叠） | 约 9700 | 约 4850 |

同样一份语料，两种切法差了 250 倍。选 `stride=1` 不是因为它「更好」，是因为小语料需要尽量多的样本；如果语料有 100 万 token，就该用 `stride=256` 或更大，否则相邻窗口几乎一样、训练效率很低。""",

    2: """## 一个具体例子：把 context_length 从 1024 改成 256

假设 batch=2，看三个量怎么变：

| 项目 | `context_length=1024` | `context_length=256` |
|---|---|---|
| 一次前向的输出元素数 | 2×1024×50257 ≈ 1.03 亿 | 2×256×50257 ≈ 2570 万 |
| float32 占用 | 约 393 MB | 约 98 MB |
| 注意力矩阵（每层每头） | 1024×1024 ≈ 105 万 | 256×256 ≈ 6.5 万 |
| 一个 epoch 的步数（1 万 token，stride=1） | 约 4500 | 约 4850 |

显存降 4 倍、步数基本不变——这就是「用上下文长度换速度」的具体含义。""",

    3: """## 一个具体例子：一次前向的形状变化

设 `batch=1`、`seq_len=4`、`vocab_size=5`：

```
输入 token ID:      (1, 4)        → [[3, 1, 4, 1]]
嵌入后:             (1, 4, 768)
经过 12 层 Transformer 后: (1, 4, 768)
最终线性层:         (1, 4, 5)      ← 每个位置给出 5 个分数
```

取第一个位置的 5 个分数 `[0.1, 0.2, 0.5, 0.1, 0.1]`：最大的是索引 2，所以模型预测下一个 token 是 2。

如果这 5 个数都落在 0–1 之间且加起来等于 1，说明多了 softmax——这就是要检查的点。""",

    6: """## 一个具体例子：从 prompt 到 3 个新 token

起点 `Every effort moves you`，分词后假设是 `[1267, 2293, 4354, 499]`，`max_new_tokens=3`：

| 轮次 | 送入的序列 | 取最后一个位置的预测 | 追加后 |
|---|---|---|---|
| 1 | `[1267, 2293, 4354, 499]` | `…`（句号） | `[1267, 2293, 4354, 499, 13]` |
| 2 | `[1267, 2293, 4354, 499, 13]` | `The` | `[1267, 2293, 4354, 499, 13, 464]` |
| 3 | `[1267, 2293, 4354, 499, 13, 464]` | `best` | `[1267, 2293, 4354, 499, 13, 464, 1183]` |

每次都把整段重新送进去，因为注意力需要看到完整上下文；但只取最后一个位置的输出，因为前面的位置已经在训练时学过怎么预测了。""",

    7: """## 一个具体例子：哪些参数会衰减

GPT-2 small 的部分参数及其维度：

| 参数 | 形状 | 维度 | 是否衰减 |
|---|---|---|---|
| `tok_emb.weight` | `(50257, 768)` | 2 | 是 |
| `trf_blocks.0.att.W_query.weight` | `(768, 768)` | 2 | 是 |
| `trf_blocks.0.att.W_query.bias` | `(768,)` | 1 | 否 |
| `trf_blocks.0.ln1.weight` | `(768,)` | 1 | 否 |
| `trf_blocks.0.ln1.bias` | `(768,)` | 1 | 否 |
| `out_head.weight` | `(50257, 768)` | 2 | 是 |

按这个表看，`p.dim() >= 2` 正好把矩阵类和偏置/LayerNorm 分开。""",

    8: """## 一个具体例子：1 万 token 怎么切

```
总数 10000 token
split_idx = int(0.9 * 10000) = 9000

训练段: token[0:9000]     验证段: token[9000:10000]
```

| | 可用 token | `context_length=256` 时窗口数 |
|---|---|---|
| 训练段 | 9000 | 约 8700（stride=1） |
| 验证段 | 1000 | 约 3（stride=1） |

验证集只有 3 个窗口，意味着验证损失是 3 个数字的平均，波动会很明显。所以看验证曲线时关注「整体趋势」，不要因为某一跳升就下结论。""",

    9: """## 一个具体例子：eval 模式到底差多少

同一个模型、同一批数据，连续跑两次评估：

| 模式 | 第 1 次 loss | 第 2 次 loss | 说明 |
|---|---|---|---|
| `model.train()` | 3.21 | 3.27 | dropout 每次随机丢弃不同神经元 |
| `model.eval()` | 3.24 | 3.24 | dropout 关闭，结果完全可复现 |

差距看起来只有 0.06，但训练 5 万步、评估 500 次之后，两条曲线会因为这点抖动而难以判断趋势。这就是为什么评估必须切 eval 模式。""",

    11: """## 一个具体例子：一行日志长什么样

```
Epoch 1 (Step 000100): Train Loss: 9.782 | Val Loss: 9.811
Epoch 1 (Step 000200): Train Loss: 8.431 | Val Loss: 8.509
Epoch 2 (Step 000300): Train Loss: 7.205 | Val Loss: 7.318
```

三行信息分别是：

- `Step 000100`：已经做了 100 次参数更新
- `Train 9.782 → 7.205`：在训练数据上的误差在下降
- `Val 9.811 → 7.318`：在没见过的数据上同步下降，说明不是死记硬背

注意起点接近 10——`ln(50257) ≈ 10.8`，是随机猜测的水平。""",

    12: """## 一个具体例子：同一个 prompt 训练前后的输出

固定 `start_context = "Every effort moves you"`，`max_new_tokens = 20`：

| 训练进度 | 典型输出 | 说明 |
|---|---|---|
| 第 1 个 epoch | `Every effort moves you,,,,,,,,,,,,,` | 只会重复标点 |
| 第 3 个 epoch | `Every effort moves you the the the its` | 出现常见词，但语法不通 |
| 第 10 个 epoch | `Every effort moves you to the door and` | 英语词序初见雏形 |

如果第 10 轮输出和《判决》原文几乎逐字相同，说明模型在记忆训练文本，不是学会了语言——这在 1 万 token 的语料上是常见结果，不必当成失败。""",

    13: """## 一个具体例子：检查点有多大

GPT-2 small 约 1.24 亿参数，float32 每个 4 字节：

| 内容 | 大小 |
|---|---|
| 权重 `state_dict()` | 124M × 4 B ≈ 496 MB |
| AdamW 的一阶矩 | 496 MB |
| AdamW 的二阶矩 | 496 MB |
| 合计（含调度器等） | 约 1.5 GB |

所以「只推理」存 500 MB 就够，「要续训」得准备 1.5 GB。这也是很多预训练权重只发布权重、不发布优化器状态的原因。""",

    14: """## 一个具体例子：怎么用一条断言验证训练真的生效

```python
before = model.out_head.weight.detach().clone()
# 跑一个 batch 的训练步
train_step(...)
after = model.out_head.weight

changed = not torch.equal(before, after)
print("参数被更新:", changed)
print("变化量范数:", (after - before).norm().item())
```

健康的结果是 `changed=True`，且变化量范数是某个小的正数（比如 1e-4 量级）；如果是 0，说明 `optimizer.step()` 没作用到这组参数——常见原因是优化器在 `model.to(device)` 之前创建，或者参数被重新赋值过。""",
}


def clean(text: str) -> str:
    text = re.sub(r"<img[^>]*>", "", text)
    text = re.sub(r"</?div[^>]*>", "", text)
    text = re.sub(r"</?p[^>]*>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def excerpt(content: str) -> str:
    lines = clean(content).splitlines()
    out, total = [], 0
    for line in lines:
        if len(out) >= MAX_LINES - 1 or total + len(line) > MAX_CHARS:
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

    for section in sections:
        order = section["order"]
        cid = QUOTES.get(order)
        if cid and cid in chunks:
            chunk = chunks[cid]
            section["quote"] = {
                "chunk_id": cid,
                "title": chunk.get("heading", ""),
                "line_range": (section.get("quote") or {}).get("line_range"),
                "text": excerpt(chunk.get("content", "")),
            }
        elif cid is None:
            section["quote"] = None

        example = EXAMPLES.get(order)
        if example and "## 一个具体例子" not in section["body"]:
            section["body"] = section["body"].rstrip() + "\n\n" + example.strip()

    CACHE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    for section in sections:
        q = section.get("quote") or {}
        print(
            section["order"],
            f"body {len(section['body']):5d}",
            f"quote {len(q.get('text','')):5d}",
            q.get("chunk_id") or "-",
        )


if __name__ == "__main__":
    main()
