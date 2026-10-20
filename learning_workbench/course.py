"""26 个实验的入口；算法实现集中在 data/model/training/lora 中。"""
from dataclasses import asdict
import json
import math
from pathlib import Path
import platform

import torch
from torch import nn

from data import (ToyBPE, corpus_batches, instruction_batch, load_corpus,
                  load_instructions, make_tokenizer)
from lora import install_lora
from model import GPT, GPTConfig
from training import evaluate, generate, language_loss, load_checkpoint, save_checkpoint, train_steps

ROOT = Path(__file__).resolve().parent
SEED = 123
TITLES = ["看见整个流程", "准备可复现的环境", "认识张量形状", "梯度与参数更新",
          "文字变成编号", "观察 BPE 合并", "输入窗口与下一词目标", "词嵌入与位置嵌入",
          "注意力加权", "查询、键和值", "遮住未来", "拆开多个注意力头",
          "归一化与前馈网络", "残差与 Transformer 块", "组装同一个 GPT",
          "用损失衡量预测", "第一次训练", "控制采样", "保存、恢复与预训练边界",
          "定位训练问题", "把同一模型用于分类", "制作指令数据", "微调回答部分",
          "学习率调度（选修）", "LoRA（选修）", "跑通整个工程"]


def numbers(tensor, digits=5):
    return torch.round(tensor.detach().cpu() * 10 ** digits).div(10 ** digits).tolist()


class Experiment:
    def __init__(self, artifact_dir):
        torch.manual_seed(SEED)
        torch.set_num_threads(1)
        self.folder = Path(artifact_dir)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.tokenizer = make_tokenizer()
        self.model = GPT(GPTConfig(vocab_size=len(self.tokenizer)))
        self.train, self.validation = corpus_batches(self.tokenizer)
        self.x, self.y = (part[:4] for part in self.train)
        self.artifacts = []
        self.source = "固定种子初始化；尚未训练"

    def use_base(self):
        path = self.folder / "base.pt"
        if path.exists():
            self.model, self.tokenizer, _ = load_checkpoint(path)
            self.source = "artifacts/base.pt（第17课训练结果）"
        else:
            self.source = "未找到第17课存档；本次沿用固定种子初始化模型，仍可检查计算过程"

    def save(self, filename, metadata):
        path = save_checkpoint(self.folder / filename, self.model, self.tokenizer, metadata)
        self.artifacts.append(str(path))
        return path

    def losses(self):
        return {"train_loss": evaluate(self.model, *self.train),
                "validation_loss": evaluate(self.model, *self.validation)}


def experiment_1(e):
    text = "我在学习"
    ids = torch.tensor([e.tokenizer.encode(text)])
    logits = e.model(ids)
    return {"输入文字": text, "token_ids": ids.tolist(), "嵌入形状": list(e.model.embed(ids).shape),
            "预测分数形状": list(logits.shape), "词表大小": len(e.tokenizer),
            "最后位置最高分候选": e.tokenizer.decode([logits[0, -1].argmax()]),
            "解释": "这只是随机初始化模型的计算结果，不是已学会语言。"}


def experiment_2(e):
    first = e.model(e.x).detach()
    torch.manual_seed(SEED)
    repeated = GPT(e.model.config)(e.x).detach()
    return {"Python": platform.python_version(), "PyTorch": torch.__version__,
            "处理器架构": platform.machine(), "使用设备": "cpu", "随机种子": SEED,
            "MPS可用但本课不启用": torch.backends.mps.is_available(),
            "重新初始化的最大差异": float((first - repeated).abs().max()),
            "配置": asdict(e.model.config)}


def experiment_3(e):
    embeddings = e.model.embed(e.x)
    return {"编号形状_B_T": list(e.x.shape), "编号数据类型": str(e.x.dtype),
            "嵌入形状_B_T_D": list(embeddings.shape),
            "第一条样本前四个编号": e.x[0, :4].tolist(),
            "第一条样本第一个token前四个特征": numbers(embeddings[0, 0, :4]),
            "交换批次与时间维后的形状": list(embeddings.transpose(0, 1).shape)}


def experiment_4(e):
    parameter = e.model.output.weight
    before = parameter.detach().clone()
    optimizer = torch.optim.SGD(e.model.parameters(), lr=0.1)
    before_backward = parameter.grad is None
    loss = language_loss(e.model(e.x), e.y)
    loss.backward()
    after_backward = float((parameter.detach() - before).abs().max())
    gradient = float(parameter.grad.norm())
    optimizer.step()
    return {"loss": float(loss.detach()), "backward前梯度为空": before_backward,
            "backward后梯度范数": gradient, "backward后权重最大变化": after_backward,
            "step后权重最大变化": float((parameter.detach() - before).abs().max()),
            "解释": "backward 计算梯度，optimizer.step 才更新参数。"}


def experiment_5(e):
    text = "学习模型。"
    ids = e.tokenizer.encode(text)
    return {"文字": text, "字符": list(text), "编号": ids, "解码": e.tokenizer.decode(ids),
            "未知字符示例": "🦊", "未知字符编号": e.tokenizer.encode("🦊"),
            "固定特殊编号": {"pad": 0, "unk": 1, "eos": 2},
            "解释": "编号仅是查表索引，编号大小不代表意义接近。"}


def experiment_6(e):
    text = "学习模型，学习模型。学习模型，学习模型。"
    tokenizer = ToyBPE(text, merges=8)
    ids = tokenizer.encode(text)
    return {"文字": text, "合并前字符数": len(text), "合并规则": tokenizer.rules,
            "合并后token": [tokenizer.vocabulary[i] for i in ids], "合并后token数": len(ids),
            "解码与原文一致": tokenizer.decode(ids) == text,
            "边界": "这是 Unicode 字符起步的教学 BPE；不是 GPT-2 byte-level BPE。主模型继续沿用第5课词表。"}


def experiment_7(e):
    return {"输入X": e.x[0].tolist(), "目标Y": e.y[0].tolist(),
            "输入文字": e.tokenizer.decode(e.x[0]), "目标文字": e.tokenizer.decode(e.y[0]),
            "X去掉开头等于Y去掉结尾": torch.equal(e.x[0, 1:], e.y[0, :-1]),
            "训练窗口数": len(e.train[0]), "验证窗口数": len(e.validation[0]),
            "切分方式": "原始 token 流前80%训练、后20%验证；分别制作窗口，窗口不跨边界。"}


def experiment_8(e):
    token = torch.tensor([[e.tokenizer.encode("学")[0]] * 2])
    token_vectors = e.model.token_embedding(token)
    combined = e.model.embed(token)
    return {"同字符的token向量相同": torch.equal(token_vectors[0, 0], token_vectors[0, 1]),
            "token向量前4维": numbers(token_vectors[0, 0, :4]),
            "位置0向量前4维": numbers(e.model.position_embedding.weight[0, :4]),
            "位置1向量前4维": numbers(e.model.position_embedding.weight[1, :4]),
            "相加后两个位置向量最大差异": float((combined[0, 0] - combined[0, 1]).detach().abs().max())}


def attention_inputs(e):
    block = e.model.blocks[0]
    return block.attention, block.norm1(e.model.embed(e.x[:1, :4]))


def experiment_9(e):
    # Reuse lesson 8 embeddings, with no learned Q/K/V projection yet.
    x = e.model.embed(e.x[:1, :4])[0]
    scores = x @ x.T
    weights = scores.softmax(dim=-1)
    return {"输入形状_T_D":list(x.shape), "点积分数":numbers(scores),
            "注意力权重":numbers(weights), "每行权重和":numbers(weights.sum(-1)),
            "加权输出前3维":numbers((weights @ x)[:, :3]),
            "对应代码":"softmax(x @ x.T) @ x；本课不引入Q/K/V参数或未来掩码。"}


def experiment_10(e):
    attention, x = attention_inputs(e)
    query, key, value = (layer(x) for layer in (attention.query, attention.key, attention.value))
    scores = query @ key.transpose(-2, -1) / math.sqrt(query.shape[-1])
    weights = scores.softmax(dim=-1)
    return {"Q形状_B_T_D":list(query.shape), "K形状":list(key.shape), "V形状":list(value.shape),
            "注意力权重":numbers(weights[0]), "输出形状":list((weights @ value).shape),
            "缩放除数":math.sqrt(query.shape[-1]),
            "说明":"复用同一组线性投影，先观察单头无掩码计算；第11课再限制未来信息。"}


def causal_difference(model, inputs):
    changed = inputs.clone()
    split = inputs.shape[1] // 2
    changed[:, split:] = (changed[:, split:] + 1) % model.config.vocab_size
    with torch.no_grad():
        return float((model(inputs)[:, :split] - model(changed)[:, :split]).abs().max())


def experiment_11(e):
    attention, x = attention_inputs(e)
    weights = attention.attention_weights(x)[0, 0]
    return {"第一头的因果权重矩阵": numbers(weights), "未来位置最大权重": float(weights.detach().triu(1).max()),
            "修改后半段token时前半段logits最大变化": causal_difference(e.model, e.x),
            "预期": "两个最大值均应为0；对角线仍可看到当前位置。"}


def experiment_12(e):
    attention, x = attention_inputs(e)
    return {"拆头前形状": list(x.shape), "拆头后形状": list(attention.split_heads(x).shape),
            "每一头在最后位置的注意力": numbers(attention.attention_weights(x)[0, :, -1]),
            "拼接投影后形状": list(attention(x).shape),
            "每头维度": attention.head_dim, "头数": attention.num_heads}


def experiment_13(e):
    x = e.model.embed(e.x)
    block = e.model.blocks[0]
    normalized = block.norm1(x)
    return {"归一化前均值": float(x[0, 0].detach().mean()),
            "归一化后均值": float(normalized[0, 0].detach().mean()),
            "归一化后方差": float(normalized[0, 0].detach().var(unbiased=False)),
            "FFN输入形状": list(x.shape), "FFN中间维度": block.feed_forward.layers[0].out_features,
            "FFN输出形状": list(block.feed_forward(normalized).shape),
            "说明": "LayerNorm 沿每个 token 的特征维归一化；FFN 单独变换每个位置。"}


def experiment_14(e):
    x = e.model.embed(e.x)
    block = e.model.blocks[0]
    attention_branch = block.attention(block.norm1(x))
    residual = x + attention_branch
    output = residual + block.feed_forward(block.norm2(residual))
    return {"原输入形状": list(x.shape), "注意力分支形状": list(attention_branch.shape),
            "残差相加后形状": list(residual.shape), "完整block形状": list(output.shape),
            "手动两次残差与block调用最大差异": float((output - block(x)).detach().abs().max()),
            "注意力分支平均幅度": float(attention_branch.detach().abs().mean())}


def experiment_15(e):
    shapes = [{"位置": "embed", "形状": list(e.model.embed(e.x).shape)}]
    x = e.model.embed(e.x)
    for index, block in enumerate(e.model.blocks):
        x = block(x)
        shapes.append({"位置": f"block_{index + 1}", "形状": list(x.shape)})
    shapes.append({"位置": "logits", "形状": list(e.model(e.x).shape)})
    return {"形状沿途记录": shapes, "参数总数": sum(p.numel() for p in e.model.parameters()),
            "配置": asdict(e.model.config), "唯一模型定义": "model.py:GPT"}


def experiment_16(e):
    logits = e.model(e.x)
    probabilities = logits.softmax(-1)
    correct = probabilities.gather(-1, e.y.unsqueeze(-1)).squeeze(-1)
    manual = -correct.log().mean()
    loss = language_loss(logits, e.y)
    return {"第一个真实答案": e.tokenizer.decode([e.y[0, 0]]),
            "logits原形状_B_T_V": list(logits.shape), "targets原形状_B_T": list(e.y.shape),
            "展平logits形状_BT_V": list(logits.flatten(0, 1).shape),
            "展平targets形状_BT": list(e.y.flatten().shape),
            "分配给它的概率": float(correct[0, 0].detach()),
            "该位置负对数概率": float(-correct[0, 0].detach().log()),
            "手动平均负对数概率": float(manual.detach()), "cross_entropy": float(loss.detach()),
            "两种算法差异": float((manual - loss).detach().abs())}


def experiment_17(e):
    before = e.losses()
    training = train_steps(e.model, *e.train, steps=40)
    after = e.losses()
    e.save("base.pt", {"stage": "tiny_pretraining", "step": 40, "seed": SEED})
    return {"更新前": before, "更新后": after, "参数最大变化": training["parameter_max_change"],
            "训练记录": training["history"][::8] + training["history"][-1:],
            "已保存": "base.pt；第18、19、21、23、25课会读取它。",
            "边界": "几十步和七百余字只用于观察机制；验证损失可能上升，不承诺生成流畅语言。"}


def experiment_18(e):
    e.use_base()
    prompt = "我在学习"
    ids = torch.tensor([e.tokenizer.encode(prompt)])
    results = {}
    for label, temperature, top_k in [("贪心", 0, None), ("温度0.7与top_k5", 0.7, 5), ("温度1.3与top_k20", 1.3, 20)]:
        results[label] = e.tokenizer.decode(generate(e.model, ids, temperature=temperature, top_k=top_k)[0])
    return {"模型来源": e.source, "提示": prompt, "生成": results, "采样种子": SEED,
            "说明": "相同权重与种子便于比较采样规则；输出可能不通顺。"}


def experiment_19(e):
    e.use_base()
    before = e.model(e.x).detach()
    path = e.save("saved_model.pt", {"stage": "save_load_demo", "source": e.source})
    restored, tokenizer, metadata = load_checkpoint(path)
    return {"模型来源": e.source, "存档包含": ["模型配置", "字符词表", "权重", "阶段信息"],
            "恢复后最大预测差异": float((before - restored(e.x)).detach().abs().max()),
            "恢复后词表相同": tokenizer.vocabulary == e.tokenizer.vocabulary,
            "恢复的阶段信息": metadata, "存档字节数": path.stat().st_size,
            "预训练边界": "本文件来自我们的玩具 GPT，不是 GPT-2 预训练权重。GPT-2 的尺寸、词表及权重映射均不同，参见 README 的可选扩展。",
            "继续训练边界": "这里恢复模型用于推理或新建优化器训练；未保存 Adam 状态，不能声称精确续训。"}


def experiment_20(e):
    errors = []
    for bad in [e.x[0], torch.zeros(1, e.model.config.context_length + 1, dtype=torch.long)]:
        try:
            e.model(bad)
        except ValueError as error:
            errors.append(str(error))
    loss = language_loss(e.model(e.x), e.y)
    loss.backward()
    gradients = [p.grad for p in e.model.parameters() if p.grad is not None]
    return {"刻意触发并定位的错误": errors, "loss是有限数": bool(torch.isfinite(loss)),
            "所有梯度有限": all(bool(torch.isfinite(g).all()) for g in gradients),
            "非零梯度张量数": sum(bool(g.abs().sum() > 0) for g in gradients),
            "未来泄漏检查的最大差异": causal_difference(e.model, e.x),
            "检查顺序": "先检查形状与目标错位，再检查有限损失、非零梯度、参数变化和验证损失。"}


def experiment_21(e):
    e.use_base()
    train_texts = ["服务很好", "我很喜欢", "结果满意", "体验很棒", "服务很差", "我很失望", "结果难过", "体验糟糕"]
    test_texts = ["这次服务很好", "体验很好", "这次服务很差", "体验很差"]
    labels = torch.tensor([1, 1, 1, 1, 0, 0, 0, 0])
    test_labels = torch.tensor([1, 1, 0, 0])

    def encode(texts):
        ids = [e.tokenizer.encode(text) for text in texts]
        lengths = torch.tensor([len(row) for row in ids])
        return torch.tensor([row + [0] * (int(lengths.max()) - len(row)) for row in ids]), lengths

    x, lengths = encode(train_texts)
    test_x, test_lengths = encode(test_texts)
    head = nn.Linear(e.model.config.embedding_dim, 2)

    def classify(inputs, lens):
        hidden = e.model.hidden(inputs)
        return head(hidden[torch.arange(len(inputs)), lens - 1])

    optimizer = torch.optim.AdamW(list(e.model.parameters()) + list(head.parameters()), lr=0.003)
    before = float(nn.functional.cross_entropy(classify(x, lengths), labels).detach())
    for _ in range(30):
        optimizer.zero_grad(set_to_none=True)
        loss = nn.functional.cross_entropy(classify(x, lengths), labels)
        loss.backward()
        optimizer.step()
    with torch.no_grad():
        predictions = classify(test_x, test_lengths).argmax(-1)
        after = float(nn.functional.cross_entropy(classify(x, lengths), labels))
    e.save("classification_backbone.pt", {"stage": "tiny_classification", "step": 30})
    path = e.folder / "classification_head.pt"
    torch.save({"state": head.state_dict(), "labels": ["负面", "正面"]}, path)
    e.artifacts.append(str(path))
    return {"起点": e.source, "表示来源": "同一 GPT.hidden 的最后一个真实字符；跳过末尾 padding。",
            "分类头形状": list(head.weight.shape), "训练前loss": before, "训练后loss": after,
            "测试文本": test_texts, "测试预测": predictions.tolist(), "测试真实标签": test_labels.tolist(),
            "测试准确率": float((predictions == test_labels).float().mean()),
            "边界": "8条训练、4条测试只是计算演示；样例太少，准确率不代表真实产品性能。"}


def experiment_22(e):
    examples = load_instructions()
    x, y = instruction_batch(examples, e.tokenizer)
    return {"原始第一条": examples[0], "输入解码": e.tokenizer.decode(x[0]), "输入编号": x[0].tolist(),
            "目标编号_-100代表不计入loss": y[0].tolist(),
            "参与loss的回答": e.tokenizer.decode(y[0][y[0] != -100]),
            "每条参与loss的token数": (y != -100).sum(-1).tolist(),
            "说明": "回答首字符和EOS也参加loss；问题与补齐位置使用-100忽略。"}


def experiment_23(e):
    e.use_base()
    x, y = instruction_batch(load_instructions(), e.tokenizer)
    before = evaluate(e.model, x, y)
    result = train_steps(e.model, x, y, steps=30, learning_rate=0.003)
    after = evaluate(e.model, x, y)
    e.save("instruction.pt", {"stage": "tiny_instruction_finetuning", "step": 30, "source": e.source})
    prompt = "问：你好。\n答："
    ids = torch.tensor([e.tokenizer.encode(prompt)])
    return {"起点": e.source, "回答部分训练前loss": before, "回答部分训练后loss": after,
            "参数最大变化": result["parameter_max_change"],
            "训练样例的贪心输出": e.tokenizer.decode(generate(e.model, ids, max_new_tokens=6, temperature=0)[0]),
            "边界": "只检查4个训练样例的拟合，没有独立指令评测；不能据此宣称具有通用问答能力。"}


def experiment_24(e):
    steps, warmup, maximum = 12, 3, 0.005
    rates = [maximum * (step + 1) / warmup if step < warmup else
             maximum * 0.5 * (1 + math.cos(math.pi * (step - warmup) / (steps - warmup - 1)))
             for step in range(steps)]
    result = train_steps(e.model, *e.train, steps=steps, learning_rates=rates, max_grad_norm=1.0)
    return {"选修": True, "学习率序列": rates, "梯度裁剪上限": 1.0,
            "真实训练记录": result["history"],
            "参数最大变化": result["parameter_max_change"],
            "边界": "短实验展示热身与余弦退火，不证明它一定优于恒定学习率。"}


def experiment_25(e):
    e.use_base()
    before_logits = e.model(e.x).detach()
    install_lora(e.model, rank=4)
    initial_difference = float((before_logits - e.model(e.x)).detach().abs().max())
    frozen = {name: p.detach().clone() for name, p in e.model.named_parameters() if not p.requires_grad}
    adapters = {name: p.detach().clone() for name, p in e.model.named_parameters() if p.requires_grad}
    x, y = instruction_batch(load_instructions(), e.tokenizer)
    before = evaluate(e.model, x, y)
    train_steps(e.model, x, y, steps=25, learning_rate=0.01)
    after = evaluate(e.model, x, y)
    maximum_change = max(float((parameter.detach() - frozen[name]).abs().max())
                         for name, parameter in e.model.named_parameters() if name in frozen)
    adapter_change = max(float((parameter.detach() - adapters[name]).abs().max())
                         for name, parameter in e.model.named_parameters() if name in adapters)
    trainable = sum(p.numel() for p in e.model.parameters() if p.requires_grad)
    path = e.save("lora.pt", {"stage": "tiny_lora", "step": 25, "lora_rank": 4, "source": e.source})
    restored, _, _ = load_checkpoint(path)
    return {"选修": True, "起点": e.source, "只改动的位置": "两个 block 的 query/value 投影",
            "安装LoRA时预测最大变化": initial_difference,
            "可训练参数": trainable, "全部参数": sum(p.numel() for p in e.model.parameters()),
            "训练前loss": before, "训练后loss": after, "原参数最大变化": maximum_change,
            "适配器参数最大变化": adapter_change,
            "LoRA存档恢复最大差异": float((e.model(e.x) - restored(e.x)).detach().abs().max()),
            "边界": "存档包含基础权重与适配器；真实大模型还需匹配基础权重版本和分词器。"}


def experiment_26(e):
    e.use_base()
    before = e.losses()
    training = train_steps(e.model, *e.train, steps=8)
    path = e.save("integrated.pt", {"stage": "integration", "additional_steps": 8, "source": e.source})
    restored, tokenizer, _ = load_checkpoint(path)
    ids = torch.tensor([tokenizer.encode("我在学习")])
    return {"起点": e.source, "本次更新前": before, "本次更新后": e.losses(),
            "输入形状_B_T": list(e.x.shape), "嵌入形状_B_T_D": list(e.model.embed(e.x).shape),
            "输出形状_B_T_V": list(e.model(e.x).shape),
            "参数最大变化": training["parameter_max_change"],
            "保存恢复最大差异": float((e.model(e.x) - restored(e.x)).detach().abs().max()),
            "未来泄漏最大差异": causal_difference(restored, e.x),
            "恢复后生成": tokenizer.decode(generate(restored, ids, max_new_tokens=20, temperature=0.7, top_k=5)[0]),
            "下一步": "改变一项因素并保留观察：语料、步数或采样。比较验证损失，别只看训练样例。"}


EXPERIMENTS = [experiment_1, experiment_2, experiment_3, experiment_4, experiment_5, experiment_6,
               experiment_7, experiment_8, experiment_9, experiment_10, experiment_11, experiment_12,
               experiment_13, experiment_14, experiment_15, experiment_16, experiment_17, experiment_18,
               experiment_19, experiment_20, experiment_21, experiment_22, experiment_23, experiment_24,
               experiment_25, experiment_26]


def run_lesson(number, *, artifact_dir=None):
    """执行一课并返回可显示的真实观察；每课也写入自己的 JSON 记录。"""
    if isinstance(number, bool) or not isinstance(number, int) or not 1 <= number <= 26:
        raise ValueError("课程编号应为 1 至 26 的整数。")
    experiment = Experiment(artifact_dir or ROOT / "artifacts")
    observations = EXPERIMENTS[number - 1](experiment)
    observation_file = experiment.folder / f"lesson_{number:02d}.json"
    result = {"lesson": number, "title": TITLES[number - 1], "seed": SEED,
              "execution": "本地 CPU 实际执行", "observations": observations,
              "artifacts": experiment.artifacts + [str(observation_file)]}
    observation_file.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    return result
