# AutoPilot 上下文注入 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 AutoPilot 逐步讲解中，让 AI 知道用户已经学过哪些步骤，从而不重复解释已学概念，只简短提醒并聚焦新内容。

**Architecture:** 在 `handleExplain` 调用 `chatWithModel` 之前，根据 `actionSteps[0..idx-1]` 构建"已学步骤"上下文字符串，拼接在原有 prompt 最前面。第一步（idx===0）不添加任何前缀，行为与现在完全相同。

**Tech Stack:** React（JSX），无额外依赖

---

### Task 1: 修改 `handleExplain`，注入前序步骤上下文

**Files:**
- Modify: `frontend/src/components/StepActionPanel.jsx:152-186`

- [ ] **Step 1: 替换 `handleExplain` 函数体**

将 `StepActionPanel.jsx` 第 152–186 行的 `handleExplain` 替换为以下内容：

```javascript
const handleExplain = async (idx, action) => {
  if (aiContent[idx]) return;
  setLoadingIdx(idx);
  try {
    // 构建前序步骤上下文（第一步不添加）
    let previousStepsContext = "";
    if (idx > 0) {
      const prevList = actionSteps
        .slice(0, idx)
        .map((s, i) => `步骤${i + 1}：${s.action}${s.detail ? ` — ${s.detail}` : ""}`)
        .join("\n");
      previousStepsContext = `学生已经按顺序完成了以下步骤，这些概念不需要从头解释：\n${prevList}\n\n讲解规则（重要）：\n- 涉及上面已学的概念时，用一句话简短提醒（例如："Q/K/V 你已经熟悉了，这里的区别是..."），然后直接进入新内容\n- 某个概念是这步首次出现的新知识，就完整展开，不因为追求简洁而省略\n- 重点始终放在"这步新增了什么，为什么要这样做"\n\n`;
    }

    const res = await chatWithModel(
      `${previousStepsContext}请详细解释这个操作步骤，并且一定要适合零基础学习者阅读。

请按下面结构回答：
1. 先用一个生活化类比解释核心思想，不要一上来写公式。
2. 用最少的专业词，把这一步到底要做什么讲清楚。
3. 再把类比和专业术语一一对应起来。
4. 给出一个很小的数字例子，逐步算出结果。
5. 最后给出可运行代码，并用中文注释解释每一行。

写作要求：
- 遇到专业词，先用括号解释它是什么意思。
- 公式可以出现，但必须放在通俗解释之后。
- 不要假设我已经懂矩阵、softmax、mask、Q/K/V。
- 输出要像老师在白板上一边画图一边讲，而不是论文说明。

操作步骤：
${action}`,
      stepTitle,
      stepObjective
    );
    const newContent = { ...aiContent, [idx]: res.answer };
    setAiContent(newContent);
    onAutopilotUpdate(newContent, idx);
  } catch (err) {
    const newContent = { ...aiContent, [idx]: "加载失败: " + err.message };
    setAiContent(newContent);
  } finally {
    setLoadingIdx(null);
  }
};
```

- [ ] **Step 2: 手动验证——第一步行为不变**

打开 AutoPilot 模式，进入任意章节的第 1 步，点击「AI 详细讲解」。

预期：讲解正常生成，内容与改动前一致，不出现"已学步骤"前缀文字。

- [ ] **Step 3: 手动验证——第二步起聚焦新内容**

在同一章节点击进入第 2、3、4 步，依次点击「AI 详细讲解」。

预期（逐项检查）：
1. 讲解开头或行文中出现类似"Q/K/V 你已经熟悉了"或"在前面步骤中我们已经..."的简短提醒
2. 该步首次出现的新概念（如"权重分割"、"reshape + transpose"）有完整展开讲解
3. 已在前序步骤详细解释过的概念（如 softmax 定义、Q/K/V 含义）不再从头重新讲一遍
4. 步骤 detail 为空的步骤，prompt 不出现 ` — undefined` 或多余破折号（检查浏览器 Network 面板的请求体）

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/StepActionPanel.jsx
git commit -m "feat: inject previous steps context into autopilot prompt"
```
