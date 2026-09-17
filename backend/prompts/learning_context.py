def format_learning_context(records: list[dict] | None) -> str:
    """Describe user-confirmed coverage without inferring verified mastery."""
    if not records:
        return ""

    lines = ["学习记录（只代表已学过，不等于已经掌握；有疑问时仍应针对性补讲）："]
    for record in records[:26]:
        if record.get("status") != "covered":
            continue
        title = str(record.get("title", ""))[:100]
        lines.append(f"用户确认已学过：{title}")
        concepts = [str(item)[:80] for item in (record.get("concepts") or [])[:6]]
        actions = [str(item)[:80] for item in (record.get("taught_actions") or [])[:5]]
        if concepts or actions:
            lines.append("实际课程涉及：" + "；".join(concepts + actions))
        points = [str(item)[:180] for item in (record.get("taught_points") or [])[:2]]
        if points:
            lines.append("课程讲解要点：" + "；".join(points))
        explained = [str(item)[:80] for item in (record.get("explained_actions") or [])[:5]]
        if explained:
            lines.append("AI 曾详细讲解：" + "；".join(explained))
        definitions = [str(item)[:120] for item in (record.get("code_definitions") or [])[:16]]
        if definitions:
            lines.append("课程示例中定义：" + "；".join(definitions) + "（不代表用户本地文件已创建）")
        artifact = str(record.get("artifact") or "")[:120]
        if artifact:
            lines.append("课程交付物（不代表已提交代码）：" + artifact)
        questions = [str(item)[:120] for item in (record.get("past_questions") or [])[-2:]]
        if questions:
            lines.append("曾提问（不代表仍未掌握）：" + "；".join(questions))
    return "\n".join(lines)
