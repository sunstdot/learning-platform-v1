import test, { after, before } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createServer } from 'vite';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';

let server;
let LadderPage;
let PredictCheck;
before(async () => {
  server = await createServer({ server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom' });
  LadderPage = (await server.ssrLoadModule('/src/pages/LadderPage.jsx')).default;
  PredictCheck = (await server.ssrLoadModule('/src/components/ladder/PredictCheck.jsx')).default;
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
  // 颜色之外还要有小标记：只靠色相区分对色弱读者无效。
  const css = readFileSync(new URL('../src/App.css', import.meta.url), 'utf8');
  for (const status of ['done', 'card_only', 'skipped', 'todo']) {
    assert.match(css, new RegExp(`\\[data-status="${status}"\\]`), `缺少 ${status} 的样式`);
  }
  for (const marker of ["content: '✓'", "content: '✎'", "content: '—'"]) {
    assert.ok(css.includes(marker), `缺少标记 ${marker}`);
  }
});

test('done check renders skipped artifacts, the note, and machine checks', () => {
  const part = {
    id: 'h04', milestone: 'M1', title: '边界', status: 'skipped',
    done: { checks: ['空串不报错'] },
  };
  const skipped = renderToStaticMarkup(createElement(LadderPage, {
    initialData: { goal: 'g', album_prompt: 'p', milestones: [], parts: [part] },
    initialPart: { ...part, artifact: { part: 'h04', ok: false, skipped: true, note: '这几个用例我手算过', checks: { skipped: true } } },
  }));
  assert.match(skipped, /已跳过（留了原因）/);
  assert.match(skipped, /这几个用例我手算过/);
  assert.doesNotMatch(skipped, /未通过/);

  const passed = renderToStaticMarkup(createElement(LadderPage, {
    initialData: { goal: 'g', album_prompt: 'p', milestones: [], parts: [part] },
    initialPart: { ...part, artifact: { part: 'h04', ok: true, skipped: false, note: '', checks: { tests_run: 9, failures: 0, shape: [2, 6, 768] } } },
  }));
  assert.match(passed, /已通过/);
  assert.match(passed, /tests_run/);
  assert.match(passed, /9/);
  assert.match(passed, /\[2,6,768\]/);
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
  const order = ['今天的产物', '为什么现在做它', '只读这一段', '你写这几行', '先预测', '跑什么', '对答案', '一句话卡片', '完成判据'];
  let last = -1;
  for (const heading of order) {
    const at = html.indexOf(heading);
    assert.ok(at > last, `${heading} 顺序错误`);
    last = at;
  }
});

test('resume card renders every card the backend sends', () => {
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
      ],
    },
  }));
  assert.match(html, /停在：h09/);
  // 只留最近三张是后端的事（ladder.py 的 cards[-3:]）；前端原样渲染，不再切一遍。
  for (const text of ['第一张', '第二张', '第三张']) {
    assert.match(html, new RegExp(text));
  }
});

test('resume card falls back to static text when the coach has no answer', () => {
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: {
      goal: 'g', album_prompt: 'p', milestones: [], parts: [],
      current_part: 'h09', cards: [],
    },
  }));
  assert.match(html, /停在：h09/);
  assert.doesNotMatch(html, /教练/);
});

test('resume card renders the coach text under 教练 before the goal', () => {
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: {
      goal: '造出一个能加载 GPT-2 权重并生成通顺英文的模型',
      album_prompt: 'p', milestones: [], parts: [],
      current_part: 'h09', cards: [],
    },
    initialCoach: '模型已经能读出编号，还缺向量查表；下一步只做 h06。',
  }));
  assert.match(html, /教练/);
  assert.match(html, /下一步只做 h06/);
  assert.ok(html.indexOf('教练') < html.indexOf('造出一个能加载 GPT-2'));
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

const PREDICT_PART = {
  id: 'h99', milestone: 'M1', title: '预测题', status: 'todo',
  predict: {
    question: '同一段文本里，频率高的字编号会更小吗？',
    options: ['会，按频率排序', '不会，按首次出现顺序', '取决于实现，两者都常见'],
    answer: 2,
  },
};

test('the answer stays hidden until a choice and a reason exist', () => {
  const options = { part: PREDICT_PART, onChange: () => {} };
  const before = renderToStaticMarkup(createElement(PredictCheck, { ...options, value: null }));
  assert.doesNotMatch(before, /正确答案/);

  const choiceOnly = renderToStaticMarkup(createElement(PredictCheck, {
    ...options, value: { choice: 1, reason: '' },
  }));
  assert.doesNotMatch(choiceOnly, /正确答案/);

  const reasonOnly = renderToStaticMarkup(createElement(PredictCheck, {
    ...options, value: { reason: '先猜按首次出现顺序' },
  }));
  assert.doesNotMatch(reasonOnly, /正确答案/);
});

test('the answer is revealed with a verdict once choice and reason are both there', () => {
  const html = renderToStaticMarkup(createElement(PredictCheck, {
    part: PREDICT_PART,
    value: { choice: 1, reason: '先猜按首次出现顺序' },
    onChange: () => {},
  }));
  assert.match(html, /你选的是 B，正确答案是 C/);
  assert.match(html, /正确答案：取决于实现，两者都常见/);
});

test('a part without a predict block says so instead of revealing anything', () => {
  const html = renderToStaticMarkup(createElement(PredictCheck, {
    part: { ...PREDICT_PART, predict: undefined },
    value: { choice: 0, reason: '随便写' },
    onChange: () => {},
  }));
  assert.match(html, /没有预测题/);
  assert.doesNotMatch(html, /正确答案/);
});

test('a recall-only prediction shows its note, not a verdict', () => {
  // 回忆题的 predict 里没有 answer：渲染时就该只出 note，不能出现任何判定字样。
  const html = renderToStaticMarkup(createElement(PredictCheck, {
    part: {
      ...PREDICT_PART,
      predict: {
        question: '重写时最先想不起来的是哪一块？',
        options: ['词表构建', '特殊符号处理', 'encode / decode 的对称性'],
        note: '本题无标准答案，用于回忆，不参与 ok 判定',
      },
    },
    value: { choice: 0, reason: '我先想起词表' },
    onChange: () => {},
  }));
  assert.match(html, /本题无标准答案/);
  assert.doesNotMatch(html, /正确答案/);
});

test('opening a part puts its detail above the ladder, not below thirty rows', () => {
  // 点击零件后详情必须在列表之上：之前它渲染在 30 个零件之后，
  // 点在顶部的用户看不到任何变化。
  const part = {
    id: 'h01', milestone: 'M1', title: '字符表', status: 'todo',
    product: '产物', gap: '缺口', files: ['mylm/tokenizer.py'], write_lines: 8,
    scaffold: '骨架', run: { command: 'python3 mylm/run_part.py h01', expect: 'x' },
    compare: 'original_course.py 5', refs: [], done: { checks: ['a'] },
  };
  const other = { id: 'h02', title: '词表', milestone: 'M1', status: 'todo' };
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: { goal: 'g', album_prompt: 'p', milestones: [], parts: [part, other] },
    initialPart: part,
  }));
  const detail = html.indexOf('今天的产物');
  const list = html.indexOf('ladder__parts');
  assert.ok(detail > -1, '详情应渲染');
  assert.ok(list > -1, '列表应渲染');
  assert.ok(detail < list, '详情必须在列表之前');
  assert.match(html, /aria-pressed="true"/);
});

test('the ladder owns its scrolling because #root clips overflow', () => {
  // #root 是 height:100% + overflow:hidden；页面不自带滚动容器，
  // 超出一屏的内容会被裁掉，滚轮完全没反应。
  const css = readFileSync(new URL('../src/App.css', import.meta.url), 'utf8');
  const shell = css.slice(css.indexOf('.ladder {'), css.indexOf('.ladder__'));
  assert.match(shell, /height:\s*100%/, '.ladder 需要撑满 #root');
  assert.match(shell, /overflow-y:\s*auto/, '.ladder 需要自己滚动');
});
