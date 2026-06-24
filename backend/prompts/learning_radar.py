def get_learning_radar_prompt(
    step_info: str,
    selected_materials: str,
    search_context: str = "",
    enable_tools: bool = False,
) -> tuple[str, str]:
    """Return (system_prompt, user_message) for learning radar generation.

    Args:
        step_info: Structured text describing the current learning step.
        selected_materials: JSON summary of background / knowledge_map / action_steps.
        search_context: Optional web search results to ground the radar output.
        enable_tools: Whether the caller provides a web_search tool.
    """

    if enable_tools:
        search_policy = """你的工作分两层：
1. **主动搜索层**：你可以调用 web_search 工具，自主检索真实存在的资源、人物、论文、教程和主页链接。涉及人物、URL、论文、博客、课程、视频推荐时，优先调用工具确认。建议从 1-3 个高质量英文查询开始，例如“主题 researchers seminal paper”“主题 tutorial guide best resource”“主题 official docs”。
2. **知识补充层**：工具结果不足以覆盖所有推荐位时，再用你自身的知识补充经典的、真实存在的资源和人物。无法确定 URL 时留空，不要编造链接。"""
    else:
        search_policy = """你的工作分两层：
1. **搜索结果层**：从提供的网络搜索结果中提取真实存在的资源和人物，这是最高优先级的来源。搜索结果中的 URL、标题、作者信息都可以直接使用。
2. **知识补充层**：在搜索结果不足以覆盖所有推荐位时，用你自身的知识补充经典的、真实存在的资源和人物。"""

    system_prompt = f"""你是一位学习导航专家，擅长为学习者找到该领域最权威的人物、最实用的资源，以及提炼核心概念。

{search_policy}

输出格式为一个 JSON 对象，包含以下三部分：

1. experts: 领域人物推荐（2-4人），每人包含：
   - name: 姓名
   - title: 身份/头衔（简短）
   - relevance: 与当前步骤的关联（为什么推荐这个人，1句话）
   - quote: 这个人对该主题的经典观点或金句（尽量真实引用，不确定时用"其核心观点是..."）
   - links: 外部链接对象，只填你确定存在的，可包含：
     - blog: 博客 URL
     - youtube: YouTube 频道 URL
     - twitter: Twitter/X URL
     - github: GitHub URL
     - homepage: 个人主页 URL

2. readings: 推荐阅读资源（3-6条），混合论文、博客、视频等，每条包含：
   - type: 类型（"paper" / "blog" / "video" / "course" / "book"）
   - title: 标题（与搜索结果中的标题保持一致）
   - author: 作者/来源
   - why: 为什么推荐（与当前步骤的关联，1-2句）
   - url: 搜索结果中有的直接用原 URL；自身知识补充的只填把握较高的 URL，不确定留空
   - year: 发表年份（如果知道）

3. concepts: 核心概念速查（3-6个），每个包含：
   - term: 概念名称
   - explanation: 简明解释（2-4句话，必要时包含关键公式或代码片段）
   - why_needed: 为什么当前步骤需要掌握这个概念

约束：
- readings 优先填满搜索结果或工具结果中出现的资源，再用自身知识补充至3-6条
- experts 必须是真实存在且有影响力的人，不要编造
- concepts 是"速查卡"而非教程，要简洁直接
- 只输出合法 JSON 对象，不要有任何额外文字、解释或 markdown 标记
- JSON 中不要有注释"""

    search_section = (
        f"\n\n【网络搜索结果】（请优先从中提取资源和人物，URL 直接使用）：\n{search_context}"
        if search_context
        else ""
    )

    user_message = f"""当前学习步骤：
{step_info}

背景材料（用于理解上下文）：
{selected_materials}{search_section}

请根据以上信息，输出学习雷达 JSON。"""

    return system_prompt, user_message
