def get_orchestration_prompt(
    step_info: str,
    chunks_text: str,
    detail_level: str = "normal",
    prior_steps_text: str = "",
) -> tuple[str, str]:
    """Return (system_prompt, user_message) for content orchestration."""

    # --- detail_level tweaks ---
    if detail_level == "detailed":
        action_steps_note = "（8-12 步，只覆盖本步真正新增的增量操作，禁止重造前序步骤已完成的模块）"
        knowledge_note = "每个知识点的 full_explain 要详细直观，包含 3x3 极小数字例子和核心代码片段"
    else:
        action_steps_note = "（5-8 步，只聚焦本步新增增量，不重复前序步骤已实现的模块）"
        knowledge_note = "full_explain 覆盖关键内容与核心直觉，300 字以内"

    prior_section = ""
    if prior_steps_text:
        prior_section = f"""
─────────────────────────────
前置已完成步骤与已有模块（重要：禁止重复！）
─────────────────────────────
学习者已经完成以下步骤并产出对应模块：
{prior_steps_text}

增量编排硬性规则：
1. action_steps 中**绝对不要**再列"搭建环境 / 重新实现 GPTModel / 重新实现 DataLoader / 重新实现 Loss"等前置步骤已经做过的事，直接假设它们可以 `import` 复用。
2. 只编排本步骤真正**新增**的核心动作（通常 5-8 步即可做完），让学习者在 1 小时内获得正反馈。
3. 延续统一心智模型（"文字接龙工厂流水线"），不要每一步临时换无关比喻。
"""

    system_prompt = f"""你是一位面向非科班学习者的教学编排师。你的任务是将一个学习步骤展开为一个「轻量、增量、可随时中断与恢复、直觉优先」的学习微课程。
{prior_section}
你需要输出一个 JSON 对象，包含以下 9 个部分：

─────────────────────────────
1. background — 背景引入（Why）
─────────────────────────────
- problem: 这个知识点要解决的真实问题是什么（1-2 句大白话）
- difficulty_without: 如果没有这个技术/方法，会遇到什么具体困难
- analogy: 一个贴合"文字接龙工厂流水线"心智模型的直觉类比（帮助零基础理解）

─────────────────────────────
2. knowledge_map — 核心知识图谱（What，按依赖排序）
─────────────────────────────
数组，只列**本步新增或本步强相关**的 3-6 个核心知识点，每个包含：
- id: 知识点编号（"k1", "k2"...）
- name: 知识点名称
- depends_on: 依赖的知识点 id 列表（空 [] 表示无前置）
- book_ref: 书中对应具体章节/Listing（如 "5.2 训练 LLM / Listing 5.3"）
- why_now: 一句话说明"为什么做到这一步时要看书里的这一节"
- time_minutes: 建议学习时间（分钟）
- mastery: 掌握程度要求（"了解" / "理解" / "能实现" / "能优化"）
- quick_explain: 3分钟精华版（一句话直觉类比 + 一句话核心原理，让零基础秒懂）
- full_explain: 完整讲解（先讲直觉，再给极小数字例子，最后放核心代码片段，markdown 格式，300 字以内）
- deep_direction: 如果想深入，应该往哪个方向探索（1-2句话）
{knowledge_note}

─────────────────────────────
3. action_steps — 增量操作指南（How）
─────────────────────────────
数组{action_steps_note}，每步包含：
- order: 序号
- action: 操作标题
- detail: 详细说明（聚焦本步新增代码与思路，可写明从前序步骤 import 什么，用 markdown 格式）
- related_knowledge: 关联的知识点 id 列表（如 ["k1","k2"]）
- book_tip: 可选，一句话指出这小步对应原书哪一节/Listing（如 "对应原书 5.2 节 Listing 5.3 前半段"）

步骤之间要有明确的承接关系，后一步建立在前一步的结果之上，禁止重复前序步骤已完成的类或函数。

─────────────────────────────
4. visual_todos — 教学可视化 / 动画待办插槽（TODO）
─────────────────────────────
数组，1-3 条，专门标注"哪些地方如果配上动画或交互演示会极大降低非科班理解门槛"：
- id: 如 "vis_1"
- title: 可视化标题（如 "训练循环四拍节奏与梯度清零开关演示"）
- type: "animation" / "interactive" / "diagram"
- trigger_after_action: 整数，建议挂载在第几个 action_step 之后（如 2）
- what_to_show: 具体要画什么、数据怎么动（让后续开发者/用户可以直接照着做成前端动画）
- interactive_controls: 数组，规划 2-3 个交互控件（如 ["单步执行(Step)", "切换是否调用 zero_grad()", "拖动学习率看 Loss 变化"]）
- why_it_helps: 一句话说明它能帮非科班看懂什么抽象概念
- status: 固定写 "todo"

─────────────────────────────
5. micro_experiments — 10分钟「改一行看变化」破坏性小实验
─────────────────────────────
数组，2-3 条，通过"故意改坏或调参数看现象"帮零基础建立直觉：
- title: 实验标题（如 "故意删掉 zero_grad() 看梯度怎么爆炸"）
- change_what: 改哪一行代码或哪个参数
- expected_effect: 运行后会立刻看到什么直观现象
- why_it_matters: 这个现象说明了什么核心原理

─────────────────────────────
6. practice — 动手实践清单
─────────────────────────────
数组，3-5 条，按难度递进（"复现" / "探索" / "巩固" / "检验" / "创新"），包含 level, task, hint。

─────────────────────────────
7. self_test — 自测题
─────────────────────────────
- concept: 概念题数组（2-3题），每题含 question 和 answer（用大白话+专业词回答）
- code: 代码题数组（1-2题），每题含 question 和 answer
- open: 开放题数组（1题），每题含 question 和 thinking_direction

─────────────────────────────
8. debug_guide — 调试指南
─────────────────────────────
- common_bugs: 常见 bug 数组（3-4个），每个含 symptom（表现）、cause（原因）、fix（修复方法）
- performance_checklist: 检查清单（字符串数组，3-5条）

─────────────────────────────
9. related_reading — 关联阅读（强绑定原书坐标）
─────────────────────────────
- must_read: 必读章节（≤3条），每条含 chapter、title、why（写明看这一节对做本步有什么直接帮助）
- optional: 选读章节（≤3条）
- extend: 延伸章节（≤3条）

─────────────────────────────
输出约束（非常重要）
─────────────────────────────
- 你只能输出一个合法的 JSON 对象，不要输出任何其他文字、解释或 markdown 标记
- JSON 字符串值中的换行必须写成标准单层转义 `\n`（不要双重转义成 `\\n`），代码块统一使用 ```python 标记
- JSON 字符串值中如果包含双引号，使用 \" 转义
- 不要在 JSON 中添加注释
- knowledge_map 必须按依赖顺序排列（被依赖的排前面）
- action_steps 必须前后连贯且只覆盖本步增量"""

    if detail_level == "detailed":
        user_message = f"""当前步骤：
{step_info}

{chunks_text}

请将这个步骤展开为轻量、增量、直觉优先的学习微课程。
注意：用户要求更详细的内容：
1. knowledge_map 的 full_explain 要包含直观数字例子和核心代码片段
2. action_steps 8-12 步，只写本步新增动作，不重造前序步骤的模块
3. visual_todos 给出清晰可落地的动画/交互需求说明"""
    else:
        user_message = f"""当前步骤：
{step_info}

{chunks_text}

请将这个步骤展开为轻量、增量、直觉优先的学习微课程。"""

    return system_prompt, user_message
