export function buildAutopilotPrompt(actionSteps, idx) {
  const current = actionSteps[idx] || {};
  const completed = actionSteps
    .slice(0, idx)
    .map((step, stepIdx) => `步骤${stepIdx + 1}：${step.action || ""}${step.detail ? `；已给出的操作：${step.detail.slice(0, 1200)}` : ""}`)
    .join("\n");

  const priorContext = completed
    ? `学生已经完成：\n${completed}\n\n已完成步骤中的概念只需一句话唤醒，不要重新定义、重新类比或重复完整代码。\n\n`
    : "";
  const action = `${current.action || ""}${current.detail ? `：${current.detail}` : ""}`;

  return `${priorContext}请聚焦讲解下面这个操作步骤相对前面新增了什么，并帮助学生立刻完成它。

请按下面结构回答：
1. 承接：一句话说明复用了前面什么结果。
2. 本步新增：只解释这一步首次出现的概念或变化。
3. 动手修改：给出明确操作；涉及代码时只给出本步新增或修改的代码，不重复已有完整模块。
4. 验证：给出运行方式、预期输出或检查标准。
5. 按需理解：类比不是固定环节。只有新概念确实抽象时才使用，最多使用一个、控制在 2-3 句话；不需要时省略。

写作要求：
- 默认学生已经掌握前序步骤，不从零重讲。
- 前序操作的描述不等于用户本地文件已存在；核对前序代码中实际定义的函数，不能把未定义的函数说成“直接复用”。
- 当前操作若缺少必要的函数或变量，指出缺口并给出最小补齐代码；不要用不可运行的导入或检查命令代替验证。
- 优先使用准确术语和具体代码，提高有效知识密度。
- 不为了显得详细而增加段落；能直接行动就直接行动。

操作步骤：
${action}`;
}
