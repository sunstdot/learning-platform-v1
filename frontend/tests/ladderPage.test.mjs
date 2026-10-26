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

test('part detail renders nine sections in order', () => {
  const part = {
    id: 'h11', milestone: 'M3', title: '缩放', status: 'todo',
    product: '输出形状不变', gap: '点积随维度变大',
    files: ['mylm/attention.py'], write_lines: 3, scaffold: '只留缩放一行',
    predict: { question: '会变尖还是变平？', options: ['变尖', '变平'], answer: 0 },
    run: { command: 'python3 mylm/run_part.py h11', expect: '最大权重变小' },
    compare: 'original_course.py 10',
    refs: [{ role: 'core', action: '实现前向', concise: '只加缩放', expected: '稳定', source_refs: [] }],
    done: { checks: ['attn_rowsum == 1.0'] },
  };
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: { goal: 'g', album_prompt: 'p', milestones: [], parts: [part] },
    initialPart: part,
  }));
  const order = ['今天的产物', '为什么现在做它', '只读这一段', '你写这几行', '先预测', '跑什么', '对答案', '完成判据', '一句话卡片'];
  let last = -1;
  for (const heading of order) {
    const at = html.indexOf(heading);
    assert.ok(at > last, `${heading} 顺序错误`);
    last = at;
  }
});

test('resume card shows last three cards and current part', () => {
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: {
      goal: 'g',
      album_prompt: 'p',
      milestones: [],
      parts: [],
      current_part: 'h09',
      cards: [
        { part: 'h01', text: '第一张' },
        { part: 'h02', text: '第二张' },
        { part: 'h03', text: '第三张' },
        { part: 'h04', text: '第四张' },
      ],
    },
  }));
  assert.match(html, /停在：h09/);
  assert.match(html, /第二张/);
  assert.match(html, /第三张/);
  assert.match(html, /第四张/);
  assert.doesNotMatch(html, /第一张/);
});

test('card editor uses the three-line template', () => {
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: { goal: 'g', album_prompt: 'p', milestones: [], parts: [] },
    initialPart: { id: 'h01', milestone: 'M1', title: 't', refs: [], done: { checks: [] } },
  }));
  assert.match(html, /我以为/);
  assert.match(html, /实际/);
  assert.match(html, /所以/);
});

test('empty album explains when the first shot appears', () => {
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: { goal: 'g', album_prompt: 'Every effort moves you', milestones: [], parts: [] },
    initialAlbum: { prompt: 'Every effort moves you', shots: [] },
  }));
  assert.match(html, /h08/);
  assert.match(html, /Every effort moves you/);
});

test('album renders shots in part order', () => {
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: { goal: 'g', album_prompt: 'p', milestones: [], parts: [] },
    initialAlbum: { prompt: 'p', shots: [{ part: 'h19', text: '第二张' }, { part: 'h08', text: '第一张' }] },
  }));
  assert.ok(html.indexOf('第一张') < html.indexOf('第二张'));
});
