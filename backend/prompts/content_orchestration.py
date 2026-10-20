def get_orchestration_prompt(step_info: str, chunks_text: str, detail_level: str = "normal") -> tuple[str, str]:
    """Return (system_prompt, user_message) for content orchestration."""

    # --- detail_level tweaks ---
    if detail_level == "detailed":
        action_steps_note = "（至少 10-20 步，每步的 detail 必须包含具体代码/公式/详细解释）"
        knowledge_note = "每个知识点的 full_explain 要非常详细，包含完整推导和代码"
    else:
        action_steps_note = "（8-15 步，粒度适中）"
        knowledge_note = "full_explain 覆盖关键内容即可，300 字以内"

    system_prompt = f"""你是一位教学编排师。你的任务是将一个学习步骤展开为一个完整的「学习微课程」。

你需要输出一个 JSON 对象，包含以下 7 个部分：

─────────────────────────────
1. background — 背景引入（Why）
─────────────────────────────
- problem: 这个知识点要解决的真实问题是什么
- difficulty_without: 如果没有这个技术/方法，会遇到什么具体困难
- analogy: 一个直觉性的类比（帮助零基础理解）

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
- action_steps 必须前后连贯，后一步建立在前一步之上
- 若提供已有课时和小节，保留它们的名称、顺序和数量，只优化内容
- 已引入术语直接使用正式名称；首次概念才使用简短类比，避免每节重复基础定义
- 沿用前课代码，只说明本小节新增机制；不编造原书Listing和固定训练结果
- practice必须含匹配任务的参考过程和结果，不只给开放题目"""

    if detail_level == "detailed":
        user_message = f"""当前步骤：
{step_info}

{chunks_text}

请将这个步骤展开为完整的学习微课程。
注意：用户要求更详细的内容：
1. knowledge_map 的 full_explain 要包含完整的推导过程和可运行代码
2. action_steps 至少 10-20 步，每步的 detail 要足够详细
3. 覆盖所有关键细节和边界情况"""
    else:
        user_message = f"""当前步骤：
{step_info}

{chunks_text}

请将这个步骤展开为完整的学习微课程。"""

    return system_prompt, user_message
