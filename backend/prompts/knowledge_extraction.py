def get_knowledge_prompt(step_info: str, selected_materials: str) -> tuple[str, str]:
    """Return (system_prompt, user_message) for knowledge extraction."""

    system_prompt = """你是一位知识萃取师。你的任务是从已选定的学习材料中，提取当前步骤相关的知识点。

重要：只从提供的材料中提取，不要添加材料中没有的内容。

将知识点分为三组：
1. must_know（必须知道）：不知道就无法完成当前步骤的知识
2. will_encounter（操作时会遇到）：做的过程中会碰到需要了解的知识
3. error_reference（遇错再看）：出问题时用来排查的知识

每个知识点包含：
- name: 知识点名称
- brief: 简要说明（1-2句话）
- why_needed: 为什么当前步骤需要这个知识

输出 JSON 格式：
{
  "must_know": [...],
  "will_encounter": [...],
  "error_reference": [...]
}"""

    user_message = f"""当前步骤：
{step_info}

已选定的学习材料：
{selected_materials}

请从以上材料中提取当前步骤相关的知识点。"""

    return system_prompt, user_message
