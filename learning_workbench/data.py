"""第 5–8、21–23 课共用的数据；全部示例随工程分发，无需下载。"""
from collections import Counter
import json
from pathlib import Path

import torch

DATA_DIR = Path(__file__).resolve().parent / "data"


class CharacterTokenizer:
    """教学字符词表；并非 GPT-2 的 byte-level BPE 词表。"""

    def __init__(self, text="", *, vocabulary=None):
        self.vocabulary = vocabulary or ["<pad>", "<unk>", "<eos>"] + sorted(set(text))
        self.to_id = {token: index for index, token in enumerate(self.vocabulary)}
        self.pad_id, self.unk_id, self.eos_id = 0, 1, 2

    def __len__(self):
        return len(self.vocabulary)

    def encode(self, text):
        return [self.to_id.get(char, self.unk_id) for char in text]

    def decode(self, ids):
        return "".join(self.vocabulary[int(index)] for index in ids
                       if int(index) not in (self.pad_id, self.eos_id))


class ToyBPE:
    """真实执行相邻符号合并，起点是 Unicode 字符；只用于演示 BPE。"""

    def __init__(self, text, merges=8):
        self.vocabulary = sorted(set(text))
        self.rules = []
        pieces = list(text)
        for _ in range(merges):
            counts = Counter(zip(pieces, pieces[1:]))
            if not counts or max(counts.values()) < 2:
                break
            pair = min(counts, key=lambda p: (-counts[p], p))
            self.rules.append(pair)
            merged = "".join(pair)
            if merged not in self.vocabulary:
                self.vocabulary.append(merged)
            pieces = self._merge(pieces, pair)
        self.to_id = {piece: i for i, piece in enumerate(self.vocabulary)}

    @staticmethod
    def _merge(pieces, pair):
        result, position = [], 0
        while position < len(pieces):
            if tuple(pieces[position:position + 2]) == pair:
                result.append("".join(pair))
                position += 2
            else:
                result.append(pieces[position])
                position += 1
        return result

    def encode(self, text):
        pieces = list(text)
        for pair in self.rules:
            pieces = self._merge(pieces, pair)
        return [self.to_id[piece] for piece in pieces]

    def decode(self, ids):
        return "".join(self.vocabulary[index] for index in ids)


def load_corpus():
    return (DATA_DIR / "corpus.txt").read_text(encoding="utf-8")


def load_instructions():
    return json.loads((DATA_DIR / "instructions.json").read_text(encoding="utf-8"))


def make_tokenizer():
    # 固定词表覆盖演示输入；词表构建没有使用验证集的 next-token 标签训练权重。
    instructions = "".join(item["instruction"] + item["response"] for item in load_instructions())
    return CharacterTokenizer(load_corpus() + instructions + "问：答：\n0123456789+")


def make_windows(token_ids, context_length=16, stride=8):
    starts = range(0, len(token_ids) - context_length, stride)
    inputs = [token_ids[start:start + context_length] for start in starts]
    targets = [token_ids[start + 1:start + context_length + 1] for start in starts]
    if not inputs:
        raise ValueError("文本至少需要 context_length + 1 个 token。")
    return torch.tensor(inputs, dtype=torch.long), torch.tensor(targets, dtype=torch.long)


def corpus_batches(tokenizer, context_length=16):
    ids = tokenizer.encode(load_corpus())
    split = int(len(ids) * 0.8)
    # 先切分，再各自制作窗口，避免训练窗口与验证窗口重叠。
    return (make_windows(ids[:split], context_length),
            make_windows(ids[split:], context_length))


def instruction_batch(examples, tokenizer, context_length=16):
    inputs, targets = [], []
    for example in examples:
        prefix = tokenizer.encode(f"问：{example['instruction']}\n答：")
        response = tokenizer.encode(example["response"]) + [tokenizer.eos_id]
        sequence = prefix + response
        if len(sequence) - 1 > context_length:
            raise ValueError("指令样例超出上下文；请缩短文本或使用更长的模型配置。")
        x = sequence[:-1]
        # y[t] 对应 sequence[t+1]；第一个回答字符也必须参加损失。
        y = [token if position >= len(prefix) else -100
             for position, token in enumerate(sequence[1:], start=1)]
        inputs.append(x + [tokenizer.pad_id] * (context_length - len(x)))
        targets.append(y + [-100] * (context_length - len(y)))
    return torch.tensor(inputs), torch.tensor(targets)
