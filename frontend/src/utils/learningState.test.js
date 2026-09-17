import test from "node:test";
import assert from "node:assert/strict";

import { buildLearningContext, markStepCovered, unmarkStepCovered } from "./learningState.js";

const steps = [
  { step_id: "step_1", title: "张量基础", key_concepts: ["张量"], deliverable: "tensor.py" },
  { step_id: "step_2", title: "实现 GPTModel", key_concepts: ["GPTModel"], deliverable: "gpt.py" },
  { step_id: "step_3", title: "训练循环", key_concepts: ["AdamW"], deliverable: "train.py" },
];

test("confirmed prior steps use cached teaching evidence without claiming mastery", () => {
  const context = buildLearningContext(
    steps,
    "step_3",
    { coveredThroughStepId: "step_2", covered: {} },
    {
      step_2: {
        knowledge_map: [{ name: "位置嵌入", quick_explain: "把位置向量加到词向量上，保持序列顺序信息。" }],
        action_steps: [{ action: "组装 GPTModel" }],
      },
    },
    {
      step_2: {
        autopilot: { 0: "曾生成讲解" },
        chat: [{ role: "user", content: "位置嵌入为何相加？" }, { role: "assistant", content: "解释" }],
      },
    },
  );

  assert.equal(context.length, 2);
  assert.deepEqual(context[1], {
    step_id: "step_2",
    title: "实现 GPTModel",
    status: "covered",
    concepts: ["位置嵌入"],
    taught_points: ["把位置向量加到词向量上，保持序列顺序信息。"],
    taught_actions: ["组装 GPTModel"],
    explained_actions: ["组装 GPTModel"],
    code_definitions: [],
    artifact: "gpt.py",
    past_questions: ["位置嵌入为何相加？"],
  });
  assert.equal(context.some((item) => item.step_id === "step_3"), false);
  assert.equal(JSON.stringify(context).includes("曾生成讲解"), false);
});

test("recent code definitions come from taught snippets, not merely mentioned calls", () => {
  const context = buildLearningContext(
    steps,
    "step_3",
    { coveredThroughStepId: "step_2" },
    { step_2: { action_steps: [{ action: "评估", detail: "调用 calc_loss_batch(...)" }] } },
    { step_2: { autopilot: { 0: "```python\ndef calc_loss_loader(data_loader, model, device):\n    return 1\n```\n调用 calc_loss_batch(...)" } } },
  );

  assert.deepEqual(context[1].code_definitions, ["calc_loss_loader(data_loader, model, device)"]);
});

test("unconfirmed prior content is not treated as covered", () => {
  const context = buildLearningContext(steps, "step_3", { covered: {} }, {
    step_2: { knowledge_map: [{ name: "GPTModel" }] },
  }, {});
  assert.deepEqual(context, []);
});

test("explicit completion marks only the chosen step", () => {
  const state = markStepCovered({ coveredThroughStepId: "step_1", covered: {} }, "step_2");
  assert.deepEqual(state, { coveredThroughStepId: "step_1", covered: { step_2: true } });
});

test("explicit completion can be undone without changing other steps", () => {
  const state = unmarkStepCovered(
    { coveredThroughStepId: "step_1", covered: { step_2: true, step_3: true } },
    "step_2",
  );

  assert.deepEqual(state, { coveredThroughStepId: "step_1", covered: { step_3: true } });
});

test("older coverage stays compact while recent teaching evidence remains detailed", () => {
  const path = Array.from({ length: 7 }, (_, index) => ({
    step_id: `step_${index + 1}`,
    title: `主题${index + 1}`,
    key_concepts: [`概念${index + 1}`],
  }));
  const detail = Object.fromEntries(path.map((step) => [step.step_id, {
    action_steps: [{ action: `${step.title}动手操作` }],
  }]));
  const ai = Object.fromEntries(path.map((step) => [step.step_id, {
    autopilot: { 0: "AI 讲解" },
    chat: [{ role: "user", content: `${step.title}疑问` }],
  }]));

  const context = buildLearningContext(
    path, "step_7", { coveredThroughStepId: "step_6", covered: {} }, detail, ai
  );

  assert.deepEqual(context[0].taught_actions, []);
  assert.deepEqual(context[0].taught_points, []);
  assert.deepEqual(context[0].explained_actions, []);
  assert.deepEqual(context[0].past_questions, []);
  assert.deepEqual(context[5].taught_actions, ["主题6动手操作"]);
  assert.deepEqual(context[5].past_questions, ["主题6疑问"]);
});
