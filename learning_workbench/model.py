"""全课程唯一的 GPT 定义。顺着 embed → blocks → final_norm → output 阅读。"""
from dataclasses import dataclass
import math

import torch
from torch import nn


@dataclass
class GPTConfig:
    vocab_size: int
    context_length: int = 16
    embedding_dim: int = 32
    num_heads: int = 4
    num_layers: int = 2


class CausalSelfAttention(nn.Module):
    def __init__(self, config):
        super().__init__()
        if config.embedding_dim % config.num_heads:
            raise ValueError("embedding_dim 必须能被 num_heads 整除。")
        self.num_heads = config.num_heads
        self.head_dim = config.embedding_dim // config.num_heads
        self.query = nn.Linear(config.embedding_dim, config.embedding_dim, bias=False)
        self.key = nn.Linear(config.embedding_dim, config.embedding_dim, bias=False)
        self.value = nn.Linear(config.embedding_dim, config.embedding_dim, bias=False)
        self.projection = nn.Linear(config.embedding_dim, config.embedding_dim)
        self.register_buffer("future_mask", torch.triu(torch.ones(
            config.context_length, config.context_length, dtype=torch.bool), diagonal=1))

    def split_heads(self, tensor):
        batch, length, _ = tensor.shape
        return tensor.view(batch, length, self.num_heads, self.head_dim).transpose(1, 2)

    def attention_weights(self, x):
        query, key = self.split_heads(self.query(x)), self.split_heads(self.key(x))
        scores = query @ key.transpose(-2, -1) / math.sqrt(self.head_dim)
        length = x.shape[1]
        scores = scores.masked_fill(self.future_mask[:length, :length], float("-inf"))
        return torch.softmax(scores, dim=-1)

    def forward(self, x):
        weights = self.attention_weights(x)
        values = self.split_heads(self.value(x))
        context = weights @ values
        context = context.transpose(1, 2).contiguous().view(x.shape)
        return self.projection(context)


class FeedForward(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.layers = nn.Sequential(nn.Linear(config.embedding_dim, 4 * config.embedding_dim),
                                    nn.GELU(), nn.Linear(4 * config.embedding_dim, config.embedding_dim))

    def forward(self, x):
        return self.layers(x)


class TransformerBlock(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.norm1 = nn.LayerNorm(config.embedding_dim)
        self.attention = CausalSelfAttention(config)
        self.norm2 = nn.LayerNorm(config.embedding_dim)
        self.feed_forward = FeedForward(config)

    def forward(self, x):
        x = x + self.attention(self.norm1(x))
        return x + self.feed_forward(self.norm2(x))


class GPT(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.token_embedding = nn.Embedding(config.vocab_size, config.embedding_dim)
        self.position_embedding = nn.Embedding(config.context_length, config.embedding_dim)
        self.blocks = nn.ModuleList([TransformerBlock(config) for _ in range(config.num_layers)])
        self.final_norm = nn.LayerNorm(config.embedding_dim)
        self.output = nn.Linear(config.embedding_dim, config.vocab_size, bias=False)

    def embed(self, token_ids):
        if token_ids.ndim != 2:
            raise ValueError("输入形状应为 [批次 B, token 数 T]。")
        if token_ids.shape[1] > self.config.context_length:
            raise ValueError("输入超过上下文长度，请先截取最后 context_length 个 token。")
        positions = torch.arange(token_ids.shape[1], device=token_ids.device)
        return self.token_embedding(token_ids) + self.position_embedding(positions)

    def hidden(self, token_ids):
        x = self.embed(token_ids)
        for block in self.blocks:
            x = block(x)
        return self.final_norm(x)

    def forward(self, token_ids):
        return self.output(self.hidden(token_ids))
