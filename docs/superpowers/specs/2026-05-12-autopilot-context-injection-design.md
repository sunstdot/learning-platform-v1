# AutoPilot 上下文注入设计文档

**日期：** 2026-05-12  
**状态：** 已批准，待实现  
**影响范围：** `frontend/src/components/StepActionPanel.jsx`

---

## 问题

AutoPilot 模式下，每一步的 AI 讲解是完全孤立生成的——prompt 里没有任何关于前序步骤已讲过什么的信息。当一个章节的多个步骤围绕同一个核心概念展开时（如多头注意力的 8 个步骤），AI 会在每步中重复解释 Q/K/V、softmax、矩阵乘法等基础概念，导致：

1. 用户从第 3 步开始产生跳读冲动
2. 每步讲解篇幅虚长，核心新内容被稀释
3. 不符合"老师循序渐进教学"的自然节奏

## 目标

- 每步讲解只聚焦"这步新增了什么"
- 已学概念用一句话简短提醒，而不是完全略过或重新展开
- 不通过限制字数来压缩，而是通过重定向焦点来消除重复
- 如果某个概念确实是该步首次引入，依然完整展开讲解

## 前提条件

- 用户按顺序浏览步骤（产品设计如此）
- 步骤列表（`actionSteps`）是静态数据，所有步骤的 `action` 和 `detail` 字段在组件加载时已存在
- 不引入额外的 API 调用或新的 cache 字段

---

## 设计方案

### 方案选择

选择**方案一：前序步骤 metadata 注入**（轻量方案），理由：

- `actionSteps[0..idx-1]` 的 `action` + `detail` 已在内存中，零额外成本
- 步骤描述足够明确，AI 可准确推断哪些概念已讲过
- 实现改动最小（1 个文件，1 个函数，~15 行新增）
- 可扩展：若将来需要更精确的概念追踪，可在此基础上叠加

### 改动位置

**文件：** `frontend/src/components/StepActionPanel.jsx`  
**函数：** `handleExplain(idx, action)`  
**位置：** `chatWithModel` 调用之前

### Prompt 结构

新 prompt 结构 = **已学上下文前缀**（仅 idx > 0 时存在）+ **原有 prompt**（不变）

#### 已学上下文前缀格式

```
学生已经按顺序完成了以下步骤，这些概念不需要从头解释：

步骤1：{action} — {detail}
步骤2：{action} — {detail}
...

讲解规则（重要）：
- 涉及上面已学的概念时，用一句话简短提醒（例如："Q/K/V 你已经熟悉了，这里的区别是..."），然后直接进入新内容
- 某个概念是这步首次出现的新知识，就完整展开，不因为追求简洁而省略
- 重点始终放在"这步新增了什么，为什么要这样做"

```

#### 特殊情况

- `idx === 0`（第一步）：不添加上下文前缀，prompt 与现在完全相同
- `step.detail` 为空时：只输出 `步骤N：{action}`，不加破折号

### 伪代码

```javascript
const handleExplain = async (idx, action) => {
  if (aiContent[idx]) return;
  setLoadingIdx(idx);
  try {
    // 构建已学步骤上下文（仅第 2 步起生效）
    let previousStepsContext = "";
    if (idx > 0) {
      const prevList = actionSteps
        .slice(0, idx)
        .map((s, i) => `步骤${i + 1}：${s.action}${s.detail ? ` — ${s.detail}` : ""}`)
        .join("\n");

      previousStepsContext = `学生已经按顺序完成了以下步骤，这些概念不需要从头解释：\n${prevList}\n\n讲解规则（重要）：\n- 涉及上面已学的概念时，用一句话简短提醒（例如："Q/K/V 你已经熟悉了，这里的区别是..."），然后直接进入新内容\n- 某个概念是这步首次出现的新知识，就完整展开，不因为追求简洁而省略\n- 重点始终放在"这步新增了什么，为什么要这样做"\n\n`;
    }

    const res = await chatWithModel(
      `${previousStepsContext}请详细解释这个操作步骤...（原有 prompt 不变）`,
      stepTitle,
      stepObjective
    );
    // 以下逻辑不变
  }
};
```

---

## 不改动的内容

| 内容 | 原因 |
|------|------|
| `aiContent` 的数据结构 | 存储格式不变，缓存仍以 `idx` 为 key |
| `onAutopilotUpdate` 调用逻辑 | 无需感知 prompt 变化 |
| UI 渲染部分 | 展示逻辑与生成逻辑完全解耦 |
| 原有 prompt 的格式要求 | 五段式结构（类比→专业词→对应→数字例子→代码）保持不变 |
| 已缓存的讲解 | `if (aiContent[idx]) return` 保证已生成的内容不会被重新生成 |

---

## 验证标准

手动测试：对同一章节连续生成 3 步以上的讲解，检查：

1. 第 1 步：讲解中不出现"你已经学过"之类的前置提醒（因为是第一步）
2. 第 2 步起：讲解中对前序步骤的共有概念有简短提醒，不完整重复
3. 新概念（该步首次引入）依然有完整展开
4. 步骤 detail 为空时，prompt 不会出现 ` — undefined` 或 ` — ` 的格式问题
