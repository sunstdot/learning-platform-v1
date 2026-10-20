"""同一 GPT 的损失、更新、采样和存档。"""
from dataclasses import asdict
import math
from pathlib import Path

import torch
from torch.nn import functional as F

from data import CharacterTokenizer
from model import GPT, GPTConfig


def language_loss(logits, targets):
    return F.cross_entropy(logits.flatten(0, 1), targets.flatten(), ignore_index=-100)


@torch.no_grad()
def evaluate(model, inputs, targets):
    was_training = model.training
    model.eval()
    loss = float(language_loss(model(inputs), targets))
    model.train(was_training)
    return loss


def train_steps(model, inputs, targets, steps=40, learning_rate=0.005, batch_size=4,
                learning_rates=None, max_grad_norm=None):
    model.train()
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],
                                 lr=learning_rate, weight_decay=0.01)
    first_parameter = next(p for p in model.parameters() if p.requires_grad)
    before = first_parameter.detach().clone()
    history = []
    for step in range(steps):
        if learning_rates is not None:
            optimizer.param_groups[0]["lr"] = learning_rates[step]
        positions = (torch.arange(batch_size) + step * batch_size) % len(inputs)
        optimizer.zero_grad(set_to_none=True)
        loss = language_loss(model(inputs[positions]), targets[positions])
        loss.backward()  # 只产生梯度；这一行不会更新权重。
        gradient_norm = math.sqrt(sum(float(p.grad.detach().square().sum())
                                      for p in model.parameters() if p.grad is not None))
        if max_grad_norm is not None:  # 第24课才启用的可选优化。
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_grad_norm)
        optimizer.step()  # 权重在这里改变。
        history.append({"step": step + 1, "loss": float(loss.detach()),
                        "gradient_norm": gradient_norm, "max_grad_norm": max_grad_norm,
                        "learning_rate": optimizer.param_groups[0]["lr"]})
    return {"history": history,
            "parameter_max_change": float((first_parameter.detach() - before).abs().max())}


@torch.no_grad()
def generate(model, token_ids, max_new_tokens=24, temperature=1.0, top_k=None, seed=123):
    if temperature < 0 or (top_k is not None and top_k < 1):
        raise ValueError("temperature 应 >= 0；top_k 应 >= 1。")
    was_training = model.training
    model.eval()
    generator = torch.Generator(device="cpu").manual_seed(seed)
    result = token_ids.clone()
    for _ in range(max_new_tokens):
        logits = model(result[:, -model.config.context_length:])[:, -1, :]
        if temperature == 0:
            next_id = logits.argmax(dim=-1, keepdim=True)
        else:
            logits = logits / temperature
            if top_k is not None:
                cutoff = torch.topk(logits, min(top_k, logits.shape[-1]), dim=-1).values[:, -1:]
                logits = logits.masked_fill(logits < cutoff, float("-inf"))
            next_id = torch.multinomial(torch.softmax(logits, dim=-1), 1, generator=generator)
        result = torch.cat((result, next_id), dim=1)
    model.train(was_training)
    return result


def save_checkpoint(path, model, tokenizer, metadata=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"format_version": 1, "config": asdict(model.config),
                "vocabulary": tokenizer.vocabulary, "model_state": model.state_dict(),
                "metadata": metadata or {}}, path)
    return path


def load_checkpoint(path):
    # 仅加载权重与普通数据，不执行 pickle 中的任意 Python 对象。
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    model = GPT(GPTConfig(**checkpoint["config"]))
    if checkpoint["metadata"].get("lora_rank"):
        from lora import install_lora
        install_lora(model, rank=checkpoint["metadata"]["lora_rank"])
    model.load_state_dict(checkpoint["model_state"])
    tokenizer = CharacterTokenizer(vocabulary=checkpoint["vocabulary"])
    return model, tokenizer, checkpoint["metadata"]
