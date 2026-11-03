"""step_17 正文 v3：以原版（happy 分支 aiCache.autopilot）为基准做优化。

与原版的关系：
- 保留原版的完整深度：生活类比 / 核心拆解 / 术语对照 / 数字示例 / 完整代码 / 关键点解释
- 去掉的是「重复」而非「深度」：同一机制不在类比、拆解、术语表三处各讲一遍
- 第 1 步补回对前 16 步的回顾，避免新读者断档
"""

import json
from pathlib import Path

CACHE = Path(__file__).resolve().parents[2] / "data/cache/steps/build-a-large-language-model-cn__从零构建一个大语言模型-d0f7b127/step_17.json"

BODIES = {
    1: """## 先回顾：你在前 16 步已经有什么

预训练不是从零开始，它建立在三个已经跑通的部件上。先确认你还记得它们的样子：

**分词**（第 2–6 步）：`tiktoken` 把文本切成 token 并映射为整数 ID。GPT-2 的词表大小是 50257，所以任意一个 token ID 都落在 0–50256 之间。一句话 `"It was the wrong No."` 会变成大约 `[1026, 373, 262, 4233, 785, 13]` 这样一串整数——模型只认识数字，不认识字母。

**滑动窗口与输入-目标对**（第 7 步）：把长 token 序列切成固定长度 `context_length` 的窗口。每个窗口取 `T+1` 个 token，前 `T` 个作输入、后 `T` 个作目标，也就是目标整体右移一位。这样一个窗口能提供 `T` 个训练信号，而不是一个。

**GPTModel 的前向**（第 15 步）：输入形状 `(batch, seq_len)` 的 token ID，输出 `(batch, seq_len, vocab_size)` 的 logits。最后一层没有 softmax——这是有意的，因为交叉熵损失内部会做 log-softmax。

这一节要补的，是这三个部件之外、训练还需要的东西：数据从哪里来，依赖装在哪。

## 生活化类比：准备厨房

假设你要烤一个面包，但你从没做过。你要先做两件事：

**买面粉**。面粉就是你这次要学的数据——伊迪丝·华顿的短篇小说《判决》（`the_verdict.txt`）。它是一袋还没拆封的干面粉：全是文字，还不能直接喂给模型。

**备工具**。烤箱、面粉筛、相机，对应三个库：

- `torch` 是烤箱。它是深度学习框架，提供张量运算和自动微分，第 3 步你已经写过一个最小的神经网络，用的就是它。
- `tiktoken` 是面粉筛。它把整段文字筛成一小粒一小粒的 token，每一步筛法都是 GPT-2 训练时用的那一套。
- `matplotlib` 是相机。它在第 13 步才真正用上——把训练过程中的损失拍成曲线图。

## 为什么偏偏选《判决》这篇小说

这不是随便挑的。三个理由都很具体：

**没有版权顾虑**。它是公有领域的作品，可以自由分发和使用。

**足够小**。全文约 4 万字符，按平均每个 token 4 个字符算，约 1 万个 token。`context_length=256`、步长为 1 时能切出近一万个训练窗口。在普通笔记本的 CPU 上跑 10 个 epoch 只需几分钟——这个量级决定了你能在一个下午里反复调参、观察现象。

**足够真**。它是自然的英文散文，有标点、有句式变化、有重复用词。用它训出来的模型能学到真实的语言统计规律，而不是一个人造数据集上的特殊模式。

如果换成一本 500 页的书，同样的实验要多花几十倍时间，而你观察到的现象——loss 下降、过拟合、生成样例从乱码变成词——完全一样。学习阶段用小数据，是把时间花在理解机制上，不是花在等训练。

## 类比与术语对照

| 生活化类比 | 专业术语 | 说明 |
|---|---|---|
| 一袋面粉 | 语料库 / 训练文本 | 训练用的原始文字数据，这里是《判决》全文 |
| 面粉筛 | 分词器（`tiktoken`） | 把连续文字切成最小处理单元，并转成数字 ID |
| 一粒粒面粉 | Token | 切分后的最小单位，可能是单词，也可能是词的一部分 |
| 智能烤箱 | PyTorch（`torch`） | 提供张量运算与自动微分，是模型计算的基础 |
| 相机拍照 | `matplotlib` | 把训练过程中每一步的 loss 画成曲线，肉眼可见是否在进步 |
| 烤一次 | 一个训练步骤（training step） | 送入一批 token、算误差、更新参数 |

## 代码：装依赖并验证

```python
# 在终端执行，只需装一次
# pip install torch tiktoken matplotlib

import torch
import tiktoken
import matplotlib.pyplot as plt

print("torch", torch.__version__)
print("CUDA 可用:", torch.cuda.is_available())
print("tiktoken 编码器:", tiktoken.get_encoding("gpt2").n_vocab)
```

第三行打印 `50257`，就是 GPT-2 的词表大小，和第 2 步学的一致。**把这次导入放在第 1 步做**，是因为依赖问题应该在第一分钟暴露，而不是等到第 13 步画图时才发现 `matplotlib` 没装。

## 本节要点

- 前 16 步的分词、窗口切分、GPTModel 前向是本节的三个输入，这节只是把它们接到真实数据上
- 选小语料的目的是缩短单次实验时间，不改变要观察的现象
- 三个依赖各管一段：计算、分词、画图
""",

    2: """## 这一节在解决什么

到这里，散落在前面各步的配置值已经不少了：词表大小、嵌入维度、层数、头数、上下文长度、批大小、学习率、训练轮数……如果它们散在各个文件里，调一次参数要翻五处。

这一节把它们集中成一处，后面训练循环只引用变量名。

## 逐个理解每个超参数

**模型侧**——`GPT_CONFIG_124M` 你在第 15 步见过，这里只改一个值：

```python
GPT_CONFIG_124M = {
    "vocab_size": 50257,     # 词表大小，等于 tiktoken gpt2 的 n_vocab
    "context_length": 256,   # 从 1024 压到 256
    "emb_dim": 768,          # 每个 token 的嵌入向量维度
    "n_heads": 12,           # 注意力头数
    "n_layers": 12,          # Transformer 块数
    "drop_rate": 0.1,        # dropout 概率
    "qkv_bias": False,       # Q/K/V 线性层是否带偏置
}
```

`context_length` 从 1024 压到 256 是这一节最重要的决定，它同时影响三件事：

- **位置编码表的大小**：模型只为前 256 个位置准备了向量
- **每个训练窗口的长度**：一次最多看 256 个 token
- **显存占用**：注意力矩阵是 `seq_len × seq_len`，从 1024 降到 256，这项从 100 万降到 6.5 万，缩小 16 倍

代价是模型一次只能看到 256 个 token 的上下文。对《判决》这样的短篇足够，对长文档不够——这是明确用能力换速度。

**训练侧**：

| 参数 | 值 | 作用 | 设错会怎样 |
|---|---|---|---|
| `batch_size` | 2 | 每步并行处理几个窗口 | 太大显存爆，太小梯度噪声大、训练抖动 |
| `lr` | 5e-4 | 每步参数更新的基准步长 | 太大 loss 变 nan，太小几百步看不到变化 |
| `weight_decay` | 0.1 | 权重衰减强度，压制过大的权重 | 太大模型欠拟合，太小容易记住训练集 |
| `num_epochs` | 10 | 完整遍历数据集的次数 | 太少没学到，太多过拟合 |
| `eval_freq` | 100 | 多少步做一次验证评估 | 太小训练时间翻倍，太大曲线太稀疏看不出趋势 |
| `max_new_tokens` | 50 | 评估时生成多长的样本文本 | 只影响观察，不影响训练 |

## 算一下这个配置的量级

- 约 1 万个 token，`context_length=256`、步长 1 → 约 1 万个窗口
- `batch_size=2` → 每个 epoch 约 5000 步
- `num_epochs=10` → 总共约 5 万步参数更新
- `eval_freq=100` → 整个训练做 500 次验证评估

这个数字很关键：它告诉你 10 个 epoch 不是「看 10 遍就学会了」，而是 5 万次「猜下一个词、算错多少、改一点」的循环。

## 代码

```python
config = {
    "batch_size": 2,
    "num_epochs": 10,
    "lr": 5e-4,
    "weight_decay": 0.1,
    "eval_freq": 100,
    "eval_iter": 1,          # 每次评估用几个批次估算验证损失
    "max_new_tokens": 50,
    "start_context": "Every effort moves you",   # 生成样例的固定提示
}
```

`start_context` 用书里出现过的一句开头，是为了让生成结果容易和原文对照——模型如果只会瞎编，你一眼就能看出来。

## 本节要点

- 超参数集中定义的目的是「改一处、全局生效」
- `context_length` 同时决定位置表大小、窗口长度和显存，是影响最大的一个
- `eval_freq` 是「验证成本」与「观察密度」的折中
""",

    3: """## 这一节要确认什么

GPTModel 在第 15 步已经完整实现——嵌入层、多头注意力、LayerNorm、前馈网络、残差连接，一个不少。这一节不重写任何一层，只做**接入核对**：确认它的两个端点符合训练循环的期望。

## 输入端：接受什么

输入是形状 `(batch, seq_len)` 的整数张量，每个元素是一个 token ID。

以本节配置为例，`batch_size=2`、`context_length=256` 时，输入形状是 `(2, 256)`，共 512 个整数，取值都在 0–50256 之间。

## 输出端：返回什么

输出是 `(batch, seq_len, vocab_size)` 的 logits，即 `(2, 256, 50257)`。

logits 是**未归一化的分数**，不是概率。要变成概率需要过 softmax，但模型的最后一层故意不做这一步。

## 为什么最后不加 softmax

这是初学者最容易踩的坑，值得说清楚。

PyTorch 的 `cross_entropy` 内部做的是 `log_softmax` 再取负对数。如果你的模型已经 softmax 过一次，等于做了两次归一化：

- 第一次 softmax 把分数压到 0–1 之间，梯度被压平
- 第二次在已经很平的分布上再归一化，梯度更小

结果是训练变得极慢，甚至完全不动，而 loss 看起来「正常」。所以正确的约定是：**模型输出 logits，损失函数负责 softmax**。

## 算一下输出有多大

`2 × 256 × 50257 ≈ 2570 万` 个浮点数。float32 下占 98 MB——**这是一次前向传播的输出**，还没算中间层的激活值和梯度。

这就是 `context_length` 必须压到 256 的原因：如果保持 1024，同样批量的输出会变成 393 亿字节量级的计算量，笔记本根本跑不动。

## 代码：核对两个端点

```python
import torch

model = GPTModel(GPT_CONFIG_124M)

x = torch.randint(0, 50257, (2, 256))   # 模拟一批 token ID
logits = model(x)

print(logits.shape)        # torch.Size([2, 256, 50257])
print(logits.dtype)        # torch.float32
print(logits.min().item(), logits.max().item())   # 有正有负，说明没经过 softmax
```

最后一行是判断「有没有多加 softmax」的快速方法：如果所有值都落在 0–1 之间，就是多了。

## 本节要点

- 模型本身不用改，只需要核对形状约定
- 输出是 logits 不是概率，softmax 交给损失函数
- 输出张量的体积是显存占用的主要来源之一
""",

    4: """## 这一节要做什么

数据加载器在第 7 步已经写好，这一节把它接到《判决》上，并确认切片规则。规则只有一条，但它决定了整个训练的信号质量。

## 核心规则：一个窗口，T 个训练信号

每个窗口取 `T+1` 个连续 token。前 `T` 个作输入，后 `T` 个作目标——目标就是输入右移一位。

```python
T = 256
x = token_ids[i : i + T]          # 输入
y = token_ids[i + 1 : i + T + 1]  # 目标，整体右移一位
```

以 `token_ids = [10, 20, 30, 40, 50]`、`T=3` 为例：

| 位置 | 输入 | 目标 |
|---|---|---|
| 0 | `[10, 20, 30]` | `[20, 30, 40]` |
| 1 | `[20, 30, 40]` | `[30, 40, 50]` |

**为什么不是「一个窗口一个样本」**：语言模型的任务是「给定前文，预测下一个词」。在一个长度 256 的窗口里，位置 0 用 `[10]` 预测 `20`，位置 1 用 `[10,20]` 预测 `30`……每个位置都是一个合法的预测任务。所以一个窗口提供 256 个训练信号，而不是 1 个。

## 步长与重叠

`stride` 决定相邻窗口的起点间隔：

- `stride=1`：窗口几乎完全重叠，样本量最大，但相邻样本高度相关
- `stride=256`：窗口不重叠，样本量最小，每个窗口独立

本节用 `stride=1`，因为语料只有 1 万个 token，需要尽量多的样本。代价是同一个句子会在多个窗口里出现——这在预训练里是可接受的，因为任务本身是「预测下一个词」，重复出现只意味着多做几次同样的预测。

## 验证：一条断言

```python
assert torch.equal(x[1:], y[:-1]), "目标必须是输入右移一位"
```

这条断言只要通过，就说明切片对齐没问题。它比肉眼检查整个张量快得多，也可靠得多——位置错一位是这类 bug 里最常见、最难发现的一种。

## 代码

```python
from torch.utils.data import DataLoader

train_loader = create_dataloader_v1(
    train_data, batch_size=config["batch_size"],
    max_length=config["context_length"], stride=1,
    shuffle=True, drop_last=True, num_workers=0,
)
```

两个参数的取舍：`shuffle=True` 让每个 epoch 的批次顺序不同，避免模型学到「批次顺序」这种无意义信息；`drop_last=True` 丢掉最后不满一个批次的样本，保证每个批次的张量形状一致。

## 本节要点

- 每窗口 `T+1` 个 token，输入前 `T`、目标后 `T`
- 一个窗口提供 `T` 个训练信号，不是 1 个
- 用 `x[1:] == y[:-1]` 一条断言验证对齐
""",

    5: """## 这一节要做什么

把损失计算包成一个函数，供训练和评估两条路径共用。看起来简单，但形状对齐有一个细节，做错了 loss 会算得看起来正常、实际错误。

## 形状问题

模型输出 `logits` 形状 `(B, T, V)`，目标 `targets` 形状 `(B, T)`。PyTorch 的交叉熵要求：

- 输入的第一维是「样本数」，最后一维是「类别数」
- 目标是一维，元素是类别索引

所以要把 `(B, T, V)` 展平成 `(B*T, V)`，把 `(B, T)` 展平成 `(B*T,)`。

```python
loss = torch.nn.functional.cross_entropy(
    logits.flatten(0, 1),   # (B, T, V) -> (B*T, V)
    targets.flatten(),      # (B, T)    -> (B*T)
    ignore_index=-100,      # 忽略值为 -100 的位置
)
```

展平后，第 `i*T + j` 个样本就是「第 i 个窗口第 j 个位置的预测」，与目标的展平顺序一一对应。**顺序对齐是关键**——如果两者用了不同的展平方向，loss 仍会算出一个数字，但每个位置都在和错误的答案比较。

## 为什么是「平均」而不是「求和」

交叉熵默认对所有位置取平均，得到一个标量。

这个选择有实际后果：`batch_size` 从 2 改成 4 时，平均损失的量级不变，你可以直接比较两种配置的曲线；如果是求和，总损失会随 batch 翻倍，曲线整体上一个台阶，看起来像模型变差了。

## 计算它到底在算什么

以 `vocab_size=5` 的玩具例子，某个位置模型给出 logits `[0.1, 0.2, 0.5, 0.1, 0.1]`，正确 token 是索引 2：

1. softmax 后约为 `[0.18, 0.20, 0.27, 0.18, 0.18]`
2. 正确类别的概率是 `0.27`
3. 损失 = `-ln(0.27) ≈ 1.31`

如果模型完全平均分配（每个 `0.2`），损失是 `-ln(0.2) ≈ 1.61`。所以**损失越低，说明模型把概率越集中地押在正确答案上**。词表是 50257 时，随机猜测的损失约 `ln(50257) ≈ 10.8`——这就是为什么训练开始时 loss 接近 11，而不是 0。

## 本节要点

- 两个张量都要展平，且展平顺序必须一致
- 用平均而不是求和，保证不同 batch 大小的曲线可比
- `ln(vocab_size)` 是随机猜测的基准线
""",

    6: """## 这一节要做什么

生成函数在第 15 步写过，这一节确认它在训练中的用法，并理解一个容易被忽略的前提。

## 贪心解码的循环

每一步：

1. 取当前序列的**最后 `context_length` 个 token**（不是整个序列——模型只能看这么长）
2. 送进模型，得到 `(seq_len, vocab_size)` 的 logits
3. 只取**最后一个位置**的 logits，选概率最高的 token
4. 把它拼到序列尾部
5. 重复 `max_new_tokens` 次

```python
idx_cond = idx[:, -context_length:]
logits = model(idx_cond)
logits = logits[:, -1, :]          # 只要最后一个位置
idx_next = torch.argmax(logits, dim=-1, keepdim=True)
idx = torch.cat((idx, idx_next), dim=1)
```

**为什么只取最后一个位置**：前面所有位置的预测在训练时已经算过了，生成时只关心「接下来该出什么」。

**为什么要截断到 `context_length`**：位置编码表只有 256 项，喂超过 256 个 token 会越界。

## 一个必须注意的前提

训练时 `dropout` 是随机的。如果不切到 `eval` 模式就生成：

- 同一个 prompt，连续两次生成的结果不同
- 你无法判断「这次输出变好了」是模型进步了，还是 dropout 刚好没关掉某些连接

所以每次生成样例前必须调用 `model.eval()`，生成后切回 `model.train()`。这不是可选的优化，是让观察结果可信的前提。

## 这个函数的局限

贪心解码永远选概率最高的词，结果是：

- 输出稳定、可复现
- 但容易重复、死板，长文本上会陷入循环（比如反复输出 `the the the`）

第 18 步会讲 temperature 缩放和 top-k 采样如何打破这个限制。本节先用最简单的版本，是为了在评估时有一个**稳定可比**的基线。

## 本节要点

- 每步只取最后一个位置的 logits
- 输入要截断到 `context_length`
- 生成前必须 `model.eval()`
- 贪心解码的价值是稳定可比，不是生成质量
""",

    7: """## 这一节的核心：为什么优化器要分组

构造 AdamW 时把参数分两组，是这一步唯一需要真正理解的东西。

```python
decay, no_decay = [], []
for name, p in model.named_parameters():
    if p.dim() >= 2:          # 矩阵类参数
        decay.append(p)
    else:                     # 偏置、LayerNorm 参数
        no_decay.append(p)

optimizer = torch.optim.AdamW([
    {"params": decay,    "weight_decay": 0.1},
    {"params": no_decay, "weight_decay": 0.0},
], lr=5e-4)
```

**权重衰减在做什么**：每一步把权重往 0 的方向拉一点点，等效于在损失里加了一项 `λ·||W||²`。它的作用是抑制过大的权重，防止模型靠「记住」训练数据来降低损失。

**为什么偏置不该衰减**：偏置的作用是把激活值整体平移（相当于加一个常数）。把它往 0 拉，就是在把正确的平移量往错的方向拖。LayerNorm 的缩放参数类似——它的正确值本来就接近 1，衰减会让它偏离。

**`p.dim() >= 2` 为什么能判断**：矩阵类的权重（`nn.Linear`、嵌入层）是 2 维以上；偏置是 1 维；LayerNorm 的 `weight`/`bias` 也是 1 维。这个判据在 GPT 类模型上通用。

## 一个顺序问题

先 `model.to(device)` 再建优化器。

理论上 PyTorch 的 `to()` 是原地改数据，优化器持有的参数对象通常仍然有效。但如果你写的是 `model = model.to(device)`（重新赋值），拿到的是新对象，而优化器还指向旧的——训练会「看起来在跑、参数却没更新」。先搬设备再建优化器，能完全避开这类问题。

## 代码

```python
model = GPTModel(GPT_CONFIG_124M)
model.to(device)

optimizer = torch.optim.AdamW([
    {"params": [p for p in model.parameters() if p.dim() >= 2], "weight_decay": 0.1},
    {"params": [p for p in model.parameters() if p.dim() < 2],  "weight_decay": 0.0},
], lr=5e-4)
```

这里用的是简洁写法，效果和上面的显式分组相同。

## 本节要点

- 矩阵参数衰减、偏置和 LayerNorm 不衰减
- `p.dim() >= 2` 是通用判据
- 先搬设备、再建优化器
""",

    8: """## 这一节唯一的坑：顺序

划分训练集和验证集，顺序搞反会让整个验证结果失去意义。

**正确顺序**：

1. 先按 90%/10% 把 token 序列切成两段
2. 在训练段里开窗，得到 `train_loader`
3. 在验证段里开窗，得到 `val_loader`

**错误顺序**（很常见）：

1. 先在全文上开一堆重叠窗口
2. 再随机把这些窗口分成训练和验证

看起来差不多，但后者会造成**数据泄漏**：`stride=1` 时相邻窗口共享 255 个 token，随机分组必然把几乎相同的两个窗口分到训练和验证两边。验证损失因此虚低——模型不是泛化好，是「验证集里都是它见过的内容」。

## 验证段够不够

每个窗口需要 `context_length + 1` 个 token 才能切出来。

《判决》约 1 万个 token，10% 是 1000 个。`context_length=256` 时，1000 个 token 只够切出约 3 个窗口。

这意味着：

- 验证损失是**3 个窗口的平均**，波动较大
- 它适合看趋势（降还是平了），不适合当作精确指标比较不同实验
- 如果验证段比 257 还短，就一个窗口都切不出来，会直接报错

真要做严谨对比，需要更长的语料——但那是后面步骤的事。

## 代码

```python
split_idx = int(0.9 * len(token_ids))
train_ids, val_ids = token_ids[:split_idx], token_ids[split_idx:]

train_loader = create_dataloader_v1(train_ids, batch_size=2, max_length=256, stride=1, shuffle=True, drop_last=True)
val_loader   = create_dataloader_v1(val_ids,   batch_size=2, max_length=256, stride=1, shuffle=False, drop_last=False)
```

验证集 `shuffle=False`、`drop_last=False`：评估时不关心顺序，也不该丢掉最后几个样本——评估要覆盖全部数据。

## 本节要点

- 先切文本、再开窗，不能先开窗再分组
- 验证段必须至少有 `context_length + 1` 个 token
- 验证集不做 shuffle、不丢尾批
""",

    9: """## 这一节的目标

评估函数只回答一个问题：**模型在没见过的数据上表现如何**。它的设计要点全部围绕「不改变任何状态、结果可复现」。

## 三件必须同时做的事

**1. `model.eval()`**

关掉 dropout。具体影响有多大：同一个模型、同一批数据，训练模式下连续两次前向的 loss 可能相差 0.05；评估模式下两次完全相同。如果你在评估时看到损失忽高忽低，先查这一行。

**2. `torch.no_grad()`**

不构建计算图。评估不需要梯度，跳过它省下的是整张计算图的显存——在 CPU 上省时间不多，在 GPU 上可能直接决定能不能跑起来。

**3. 结束后恢复 `model.train()`**

这一条最容易漏。评估是在训练循环中间调用的，结束时如果不切回训练模式，**后面的训练步会在没有 dropout 的状态下跑完**。前后的训练损失因此不可比，曲线会出现一个说不清的台阶。

## 周期性评估的机制

不是每步都评估，而是每 `eval_freq` 步一次。原因很实际：验证集前向和训练步一样贵，每步都算会让训练时间翻倍，而损失的变化在 100 步的尺度上才看得出趋势。

```python
if global_step % eval_freq == 0:
    train_loss = calc_loss_batch(x, y, model)        # 同一份权重
    val_loss = calc_loss_loader(val_loader, model)   # 同一份权重
```

**两条损失必须在同一份权重下算**。如果先算训练损失、再跑几步、再算验证损失，比较的就是两个不同时刻的模型。

## 代码

```python
@torch.no_grad()
def evaluate_loss(model, data_loader, device, num_batches=None):
    model.eval()
    losses = []
    for i, (x, y) in enumerate(data_loader):
        if num_batches and i >= num_batches:
            break
        x, y = x.to(device), y.to(device)
        losses.append(calc_loss_batch(x, y, model).item())
    model.train()          # 恢复训练模式
    return sum(losses) / len(losses)
```

`num_batches` 是成本控制：训练中途的快速评估可以只看 1 个批次，训练结束时的最终评估再看全部。

## 本节要点

- `eval()` + `no_grad()` + 恢复 `train()`，三者缺一不可
- 两条损失在同一份权重下计算
- 周期性评估是「验证成本」与「观察密度」的折中
""",

    10: """## 生活化类比：一个学生怎么刷题备考

想象你要训练一个学生（**模型**）做「下一句填空」题。

你给他一整个学期的全部资料（**数据集**），然后反复让他做小测验：一次抽一小段话，遮住最后一个词让他猜。他猜完，你核对答案，算出错得有多离谱（**loss**），然后告诉他错在哪、该怎么改（**反向传播**）。但你不能一次纠正太猛，否则他反而全忘光，所以每次只微调一点点思路（**优化器更新参数**）。

为了不让他钻牛角尖、一次改得太极端（**梯度爆炸**），你限制他每次调整的幅度（**梯度裁剪**）。刚开始讲得慢一点，让他先进入状态，后面再慢慢加快（**学习率 warmup 与衰减**）。每隔一段时间，你拿一份他没见过的真题（**验证集**）考他，看看他是真的进步了，还是只背了练习题（**过拟合**）。

这就是主训练循环在做的事：**反复「看输入 → 猜输出 → 算错误 → 修正参数 → 定期验证」**。

## 你现在已经拥有什么

这一节不引入新部件，只把前面 9 个小节准备好的东西串起来：

| 已有的 | 变量名 | 来自哪一步 |
|---|---|---|
| GPT 模型 | `model` | 第 3 步（第 15 步的实现） |
| 训练数据加载器 | `train_loader` | 第 4 步 |
| 验证数据加载器 | `val_loader` | 第 8 步 |
| 损失函数 | `calc_loss_batch` | 第 5 步 |
| 评估函数 | `evaluate_loss` | 第 9 步 |
| 优化器 | `optimizer` | 第 7 步 |
| 超参数 | `config` | 第 2 步 |

训练循环要做的，就是按正确顺序调用它们。

## 类比与术语对照

| 生活化类比 | 专业术语 | 说明 |
|---|---|---|
| 一轮小测验 | 一个 epoch | 遍历完整个训练集一次 |
| 抽一小段话让他猜 | 一个 step / iteration | 处理一个 batch：一次前向 + 反向 + 更新 |
| 他猜的与正确答案的差距 | loss（损失） | 交叉熵，衡量预测分布与真实标签的差异 |
| 告诉他错在哪、该怎么改 | 反向传播 + 梯度 | 计算 loss 对每个参数的偏导，指明调整方向 |
| 不让他一次改太猛 | 梯度裁剪 | 把梯度整体长度限制在阈值以内 |
| 每次只微调一点 | 优化器更新参数 | `optimizer.step()` 按梯度与学习率调整权重 |
| 开始时讲慢点、后来加快 | 学习率调度 | 从很小的值线性增到目标值，再按余弦衰减 |
| 定期用没见过的真题考他 | 验证集评估 | 每隔 `eval_freq` 步在 `val_loader` 上算 loss |

## 小数字例子：走通一个 step

用一个能手动算的极小设定：

- `vocab_size=5`（词表只有 0–4 五个 token）
- `context_length=3`（每次看 3 个 token，猜第 4 个）
- `batch_size=1`
- 当前一批数据：`input_ids=[0,1,2]`，`targets=[1,2,3]`

注意目标是输入右移一位，这正是第 4 步讲的规则。

**step 开始**（模型随机初始化，所以预测完全是乱的）：

**1. `optimizer.zero_grad()`**——清空上一步残留的梯度。不清的话，下面算出来的梯度会和上一步累加。

**2. 前向**：输入 `(1,3)` → 输出 `logits` 形状 `(1,3,5)`。假设数值是：

```python
logits[0,0,:] = [0.1, 0.2, 0.5, 0.1, 0.1]   # 第 0 个位置，预测下一个
logits[0,1,:] = [0.3, 0.1, 0.1, 0.4, 0.1]   # 第 1 个位置
logits[0,2,:] = [0.2, 0.2, 0.2, 0.2, 0.2]   # 第 2 个位置，几乎平均
```

**3. 算损失**：目标是 `[1,2,3]`。

- 位置 0：正确答案 1，但模型给 2 的分数最高（0.5）→ 错得较多
- 位置 1：正确答案 2，模型给 3 的分数最高（0.4）→ 错
- 位置 2：正确答案 3，模型几乎平均分配 → 也错

三个位置平均下来，loss 会是一个较大的数，比如 `2.3`。参照基准：随机猜测大约是 `ln(5) ≈ 1.61`，所以 `2.3` 说明模型不仅没学会，还比瞎猜更糟——这是随机初始化的正常状态。

**4. `loss.backward()`**：算出 loss 对每个参数的偏导，写进每个参数的 `.grad`。**参数本身还没变**。

**5. 梯度裁剪**：把所有参数的梯度拼成一个长向量，算 L2 范数。如果范数是 3.0、阈值 `max_norm=1.0`，缩放因子就是 1/3，每个分量乘以 1/3——方向不变，长度截到 1.0。随机初始化时梯度常常很大，这一步经常真的触发。

**6. `optimizer.step()`**：按梯度方向和当前学习率更新参数。**到这一步参数才真正改变**。

**7. `scheduler.step()`**：学习率按调度规则走一步。

**8. 记录这次的 loss：`2.3`。**

所有 step 跑完构成一个 epoch，下一个 epoch 从数据开头再来一遍。每 100 步在验证集上也算一次 loss——假设第一次是 `2.5`，到第 500 步降到 `2.0`，说明模型在进步。

## 完整代码

```python
import time
import torch

num_epochs = config["num_epochs"]
eval_freq = config["eval_freq"]
train_losses, val_losses, track_tokens_seen = [], [], []
tokens_seen, global_step = 0, -1

start_time = time.time()

for epoch in range(num_epochs):
    model.train()                                    # 启用 dropout

    for input_batch, target_batch in train_loader:
        optimizer.zero_grad()                        # 1. 清梯度
        input_batch = input_batch.to(device)         # 2. 搬设备
        target_batch = target_batch.to(device)

        logits = model(input_batch)                  # 3. 前向
        loss = calc_loss_batch(logits, target_batch, model)   # 4. 标量损失
        loss.backward()                              # 5. 写 .grad

        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)   # 6. 裁剪
        optimizer.step()                             # 7. 改参数

        tokens_seen += input_batch.numel()
        global_step += 1

        if global_step % eval_freq == 0:             # 8. 周期评估
            train_loss = calc_loss_batch(input_batch, target_batch, model)
            val_loss = evaluate_loss(model, val_loader, device)
            train_losses.append(train_loss.item())
            val_losses.append(val_loss)
            track_tokens_seen.append(tokens_seen)
            print(f"Epoch {epoch+1} (Step {global_step:06d}): "
                  f"Train {train_loss:.3f}, Val {val_loss:.3f}")
```

## 关键点解释

- **`zero_grad()` 必须在每批最开始**：PyTorch 的 `.grad` 默认累加，不清零等于用两批梯度之和，有效步长翻倍。
- **`backward()` 只算梯度，`step()` 才改参数**：想确认更新生效，比对 `step()` 前后某个参数的值——这比看 loss 更直接。
- **`clip_grad_norm_` 的 `max_norm` 是 L2 范数上限**：超过就整体等比缩小，方向不变。
- **裁剪在学习率调度之前还是之后**：裁剪作用于梯度，调度作用于学习率，两者独立，但都要在 `step()` 之前完成。
- **记录 `tokens_seen` 而不是 `step` 作横轴**：不同 `batch_size` 下，看到相同数量的 token 需要的步数不同，用 token 数对比更公平。

## 本节要点

- 八步顺序：清梯度 → 搬设备 → 前向 → 损失 → 反向 → 裁剪 → 更新 → 调度
- 参数只在 `step()` 时改变
- 训练损失与验证损失必须在同一份权重下成对记录
""",

    11: """## 这一节为什么重要

5 万步训练会持续十几分钟到几十分钟。日志把这段时间压缩成几十行可读记录，让你能回答三个问题：训练到哪了、这批数据上错多少、没见过的数据上错多少。

## 每条日志要包含什么

```python
print(f"Epoch {epoch+1} (Step {global_step:06d}): "
      f"Train Loss: {train_loss:.3f} | Val Loss: {val_loss:.3f}")
```

| 字段 | 为什么需要 |
|---|---|
| `epoch` | 知道现在第几轮，方便和调参记录对照 |
| `global_step` | 唯一标识一次参数更新，定位问题用 |
| `train_loss` | 训练集上的误差 |
| `val_loss` | 验证集上的误差，判断泛化 |

`global_step` 用零填充到 6 位（`{global_step:06d}`），是为了日志按列对齐——几千行日志里，对齐与否直接影响能不能一眼扫出趋势。

## 两个容易踩的坑

**坑一：两条 loss 必须同一份权重**。`train_loss` 和 `val_loss` 要在相邻两行代码里算完，中间不能插入 `step()`。否则比较的是「第 N 步的模型」和「第 N+1 步的模型」，曲线交叉的地方就没有意义。

**坑二：不要补造「第 0 步」**。训练开始前没跑过任何步，就没有 loss 数据。有些实现为了「曲线完整」补一个初始点，那会让横轴和真实步数错位。画图时横轴直接用 `track_tokens_seen` 或 `global_step` 的真实值。

## 批次损失 vs 评估损失

批次训练损失受 dropout 影响会明显抖动，而评估时的训练损失是在 `eval` 模式下算的、更平稳。如果你两个都记录，**给它们不同的名字**（比如 `batch_loss` 和 `train_loss`），不要混在一条线上——否则曲线上会同时出现一个抖动序列和一个平滑序列，看不出到底哪个是真的。

## 本节要点

- 日志四要素：epoch、global_step、train_loss、val_loss
- 两条损失在同一份权重下成对计算
- 不补造第 0 步，横轴用真实步数
""",

    12: """## 这一节补上「看见」的能力

损失数字告诉你模型在变好，但不告诉你它在说什么。数字从 2.3 降到 1.8，你可能觉得学得不错，实际输出也许还是 `the the the`。

每个 epoch 结束用固定 prompt 生成一段样本，是唯一能直接看到前后差别的办法。

## 固定全部条件

要让两次生成可比，四个条件都不能变：

1. **同一个 prompt**（`start_context`）
2. **同一个长度**（`max_new_tokens`）
3. **同一套解码策略**（本节是贪心）
4. **生成前切到 eval 模式**

少任何一个，「输出变好」都可能只是换了个更容易的输入。

## 代码

```python
for epoch in range(num_epochs):
    train_model_one_epoch(...)

    model.eval()
    context_size = config["context_length"]
    encoded = tokenizer.encode(config["start_context"])
    token_ids = torch.tensor(encoded).unsqueeze(0)

    with torch.no_grad():
        for _ in range(config["max_new_tokens"]):
            idx_cond = token_ids[:, -context_size:]
            logits = model(idx_cond)[:, -1, :]
            token_ids = torch.cat((token_ids, torch.argmax(logits, dim=-1, keepdim=True)), dim=1)

    print(tokenizer.decode(token_ids.squeeze(0).tolist()))
    model.train()
```

## 怎么判断「变好了」

标准要保守。在 4 万字符的语料上训 10 个 epoch，可能看到的变化是：

- 第 1 轮：输出几乎随机，比如 `Every effort moves you ________`
- 第 5 轮：出现英语的常见词形和标点，但语义不通
- 第 10 轮：能续出语法合理的短句，但内容可能与《判决》原文高度重合

第三点要特别警惕：**和原文高度重合说明模型在记忆，不是在学习**。判断通用语言能力需要更大的语料——本节只是提供一个「每轮都能对比」的观察窗口，不是能力评测。

## 本节要点

- 四个条件固定：prompt、长度、解码策略、eval 模式
- 输出和原文重合度高是记忆，不是学习
- 这一步看的是「有没有变化」，不是「变化好不好」
""",

    13: """## 这一节要保存什么

保存分两个层次，取决于你之后要做什么。

| 目标 | 保存内容 | 大小 | 加载方式 |
|---|---|---|---|
| 只做推理 | `model.state_dict()` | 约 500 MB（124M 参数） | 先用同样配置重建结构，再 `load_state_dict` |
| 要接着训练 | 权重 + 优化器 + 调度器 + 步数 + 随机种子 | 约 1.5 GB | 需要全部恢复，否则续训不等价 |

**为什么续训要多存三样**：

- **优化器状态**：AdamW 为每个参数维护一阶矩和二阶矩（两个动量），少了它们，续训开始时会有一个明显的 loss 跳变——相当于优化器「失忆」重新累积
- **调度器状态**：学习率在第 5000 步和第 100 步是不同的，不恢复就会从初始值重新走一遍
- **步数与随机种子**：不恢复步数，`global_step % eval_freq` 的节奏会错；不恢复种子，dropout 的随机序列会不同

## 代码

```python
def save_checkpoint(model, optimizer, scheduler, epoch, global_step, path):
    torch.save({
        "model": model.state_dict(),
        "optimizer": optimizer.state_dict(),
        "scheduler": scheduler.state_dict(),
        "epoch": epoch,
        "global_step": global_step,
        "config": GPT_CONFIG_124M,
    }, path)
```

`config` 也存进去，是为了加载时不用猜模型结构——键名对不上是加载失败最常见的原因。

## 损失曲线怎么画

```python
import matplotlib.pyplot as plt

plt.plot(track_tokens_seen, train_losses, label="Train loss")
plt.plot(track_tokens_seen, val_losses, label="Validation loss")
plt.xlabel("Tokens seen")
plt.ylabel("Loss")
plt.legend()
plt.show()
```

横轴用 `track_tokens_seen` 而不是序号，是因为评估间隔不一定均匀——用 token 数能反映真实训练进度。

**两条曲线的缺口就是过拟合程度**：训练损失继续降、验证损失走平或回升，说明模型开始在背数据。在这个小语料上，过拟合来得很快，看到缺口是正常的，不必惊慌，但要理解它意味着什么。

## 本节要点

- 只推理存权重，续训要多存优化器、调度器、步数、种子
- `config` 一起存，避免加载时猜结构
- 两条曲线的缺口 = 过拟合程度
""",

    14: """## 这一节验证什么

跑完脚本后，检查的是**流程证据**，不是某个具体数值。很多教程会说「loss 应该降到 1.0 以下」，那是特定语料、特定配置的结果，换个数据集就不成立。

## 四项检查

**1. loss 是有限值**

出现 `nan` 或 `inf`，通常是三个原因之一：学习率过大（更新步子太大，参数飞出去）、数据里有异常 token（ID 越界）、损失函数里除零。先打印前几个 batch 的 loss，定位是第几步开始变 nan 的。

**2. 至少一个参数真的变了**

这验证的是更新链路，比看 loss 更直接：

```python
before = model.out_head.weight.clone()
# 跑一步训练
assert not torch.equal(before, model.out_head.weight), "参数没有被更新"
```

如果这条断言失败，说明 `backward()` 或 `step()` 没有真正生效——问题可能出在 `zero_grad` 位置、参数没有被优化器持有，或者计算图被意外断开。

**3. 训练损失持续下降**

不降的话，按这个顺序排查：

- `zero_grad()` 是不是放在每次前向之前
- 学习率是不是太小（1e-8 这种量级几乎不动）
- 模型输出是不是经过了多余的 softmax

**4. 验证损失与训练损失量级相近**

差距过大（比如训练 1.0、验证 8.0）说明模型只记住了训练集；量级相近说明学到的是可泛化的规律。

## 一个必须纠正的预期

在 4 万字符的语料上训 10 个 epoch：

- loss **不会**从 10 降到 1
- 生成的句子**不会**流畅
- 能观察到的只是「从乱码变成有英语词形的片段」

这已经说明整条链路是对的。真正的语言能力需要更大的数据、更多的参数、更长的训练——那是后续步骤和完整工程的事。把这个预期说清楚，比给出一个虚假的「成功标准」更有价值。

## 本节要点

- 看流程证据：loss 有限、参数真变、训练 loss 下降、验证 loss 量级相近
- 参数变化比 loss 更直接地验证更新链路
- 小语料的训练结果不能宣称「模型会说话了」
""",
}


def main() -> None:
    data = json.loads(CACHE.read_text(encoding="utf-8"))
    sections = data["stepDetail"]["step_v4"]["sections"]
    updated = 0
    for section in sections:
        body = BODIES.get(section["order"])
        if body:
            section["body"] = body.strip()
            updated += 1
    CACHE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    lens = [len(s["body"]) for s in sections]
    print(f"updated {updated} sections")
    print(f"lengths {lens}")
    print(f"total {sum(lens)}  avg {sum(lens)//len(lens)}")


if __name__ == "__main__":
    main()
