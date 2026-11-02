"""h22：在真实的下一 token 预测任务里补全训练循环。"""
import math

import torch
from torch import nn
from torch.nn import functional as F


class TinyNextTokenModel(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.token_scores = nn.Embedding(vocab_size, vocab_size)

    def forward(self, inputs):
        return self.token_scores(inputs)


def make_batch():
    ids = torch.tensor([0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 4, 0, 1, 2, 4])
    return ids[:-1].repeat(4, 1), ids[1:].repeat(4, 1)


def train_batch(model, optimizer, inputs, targets):
    # TODO(h22)：依次补 zero_grad、前向与交叉熵、backward、step，并返回 loss。
    raise NotImplementedError("补全 zero_grad、前向与 loss、backward、step")


def _loss(model, inputs, targets):
    with torch.no_grad():
        return float(F.cross_entropy(model(inputs).flatten(0, 1), targets.flatten()))


def run_training_demo():
    try:
        torch.manual_seed(22)
        inputs, targets = make_batch()
        model = TinyNextTokenModel(vocab_size=5)
        optimizer = torch.optim.AdamW(model.parameters(), lr=0.05, weight_decay=0.0)
        parameter = next(model.parameters())
        before = parameter.detach().clone()
        initial_loss = _loss(model, inputs, targets)
        history = []
        gradient_norm = 0.0
        for step in range(40):
            loss = train_batch(model, optimizer, inputs, targets)
            if step == 0:
                gradient_norm = math.sqrt(sum(
                    float(p.grad.detach().square().sum())
                    for p in model.parameters() if p.grad is not None
                ))
            history.append({"step": step + 1, "loss": float(loss)})
        parameter_max_change = float((parameter.detach() - before).abs().max())
        parameter_updated = parameter_max_change > 0
        gradient_ok = math.isfinite(gradient_norm) and gradient_norm > 0
        loss_decreased = history[-1]["loss"] < initial_loss
        checks = {
            "input_ids": inputs[0].tolist(),
            "target_ids": targets[0].tolist(),
            "initial_loss": initial_loss,
            "final_loss": history[-1]["loss"],
            "history": history,
            "parameter_max_change": parameter_max_change,
            "gradient_norm": gradient_norm,
            "parameter_updated": parameter_updated,
            "loss_decreased": loss_decreased,
        }
        return {"ok": parameter_updated and gradient_ok and loss_decreased and len(history) == 40,
                "checks": checks}
    except Exception as exc:
        return {"ok": False, "checks": {"reason": f"{type(exc).__name__}: {exc}"}}
