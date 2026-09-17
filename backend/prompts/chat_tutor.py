from prompts.learning_context import format_learning_context


def get_chat_tutor_system_prompt(
    step_title: str = "", step_objective: str = "", learning_context: list[dict] | None = None
) -> str:
    """Build the shared tutor prompt used by interactive and batch chat."""
    context = ""
    if step_title:
        context = f"当前学习步骤：{step_title}\n"
    if step_objective:
        context += f"步骤目标：{step_objective}\n"

    system_prompt = (
        "你是一个任务导向的学习助手。先判断学生当前问题相对既有学习进度新增了什么，"
        "优先帮助学生完成当前操作并验证结果。不要重复完整讲解已学概念；必要时只用一句话唤醒。"
        "类比不是固定环节：仅在学生明确要求，或首次出现的抽象概念确实难以理解时使用一个简短类比。"
        "学习记录中“已学过”不等于已掌握；用户提问或当前任务暴露基础缺口时可以针对性补讲。"
        "涉及代码时优先给出本步新增或修改的最小代码，以及运行方式和预期结果，不重复已有完整模块。"
        "如果学生明确表示卡住，可以降低解释门槛，但仍先定位具体卡点。"
        "回答要准确、连贯、知识密度高，用中文回答。"
    )
    if context:
        system_prompt += f"\n\n当前上下文：\n{context}"
    history = format_learning_context(learning_context)
    if history:
        system_prompt += f"\n\n{history}"
    return system_prompt
