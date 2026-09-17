import test from "node:test";
import assert from "node:assert/strict";

import { buildAutopilotPrompt } from "./autopilotPrompt.js";


test("focuses later explanations on the incremental change", () => {
  const steps = [
    { action: "实现 GPTModel", detail: "完成模型前向传播" },
    { action: "创建 AdamW", detail: "连接模型参数和优化器" },
  ];

  const prompt = buildAutopilotPrompt(steps, 1);

  assert.match(prompt, /已经完成：\n步骤1：实现 GPTModel/);
  assert.match(prompt, /本步新增/);
  assert.match(prompt, /只给出本步新增或修改的代码/);
  assert.doesNotMatch(prompt, /先用一个生活化类比/);
  assert.doesNotMatch(prompt, /不要假设我已经懂/);
  assert.match(prompt, /步骤1：实现 GPTModel；已给出的操作：完成模型前向传播/);
  assert.match(prompt, /不能把未定义的函数说成“直接复用”/);
});


test("allows one short analogy only when a new abstraction needs it", () => {
  const prompt = buildAutopilotPrompt([{ action: "理解低秩分解", detail: "解释矩阵 A 和 B" }], 0);

  assert.match(prompt, /类比不是固定环节/);
  assert.match(prompt, /最多使用一个、控制在 2-3 句话/);
});
