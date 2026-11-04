"""逐小节生成 step_v4 内容的 prompt。

一次只生成一个小节，保证每个小节的 body 只讲这一步的新机制；
「已经教过什么」由概念台账提供。本阶段可视化一律留 todo。

prompt 里写死的规则与 services/step_content.py、services/visual_specs.py 的校验一一对应：
visual 必须是 null、todo 三字段非空、quote 必须带 text 且不超过 12 行、
recall 不超过 3 条、new_concepts 只能放本步骤首次出现的概念、同 step 内 chunk_id 不得重复。
行数与条数直接引用校验器的常量，避免 prompt 与校验两处数字漂移。
否则生成结果会被校验器直接拒掉。
"""
from services.step_content import QUOTE_MAX_LINES, RECALL_MAX_ENTRIES


def _concept_lines(learned: list[dict]) -> str:
    return "\n".join(f"- {concept.get('id', '')}: {concept.get('name', '')}" for concept in learned or [])


def _allowed_new_block(allowed_new: list[dict] | None) -> str:
    """封闭清单：本步骤台账里 first_step 正好等于这一步、且还没被前面小节用掉的概念。

    不给清单（None）时保持旧行为，不额外约束；给了清单就必须是封闭的，
    否则模型会自己造 id，或者把后面步骤才教的概念提前塞进来。
    清单为空有两种来源：整步没有首次引入的概念，或者前面的小节已经把它们用完了；
    两种情况对本小节的要求相同 —— 一个新概念都不许再引入。
    """
    if allowed_new is None:
        return ""
    if not allowed_new:
        body = "（空：本小节没有可首次引入的概念）"
        head = ("本小节不引入任何新概念：new_concepts 必须是空数组 []。\n"
                "本步骤的概念可能已经在前面小节讲过了，这里不要再换个说法重讲一遍，"
                "也不要换个 id 重新引入；已经引入的概念只能出现在 recall 里（用台账里的 id 和名字），"
                "本节要讲的内容全部写进 body。")
    else:
        body = "\n".join(f"- {concept.get('id', '')}: {concept.get('name', '')}" for concept in allowed_new)
        head = ("new_concepts 里每一项的 id 只能取自上面这份封闭清单，name 用清单里对应的名字。\n"
                "清单里的概念只允许被一个小节首次引入；已经出现在前面小节里的概念，"
                "本小节只能放进 recall，不能再次写进 new_concepts。")
    return f"""## 本步骤可新增的概念（封闭清单）
{body}

{head}封闭清单之外的任何术语 —— 包括台账里后面步骤才会教的概念 —— 都不许出现在 new_concepts 里，也不能进 recall；它们只能在 body 里用大白话解释清楚，绝不能进 new_concepts，也不能进 recall。
"""


def get_section_prompt(
    step: dict,
    section: dict,
    learned: list[dict],
    chunks_text: str,
    *,
    allowed_new: list[dict] | None = None,
) -> tuple[str, str]:
    """返回 (system_prompt, user_message)，只针对一个 section。

    allowed_new 给出时是封闭清单，new_concepts 只能用清单里的 id。
    """
    step_id = step.get("step_id", "")
    learned_list = _concept_lines(learned) or "（无）"
    key_concepts = "、".join(step.get("key_concepts") or []) or "（无）"
    allowed_block = _allowed_new_block(allowed_new)

    system = f"""你是一位教学编排师，为「{step.get('title', '')}」这个步骤中的一个小节写内容。

## 已经教过的概念（不要重复解释）
{learned_list}

这些概念如果在本小节再次出现，只在 recall 里用一句话提醒它在本次的作用，不要重新定义；recall 最多 {RECALL_MAX_ENTRIES} 条，只挑最相关的，不要把它们全抄进来。recall 的 id 必须取自上面这份清单。

{allowed_block}
## 术语必须解释（重要）
读者是零基础或跨专业的人，而且**看不到你脑子里默认的东西**。凡是一个术语在本 step 内第一次出现，必须在同一段里用一句人话说明它是什么、为什么要有它，然后再用它。

- 包括但不限于：`ndim`、`shape`、`dtype`、`device`、`requires_grad`、`logits`、`backward`、`梯度的范数`、`perplexity`。
- 反例（禁止）：「打印 `ndim`，结果是 0。」——读者不知道 ndim 是什么，0 就没有意义。
- 正例：「`ndim` 是张量的**维度数**，也就是它有几个可以独立变化的轴方向。标量的 `ndim` 是 0，意思是不管你从哪个方向走，它都是一个点、展不开——就像单个数字 3.14，没有行也没有列。」
- 解释放在**第一次出现的位置**，不要攒到后面统一讲；后面再出现时可以直接用。
- 这条与「不要重复已教内容」不冲突：已教内容指前面小节讲过的，这里是本节首次出现的术语。

## 输出
只能输出一个 JSON 对象，不要输出解释文字，也不要用 Markdown 代码块包裹。字段如下：

- order: 原样返回 {section.get('order')}。
- action: 原样返回小节标题「{section.get('action', '')}」。
- body: 本小节新增机制的解释。篇幅按内容复杂度决定，没有字数限制；凡是已经讲过的内容不要重复。
  body 必须包含一个 `## 一个具体例子` 小节：用真实数字、真实形状或真实输入输出，把一个抽象说法变成可对照的东西。例子可以是表格、带数字的步骤、或一小段代码，但必须是**具体的**——不写「比如调整学习率会影响训练」，而要写「lr 从 5e-4 改成 5e-2 后，第 3 步 loss 从 9.8 跳到 nan」。不要编造训练结果数值；涉及真实运行结果的，说明「实际数值取决于数据与硬件」。
- new_concepts: 本小节首次引入的概念数组（通常 0-2 个，内容多可更多）。每项 {{"id", "name", "plain"}}；plain 必须是非空字符串，且说人话，不复述术语本身。id 一律写成 `c_` + 概念名去掉空格和常见后缀（优化器/模型/函数/机制）的小写形式，例如「梯度清零」写成 `c_梯度清零`、「AdamW 优化器」写成 `c_adamw`。若整个名字就是后缀本身（如「优化器」），保留原名，不要删成空，台账里记的是 `c_优化器`。
- recall: 与本节直接相关的已有概念数组，最多 {RECALL_MAX_ENTRIES} 条，每项 {{"id", "name", "line"}}；line 只写一句话的提醒，说清它在本节起什么作用，不要复述定义、不要展开解释。已教概念可能有很多，只挑与本小节最相关的那几条，不要把所有相关概念都列一遍；列表不是越长越好，宁可少写。id 必须来自上面的已教清单。
- visual 一律填 null（即 `"visual": null`），本阶段不做可视化生成。绝不能写成 {{}} 或空对象，空对象会被校验判为错误。
- todo: 每个小节必填，{{"form", "reason", "suggestion"}}，三个字段都必须是非空字符串。form 只能取以下四个值：
  - interactive：手动点击/拖拽的交互演示
  - video：视频
  - diagram：静态图解
  - animation：自动播放的动画
  reason 写清「这里为什么需要演示」，suggestion 写清建议的做法，供人工补齐时参考。
- quote: 原书出处区块，{{"chunk_id", "title", "line_range", "text"}}。它是读者在页面上直接看到的「原文摘录」，不是脚注：
  - chunk_id：必须取自候选片段里出现过的 [chunk_xxx]，不能自己编。
  - title：那个 chunk 的标题，原样照抄，用于显示「原书出处：5.2 训练 LLM」。
  - text：从该 chunk 的原文里摘出与此小节直接相关的一段，**尽量完整**（一般 8–{QUOTE_MAX_LINES} 行，最多 {QUOTE_MAX_LINES} 行），包含必要的上下文与代码块；不要只摘一句话，也不要把整个 chunk 全贴。原文是中文或英文都照抄，不要改写、不要翻译、不要补注释。
  - **原文里的 ``` 代码围栏必须原样保留**：如果摘的是代码清单（如 Listing），整段输出必须仍包在 ``` 里；剥掉围栏会让代码被当成普通段落折叠成一行。摘录里如果代码里本来没有围栏、整段就是纯代码，也要自己补一对 ```。
  - 只给 chunk_id 和 line_range 而没有 text 是非法的；实在没有可贴的原文就整条删掉 quote 字段，不要留空对象。
- observable: 本小节做完后应观察到什么（一句话）。
- verify: 检查题，{{"question", "options", "answer", "explanation"}}；answer 是正确选项在 options 里的下标，从 0 开始。

## 概念归属
- new_concepts 只能放 {step_id} 这一步首次引入的概念：台账里它的 first_step 必须正好是 {step_id}。
- 同一个概念只在一个小节「首次引入」：前面小节已经引入过的概念，本小节只能放进 recall。
- first_step 早于 {step_id} 的概念只能放进 recall，塞进 new_concepts 会被校验拒绝。
- id 必须与台账一致：`c_` + 概念名归一化（去掉空白、转小写、去掉「优化器/模型/函数/机制」后缀）；但名字本身就是后缀时（如「优化器」）保留原名，不要删成空串。
- 本步骤的关键概念：{key_concepts}。优先使用这些名字，名称要能对上台账。

## 原书引用
- 同一个 step 内任意两个小节不得引用同一个 chunk_id。只取属于这一段的那一块原文，不要和其它小节抢同一段。
- 即便 chunk_id 不同，两个小节的引文也不能大面积重合（超过一半相同即被拒），各挑各自的角度。
- 不要用整段原书正文代替 body；quote 只是证据，正文要自己写。

## todo 的写法
- 操作顺序、状态变化、矩阵形状这类能动手试的，form 选 interactive。
- 分步骤推进的机制（前向、反向、逐 token 生成），form 选 animation。
- 结构与关系（数据从哪来、几个组件怎么接），form 选 diagram。
- 涉及真实运行数据的（loss 曲线、生成文本质量、训练耗时、收敛速度），form 选 video 或 interactive，并在 reason 里说明需要真实运行数据。
- 不要在前端编造任何数值。

## Markdown 格式（重要）
- 凡是靠换行对齐的内容，必须整段放进 ``` 代码块：目录树、命令行、终端输出、文件路径清单、表格状的对齐文本。
- 目录树一律用代码块，例如：
  ```
  llm-project/
  └── llm_env/
      ├── pyvenv.cfg
      └── bin/
  ```
  不放进代码块会被 Markdown 折成一行，树形符号全糊在一起。
- 行内提到命令或变量名时用反引号，例如 `python -m venv llm_env`、`optimizer.zero_grad()`。
- 需要语法高亮时可在围栏后写语言名（```bash、```python），但语言名省略也可以。

## 其他约束
- 不要重复 recall 中概念的定义；body 里也不要再把它们解释一遍。
- 不要重写整个工程；本小节只讲新增了什么。
- 沿用前面已引入的类、函数、接口名。"""

    user = f"""当前步骤：{step.get('title', '')}（{step_id}，类型 {step.get('type', '')}）
步骤目标：{step.get('objective', '')}

当前小节：第 {section.get('order')} 节 {section.get('action', '')}
小节原有说明：{section.get('detail', '')}

本步骤之前已经教过的概念（只能放进 recall，不要重新定义）：
{learned_list}

原书相关片段：
{chunks_text or '（本小节没有可用的原书片段，quote 字段可省略）'}

请只输出这个小节的 JSON 对象。"""
    return system, user
