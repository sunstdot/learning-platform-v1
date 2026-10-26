"""M1：把文字变成编号。TODO 标记处由每个零件逐块填写。"""
UNK = "<unk>"
EOT = "<eot>"


def build_vocab(text):
    """返回 {字符: 编号}，真实字符在前，特殊符号追加在后。"""
    chars = sorted(set(text))
    # TODO(h01)：给真实字符分配从 0 开始的连续编号
    vocab = {}
    # TODO(h02)：把 UNK 与 EOT 追加到末尾，编号不允许跳号
    return vocab


class Tokenizer:
    def __init__(self, vocab):
        self.vocab = vocab
        self.inverse = {index: char for char, index in vocab.items()}
        self.unk = vocab.get(UNK)
        self.eot = vocab.get(EOT)

    def encode(self, text):
        # TODO(h03)：逐字符查表；词表外的字符映射到 self.unk
        return []

    def decode(self, ids):
        # TODO(h03)：按编号还原字符；跳过特殊符号
        return ""
