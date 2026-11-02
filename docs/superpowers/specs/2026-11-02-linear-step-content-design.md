# 线性步骤内容重构设计文档

**日期：** 2026-11-02
**状态：** 待评审
**影响范围：** `backend/prompts/`、`backend/services/step_detail.py`、`backend/services/course_refinement.py`、`frontend/src/components/StepActionPanel.jsx`、`frontend/src/components/ActionContent.jsx`、`frontend/src/components/LearningVisual.jsx`

---

## 问题

用户反馈的四个问题（步骤内重复、概念难懂、缺可视化、知识图谱割裂）在代码里都能定位到具体成因：

1. **重复** — Step 17 的 14 个小节只引用 11 个不同的原书 chunk，其中 `Listing 5.3 train_model_simple`（7580 字，整段训练函数）被 7 个小节同时引用。`concise` 正文 322 个小节平均只有 112 字，其余体积来自同一段原书全文、同一份完整代码和固定模板外壳。`course_refinement.py:140` 还把 `concise + takeaway + expected` 再拼一遍写进 `aiCache.autopilot`。
2. **难懂** — `content_orchestration.py` 把 `full_explain` 硬限制在 300 字；每个步骤独立生成，模型看不到学习者已经学过什么，无法只讲增量。`refinement.concept_notes` 里记了每个术语的 `first_step`，但生成链路没有使用。
3. **缺可视化** — `LearningVisual.jsx` 现有约 28 个交互演示、`VISUAL_TYPES` 注册表，但 Step 17 的 14 个小节只有 3 个带可视化；没有任何覆盖率约束。选组件靠标题正则匹配（`LearningVisual.jsx:362-387`），不可靠。
4. **知识图谱割裂** — 同一个 Step 有 5 套并行知识呈现（`action_steps`、`refinement.actions`、`knowledge_map`、`related_reading`、`aiCache.autopilot`），`knowledge_map` 与 `related_reading` 都要求用户离开当前动作去别处阅读。

同时，现有界面大量依赖折叠：`knowledge_map` 列表点击展开 + 三档深度切换、`RelatedReading` 的「本步骤关联阅读」、`ActionContent` 里的原书全文区、`KnowledgePanel` 的可折叠条目、`StepActionPanel` 的「显示答案」。用户明确要求**产品动线清晰、不要折叠**。

## 目标

- 一个 Step 内部是**一条从上读到下的单线**，没有折叠、没有切换档位、没有「点开再看」。
- 每个小节只承载**一处新信息**；同一段原书内容在一个 Step 内最多出现一次。
- 每个首次出现的概念都有一句人能看懂的解释。
- 概念挂在实际用到它的那个小节上，不再有独立的「知识图谱」阅读任务。
- 需要可视化的位置全部先留 TODO，写清形态与原因，后续逐个补齐。

## 非目标

- 不改动步骤（26 步）的划分方式与顺序。
- 不改动左侧步骤导航、AutoPilot 的「上一小节 / 下一小节」分页。
- 不引入用户账号体系或后端学习状态持久化。
- 不改动右侧「学习雷达」（`KnowledgePanel.jsx`、`learning_radar` 生成链路），「不要折叠」的约束只作用于中间的步骤内容区。

## 核心原则

1. **书的小节是引用锚点，不是学习单元。** 小节标题描述「这一步要完成什么可验证的动作」，原书位置作为出处附在句子后面。
2. **篇幅跟内容复杂度走。** 不设字数预算：简单小节几句话讲完，复杂机制该展开就展开。篇幅只受一条约束——不重复已讲过的内容，多出来的字必须是新信息。
3. **线性展示优先。** 长内容靠「移动到原书页面」解决，不靠折叠隐藏。界面上不出现手风琴、展开箭头、档位切换、「显示答案」。
4. **一切都可见。** 检查题答案与解析常驻显示；原书定位常驻显示；TODO 卡片常驻显示。
5. **可视化一律先留 TODO。** 本阶段不自动生成 `visual`，每个需要演示的位置都写一条带「形态 + 原因 + 建议」的 TODO，由人工逐个补齐。

---

## 设计方案

### 1. 概念台账（concept ledger）

新增 `backend/data/curriculum/concepts.json`，由整本书**一次性**生成，之后所有步骤生成都读它。

```json
{
  "book_id": "build-a-large-language-model-cn",
  "concepts": [
    {
      "id": "c_adamw",
      "name": "AdamW",
      "first_step": "step_17",
      "first_chunk": "chunk_079",
      "plain": "一种优化器：在 Adam 的基础上把「权重衰减」从梯度里拆出来单独施加，所以正则化不会被自适应学习率缩放掉。",
      "prerequisites": ["c_gradient_descent", "c_weight_decay"],
      "book_ref": {"chunk_id": "chunk_079", "heading": "5.2 训练 LLM"}
    }
  ]
}
```

生成方式：遍历 `books/<book_id>.json` 的所有 chunk，抽取「原文定义了的概念」并归并同义项；`first_step` 取自 `llm-course-original.json` 中首个 `key_concepts` 命中该概念的步骤。

台账的用途：

- 生成步骤内容时提供「已经教过什么」的清单，从源头消除重复。
- 作为内联「前置提醒」知识的唯一来源。
- 作为可视化覆盖率校验的参照：含台账概念的小节必须有对应演示。

### 2. 小节内容结构（单一层次）

每个小节的生成产物替换现有 `refinement.actions[i]` 中的 `concise` / `illustration` / `visualization` / `detail_override`，统一成一个扁平结构：

```json
{
  "order": 10,
  "action": "实现主训练循环",
  "body": "本小节把前 9 个小节准备好的组件串成一次参数更新……",
  "new_concepts": [
    {
      "id": "c_zero_grad",
      "name": "梯度清零",
      "plain": "反向传播默认把梯度累加到上一批的结果上；zero_grad() 在每批开始前把它归零，否则这一批的梯度会混进上一批。",
      "book_ref": {"chunk_id": "chunk_079", "quote": "optimizer.zero_grad()"}
    }
  ],
  "recall": [
    {"id": "c_adamw", "line": "AdamW 已在第 17 节讲过：它是本步 optimizer.step() 实际调用的优化器。"}
  ],
  "visual": {
    "kind": "state_compare",
    "title": "一次更新里参数和梯度什么时候变",
    "question": "拖动到 backward 之后，参数变了吗？",
    "params": {"steps": ["zero_grad", "forward", "backward", "step"]}
  },
  "quote": {
    "chunk_id": "chunk_079",
    "line_range": [12, 18],
    "text": "for batch in train_loader:\n    optimizer.zero_grad()\n    loss = calc_loss_batch(...)"
  },
  "observable": "每步更新后至少一个参与优化的参数发生变化。",
  "verify": {
    "question": "backward() 之后、step() 之前，参数是否已经改变？",
    "options": ["已经改变", "还没改变", "取决于优化器"],
    "answer": 1,
    "explanation": "backward 只把梯度写进参数的 .grad，step() 才把梯度施加到参数上。"
  },
  "todo": null
}
```

字段规则：

- `body` — 必填。只讲本小节新增的机制，长度按内容复杂度决定，不设上下限；不得复述 `recall` 或前序小节已经讲过的内容。
- `new_concepts` — 通常 0–2 个，内容量大的小节可以更多。`plain` 必须是「说人话」的定义，不复述术语本身。`id` 必须存在于概念台账。
- `recall` — 0–2 条，一句话提醒，不重新解释。
- `quote` — 最多 2 处引用，`line_range` 指向原书文件中的行号，`text` 不超过 12 行（行数上限是为了防止整段重复，不是篇幅预算）。这是**唯一**允许重复出现原书文字的位置。
- `visual` — 本阶段**恒为 `null`**。字段保留，供后续人工补齐后填回；一旦填写，`kind` 必须是 `VISUAL_KINDS` 枚举之一且 `params` 满足该 kind 的 schema。
- `todo` — 本阶段**每个小节必填**，与 `visual` 互斥。形态：

```json
{
  "form": "interactive | video | diagram | animation",
  "reason": "为什么这里需要演示，以及为什么现在没做",
  "suggestion": "建议的做法，一两句话"
}
```

`form` 取值含义：`interactive` 手动点击/拖拽操作，`video` 视频，`diagram` 静态图解，`animation` 自动播放的动画。前端渲染为常驻 TODO 卡片，展示形态、原因与建议。

### 3. 可视化：保留能力，暂缓生成

`backend/services/visual_specs.py` 保留 `VISUAL_KINDS` 枚举，用于将来人工补齐时校验：

```python
VISUAL_KINDS = {
    "shape_transform",   # 张量/矩阵形状如何变化（复用 tensor / model / heads）
    "data_flow",         # 数据从文件到模型的路径（复用 pipeline / window）
    "state_compare",     # 前后状态对比（复用 training / debugging / checkpoint）
    "param_sweep",       # 单参数连续变化（复用 optimization / sampling）
    "sequence_step",     # 逐步推进的过程（复用 attention / instruction）
    "curve",             # 指标随步数变化（复用 evaluation / lossAverage）
    "metrics",           # 分类指标（复用 classificationMetrics）
    "tokens",            # 分词与编码（复用 Tokenization）
}
```

前端在 `visual` 非空时按 `kind` 查表选组件，**废弃标题正则匹配**（`LearningVisual.jsx:362-387` 的 `chooseViewKey` 整体删除）；`kind` 查不到或 `params` 不合法时，不猜、不降级，直接渲染 TODO 卡片并写明原因。

覆盖率规则——**每个小节必须给出 `todo`**（`visual` 可为空）：

| 步骤类型 | 要求 |
|---|---|
| `coding` / `debugging` | `todo` 必填，`form` 与 `reason` 非空 |
| `concept` | `todo` 必填，`form` 与 `reason` 非空 |
| `setup` / `optimization` | `todo` 必填；内容极简时 `form` 可取 `diagram` |

生成端（`prompts/step_content.py`）的要求：

- `visual` 一律输出 `null`，不要尝试挑选组件。
- 每个小节必须写出 `todo`，`form` 按内容性质选：操作/拖拽类选 `interactive`，分步过程选 `animation`，结构与关系选 `diagram`，真实运行数据（loss 曲线、生成文本质量、训练耗时）选 `video` 或 `interactive` 并在 `reason` 里写明需要真实数据。
- `reason` 写清「这里为什么需要演示」，`suggestion` 写清建议的做法，供人工补齐时直接参考。
- 不在前端编造任何数值。

`validate_step_content()` 只校验结构（`todo.form` 合法、`reason` 非空、`visual` 若非空则 `kind` 与 `params` 合法），不校验演示质量；质量由人工补齐时把关。

### 4. 前置知识内联

删除 `knowledge_map` 作为独立可折叠列表的呈现，删除 `related_reading` 卡片。

替代方式：每个小节在 `body` 之前渲染 `recall` 行，在 `body` 之后的固定位置渲染 `new_concepts`。首次引入概念的小节，`new_concepts[].book_ref` 给出原书定位链接（形如「原书 5.2 · 查看」）。

Step 级的 `knowledge_map` 数据保留在 `stepDetail` 中供生成链路使用，但**不再渲染**：既不渲染交互列表，也不渲染顶部的概念一览条——它和逐小节的 `new_concepts` 是同一批信息的两次呈现，只会增加重复感。

`/knowledge-map` 全局知识图谱页面保留，定位改为**学完全书后的复盘视角**，从学习动线中移除入口（不再出现在步骤页）。
### 5. 单线动线

单个 Step 页自上而下固定顺序，全部常驻可见：

```
Step 17 实现 GPT 预训练主循环
目标 · 交付物 · 验收标准

[1] 准备数据集与环境          ← 小节导航（点选，不分页隐藏）
[2] 定义超参数与配置
...
[10] 实现主训练循环  ←当前位置

─────────────────────────
10 / 14  实现主训练循环
本步要做：把前 9 个小节的组件串成一次参数更新
前置提醒：AdamW 已在第 17 节讲过……
正文（篇幅随复杂度）
TODO：需要什么形态的演示 · 原因 · 建议做法
原书 5.2 · 第 12–18 行：<代码引用>
新概念：梯度清零 —— 反向传播默认把梯度累加到上一批……
应观察到：每步更新后至少一个参与优化的参数发生变化
检查：backward() 之后、step() 之前，参数是否已经改变？
  ○ 已经改变  ○ 还没改变  ○ 取决于优化器
  答案：还没改变 —— backward 只把梯度写进 .grad，step() 才施加到参数上
笔记：____________________
─────────────────────────
[上一个小节]                    [下一个小节]
```

界面约束：

- **允许分页，不允许隐藏。** 小节索引（[1]…[14]）常驻在正文上方，一次只显示一个完整小节；翻页用底部的「上一个小节 / 下一个小节」，这是线性推进，不是折叠。任何「点开才能看到正文」的控件都不允许。
- 不出现手风琴、展开箭头、折叠面板、「显示答案」。
- 不出现「本步骤关联阅读」卡片。
- 不出现 `LearningVisual` 之外的自由渲染代码块；完整代码只通过 `quote` 引用短片段 + 原书链接。
- 原书全文不再整段拉取渲染；`SourceExcerpt` 组件删除，改为 `BookLocator`（标题 + 行号 + 链接 + ≤12 行引用）。

### 6. 生成链路

```
① build_concepts.py       整本书 → concepts.json（一次性，可重跑）
② generate_step_content   concepts.json 中 first_step < 当前 step 的条目 → 作为「已学」注入 prompt
③ validate_step_content   schema + 重复度 + 概念归属 + todo 必填 + visual 可选校验
④ migrate                 旧 cache 增量补字段，不覆盖用户笔记与答案
```

去重规则（③ 执行）：

- 同一 Step 内任意两个小节的 `quote.chunk_id` 不得相同。
- 同一 Step 内 `quote.text` 两两相似度（`difflib.SequenceMatcher`）不得 ≥ 0.5。
- `body` 若包含 `recall` 中概念的定义性句子，视为失败。

### 7. 兼容与迁移

- `refined_lesson()` 在读取旧缓存时，若缺少 `new_concepts` / `visual` / `quote`，按 `concise` + `illustration` 现推；`concise` 直接映射为 `body`，`illustration` 映射为一个 `data_flow` 的 `visual`（节点、连线原样保留）。
- `aiCache.autopilot` 不再在 `install_refinements()` 中由 `concise + takeaway + expected` 拼接；该字段只保留用户历史生成的讲解，新生成一律走 `ActionContent` 的显式按钮。
- `detail_override` 保留字段名以兼容旧数据，但不再渲染为「本节操作与完整代码」大段内容。

---

## 测试与验证

**自动化（后端）**

1. `validate_step_content()` 对 Step 17 的真实数据：断言 14 个小节中 `quote.chunk_id` 唯一，且两两相似度 < 0.5。
2. 断言每个小节的 `todo.form` 在 `interactive|video|diagram|animation` 内，`todo.reason` 非空。
3. 断言 `new_concepts[].id` 全部存在于 `concepts.json`，且 `first_step <= 当前 step`；同一 step 内概念 id 不重复。`first_step < 当前 step` 的条目若出现在 `new_concepts` 而非 `recall`，判为失败。
4. 断言 `visual` 全部为空（本阶段），若人工填了 `visual`，则 `kind` 在 `VISUAL_KINDS` 内且 `params` 通过 schema 校验。

**人工走查（前端）**

1. 逐个小节浏览 Step 17，确认同一段原书文字不再出现两次。
2. 确认页面中不存在任何折叠控件（用 grep 校验：`Collapse`、`expanded`、`depth-toggle`、`显示答案` 在步骤页组件中为 0 命中）。
3. 确认每个小节都有 TODO 卡片，且卡片上能看到形态、原因、建议。

**回归**

- 旧缓存导入后仍可打开 26 个 Step，笔记与答案不丢失。

---

## 风险

- **概念台账的归并质量**决定去重效果；同义概念（如「梯度下降」与「SGD」）若未归并，仍会出现重复讲解。缓解：`build_concepts.py` 保留人工复核入口，输出未归并候选供检查。
- **不设篇幅上限会让模型用冗长的话占满空间**。缓解：靠去重规则和「多出来的字必须是新信息」的 prompt 约束，而不是靠字数截断；走查时把「读起来啰嗦但没新信息」当作缺陷记录。
- **全部留 TODO 会让学习体验暂时缺演示**。这是本阶段的取舍：宁可没有演示，也不要一个错的演示；TODO 卡带上形态与建议，本身就是补齐清单。
- **删除 `related_reading` / 独立图谱**可能让用户少了「通读全书」的入口。应对：保留 `/knowledge-map` 页面，定位为复盘。

## 已决策的边界问题

- **原书行号**：`book_parser.py` 在切分 chunk 时补写 `start_line` / `end_line`（相对来源 md 文件）。对历史数据，`build_concepts.py` 重跑一次即可回填；行号缺失时降级为「章节标题 + 关键词锚点」，链接仍可跳转原书。
- **右侧学习雷达不动**：`KnowledgePanel.jsx` 保持现有形态（含其自身的折叠交互），本次改动不涉及该组件。
