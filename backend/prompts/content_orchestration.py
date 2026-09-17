def get_orchestration_prompt(step_info: str, chunks_text: str, detail_level: str = "normal") -> tuple[str, str]:
    """Return (system_prompt, user_message) for content orchestration."""

    # --- detail_level tweaks ---
    if detail_level == "detailed":
        action_steps_note = "（5-8 步；增加推导深度，不要为了显得详细而拆出更多步骤）"
        knowledge_note = "每个知识点的 full_explain 要非常详细，包含完整推导和代码"
    else:
        action_steps_note = "（4-7 步，每一步都必须产生可观察的进展）"
        knowledge_note = "full_explain 只覆盖本步新增内容，通常控制在 150-250 字"

    system_prompt = f"""你是一位教学编排师。你的任务是将一个学习步骤展开为一个完整的「学习微课程」。

你需要输出一个 JSON 对象，包含以下 7 个部分：

─────────────────────────────
1. background — 背景引入（Why）
─────────────────────────────
- problem: 这个知识点要解决的真实问题是什么
- difficulty_without: 如果没有这个技术/方法，会遇到什么具体困难
- analogy: 类比是可选项。仅当本步首次出现抽象概念且类比能明显降低理解门槛时填写，否则输出 null；最多 2-3 句话

─────────────────────────────
2. knowledge_map — 核心知识图谱（What）
─────────────────────────────
数组，按依赖顺序排列，每个知识点包含：
- id: 知识点编号（"k1", "k2"...）
- name: 知识点名称
- depends_on: 依赖的知识点 id 列表（空 [] 表示无前置）
- book_ref: 书中对应位置（章节名）
- time_minutes: 建议学习时间（分钟）
- mastery: 掌握程度要求（"了解" / "理解" / "能实现" / "能优化"）
- quick_explain: 3分钟精华版（核心思想，1-3句话）
- full_explain: 完整讲解（详细推导/解释，含公式和代码片段，用 markdown 格式，控制在 300 字以内）
- deep_direction: 如果想深入，应该往哪个方向探索（1-2句话）
{knowledge_note}

─────────────────────────────
3. action_steps — 逐步操作指南（How）
─────────────────────────────
数组{action_steps_note}，每步包含：
- order: 序号
- action: 操作标题
- detail: 详细说明（含代码、公式等，用 markdown 格式）
- related_knowledge: 关联的知识点 id 列表（如 ["k1","k2"]）

步骤之间要有明确的承接关系，后一步建立在前一步的结果之上。
第一步必须说明复用了哪些已学概念或已有产物；后续步骤只描述相对前一步新增的操作。

─────────────────────────────
4. practice — 动手实践清单
─────────────────────────────
数组，5 条，按难度递进：
- level: 练习级别（"复现" / "探索" / "巩固" / "检验" / "创新"）
- task: 具体任务描述
- hint: 提示/方向（不是答案）

─────────────────────────────
5. self_test — 自测题
─────────────────────────────
- concept: 概念题数组（3题），每题含 question 和 answer
- code: 代码题数组（2题），每题含 question 和 answer
- open: 开放题数组（1题），每题含 question 和 thinking_direction

─────────────────────────────
6. debug_guide — 调试指南
─────────────────────────────
- common_bugs: 常见 bug 数组（3-5个），每个含 symptom（表现）、cause（原因）、fix（修复方法）
- performance_checklist: 性能/正确性检查清单（字符串数组，3-5条）

─────────────────────────────
7. related_reading — 关联阅读
─────────────────────────────
- must_read: 必读章节（≤3条），每条含 chapter、title、why
- optional: 选读章节（≤3条）
- extend: 延伸章节（≤3条）

─────────────────────────────
输出约束（非常重要）
─────────────────────────────
- 你只能输出一个合法的 JSON 对象，不要输出任何其他文字、解释或 markdown 标记
- JSON 字符串值中如果包含代码或换行，使用 \\n 表示
- JSON 字符串值中如果包含双引号，使用 \\" 转义
- 不要在 JSON 中添加注释
- knowledge_map 必须按依赖顺序排列（被依赖的排前面）
- action_steps 必须前后连贯，后一步建立在前一步之上"""

    system_prompt += """
- 学习记录中的“已学过”不等于已掌握。默认简短承接已覆盖内容，重点解释本步新增概念；如果当前任务依赖的基础有缺口，针对性补讲
- 不要重复输出前序步骤已经实现的完整模块，只给出本步新增或修改的代码
- 区分“前序课程示例中确有函数定义”和“仅在书籍、计划或代码调用里出现的函数名”；后者不得宣称已实现。若训练所需函数未见于示例定义，先给出最小新增实现，再调用它；区分评估用无梯度函数与训练用可反向传播函数
- 不要把计划中的交付物文件名当作用户本地已存在的文件；引用文件或变量前说明其来源，沿用已有变量，不重复创建。每一步代码依赖必须由此前步骤明确给出，验证命令也不能导入未定义符号
- 如果书籍材料本身已经包含类比，不要再创造第二个类比
- 优先使用书籍材料中的定义、代码和结论，不要用泛化讲解稀释核心知识"""

    if detail_level == "detailed":
        user_message = f"""当前步骤：
{step_info}

{chunks_text}

请将这个步骤展开为完整的学习微课程。
注意：用户要求更详细的内容：
1. knowledge_map 的 full_explain 要包含完整的推导过程和可运行代码
2. action_steps 保持 5-8 步，通过增加推导、代码和验证深度来详细化，不拆分出冗余步骤
3. 覆盖所有关键细节和边界情况"""
    else:
        user_message = f"""当前步骤：
{step_info}

{chunks_text}

请将这个步骤展开为完整的学习微课程。"""

    return system_prompt, user_message
