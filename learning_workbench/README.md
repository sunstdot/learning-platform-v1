# 对应原有26课的连续实验工程

这是配套课程的**本地实验工程**。从文字编号到训练、生成和微调，所有课程都调用 `model.py` 里同一个 `GPT`。主 Notebook 是 [course.ipynb](course.ipynb)，不需要在不同章节之间复制或重新拼装模型。

这里的讲解、中文语料和微型实验是课程原创辅助材料。阅读线索来自 [skindhu 的中文译本](https://github.com/skindhu/Build-A-Large-Language-Model-CN)，架构与学习顺序参考 [Sebastian Raschka 的作者官方代码](https://github.com/rasbt/LLMs-from-scratch)。这是教学规模的独立实现，不是原书全文，也不是预训练 GPT-2 权重的替代品。

`original_course.py N` 与平台原有课号一致；`run.py N` 是同样的快捷入口。原有322个学习小节仍在网页中，实验入口不改变它们的划分。

## 先看这里

如果你在跟着每天一小时的阶梯学习，入口是 `mylm/README.md`；`original_course.py` 用于对答案，不是主线。

## 开始一次实验

推荐使用 Python 3.11 或 3.12，在解压后的 `learning_workbench` 文件夹打开终端。M 系列 Mac 使用原生 arm64 Python 即可；这里固定使用 CPU，不要求 CUDA 或 MPS。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python original_course.py 1
```

Windows 的激活命令是 `.venv\Scripts\activate`。依赖首次安装需要网络；安装后全部 26 课读取随包附带的数据，不下载模型、不调用 API。若环境已有不兼容依赖，请使用上面的独立虚拟环境。NumPy 限制为 1.x 是为了兼容仍使用旧版 PyTorch 的 Intel/Rosetta 环境。

每节的命令只有课程编号不同，例如：

```bash
python original_course.py 11
python original_course.py 17
python original_course.py 18
python original_course.py 19
```

第 11 课检查未来遮罩，第 17 课训练并保存 `artifacts/base.pt`，第 18、19 课复用它。**第一次建议按 1–26 顺序学；实验本身也允许跳着运行。** 没有第 17 课存档时，需要权重的后续课会明确报告使用固定种子的初始化模型，不会偷偷下载权重或暗示已训练。

执行时间取决于电脑和环境。默认单线程 CPU，32 维嵌入、4 个头、2 个块、16 个 token 的上下文，训练实验只有 8–40 次更新。第 1 课打印实际环境；首次导入 PyTorch 可能比后续实验慢。目标是让机制看得见，不是用短训练获得流畅语言能力。

## 在 Notebook 中连续学习

```bash
python -m pip install -r requirements-notebook.txt
python -m jupyter lab course.ipynb
```

确认 Notebook 内核选择刚才的 `.venv`。在 VS Code 中也可以直接打开 Notebook，并选择同一个虚拟环境。先运行开头的导入格，再运行当前课的格子；无需一次跑完所有课。每课都包含一个运行前预测和一个可核对的观察。

网页上的代码与 Notebook 使用相同入口：

```python
from original_course import run_lesson
result = run_lesson(17)
print(result["observations"])
```

`run_lesson` 返回字典：`lesson`、`title`、`seed`、`execution`、`observations`、`artifacts`。返回值来自本地真实执行，不是预填的理想结果。每次还会保存 `artifacts/lesson_17.json` 这样的观察文件。函数本身不打印；终端入口负责打印。

## 26 课如何沿用同一份代码

| 课 | 本次观察 | 主要代码入口 |
| --- | --- | --- |
| 1 | 环境、固定种子与重现 | `course.py:experiment_2` |
| 2 | 张量与自动微分 | `original_course.py:basic_tensors` |
| 3 | 小网络的完整训练循环 | `original_course.py:tiny_network` |
| 4 | 模型宏观数据流 | `course.py:experiment_1` |
| 5 | 字符词表、未知字符、解码 | `data.py:CharacterTokenizer` |
| 6 | 相邻高频符号合并 | `data.py:ToyBPE` |
| 7 | X/Y 错一位与数据切分 | `data.py:make_windows` |
| 8 | token 向量 + 位置向量 | `model.py:GPT.embed` |
| 9 | 无可训练投影的加权汇总 | `course.py:experiment_9` |
| 10 | 同一投影的单头无掩码计算 | `course.py:experiment_10` |
| 11 | 因果矩阵与未来不变性 | `model.py:CausalSelfAttention.attention_weights` |
| 12 | 拆头、加权、拼接 | `model.py:CausalSelfAttention.split_heads` |
| 13 | LayerNorm 与 FFN | `model.py:FeedForward`、`TransformerBlock` |
| 14 | 两次残差相加 | `model.py:TransformerBlock.forward` |
| 15 | 两个 block 与输出层 | `model.py:GPT` |
| 16 | 手算负对数概率与交叉熵 | `training.py:language_loss` |
| 17 | 训练/验证损失、真实更新 | `training.py:train_steps` |
| 18 | 贪心、温度、top-k | `training.py:generate` |
| 19 | 权重、配置、词表一起恢复 | `training.py:save_checkpoint/load_checkpoint` |
| 20 | 错误形状、梯度与未来泄漏 | `course.py:experiment_20` |
| 21 | 同一 backbone 接二分类头 | `course.py:experiment_21` |
| 22 | 指令/回答与 -100 掩码 | `data.py:instruction_batch` |
| 23 | 只对回答监督的微调 | `course.py:experiment_23` |
| 24 | 热身和余弦学习率 | `course.py:experiment_24` |
| 25 | 冻结基础参数、训练 LoRA | `lora.py:install_lora` |
| 26 | 训练 → 保存 → 恢复 → 生成 | `course.py:experiment_26` |

基础训练默认不做梯度裁剪。第 24 课才显式传入 `max_grad_norm=1.0`，并使用热身与余弦学习率；训练记录的 `gradient_norm` 是裁剪前范数，`max_grad_norm: null` 表示未启用裁剪。

第 6 课的 BPE 确实学习合并规则，但从 Unicode 字符起步，**不是 GPT-2 的字节级 BPE**。其余课继续使用固定字符词表，避免中途换编号导致旧权重失效。这个演示不需要额外 BPE 依赖。

## 存档与实验连续性

- `base.pt`：第 17 课的微型预训练结果。再次运行第 17 课会从固定种子重新训练并覆盖它，便于重现。
- `saved_model.pt`：第 19 课的保存/恢复实验。
- `classification_backbone.pt` 与 `classification_head.pt`：第 21 课的分类模型与标签顺序。
- `instruction.pt`：第 23 课的指令微调结果。
- `lora.pt`：第 25 课的基础权重及 LoRA 参数；同一个 `load_checkpoint` 可恢复。
- `integrated.pt`：第 26 课整合实验的结果。

派生实验从 `base.pt` 开始，不会覆盖它。常规实验每次重新初始化同样结构与种子，让概念观察不受上一课临时改动影响；沿用的是同一实现、词表和明确命名的存档。要对比两次实验，使用不同目录：

```bash
python original_course.py 17 --artifact-dir artifacts/experiment_a
python original_course.py 18 --artifact-dir artifacts/experiment_a
```

Notebook 中可写 `run_lesson(17, artifact_dir="artifacts/experiment_a")`。运行相同课会覆盖这个目录中的对应观察文件；要保留对比请换目录。

模型存档保存推理与新训练所需的配置、词表和权重，**未保存 Adam 优化器状态**；恢复后开启新的训练不等于精确恢复中断训练的轨迹。加载只使用 `torch.load(..., weights_only=True)`。如需独立查看已训练模型：

```python
import torch
from training import load_checkpoint, generate
model, tokenizer, info = load_checkpoint("artifacts/base.pt")
ids = torch.tensor([tokenizer.encode("我在学习")])
print(tokenizer.decode(generate(model, ids, temperature=0.7, top_k=5)[0]))
```

分类演示取每条文本最后一个真实字符的隐状态，不取末尾 padding；8 条训练/4 条测试不足以评估实际能力。指令实验只有 4 条训练数据，没有独立指令评测。LoRA 演示证明冻结参数不动、适配器可学习，不代表模型具备可用的通用问答能力。

## 原课程中的完整 GPT-2、垃圾短信与 Ollama 实验

网页原课19、21、23仍保留加载GPT-2、垃圾短信分类和Ollama评估的目标与步骤。这里的微型实验只是验证局部机制，不能算作这些完整任务的交付；运行步骤和所需下载请继续对照原课及原书：

1. 在作者官方仓库的 [第 5 章](https://github.com/rasbt/LLMs-from-scratch/tree/main/ch05)阅读预训练权重下载与映射代码，使用该项目自己的环境说明。
2. 使用它要求的 GPT-2 词表和完整模型配置，再加载匹配权重。本工程的 32 维中文字符 GPT 不能直接加载 GPT-2 权重。
3. 权重下载需要网络、磁盘和更多内存。分类与指令微调参看 [第 6 章](https://github.com/rasbt/LLMs-from-scratch/tree/main/ch06)和 [第 7 章](https://github.com/rasbt/LLMs-from-scratch/tree/main/ch07)；先确认硬件条件，再增加训练量。

若只想比较 GPT-2 分词，可在另外的虚拟环境安装 `tiktoken`，按作者第 2 章运行；首次加载编码可能下载资源。默认实验不会把教学 BPE 当作该依赖的等价替代。

## 检查工程

```bash
python -m unittest discover -s tests -v
```

检查包括：因果不变性、注意力归一化、目标错位、回答掩码、手算损失、反传/更新区别、训练降低简单模式损失、保存恢复、LoRA 冻结基础参数，以及全部 26 课在没有前置存档的独立目录中运行。Notebook 可以从头“全部运行”，其每一课仍然只调用以上共享代码。
