"""第25课：只在同一模型的 query/value 投影上安装 LoRA。"""
import math

import torch
from torch import nn


class LoRALinear(nn.Module):
    def __init__(self, base, rank=4):
        super().__init__()
        self.base = base
        self.scale = 1.0
        self.lora_a = nn.Parameter(torch.empty(base.in_features, rank))
        self.lora_b = nn.Parameter(torch.zeros(rank, base.out_features))
        nn.init.kaiming_uniform_(self.lora_a, a=math.sqrt(5))

    def forward(self, x):
        return self.base(x) + self.scale * x @ self.lora_a @ self.lora_b


def install_lora(model, rank=4):
    for parameter in model.parameters():
        parameter.requires_grad = False
    for block in model.blocks:
        block.attention.query = LoRALinear(block.attention.query, rank)
        block.attention.value = LoRALinear(block.attention.value, rank)
    return model
