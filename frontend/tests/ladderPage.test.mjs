import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'vite';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';

let server;
let LadderPage;
before(async () => {
  server = await createServer({ server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom' });
  LadderPage = (await server.ssrLoadModule('/src/pages/LadderPage.jsx')).default;
});
after(async () => { await server?.close(); });

test('ladder page renders the goal and album prompt', () => {
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: {
      goal: '造出一个能加载 GPT-2 权重并生成通顺英文的模型',
      album_prompt: 'Every effort moves you',
      milestones: [{ id: 'M1', title: '把文字变成编号', product: '能原样还原' }],
      parts: [{ id: 'h01', title: '字符表', milestone: 'M1', checkpoint: false, status: 'todo', has_card: false }],
    },
  }));
  assert.match(html, /造出一个能加载 GPT-2/);
  assert.match(html, /Every effort moves you/);
  assert.match(html, /h01/);
});

test('four statuses are visually distinct', () => {
  const parts = [
    { id: 'h01', title: 'a', milestone: 'M1', status: 'done' },
    { id: 'h02', title: 'b', milestone: 'M1', status: 'card_only' },
    { id: 'h03', title: 'c', milestone: 'M1', status: 'skipped' },
    { id: 'h04', title: 'd', milestone: 'M1', status: 'todo' },
  ];
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: { goal: 'g', album_prompt: 'p', milestones: [{ id: 'M1', title: 'm', product: '' }], parts },
  }));
  for (const label of ['已完成', '只写了卡片', '已跳过', '未开始']) {
    assert.match(html, new RegExp(label));
  }
});
