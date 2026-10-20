import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'vite';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';

let server;
let StepActionPanel;
let LearningVisual;
before(async () => {
  server = await createServer({ server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom' });
  StepActionPanel = (await server.ssrLoadModule('/src/components/StepActionPanel.jsx')).default;
  LearningVisual = (await server.ssrLoadModule('/src/components/LearningVisual.jsx')).default;
});
after(async () => { await server?.close(); });

function render(override) {
  const actions = [{ action: '原第一小节', detail: 'first' }, { action: '原第二小节', detail: '原有代码保留' }, { action: '原第三小节', detail: 'third' }];
  const refined = { action: '原第二小节', concise: '本小节针对性的简明解释', expected: '可核对的观察', source_refs: [], illustration: {title:'概率如何变成损失',nodes:[{label:'p = 0.5',detail:'正确目标'},{label:'loss = 0.693',detail:'负对数'}],edges:[{from:0,to:1,label:'−ln(p)'}],takeaway:'目标概率越高，损失越低'}, visualization: { type: 'loss', title: '目标概率与损失' }, ...(override ? { detail_override: '修正后的代码' } : {}) };
  return renderToStaticMarkup(createElement(StepActionPanel, {
    bookId: 'book', currentStep: { step_id: 'step_17', title: '原课程' },
    stepDetail: { content_version: 3, background:{problem:'反复讲过的背景',analogy:'又一次长篇生活类比'}, action_steps: actions, refinement: { presentation:'visual-first', actions: [{ action: '原第一小节' }, refined, { action: '原第三小节' }], practice_support: { 0: { solution: '匹配原题的参考操作' } } }, practice: [{ level: '复现', task: '原实践题' }] },
    aiCache: { mode: 'autopilot', autopilotIdx: 1, autopilot: { 1: '旧版长文中可能错误的内容' } },
    onAiCacheUpdate() {}, onRegenerate() {},
  }));
}

test('original stepper preserves selected action and hides superseded AI text on corrected actions', () => {
  const html = render(true);
  assert.match(html, /2 \/ 3/);
  assert.match(html, /原第二小节/);
  assert.match(html, /本小节针对性的简明解释/);
  assert.match(html, /修正后的代码/);
  assert.doesNotMatch(html, /旧版长文中可能错误的内容/);
  assert.match(html, /再举一个小例子/);
  assert.match(html, /匹配原题的参考操作/);
});

test('authored short lesson and diagram replace legacy prose, with the interaction visible by default', () => {
  const html = render(false);
  assert.match(html, /原有代码保留/);
  assert.doesNotMatch(html, /旧版长文中可能错误的内容/);
  assert.doesNotMatch(html, /完整讲解/);
  assert.doesNotMatch(html, /又一次长篇生活类比|反复讲过的背景/);
  assert.match(html, /<svg[^>]*role="img"/);
  assert.match(html, /概率如何变成损失/);
  assert.match(html, /learning-visual/);
  assert.doesNotMatch(html, /<details[^>]*>\s*<summary>交互观察/);
});

test('visual mechanisms follow original action titles instead of retired lesson numbering', () => {
  const renderVisual = (type, title) => renderToStaticMarkup(createElement(LearningVisual, { visualization: { type, title } }));
  assert.match(renderVisual('attention', '因果掩码：未来位置设为负无穷'), /使用因果掩码，只看当前位置及之前/);
  assert.match(renderVisual('attention', '分头与合头'), /注意力头数/);
  assert.match(renderVisual('pipeline', '权重迁移：形状相同也要核对矩阵方向'), /Linear 使用 x @ weight.T/);
  assert.match(renderVisual('pipeline', 'FFN shape：D → 4D → D'), /第二层 Linear/);
  assert.match(renderVisual('loss', '训练与验证曲线：识别过拟合信号'), /验证损失/);
  assert.match(renderVisual('instruction', 'Ollama评估：同题同配置配对比较'), /没有调用 Ollama/);
});
