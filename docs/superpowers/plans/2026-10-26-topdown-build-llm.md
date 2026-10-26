# 自顶向下学习台「第一期」实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 落地学习台的骨架与 M1（h01–h05）五个零件，使学习者可以开始每天一小时的「干中学」，并让进度由仓库里的产物而非点击决定。

**Architecture:** 后端新增 `services/ladder.py`（阶梯数据 + 校验）、`services/learner_state.py`（读 `MYLM_DIR` 下的 artifacts 与 cards）、`routers/ladder.py`（4 个只读接口 + 1 个教练接口）；前端新增 `/ladder` 页与 9 个组件，复用现有 `MarkdownContent`、`SectionDiagram`。阶梯数据放在 `backend/data/ladder/parts.json`，M2–M6 只占位不写细目（由后续计划补充，顺序已锁定）。

**Tech Stack:** Python 3.12 · FastAPI · unittest（后端既有约定）· React 19 · Vite · antd · node:test + SSR（前端既有约定）

**Spec:** `docs/superpowers/specs/2026-10-26-topdown-build-llm-design.md`

## Global Constraints

- 不修改 `backend/data/cache/plans.json`、`llm-course-original.json`、`llm-course-refinements.json`，不修改现有 26 课页面与 `/`、`/knowledge-map/:bookId` 两条路由的行为。
- `mylm/` 不得 import `model.py` / `training.py` / `lora.py`；对照只发生在运行结果层。
- 学习状态判定只有四种：`done`（artifact 存在且 `ok == true`）、`card_only`（有卡片无 artifact）、`skipped`（artifact 的 `skipped == true`）、`todo`。四者视觉必须可区分。
- `parts.json` 中每个零件至少 1 条 `core` ref，且 ref 指向的 `(step_id, action_order)` 必须真实存在于 `llm-course-refinements.json`。
- `MYLM_DIR` 默认 `learning_workbench/mylm/`，可用同名环境变量覆盖。
- 后端测试用 `unittest`，在 `backend/` 目录执行 `python3 -m unittest discover -s tests -v`。
- 前端测试用 `node --test "tests/*.test.mjs"`（Node 22 不接受目录参数），在 `frontend/` 目录执行；渲染断言用 `renderToStaticMarkup`。
- worktree 默认没有 `node_modules`。第一次跑前端测试或构建前必须先 `cd frontend && npm install`；缺失依赖会报 `Cannot find package 'vite'`，那不是代码回归。
- 所有新增中文文案与既有代码风格一致：不使用感叹号，不做打卡式鼓励，不承诺训练结果。
- 提交信息中文，结尾带 `Co-Authored-By: Claude <noreply@anthropic.com>`。

---

## 文件结构

**后端**
- `backend/data/ladder/parts.json` — 阶梯定义（6 里程碑 30 零件；M1 写全，M2–M6 只写 title/product/refs）
- `backend/services/ladder.py` — 载入与校验阶梯、组装单零件详情（合并 core refs 的正文）
- `backend/services/learner_state.py` — 读 artifacts / cards，产出四态
- `backend/services/ladder_coach.py` — 四个教练动作的 prompt 组装（网络调用走注入函数）
- `backend/routers/ladder.py` — `/api/ladder*`
- `backend/tests/test_ladder.py`、`test_learner_state.py`、`test_ladder_coach.py`

**学习仓库**
- `learning_workbench/mylm/tokenizer.py` — h01–h05 逐步长出来的文件（骨架 + TODO 区）
- `learning_workbench/mylm/run_part.py` — 每个零件的统一入口，写 `artifacts/hNN.json`
- `learning_workbench/mylm/cards/.gitkeep`、`artifacts/.gitkeep`
- `learning_workbench/mylm/README.md` — 十分钟的「今天怎么开始」

**前端**
- `frontend/src/api/client.js` — 追加 4 个函数
- `frontend/src/pages/LadderPage.jsx`
- `frontend/src/components/ladder/` — `ResumeCard.jsx`、`LadderNav.jsx`、`PartBrief.jsx`、`ScaffoldEditor.jsx`、`PredictCheck.jsx`、`RunGuide.jsx`、`CardEditor.jsx`、`DoneCheck.jsx`、`GrowthAlbum.jsx`
- `frontend/src/App.jsx` — 新增 `/ladder` 路由
- `frontend/tests/ladderPage.test.mjs`

---

## 参考映射（30 个零件 → 旧小节）

实现时直接照抄这张表；`core` 进内联，`lookup` 只挂链接。

| 零件 | core refs (step_id / action_order) | lookup |
|---|---|---|
| h01 字符表 | step_5 / 3、5、6 | — |
| h02 词表大小与特殊符号 | step_5 / 10、11 | step_6 / 11（vocab_size=50257） |
| h03 encode / decode 往返 | step_5 / 7、8、13 | step_6 / 7 |
| h04 未知字符与边界 | step_5 / 9、12、14 | step_6 / 8 |
| h05 检查点 | step_5 / 15 | — |
| h06 查表 | step_8 / 3、4 | — |
| h07 位置 | step_8 / 5、6、7、8 | — |
| h08 检查点 | step_8 / 11 | — |
| h09 相似度即权重 | step_9 / 3、4、5 | — |
| h10 Q/K/V | step_10 / 2、3、5 | — |
| h11 缩放 | step_10 / 7 | — |
| h12 因果掩码 | step_11 / 3、4、6 | — |
| h13 多头 + 热力图 | step_12 / 2、3、7 | — |
| h14 LayerNorm | step_13 / 2、3 | — |
| h15 GELU | step_13 / 4、5 | — |
| h16 前馈网络 | step_13 / 6、7 | — |
| h17 残差 | step_14 / 4、5 | — |
| h18 Transformer Block | step_14 / 7、8、9 | — |
| h19 检查点 | step_15 / 6、7 | — |
| h20 交叉熵 | step_16 / 4、5、6 | — |
| h21 困惑度 | step_16 / 7 | — |
| h22 训练循环 | step_17 / 10 | — |
| h23 train/eval | step_17 / 9 | — |
| h24 保存与恢复 | step_19 / 1、2 | — |
| h25 检查点 | step_17 / 11、12、13 | — |
| h26 贪心解码 | step_18 / 3 | — |
| h27 temperature/top-k | step_18 / 5、6、7 | — |
| h28 权重映射 | step_19 / 5、6、7 | — |
| h29 加载 GPT-2 | step_19 / 11、14 | — |
| h30 收尾 | step_19 / 15 | step_26 全课 |

---

### Task 1: 阶梯数据文件与校验

**Files:**
- Create: `backend/data/ladder/parts.json`
- Create: `backend/services/ladder.py`
- Test: `backend/tests/test_ladder.py`

**Interfaces:**
- Consumes: `backend/data/curriculum/llm-course-refinements.json`（只读）
- Produces:
  - `ladder.load_parts(data_dir=DATA_DIR) -> dict`（返回 parts.json 的内容）
  - `ladder.validate_parts(parts, refinements) -> None`（不合法时抛 `ValueError`）
  - `ladder.PART_IDS -> list[str]`（30 个 id，顺序固定）

- [ ] **Step 1: 写失败测试**

创建 `backend/tests/test_ladder.py`：

```python
import json
from pathlib import Path
import tempfile
import unittest

from services import ladder

EXPECTED_IDS = [f"h{i:02d}" for i in range(1, 31)]
MILESTONES = ["M1", "M2", "M3", "M4", "M5", "M6"]


class LadderDataTests(unittest.TestCase):
    def setUp(self):
        self.parts = ladder.load_parts()

    def test_thirty_parts_in_fixed_order(self):
        self.assertEqual([p["id"] for p in self.parts["parts"]], EXPECTED_IDS)

    def test_every_milestone_has_parts_and_one_checkpoint(self):
        for milestone in MILESTONES:
            owned = [p for p in self.parts["parts"] if p["milestone"] == milestone]
            self.assertGreaterEqual(len(owned), 3, milestone)
            checks = [p for p in owned if p.get("checkpoint")]
            self.assertEqual(len(checks), 1, milestone)
            self.assertEqual(owned[-1]["id"], checks[0]["id"])

    def test_m1_parts_are_complete(self):
        for part in self.parts["parts"][:5]:
            for key in ("product", "gap", "files", "write_lines", "scaffold",
                        "predict", "run", "compare", "refs", "done"):
                self.assertIn(key, part, f'{part["id"]} 缺少 {key}')
            self.assertLessEqual(part["write_lines"], 20)

    def test_every_part_has_a_core_ref(self):
        for part in self.parts["parts"]:
            roles = [ref["role"] for ref in part["refs"]]
            self.assertIn("core", roles, part["id"])

    def test_album_prompt_is_fixed(self):
        self.assertEqual(self.parts["album_prompt"], "Every effort moves you")


class LadderValidationTests(unittest.TestCase):
    def setUp(self):
        self.parts = json.loads(json.dumps(ladder.load_parts()))
        self.refinements = json.loads(
            (Path(__file__).resolve().parents[1] /
             "data/curriculum/llm-course-refinements.json").read_text(encoding="utf-8"))

    def test_valid_data_passes(self):
        ladder.validate_parts(self.parts, self.refinements)

    def test_unknown_step_is_rejected(self):
        self.parts["parts"][0]["refs"][0]["step_id"] = "step_999"
        with self.assertRaisesRegex(ValueError, "step_999"):
            ladder.validate_parts(self.parts, self.refinements)

    def test_unknown_action_order_is_rejected(self):
        self.parts["parts"][0]["refs"][0]["action_order"] = 99
        with self.assertRaisesRegex(ValueError, "action_order"):
            ladder.validate_parts(self.parts, self.refinements)

    def test_missing_core_ref_is_rejected(self):
        for ref in self.parts["parts"][0]["refs"]:
            ref["role"] = "lookup"
        with self.assertRaisesRegex(ValueError, "core"):
            ladder.validate_parts(self.parts, self.refinements)

    def test_part_order_change_is_rejected(self):
        self.parts["parts"][0], self.parts["parts"][1] = self.parts["parts"][1], self.parts["parts"][0]
        with self.assertRaisesRegex(ValueError, "顺序"):
            ladder.validate_parts(self.parts, self.refinements)

    def test_write_lines_over_twenty_is_rejected(self):
        self.parts["parts"][0]["write_lines"] = 35
        with self.assertRaisesRegex(ValueError, "write_lines"):
            ladder.validate_parts(self.parts, self.refinements)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m unittest tests.test_ladder -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'services.ladder'`

- [ ] **Step 3: 写 `services/ladder.py`**

```python
"""自顶向下学习台的阶梯定义：载入、校验、单零件详情。"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
PARTS_FILE = "ladder/parts.json"
MILESTONES = ["M1", "M2", "M3", "M4", "M5", "M6"]
MAX_WRITE_LINES = 20


def part_ids(count=30):
    return [f"h{i:02d}" for i in range(1, count + 1)]


PART_IDS = part_ids()


def load_parts(data_dir=DATA_DIR):
    return json.loads((Path(data_dir) / PARTS_FILE).read_text(encoding="utf-8"))


def validate_parts(parts, refinements):
    """结构、顺序与 refs 的合法性。只读校验，不改数据。"""
    owned = parts.get("parts") or []
    ids = [p.get("id") for p in owned]
    if ids != PART_IDS:
        raise ValueError(f"零件顺序或数量被改变：期望 {PART_IDS[:3]}…共 {len(PART_IDS)} 个")
    for milestone in MILESTONES:
        members = [p for p in owned if p.get("milestone") == milestone]
        if not members:
            raise ValueError(f"{milestone} 没有零件")
        checkpoints = [p for p in members if p.get("checkpoint")]
        if len(checkpoints) != 1 or members[-1]["id"] != checkpoints[0]["id"]:
            raise ValueError(f"{milestone} 必须且只能以检查点收尾")
    for part in owned:
        refs = part.get("refs") or []
        if not any(ref.get("role") == "core" for ref in refs):
            raise ValueError(f'{part["id"]} 缺少 role=core 的引用')
        if "write_lines" in part and not 0 < part["write_lines"] <= MAX_WRITE_LINES:
            raise ValueError(f'{part["id"]} write_lines 必须在 1–{MAX_WRITE_LINES} 之间')
        for ref in refs:
            step_id, order = ref.get("step_id"), ref.get("action_order")
            actions = (refinements.get(step_id) or {}).get("actions") or []
            if not actions:
                raise ValueError(f'{part["id"]} 引用了不存在的 {step_id}')
            if not any(a.get("order") == order for a in actions):
                raise ValueError(f'{part["id"]} 引用的 {step_id} 没有 action_order={order}')
        if part["milestone"] == "M1":
            for key in ("product", "gap", "files", "write_lines", "scaffold",
                        "predict", "run", "compare", "done"):
                if key not in part:
                    raise ValueError(f'{part["id"]} 缺少 {key}')
```

- [ ] **Step 4: 写 `data/ladder/parts.json`**

结构如下（M1 写全，M2–M6 只写 `id / milestone / title / product / refs / checkpoint`，细目留给后续里程碑计划）：

```json
{
  "version": 1,
  "goal": "造出一个能加载 GPT-2 权重并生成通顺英文的模型",
  "album_prompt": "Every effort moves you",
  "milestones": [
    {"id": "M1", "title": "把文字变成编号", "product": "任意中文句子变成一串整数，并能原样还原"},
    {"id": "M2", "title": "编号变成向量、知道位置", "product": "一句话变成 (T, D) 的张量"},
    {"id": "M3", "title": "模型能看见上下文", "product": "你自己输入句子的注意力热力图"},
    {"id": "M4", "title": "能完整算一遍", "product": "形状全对，输出是乱码"},
    {"id": "M5", "title": "模型会学习", "product": "loss 曲线下降，你看出它在学"},
    {"id": "M6", "title": "模型开口说话", "product": "同一提示词，生成通顺英文"}
  ],
  "parts": [
    {
      "id": "h01",
      "milestone": "M1",
      "title": "字符表：把文本里的每个字符编成一个整数",
      "product": "tokenizer.py 里出现 build_vocab(text)，返回 {字符: 编号} 且编号从 0 连续",
      "gap": "现在没有任何东西能把「你好」变成模型能吃的东西。所有后续零件都从这里开始。",
      "files": ["mylm/tokenizer.py"],
      "write_lines": 8,
      "scaffold": "读取语料的函数、打印函数、断言骨架已就绪；只留编号分配这几行",
      "predict": {
        "question": "同一段文本里，出现频率高的字，编号会更小吗？",
        "options": ["会，按频率排序", "不会，按首次出现顺序", "取决于实现，两者都常见"],
        "answer": 1
      },
      "run": {"command": "python3 mylm/run_part.py h01", "expect": "词表大小等于文本中不重复字符数"},
      "compare": "original_course.py 5",
      "refs": [
        {"step_id": "step_5", "action_order": 3, "role": "core"},
        {"step_id": "step_5", "action_order": 5, "role": "core"},
        {"step_id": "step_5", "action_order": 6, "role": "core"}
      ],
      "done": {"checks": ["vocab_size == len(set(text))", "编号从 0 开始且连续"]}
    },
    {
      "id": "h02",
      "milestone": "M1",
      "title": "词表大小与特殊符号：<unk>、文本结束符",
      "product": "词表多了两个特殊编号，未知字符有了去处",
      "gap": "上一件的词表只认识语料里出现过的字。换一段文本，遇到新字就没有编号可用。",
      "files": ["mylm/tokenizer.py"],
      "write_lines": 6,
      "scaffold": "词表构建与编号分配沿用 h01；只留特殊符号的插入位置与编号规则",
      "predict": {
        "question": "把 <unk> 和结束符放进词表，原字符的编号需要变吗？",
        "options": ["需要，全部后移", "不需要，追加在末尾即可", "取决于符号放前面还是后面"],
        "answer": 2
      },
      "run": {"command": "python3 mylm/run_part.py h02", "expect": "vocab_size == 原大小 + 2"},
      "compare": "original_course.py 5",
      "refs": [
        {"step_id": "step_5", "action_order": 10, "role": "core"},
        {"step_id": "step_5", "action_order": 11, "role": "core"},
        {"step_id": "step_6", "action_order": 11, "role": "lookup"}
      ],
      "done": {"checks": ["未知字符映射到 unk 编号", "vocab_size 增加 2"]}
    },
    {
      "id": "h03",
      "milestone": "M1",
      "title": "encode / decode 往返：decode(encode(s)) == s",
      "product": "tokenizer.py 有可调用的 encode 与 decode，往返后文本完全一致",
      "gap": "有词表不等于能双向转换。没有 encode，模型拿不到输入；没有 decode，模型的输出无法变回文字。",
      "files": ["mylm/tokenizer.py"],
      "write_lines": 10,
      "scaffold": "Tokenizer 类的构造与属性已就绪；留 encode 与 decode 两个方法体",
      "predict": {
        "question": "encode 后再 decode，哪个环节最容易让文本对不上？",
        "options": ["编号顺序", "未知字符被替换成 <unk>", "特殊符号被保留"],
        "answer": 1
      },
      "run": {"command": "python3 mylm/run_part.py h03", "expect": "roundtrip_ok == true"},
      "compare": "original_course.py 5",
      "refs": [
        {"step_id": "step_5", "action_order": 7, "role": "core"},
        {"step_id": "step_5", "action_order": 8, "role": "core"},
        {"step_id": "step_5", "action_order": 13, "role": "core"},
        {"step_id": "step_6", "action_order": 7, "role": "lookup"}
      ],
      "done": {"checks": ["decode(encode(s)) == s", "encode('') == []"]}
    },
    {
      "id": "h04",
      "milestone": "M1",
      "title": "未知字符与边界：空串、超长串、非 UTF-8 杂字符",
      "product": "边界用例全部通过，未知字符不崩溃",
      "gap": "往返能过，只说明语料内自洽。真实文本里有表情、生僻字、空输入，这些会把问题暴露出来。",
      "files": ["mylm/tokenizer.py", "mylm/test_tokenizer.py"],
      "write_lines": 12,
      "scaffold": "三个用例的输入已给出；留断言与 unk 兜底分支",
      "predict": {
        "question": "遇到词表外的字，让 encode 报错和映射到 <unk>，哪个更适合训练？",
        "options": ["报错，问题早发现", "映射到 <unk>，训练不中断", "两者都对，看阶段"],
        "answer": 1
      },
      "run": {"command": "python3 -m unittest mylm.test_tokenizer -v", "expect": "5 个用例全部通过"},
      "compare": "original_course.py 5",
      "refs": [
        {"step_id": "step_5", "action_order": 9, "role": "core"},
        {"step_id": "step_5", "action_order": 12, "role": "core"},
        {"step_id": "step_5", "action_order": 14, "role": "core"},
        {"step_id": "step_6", "action_order": 8, "role": "lookup"}
      ],
      "done": {"checks": ["空串不报错", "含表情的文本不崩溃", "未知字符落在 unk"]}
    },
    {
      "id": "h05",
      "milestone": "M1",
      "title": "检查点：从空文件重写 tokenizer.py",
      "product": "不看旧代码，从空文件写出能通过 h03/h04 全部用例的 tokenizer.py",
      "gap": "前面四件都是照着改。这一件要求你从空文件写出来，写不出来的部分才是真正没学会的地方。",
      "files": ["mylm/tokenizer.py"],
      "write_lines": 20,
      "scaffold": "只给空的 tokenizer.py 与测试文件；不给参考实现",
      "checkpoint": true,
      "predict": {
        "question": "重写时最先想不起来的是哪一块？（写下你的猜测，运行后再核对）",
        "options": ["词表构建", "特殊符号处理", "encode / decode 的对称性"],
        "answer": 0,
        "note": "本题无标准答案，用于回忆，不参与 ok 判定"
      },
      "run": {"command": "python3 -m unittest mylm.test_tokenizer -v", "expect": "上一轮全部用例通过"},
      "compare": "git stash list 里你自己上一版的 tokenizer.py",
      "refs": [{"step_id": "step_5", "action_order": 15, "role": "core"}],
      "done": {"checks": ["h03 与 h04 的全部用例通过", "没有 import model.py"]}
    },
    {"id": "h06", "milestone": "M2", "title": "查表：整数 → 向量", "product": "一句话变成 (T, D) 的嵌入张量",
     "refs": [{"step_id": "step_8", "action_order": 3, "role": "core"}, {"step_id": "step_8", "action_order": 4, "role": "core"}]},
    {"id": "h07", "milestone": "M2", "title": "位置：同一个字在不同位置得到不同向量", "product": "位置嵌入叠加后，同字不同位",
     "refs": [{"step_id": "step_8", "action_order": 5, "role": "core"}, {"step_id": "step_8", "action_order": 7, "role": "core"}]},
    {"id": "h08", "milestone": "M2", "title": "检查点：句子 → (T, D) 张量", "product": "固定提示词第一次打进成长相册", "checkpoint": true,
     "refs": [{"step_id": "step_8", "action_order": 11, "role": "core"}]},
    {"id": "h09", "milestone": "M3", "title": "相似度即权重：没有可训练参数的注意力", "product": "一段输入的注意力权重矩阵",
     "refs": [{"step_id": "step_9", "action_order": 3, "role": "core"}, {"step_id": "step_9", "action_order": 8, "role": "core"}]},
    {"id": "h10", "milestone": "M3", "title": "为什么需要 Q/K/V", "product": "SelfAttentionV1 的投影层",
     "refs": [{"step_id": "step_10", "action_order": 2, "role": "core"}, {"step_id": "step_10", "action_order": 3, "role": "core"}]},
    {"id": "h11", "milestone": "M3", "title": "缩放：sqrt(d_k) 去掉会发生什么", "product": "缩放后的稳定权重分布",
     "refs": [{"step_id": "step_10", "action_order": 7, "role": "core"}]},
    {"id": "h12", "milestone": "M3", "title": "遮住未来：因果掩码", "product": "上三角全为 0 的注意力矩阵",
     "refs": [{"step_id": "step_11", "action_order": 3, "role": "core"}, {"step_id": "step_11", "action_order": 6, "role": "core"}]},
    {"id": "h13", "milestone": "M3", "title": "检查点：多头注意力 + 热力图", "product": "自己输入句子的注意力热力图", "checkpoint": true,
     "refs": [{"step_id": "step_12", "action_order": 3, "role": "core"}, {"step_id": "step_12", "action_order": 7, "role": "core"}]},
    {"id": "h14", "milestone": "M4", "title": "层归一化：均值 ≈ 0、方差 ≈ 1", "product": "LayerNorm 模块",
     "refs": [{"step_id": "step_13", "action_order": 2, "role": "core"}, {"step_id": "step_13", "action_order": 3, "role": "core"}]},
    {"id": "h15", "milestone": "M4", "title": "GELU 与 ReLU 的差别", "product": "GELU 实现与对比曲线",
     "refs": [{"step_id": "step_13", "action_order": 4, "role": "core"}, {"step_id": "step_13", "action_order": 5, "role": "core"}]},
    {"id": "h16", "milestone": "M4", "title": "前馈网络：Linear → GELU → Linear", "product": "维度不变的前馈模块",
     "refs": [{"step_id": "step_13", "action_order": 6, "role": "core"}, {"step_id": "step_13", "action_order": 7, "role": "core"}]},
    {"id": "h17", "milestone": "M4", "title": "残差连接：为什么梯度能穿过去", "product": "有无残差的梯度范数对比",
     "refs": [{"step_id": "step_14", "action_order": 4, "role": "core"}, {"step_id": "step_14", "action_order": 5, "role": "core"}]},
    {"id": "h18", "milestone": "M4", "title": "组装 Transformer Block", "product": "形状进出不变的 block",
     "refs": [{"step_id": "step_14", "action_order": 7, "role": "core"}, {"step_id": "step_14", "action_order": 9, "role": "core"}]},
    {"id": "h19", "milestone": "M4", "title": "检查点：完整 GPT 前向", "product": "形状全对、输出乱码", "checkpoint": true,
     "refs": [{"step_id": "step_15", "action_order": 6, "role": "core"}, {"step_id": "step_15", "action_order": 7, "role": "core"}]},
    {"id": "h20", "milestone": "M5", "title": "交叉熵：logits 为什么要展平", "product": "交叉熵损失函数",
     "refs": [{"step_id": "step_16", "action_order": 4, "role": "core"}, {"step_id": "step_16", "action_order": 6, "role": "core"}]},
    {"id": "h21", "milestone": "M5", "title": "困惑度：loss 换算成「在几个词里挑一个」", "product": "困惑度计算函数",
     "refs": [{"step_id": "step_16", "action_order": 7, "role": "core"}]},
    {"id": "h22", "milestone": "M5", "title": "训练循环四步", "product": "loss 开始下降的训练循环",
     "refs": [{"step_id": "step_17", "action_order": 10, "role": "core"}]},
    {"id": "h23", "milestone": "M5", "title": "train / eval 与 no_grad", "product": "评估不改参数的证据",
     "refs": [{"step_id": "step_17", "action_order": 9, "role": "core"}]},
    {"id": "h24", "milestone": "M5", "title": "保存与恢复", "product": "恢复后预测差异为 0",
     "refs": [{"step_id": "step_19", "action_order": 1, "role": "core"}, {"step_id": "step_19", "action_order": 2, "role": "core"}]},
    {"id": "h25", "milestone": "M5", "title": "检查点：loss 曲线 + 生成结果对比", "product": "loss 曲线与固定提示的生成对比", "checkpoint": true,
     "refs": [{"step_id": "step_17", "action_order": 11, "role": "core"}, {"step_id": "step_17", "action_order": 13, "role": "core"}]},
    {"id": "h26", "milestone": "M6", "title": "贪心解码：一直取最高分", "product": "能生成文本的解码循环",
     "refs": [{"step_id": "step_18", "action_order": 3, "role": "core"}]},
    {"id": "h27", "milestone": "M6", "title": "temperature 与 top-k", "product": "可调参数的采样函数",
     "refs": [{"step_id": "step_18", "action_order": 5, "role": "core"}, {"step_id": "step_18", "action_order": 7, "role": "core"}]},
    {"id": "h28", "milestone": "M6", "title": "权重映射：把 OpenAI 的权重名对到自己的层", "product": "assign 与映射函数",
     "refs": [{"step_id": "step_19", "action_order": 5, "role": "core"}, {"step_id": "step_19", "action_order": 6, "role": "core"}]},
    {"id": "h29", "milestone": "M6", "title": "加载真实的 GPT-2，第一次通顺输出", "product": "通顺英文",
     "refs": [{"step_id": "step_19", "action_order": 11, "role": "core"}, {"step_id": "step_19", "action_order": 14, "role": "core"}]},
    {"id": "h30", "milestone": "M6", "title": "收尾：写 README，讲清每一层为什么在那", "product": "能讲给外行的 README", "checkpoint": true,
     "refs": [{"step_id": "step_19", "action_order": 15, "role": "core"}, {"step_id": "step_26", "action_order": 1, "role": "lookup"}]}
  ]
}
```

- [ ] **Step 5: 运行测试确认通过**

Run: `cd backend && python3 -m unittest tests.test_ladder -v`
Expected: PASS，11 个用例

- [ ] **Step 6: 提交**

```bash
git add backend/data/ladder/parts.json backend/services/ladder.py backend/tests/test_ladder.py
git commit -m "feat(ladder): 阶梯定义与校验，锁定 30 个零件顺序

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### Task 2: 学习者状态读取（artifacts + cards → 四态）

**Files:**
- Create: `backend/services/learner_state.py`
- Test: `backend/tests/test_learner_state.py`

**Interfaces:**
- Consumes: `MYLM_DIR` 下的 `artifacts/hNN.json` 与 `cards/hNN.md`
- Produces:
  - `learner_state.read_part_state(mylm_dir) -> dict[str, dict]`，键为 `h01`…，值为 `{"status": "done"|"card_only"|"skipped"|"todo", "artifact": dict|None, "card": str|None, "card_meta": dict}`
  - `learner_state.resolve_mylm_dir() -> Path`（读环境变量 `MYLM_DIR`，默认 `repo_root/learning_workbench/mylm`）

- [ ] **Step 1: 写失败测试**

`backend/tests/test_learner_state.py`：

```python
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from services import learner_state


def write_artifact(folder, part, payload):
    (folder / "artifacts").mkdir(parents=True, exist_ok=True)
    (folder / "artifacts" / f"{part}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def write_card(folder, part, body="我以为 A。\n实际 B。\n所以 C。"):
    (folder / "cards").mkdir(parents=True, exist_ok=True)
    (folder / "cards" / f"{part}.md").write_text(
        f"---\npart: {part}\nmilestone: M1\nskipped: false\n---\n{body}", encoding="utf-8")


class LearnerStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "artifacts").mkdir()
        (self.root / "cards").mkdir()

    def state(self):
        return learner_state.read_part_state(self.root)

    def test_done_requires_ok_true(self):
        write_artifact(self.root, "h01", {"part": "h01", "ok": True, "checks": {}})
        self.assertEqual(self.state()["h01"]["status"], "done")

    def test_ok_false_is_not_done(self):
        write_artifact(self.root, "h01", {"part": "h01", "ok": False, "checks": {}})
        self.assertEqual(self.state()["h01"]["status"], "todo")

    def test_card_without_artifact(self):
        write_card(self.root, "h02")
        self.assertEqual(self.state()["h02"]["status"], "card_only")

    def test_skipped_wins_over_ok(self):
        write_artifact(self.root, "h03", {"part": "h03", "ok": True, "skipped": True})
        self.assertEqual(self.state()["h03"]["status"], "skipped")

    def test_missing_everything_is_todo(self):
        self.assertEqual(self.state()["h04"]["status"], "todo")

    def test_unreadable_artifact_is_todo_not_crash(self):
        (self.root / "artifacts" / "h05.json").write_text("{not json", encoding="utf-8")
        state = self.state()
        self.assertEqual(state["h05"]["status"], "todo")
        self.assertIsNone(state["h05"]["artifact"])

    def test_card_meta_is_parsed(self):
        write_card(self.root, "h02")
        self.assertEqual(self.state()["h02"]["card_meta"]["milestone"], "M1")

    def test_all_thirty_parts_present(self):
        self.assertEqual(len(self.state()), 30)


class ResolveDirTests(unittest.TestCase):
    def test_env_override(self):
        with mock.patch.dict("os.environ", {"MYLM_DIR": "/tmp/custom-mylm"}):
            self.assertEqual(str(learner_state.resolve_mylm_dir()), "/tmp/custom-mylm")

    def test_default_points_at_repo_workbench(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            path = learner_state.resolve_mylm_dir()
        self.assertEqual(path.name, "mylm")
        self.assertEqual(path.parent.name, "learning_workbench")
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m unittest tests.test_learner_state -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'services.learner_state'`

- [ ] **Step 3: 写 `services/learner_state.py`**

```python
"""读取学习者仓库里的产物与卡片，得到每个零件的四态。"""
import json
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PART_IDS = [f"h{i:02d}" for i in range(1, 31)]


def resolve_mylm_dir():
    override = os.environ.get("MYLM_DIR")
    if override:
        return Path(override).expanduser()
    return REPO_ROOT / "learning_workbench" / "mylm"


def _read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _parse_card(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            for line in parts[1].strip().splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    meta[key.strip()] = value.strip()
            body = parts[2].strip()
    return meta, body


def read_part_state(mylm_dir=None):
    folder = Path(mylm_dir) if mylm_dir else resolve_mylm_dir()
    state = {}
    for part in PART_IDS:
        artifact = _read_json(folder / "artifacts" / f"{part}.json")
        card_path = folder / "cards" / f"{part}.md"
        card_meta, card_body = ({}, None)
        if card_path.exists():
            try:
                card_meta, card_body = _parse_card(card_path)
            except OSError:
                card_meta, card_body = {}, None
        if artifact and artifact.get("skipped"):
            status = "skipped"
        elif artifact and artifact.get("ok") is True:
            status = "done"
        elif card_body:
            status = "card_only"
        else:
            status = "todo"
        state[part] = {"status": status, "artifact": artifact,
                       "card": card_body, "card_meta": card_meta}
    return state
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m unittest tests.test_learner_state -v`
Expected: PASS，9 个用例

- [ ] **Step 5: 提交**

```bash
git add backend/services/learner_state.py backend/tests/test_learner_state.py
git commit -m "feat(ladder): 从 artifacts 与 cards 读取四态进度

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### Task 3: 阶梯概览与单零件详情服务

**Files:**
- Modify: `backend/services/ladder.py`
- Test: `backend/tests/test_ladder.py`（追加用例）

**Interfaces:**
- Consumes: Task 1 的 `load_parts`、Task 2 的 `read_part_state`
- Produces:
  - `ladder.overview(state=None) -> dict`，形如 `{"goal", "album_prompt", "milestones":[...], "parts":[{"id","title","milestone","checkpoint","status","has_card"}], "current_part": "h03", "cards": [{"part","text"}]}`
    - `current_part`：第一个 `status != "done"` 的零件 id；全部完成时为 `None`
    - `cards`：最近 3 张有正文的卡片，按零件顺序，供接续卡直接使用
  - `ladder.part_detail(part_id, state=None) -> dict`，零件字段 + `{"refs":[{...,"action","concise","expected","illustration","source_refs"}], "status", "artifact"}`；`refs` 中的正文来自 `llm-course-refinements.json`；`part_id` 不存在时抛 `ValueError`
  - `ladder.PART_IDS`（Task 1 已定义）供测试与 `run_part` 校验使用

- [ ] **Step 1: 追加失败测试**

在 `backend/tests/test_ladder.py` 末尾追加：

```python
class LadderViewTests(unittest.TestCase):
    def setUp(self):
        self.parts = ladder.load_parts()
        self.state = {f"h{i:02d}": {"status": "todo", "artifact": None, "card": None, "card_meta": {}}
                      for i in range(1, 31)}

    def test_overview_marks_status(self):
        self.state["h03"] = {"status": "card_only", "artifact": None, "card": "x", "card_meta": {}}
        view = ladder.overview(self.state)
        by_id = {p["id"]: p for p in view["parts"]}
        self.assertEqual(by_id["h03"]["status"], "card_only")
        self.assertEqual(by_id["h01"]["status"], "todo")
        self.assertEqual(len(view["milestones"]), 6)
        self.assertEqual(view["album_prompt"], "Every effort moves you")

    def test_current_part_is_first_unfinished(self):
        self.assertEqual(ladder.overview(self.state)["current_part"], "h01")
        self.state["h01"] = {"status": "done", "artifact": {"ok": True}, "card": "c", "card_meta": {}}
        self.state["h02"] = {"status": "skipped", "artifact": {"skipped": True}, "card": None, "card_meta": {}}
        self.assertEqual(ladder.overview(self.state)["current_part"], "h03")

    def test_current_part_none_when_all_done(self):
        for key in self.state:
            self.state[key] = {"status": "done", "artifact": {"ok": True}, "card": None, "card_meta": {}}
        self.assertIsNone(ladder.overview(self.state)["current_part"])

    def test_overview_lists_last_three_cards(self):
        for i, part in enumerate(["h01", "h02", "h03", "h04"]):
            self.state[part] = {"status": "card_only", "artifact": None, "card": f"卡{part}", "card_meta": {}}
        cards = ladder.overview(self.state)["cards"]
        self.assertEqual([c["part"] for c in cards], ["h02", "h03", "h04"])

    def test_part_detail_carries_artifact(self):
        self.state["h01"] = {"status": "done", "artifact": {"part": "h01", "ok": True}, "card": None, "card_meta": {}}
        detail = ladder.part_detail("h01", self.state)
        self.assertTrue(detail["artifact"]["ok"])

    def test_part_detail_inlines_core_refs(self):
        detail = ladder.part_detail("h01", self.state)
        self.assertEqual(detail["id"], "h01")
        self.assertEqual(detail["status"], "todo")
        core = [r for r in detail["refs"] if r["role"] == "core"]
        self.assertGreaterEqual(len(core), 1)
        for ref in core:
            self.assertTrue(ref["action"])
            self.assertTrue(ref["concise"])
            self.assertIn("illustration", ref)

    def test_lookup_ref_has_no_body(self):
        detail = ladder.part_detail("h02", self.state)
        lookups = [r for r in detail["refs"] if r["role"] == "lookup"]
        self.assertEqual(len(lookups), 1)
        self.assertNotIn("concise", lookups[0])
        self.assertIn("url", lookups[0])

    def test_unknown_part_raises(self):
        with self.assertRaisesRegex(ValueError, "h99"):
            ladder.part_detail("h99", self.state)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m unittest tests.test_ladder.LadderViewTests -v`
Expected: FAIL，`AttributeError: module 'services.ladder' has no attribute 'overview'`

- [ ] **Step 3: 实现**

在 `services/ladder.py` 追加（顶部补 `from services.learner_state import read_part_state`）：

```python
DEFAULT_STATE = {"status": "todo", "artifact": None, "card": None, "card_meta": {}}


def _state_for(part_id, state):
    return (state or {}).get(part_id) or DEFAULT_STATE


def overview(state=None):
    parts = load_parts()
    state = state if state is not None else read_part_state()
    ordered = parts["parts"]
    current = next((p["id"] for p in ordered if _state_for(p["id"], state)["status"] != "done"), None)
    cards = [{"part": p["id"], "text": _state_for(p["id"], state)["card"]}
             for p in ordered if _state_for(p["id"], state)["card"]]
    return {
        "goal": parts["goal"],
        "album_prompt": parts["album_prompt"],
        "milestones": parts["milestones"],
        "current_part": current,
        "cards": cards[-3:],
        "parts": [
            {"id": p["id"], "title": p["title"], "milestone": p["milestone"],
             "checkpoint": bool(p.get("checkpoint")),
             "status": _state_for(p["id"], state)["status"],
             "has_card": bool(_state_for(p["id"], state)["card"])}
            for p in ordered
        ],
    }


def _refinements():
    return json.loads((Path(DATA_DIR) / "curriculum/llm-course-refinements.json").read_text(encoding="utf-8"))


def part_detail(part_id, state=None):
    parts = load_parts()
    owned = next((p for p in parts["parts"] if p["id"] == part_id), None)
    if owned is None:
        raise ValueError(f"阶梯里没有 {part_id}")
    refinements = _refinements()
    resolved = []
    for ref in owned.get("refs") or []:
        action = next(a for a in refinements[ref["step_id"]]["actions"] if a["order"] == ref["action_order"])
        if ref["role"] == "core":
            resolved.append({**ref, "action": action["action"], "concise": action["concise"],
                             "expected": action.get("expected"),
                             "illustration": action.get("illustration"),
                             "visualization": action.get("visualization"),
                             "source_refs": action.get("source_refs") or []})
        else:
            first = (action.get("source_refs") or [{}])[0]
            resolved.append({**ref, "action": action["action"],
                             "url": first.get("url", ""), "title": first.get("title", "")})
    return {**owned, "refs": resolved, "status": _state_for(part_id, state)["status"],
            "artifact": _state_for(part_id, state)["artifact"]}
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m unittest tests.test_ladder -v`
Expected: PASS，18 个用例（Task 1 的 11 个 + 本任务 7 个）

- [ ] **Step 5: 提交**

```bash
git add backend/services/ladder.py backend/tests/test_ladder.py
git commit -m "feat(ladder): 阶梯概览与单零件详情，core 内联 lookup 挂链

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### Task 4: 教练服务的四个动作（prompt 组装）

**Files:**
- Create: `backend/services/ladder_coach.py`
- Test: `backend/tests/test_ladder_coach.py`

**Interfaces:**
- Consumes: `services.ladder.part_detail`、`services.learner_state.read_part_state`、`prompts.continuous_learning.teaching_system_prompt`
- Produces:
  - `ladder_coach.build_messages(action, part_id, payload=None, state=None) -> tuple[str, list[dict]]`（`(system_prompt, messages)`）
  - `ladder_coach.ACTIONS = {"resume", "diagnose", "quiz", "teachback"}`
  - 未知 `action` 抛 `ValueError`
  - 网络调用不在本服务内；路由层用注入的 `chat_fn`，便于测试

- [ ] **Step 1: 写失败测试**

`backend/tests/test_ladder_coach.py`：

```python
import unittest

from services import ladder_coach

STATE = {
    "h01": {"status": "done", "artifact": {"part": "h01", "ok": True}, "card": "我以为按频率。实际按首次出现。所以编号无意义。", "card_meta": {"milestone": "M1"}},
    "h02": {"status": "card_only", "artifact": None, "card": "我以为要后移。实际追加即可。所以先定特殊符号。", "card_meta": {"milestone": "M1"}},
    "h03": {"status": "todo", "artifact": None, "card": None, "card_meta": {}},
}


class BuildMessagesTests(unittest.TestCase):
    def test_unknown_action_raises(self):
        with self.assertRaisesRegex(ValueError, "action"):
            ladder_coach.build_messages("nope", "h03", state=STATE)

    def test_unknown_part_raises(self):
        with self.assertRaisesRegex(ValueError, "h99"):
            ladder_coach.build_messages("resume", "h99", state=STATE)

    def test_resume_carries_last_cards_and_current_part(self):
        system, messages = ladder_coach.build_messages("resume", "h03", state=STATE)
        joined = messages[-1]["content"]
        self.assertIn("按首次出现", joined)
        self.assertIn("追加即可", joined)
        self.assertIn("h03", joined)
        self.assertIn("进度不等于掌握", system)

    def test_resume_marks_skipped_parts(self):
        state = dict(STATE)
        state["h02"] = {"status": "skipped", "artifact": {"skipped": True}, "card": None, "card_meta": {}}
        _, messages = ladder_coach.build_messages("resume", "h03", state=state)
        self.assertIn("跳过", messages[-1]["content"])

    def test_diagnose_requires_error_text(self):
        with self.assertRaisesRegex(ValueError, "error"):
            ladder_coach.build_messages("diagnose", "h03", payload={}, state=STATE)

    def test_diagnose_includes_part_files_and_error(self):
        _, messages = ladder_coach.build_messages(
            "diagnose", "h03", payload={"error": "IndexError: list index out of range"}, state=STATE)
        content = messages[-1]["content"]
        self.assertIn("IndexError", content)
        self.assertIn("mylm/tokenizer.py", content)

    def test_quiz_uses_learner_own_cards(self):
        _, messages = ladder_coach.build_messages("quiz", "h02", state=STATE)
        content = messages[-1]["content"]
        self.assertIn("按首次出现", content)
        self.assertIn("追加即可", content)

    def test_quiz_refuses_without_cards(self):
        with self.assertRaisesRegex(ValueError, "卡片"):
            ladder_coach.build_messages("quiz", "h03", state=STATE)

    def test_teachback_asks_for_milestone_cards(self):
        _, messages = ladder_coach.build_messages("teachback", "h02", state=STATE)
        content = messages[-1]["content"]
        self.assertIn("M1", content)
        self.assertIn("外行", content)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m unittest tests.test_ladder_coach -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'services.ladder_coach'`

- [ ] **Step 3: 实现**

`backend/services/ladder_coach.py`：

```python
"""学习台教练的四个固定动作：接续、诊断、回忆题、讲给外行。"""
import json

from prompts.continuous_learning import teaching_system_prompt
from services import ladder

ACTIONS = {"resume", "diagnose", "quiz", "teachback"}
RESUME_CARDS = 3


def _recent_cards(state, part_id):
    order = ladder.PART_IDS
    upto = order.index(part_id)
    cards = []
    for pid in reversed(order[:upto + 1]):
        entry = (state or {}).get(pid) or {}
        if entry.get("card"):
            cards.append((pid, entry))
        if len(cards) >= RESUME_CARDS:
            break
    return cards


def _cards_in_milestone(state, milestone):
    return [(pid, entry) for pid, entry in sorted((state or {}).items())
            if (entry.get("card_meta") or {}).get("milestone") == milestone and entry.get("card")]


def build_messages(action, part_id, payload=None, state=None):
    if action not in ACTIONS:
        raise ValueError(f"未知 action：{action}")
    payload = payload or {}
    detail = ladder.part_detail(part_id, state)  # 不存在时抛 ValueError，带 part_id
    system = teaching_system_prompt() + "\n\n学习进度不等于掌握；不要用打卡、连击之类的说法。"

    if action == "resume":
        cards = _recent_cards(state, part_id)
        skipped = [pid for pid, entry in sorted((state or {}).items()) if entry.get("status") == "skipped"]
        lines = [f"当前零件：{part_id} {detail['title']}",
                 f"这一件的产物：{detail.get('product', '')}",
                 f"这一件要写的行数：约 {detail.get('write_lines', 0)} 行",
                 "最近的卡片（从新到旧）："]
        lines += [f"- {pid}：{entry['card']}" for pid, entry in cards] or ["- 还没有卡片"]
        if skipped:
            lines.append("已跳过的零件（不要假定学过）：" + "、".join(skipped))
        lines.append("请用不超过 120 字重建上下文：模型现在能做什么、还缺什么、下一步只做哪一件。")
        return system, [{"role": "user", "content": "\n".join(lines)}]

    if action == "diagnose":
        error = (payload.get("error") or "").strip()
        if not error:
            raise ValueError("diagnose 需要 payload.error")
        code = (payload.get("code") or "").strip()
        lines = [f"当前零件：{part_id} {detail['title']}",
                 f"涉及文件：{', '.join(detail.get('files') or [])}",
                 "报错原文：", error,
                 "这个零件要写的是：", (detail.get("scaffold") or "")]
        if code:
            lines += ["学习者当前代码：", code]
        lines.append("先判断这是哪一环的问题，再给一个最小修改和一句可观察的验证方式；不要重写整个文件。")
        return system, [{"role": "user", "content": "\n".join(lines)}]

    if action == "quiz":
        cards = _recent_cards(state, part_id)
        if not cards:
            raise ValueError("还没有卡片，无法出回忆题")
        lines = ["以下是学习者自己写的卡片，请据此出两道回忆题（一题预测、一题解释），",
                 "只问卡片里真实表达过的内容，不要引入新知识；先不给答案。", "卡片："]
        lines += [f"- {pid}：{entry['card']}" for pid, entry in cards]
        return system, [{"role": "user", "content": "\n".join(lines)}]

    milestone = detail["milestone"]
    cards = _cards_in_milestone(state, milestone)
    lines = [f"里程碑 {milestone}：{detail['title']}",
             "学习者要把它讲给一个完全的外行听。下面是他在这个里程碑写过的卡片："]
    lines += [f"- {pid}：{entry['card']}" for pid, entry in cards] or ["- 还没有卡片"]
    lines.append("请指出他讲不出来的地方、用错术语的地方，并给一个可以补讲的顺序。不要代他写讲稿。")
    return system, [{"role": "user", "content": "\n".join(lines)}]
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m unittest tests.test_ladder_coach -v`
Expected: PASS，9 个用例

- [ ] **Step 5: 提交**

```bash
git add backend/services/ladder_coach.py backend/tests/test_ladder_coach.py
git commit -m "feat(ladder): 教练四动作的上下文组装

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### Task 5: 路由 `/api/ladder`

**Files:**
- Create: `backend/routers/ladder.py`
- Modify: `backend/main.py`（注册路由）
- Test: `backend/tests/test_ladder_routes.py`

**Interfaces:**
- Consumes: `ladder.overview`、`ladder.part_detail`、`learner_state.resolve_mylm_dir`、`ladder_coach.build_messages`、`services.llm_client.chat`
- Produces:
  - `GET /api/ladder` → `overview()`
  - `GET /api/ladder/parts/{part_id}` → `part_detail()`，未知零件 404
  - `GET /api/ladder/album` → `{"prompt", "shots": [...]}`，shots 由 `GET /api/ladder/parts/{id}` 里的 `album` 字段或读目录实现——第一期只读 `mylm/artifacts/album/*.txt`，缺文件返回空列表
  - `POST /api/ladder/coach`，body `{action, part_id, error?, code?}` → `{"answer"}`；`action` 非法 400，AI 不可用 503
  - 模块级 `chat_fn = llm_client.async_chat`，测试用 `routers.ladder.chat_fn = fake` 替换

- [ ] **Step 1: 写失败测试**

`backend/tests/test_ladder_routes.py`：

```python
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

import main
from routers import ladder as ladder_router


class LadderRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.mylm = Path(self.temp.name)
        (self.mylm / "artifacts" / "album").mkdir(parents=True)
        (self.mylm / "cards").mkdir()
        patcher = mock.patch.dict("os.environ", {"MYLM_DIR": str(self.mylm)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = TestClient(main.app)

    def test_overview(self):
        resp = self.client.get("/api/ladder")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(len(body["parts"]), 30)
        self.assertEqual(body["parts"][0]["status"], "todo")

    def test_part_detail_and_404(self):
        self.assertEqual(self.client.get("/api/ladder/parts/h01").status_code, 200)
        self.assertEqual(self.client.get("/api/ladder/parts/h99").status_code, 404)

    def test_album_empty_when_no_shots(self):
        body = self.client.get("/api/ladder/album").json()
        self.assertEqual(body["prompt"], "Every effort moves you")
        self.assertEqual(body["shots"], [])

    def test_album_lists_shots_by_name_order(self):
        for name, text in [("h19.txt", "b"), ("h08.txt", "a")]:
            (self.mylm / "artifacts" / "album" / name).write_text(text, encoding="utf-8")
        shots = self.client.get("/api/ladder/album").json()["shots"]
        self.assertEqual([s["part"] for s in shots], ["h08", "h19"])
        self.assertEqual(shots[0]["text"], "a")

    def test_coach_rejects_unknown_action(self):
        resp = self.client.post("/api/ladder/coach", json={"action": "nope", "part_id": "h01"})
        self.assertEqual(resp.status_code, 400)

    def test_coach_returns_model_answer(self):
        async def fake_chat(messages, system_prompt, model=None):
            assert "h01" in messages[-1]["content"]
            return "直接开始 h01。"
        with mock.patch.object(ladder_router, "chat_fn", fake_chat):
            resp = self.client.post("/api/ladder/coach", json={"action": "resume", "part_id": "h01"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["answer"], "直接开始 h01。")

    def test_coach_maps_missing_error_to_400(self):
        resp = self.client.post("/api/ladder/coach", json={"action": "diagnose", "part_id": "h01"})
        self.assertEqual(resp.status_code, 400)

    def test_coach_reports_503_when_model_fails(self):
        async def broken_chat(**kwargs):
            raise RuntimeError("down")
        with mock.patch.object(ladder_router, "chat_fn", broken_chat):
            resp = self.client.post("/api/ladder/coach", json={"action": "resume", "part_id": "h01"})
        self.assertEqual(resp.status_code, 503)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m unittest tests.test_ladder_routes -v`
Expected: FAIL，`ImportError: cannot import name 'ladder' from 'routers'`

- [ ] **Step 3: 实现路由**

`backend/routers/ladder.py`：

```python
"""学习台接口：阶梯、单零件、相册、教练。"""
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services import ladder, learner_state, ladder_coach
from services.llm_client import async_chat

router = APIRouter(prefix="/api/ladder", tags=["ladder"])

chat_fn = async_chat


class CoachRequest(BaseModel):
    action: str
    part_id: str
    error: str | None = None
    code: str | None = None


@router.get("")
async def ladder_overview():
    return ladder.overview(learner_state.read_part_state())


@router.get("/parts/{part_id}")
async def ladder_part(part_id: str):
    try:
        return ladder.part_detail(part_id, learner_state.read_part_state())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/album")
async def ladder_album():
    folder = learner_state.resolve_mylm_dir() / "artifacts" / "album"
    shots = []
    if folder.is_dir():
        for path in sorted(folder.glob("*.txt")):
            try:
                shots.append({"part": path.stem, "text": path.read_text(encoding="utf-8")})
            except OSError:
                continue
    return {"prompt": ladder.load_parts()["album_prompt"], "shots": shots}


@router.post("/coach")
async def ladder_coach_endpoint(req: CoachRequest):
    try:
        system, messages = ladder_coach.build_messages(
            req.action, req.part_id, {"error": req.error, "code": req.code},
            learner_state.read_part_state())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        answer = await chat_fn(messages=messages, system_prompt=system)
        if not answer:
            raise HTTPException(status_code=502, detail="AI 返回了空响应，请稍后重试")
        return {"answer": answer}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="AI 暂时不可用；阶梯、零件正文与本地实验不受影响。") from exc
```

在 `backend/main.py` 的 import 区与 `include_router` 区各加一行：

```python
from routers.ladder import router as ladder_router
app.include_router(ladder_router)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m unittest tests.test_ladder_routes -v`
Expected: PASS，8 个用例

- [ ] **Step 5: 运行全部后端测试确认无回归**

Run: `cd backend && python3 -m unittest discover -s tests -v`
Expected: 既有 4 个测试文件与新增 3 个全部 PASS

- [ ] **Step 6: 提交**

```bash
git add backend/routers/ladder.py backend/main.py backend/tests/test_ladder_routes.py
git commit -m "feat(ladder): /api/ladder 概览、零件、相册与教练接口

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### Task 6: `mylm/` 脚手架与 M1 五个零件的可运行骨架

**Files:**
- Create: `learning_workbench/mylm/__init__.py`
- Create: `learning_workbench/mylm/tokenizer.py`
- Create: `learning_workbench/mylm/run_part.py`
- Create: `learning_workbench/mylm/test_tokenizer.py`
- Create: `learning_workbench/mylm/README.md`
- Create: `learning_workbench/mylm/artifacts/.gitkeep`、`learning_workbench/mylm/cards/.gitkeep`
- Test: `learning_workbench/mylm/test_tokenizer.py`

**Interfaces:**
- Produces:
  - `tokenizer.build_vocab(text) -> dict[str, int]`
  - `tokenizer.Tokenizer(vocab)`，方法 `encode(text) -> list[int]`、`decode(ids) -> str`，属性 `vocab`、`unk`、`eot`
  - `run_part.main(part_id) -> int`，写 `artifacts/{part_id}.json`
  - artifact 字段：`part`、`at`、`ok`、`prediction`、`checks`、`skipped`、`note`

- [ ] **Step 1: 写失败测试**

`learning_workbench/mylm/test_tokenizer.py`：

```python
import unittest

from mylm.tokenizer import Tokenizer, build_vocab

TEXT = "我在学习我在写字"


class BuildVocabTests(unittest.TestCase):
    def test_vocab_covers_every_char(self):
        vocab = build_vocab(TEXT)
        self.assertEqual(len(vocab) - 2, len(set(TEXT)))

    def test_ids_are_contiguous_from_zero(self):
        vocab = build_vocab(TEXT)
        self.assertEqual(sorted(vocab.values()), list(range(len(vocab))))

    def test_special_tokens_present(self):
        vocab = build_vocab(TEXT)
        self.assertIn("<unk>", vocab)
        self.assertIn("<eot>", vocab)

    def test_special_tokens_assigned_after_real_chars(self):
        vocab = build_vocab(TEXT)
        self.assertGreater(vocab["<unk>"], max(vocab[c] for c in set(TEXT)))
        self.assertGreater(vocab["<eot>"], vocab["<unk>"])


class RoundTripTests(unittest.TestCase):
    def setUp(self):
        self.tok = Tokenizer(build_vocab(TEXT))

    def test_roundtrip_known_text(self):
        self.assertEqual(self.tok.decode(self.tok.encode("我在学习")), "我在学习")

    def test_empty_string(self):
        self.assertEqual(self.tok.encode(""), [])
        self.assertEqual(self.tok.decode([]), "")

    def test_unknown_char_falls_back_to_unk(self):
        ids = self.tok.encode("我在学X习")
        self.assertIn(self.tok.unk, ids)

    def test_unknown_char_is_lossy_not_crashing(self):
        out = self.tok.decode(self.tok.encode("学习🙂"))
        self.assertNotIn("🙂", out)

    def test_long_text(self):
        text = ("学习" * 500)
        self.assertEqual(self.tok.decode(self.tok.encode(text)), text)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd learning_workbench && python3 -m unittest mylm.test_tokenizer -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'mylm'`

- [ ] **Step 3: 写 `tokenizer.py` 骨架（含 TODO 区）与 `__init__.py`**

`learning_workbench/mylm/__init__.py` 为空文件。

`learning_workbench/mylm/tokenizer.py`：

```python
"""M1：把文字变成编号。TODO 标记处由每个零件逐块填写。"""
UNK = "<unk>"
EOT = "<eot>"


def build_vocab(text):
    """返回 {字符: 编号}，真实字符在前，特殊符号追加在后。"""
    chars = sorted(set(text))
    # TODO(h01)：给真实字符分配从 0 开始的连续编号
    vocab = {}
    # TODO(h02)：把 UNK 与 EOT 追加到末尾，编号不允许跳号
    return vocab


class Tokenizer:
    def __init__(self, vocab):
        self.vocab = vocab
        self.inverse = {index: char for char, index in vocab.items()}
        self.unk = vocab.get(UNK)
        self.eot = vocab.get(EOT)

    def encode(self, text):
        # TODO(h03)：逐字符查表；词表外的字符映射到 self.unk
        return []

    def decode(self, ids):
        # TODO(h03)：按编号还原字符；跳过特殊符号
        return ""
```

- [ ] **Step 4: 运行测试确认失败（骨架未实现）**

Run: `cd learning_workbench && python3 -m unittest mylm.test_tokenizer -v`
Expected: FAIL，断言失败（`build_vocab` 返回空、`encode` 返回空列表、`decode` 返回空串）。**不应出现 ImportError 或 AttributeError**——骨架可以 import，只是行为未实现。

- [ ] **Step 5: 提交脚手架（TODO 区保持未实现）**

```bash
git add learning_workbench/mylm
git commit -m "feat(mylm): M1 脚手架与可运行的失败测试

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### Task 7: `run_part.py` 产物写入与预测记录

**Files:**
- Create: `learning_workbench/mylm/run_part.py`
- Modify: `learning_workbench/mylm/README.md`（写成「今天怎么开始」）
- Test: `learning_workbench/mylm/test_run_part.py`

**Interfaces:**
- 消费 Task 6 的 `Tokenizer` / `build_vocab`
- 产出：
  - `run_part.run(part_id, choice=None, note="") -> dict`，返回写盘的 artifact
  - `run_part.main(argv=None) -> int`，命令行 `python3 mylm/run_part.py h01 [--choice 1] [--note "..."] [--skip]`
  - artifact 写入 `artifacts/{part_id}.json`；`ok` 由该零件的检查函数决定；`--skip` 时 `skipped=true` 且 `note` 必填

- [ ] **Step 1: 写失败测试**

`learning_workbench/mylm/test_run_part.py`：

```python
import json
import tempfile
import unittest
from pathlib import Path

from mylm import run_part


class RunPartTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)

    def read(self, part):
        return json.loads((self.out / f"{part}.json").read_text(encoding="utf-8"))

    def test_h01_writes_artifact_with_schema(self):
        run_part.run("h01", choice=1, note="先猜按首次出现", out_dir=self.out)
        data = self.read("h01")
        for key in ("part", "at", "ok", "prediction", "checks", "skipped", "note"):
            self.assertIn(key, data)
        self.assertEqual(data["part"], "h01")
        self.assertEqual(data["prediction"]["choice"], 1)

    def test_h01_fails_when_vocab_unimplemented(self):
        run_part.run("h01", out_dir=self.out)
        self.assertFalse(self.read("h01")["ok"])

    def test_skip_requires_note(self):
        with self.assertRaisesRegex(ValueError, "note"):
            run_part.run("h01", skip=True, out_dir=self.out)

    def test_skip_marks_and_does_not_run_checks(self):
        run_part.run("h01", skip=True, note="张量部分我记得，跳过", out_dir=self.out)
        data = self.read("h01")
        self.assertTrue(data["skipped"])
        self.assertFalse(data["ok"])

    def test_unknown_part(self):
        with self.assertRaisesRegex(ValueError, "h99"):
            run_part.run("h99", out_dir=self.out)

    def test_cli_returns_zero_even_when_checks_fail(self):
        code = run_part.main(["h01"], out_dir=self.out)
        self.assertEqual(code, 0)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd learning_workbench && python3 -m unittest mylm.test_run_part -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'mylm.run_part'`

- [ ] **Step 3: 实现**

`learning_workbench/mylm/run_part.py`：

```python
"""每个零件的统一入口：跑检查、写 artifacts/hNN.json。"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from mylm import tokenizer

HERE = Path(__file__).resolve().parent
CHECKS = {}  # 由 milestones 模块注册


def _check_h01():
    vocab = tokenizer.build_vocab("我在学习我在写字")
    if not vocab:
        return {"ok": False, "checks": {"reason": "build_vocab 返回空词表"}}
    ids = sorted(vocab.values())
    contiguous = ids == list(range(len(ids)))
    size_ok = len(vocab) - len(set("我在学习写字")) == 2
    return {"ok": contiguous and size_ok,
            "checks": {"contiguous": contiguous, "special_added": size_ok, "vocab_size": len(vocab)}}


CHECKS["h01"] = _check_h01


def run(part_id, choice=None, note="", skip=False, out_dir=None):
    if part_id not in CHECKS and not skip:
        raise ValueError(f"没有 {part_id} 的检查（未实现的零件请用 --skip）")
    if skip and not note.strip():
        raise ValueError("跳过必须写 note 说明原因")
    out = Path(out_dir) if out_dir else HERE / "artifacts"
    out.mkdir(parents=True, exist_ok=True)
    if skip:
        result = {"ok": False, "checks": {"skipped": True}}
    else:
        try:
            result = CHECKS[part_id]()
        except NotImplementedError as exc:
            result = {"ok": False, "checks": {"reason": f"未实现：{exc}"}}
        except Exception as exc:  # 骨架里的空实现可能抛出任何形状错误
            result = {"ok": False, "checks": {"reason": f"{type(exc).__name__}: {exc}"}}
    artifact = {
        "part": part_id,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ok": bool(result["ok"]),
        "prediction": {"choice": choice, "reason": note} if choice is not None else None,
        "checks": result["checks"],
        "skipped": bool(skip),
        "note": note,
    }
    (out / f"{part_id}.json").write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def main(argv=None, out_dir=None):
    parser = argparse.ArgumentParser(description="运行一个零件并写入产物")
    parser.add_argument("part")
    parser.add_argument("--choice", type=int)
    parser.add_argument("--note", default="")
    parser.add_argument("--skip", action="store_true")
    args = parser.parse_args(argv)
    try:
        artifact = run(args.part, args.choice, args.note, args.skip, out_dir)
    except ValueError as exc:
        print(f"参数错误：{exc}")
        return 2
    print(json.dumps(artifact, ensure_ascii=False, indent=2))
    return 0
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd learning_workbench && python3 -m unittest mylm.test_run_part -v`
Expected: PASS，6 个用例。注意 `test_h01_fails_when_vocab_unimplemented` 在 Task 6 的骨架下应通过：`build_vocab` 返回 `{}`，检查返回 `ok=False`。

- [ ] **Step 5: 写 `README.md`（今天怎么开始）**

```markdown
# mylm

这是你自己从零写的模型。`model.py` 只用来对答案，不 import。

## 开始一件

```bash
cd learning_workbench
python3 mylm/run_part.py h01 --choice 1 --note "先猜按首次出现"
```

命令会跑这一件的检查，并把结果写进 `artifacts/h01.json`。检查不通过是正常的
——它告诉你这一段还没写完。

## 跳过一件

```bash
python3 mylm/run_part.py h02 --skip --note "词表结构我记得，跳过"
```

跳过必须有原因；相册和接续卡会据此如实显示。

## 写卡片

在 `cards/h01.md` 写三行：

```
我以为……
实际……
所以……
```

## 对答案

```bash
python3 original_course.py 5
```
```

- [ ] **Step 6: 提交**

```bash
git add learning_workbench/mylm/run_part.py learning_workbench/mylm/test_run_part.py learning_workbench/mylm/README.md
git commit -m "feat(mylm): 零件入口写产物，跳过留痕

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### Task 8: 前端 API 与 `/ladder` 路由

**Files:**
- Modify: `frontend/src/api/client.js`（追加 4 个函数）
- Modify: `frontend/src/App.jsx`（新增路由）
- Create: `frontend/src/pages/LadderPage.jsx`（先渲染空壳，Task 9–11 填充）
- Test: `frontend/tests/ladderPage.test.mjs`

**Interfaces:**
- 产出：`fetchLadder()`、`fetchLadderPart(partId)`、`fetchAlbum()`、`postCoach(action, partId, payload)`，路径对应 Task 5 的接口
- `LadderPage` 默认导出，接收可选 props `initialData` / `initialPart` / `initialCards` / `initialAlbum`（测试注入用；生产环境由请求填充）

**前置：** 这是第一次跑前端测试。worktree 没有 `node_modules`，先做软链（最快）：
`cd frontend && ln -s /Users/shitaosun/Project/AI-Personal/learning-platform-v1/frontend/node_modules node_modules`
若主仓库也没有，则 `npm install`。

- [ ] **Step 1: 写失败测试**

`frontend/tests/ladderPage.test.mjs`：

```javascript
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd frontend && node --test tests/ladderPage.test.mjs`
Expected: FAIL，`Failed to load url /src/pages/LadderPage.jsx`

- [ ] **Step 3: 追加 API 函数**

在 `frontend/src/api/client.js` 末尾追加：

```javascript
export async function fetchLadder() {
  const response = await fetch(`${API_BASE}/api/ladder`);
  if (!response.ok) throw new Error('阶梯加载失败');
  return response.json();
}

export async function fetchLadderPart(partId) {
  const response = await fetch(`${API_BASE}/api/ladder/parts/${partId}`);
  if (!response.ok) throw new Error('零件加载失败');
  return response.json();
}

export async function fetchAlbum() {
  const response = await fetch(`${API_BASE}/api/ladder/album`);
  if (!response.ok) throw new Error('相册加载失败');
  return response.json();
}

export async function postCoach(action, partId, payload = {}) {
  return postJSON('/api/ladder/coach', { action, part_id: partId, ...payload });
}
```

`API_BASE` 与 `postJSON` 沿用文件里已有的定义；若 `API_BASE` 不存在，用文件顶部既有的 base 常量替换。

- [ ] **Step 4: 写 `LadderPage.jsx` 空壳（含状态文案）**

```jsx
import { useEffect, useState } from "react";
import { fetchLadder } from "../api/client";

const STATUS_LABEL = { done: "已完成", card_only: "只写了卡片", skipped: "已跳过", todo: "未开始" };

export default function LadderPage({ initialData }) {
  const [data, setData] = useState(initialData || null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (initialData) return;
    let alive = true;
    fetchLadder().then(
      (value) => { if (alive) setData(value); },
      (err) => { if (alive) setError(err.message); },
    );
    return () => { alive = false; };
  }, [initialData]);

  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p>正在读取阶梯…</p>;

  return <main className="ladder">
    <h1>{data.goal}</h1>
    <p className="ladder__album-prompt">{data.album_prompt}</p>
    <ul className="ladder__parts">
      {(data.parts || []).map((part) => <li key={part.id} data-status={part.status}>
        <span>{part.id} · {part.title}</span>
        <span>{STATUS_LABEL[part.status] || part.status}</span>
      </li>)}
    </ul>
  </main>;
}
```

- [ ] **Step 5: 注册路由**

在 `frontend/src/App.jsx` 的 import 区加 `import LadderPage from "./pages/LadderPage";`，在 `<Routes>` 内加：

```jsx
<Route path="/ladder" element={<LadderPage />} />
```

- [ ] **Step 6: 运行测试确认通过**

Run: `cd frontend && node --test tests/ladderPage.test.mjs`
Expected: PASS，2 个用例

- [ ] **Step 7: 提交**

```bash
git add frontend/src/api/client.js frontend/src/App.jsx frontend/src/pages/LadderPage.jsx frontend/tests/ladderPage.test.mjs
git commit -m "feat(ladder): /ladder 路由与四态展示

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### Task 9: 接续卡与九段零件视图

**Files:**
- Create: `frontend/src/components/ladder/ResumeCard.jsx`
- Create: `frontend/src/components/ladder/PartBrief.jsx`
- Create: `frontend/src/components/ladder/ScaffoldEditor.jsx`
- Create: `frontend/src/components/ladder/PredictCheck.jsx`
- Create: `frontend/src/components/ladder/RunGuide.jsx`
- Create: `frontend/src/components/ladder/DoneCheck.jsx`
- Modify: `frontend/src/pages/LadderPage.jsx`
- Test: `frontend/tests/ladderPage.test.mjs`（追加）

**Interfaces:**
- `PartBrief({ part })`：渲染第 1–3 段（产物 / 缺口 / core refs）
- `ScaffoldEditor({ part })`：第 4 段，展示 `files`、`write_lines`、`scaffold`
- `PredictCheck({ part, value, onChange })`：第 5 段，选项 + 理由输入
- `RunGuide({ part })`：第 6–7 段，命令与 `expect`、`compare`
- `DoneCheck({ part, artifact })`：第 9 段，逐条展示 `done.checks` 与 artifact 对错
- `ResumeCard({ parts, cards })`：最近三张卡片 + 当前位置
- 交付：点开一个零件能看到九段，第 8 段（卡片）在 Task 10

- [ ] **Step 1: 追加失败测试**

在 `frontend/tests/ladderPage.test.mjs` 末尾追加：

```javascript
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
  const order = ['今天的产物', '为什么现在做它', '只读这一段', '你写这几行', '先预测', '跑什么', '对答案', '完成判据'];
  let last = -1;
  for (const heading of order) {
    const at = html.indexOf(heading);
    assert.ok(at > last, `${heading} 顺序错误`);
    last = at;
  }
});

test('resume card shows last three cards and current part', () => {
  const html = renderToStaticMarkup(createElement(LadderPage, {
    initialData: { goal: 'g', album_prompt: 'p', milestones: [], parts: [], currentPart: 'h03' },
    initialCards: [{ part: 'h01', text: '第一张' }, { part: 'h02', text: '第二张' }, { part: 'h03', text: '第三张' }],
  }));
  assert.match(html, /第一张/);
  assert.match(html, /第三张/);
  assert.match(html, /h03/);
});
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd frontend && node --test tests/ladderPage.test.mjs`
Expected: FAIL，找不到「今天的产物」

- [ ] **Step 3: 写五个展示组件**

`frontend/src/components/ladder/PartBrief.jsx`：

```jsx
import MarkdownContent from "../MarkdownContent";
import SectionDiagram from "../SectionDiagram";

export default function PartBrief({ part }) {
  const core = (part.refs || []).filter((ref) => ref.role === "core");
  return <section className="ladder-part__brief">
    <h3>今天的产物</h3>
    <p>{part.product}</p>
    <h3>为什么现在做它</h3>
    <p>{part.gap}</p>
    <h3>只读这一段</h3>
    {core.map((ref) => <article key={`${ref.step_id}-${ref.action_order}`}>
      <h4>{ref.action}</h4>
      <MarkdownContent content={ref.concise} />
      {ref.illustration && <SectionDiagram diagram={ref.illustration} />}
      {ref.expected && <p className="ladder-part__expected">观察：{ref.expected}</p>}
      {(ref.source_refs || []).map((source) => <a key={source.chunk_id} href={source.url} target="_blank" rel="noreferrer">在原书中查看 {source.title}</a>)}
    </article>)}
    {(part.refs || []).filter((ref) => ref.role === "lookup").map((ref) => <a key={`${ref.step_id}-${ref.action_order}`} href={ref.url} target="_blank" rel="noreferrer">延伸：{ref.title || ref.action}</a>)}
  </section>;
}
```

`frontend/src/components/ladder/ScaffoldEditor.jsx`：

```jsx
export default function ScaffoldEditor({ part }) {
  return <section className="ladder-part__scaffold">
    <h3>你写这几行</h3>
    <p>文件：{(part.files || []).join("、")}；约 {part.write_lines} 行。</p>
    <p>{part.scaffold}</p>
  </section>;
}
```

`frontend/src/components/ladder/PredictCheck.jsx`：

```jsx
export default function PredictCheck({ part, value, onChange }) {
  const predict = part.predict;
  if (!predict) return null;
  return <section className="ladder-part__predict">
    <h3>先预测</h3>
    <p>{predict.question}</p>
    {(predict.options || []).map((option, index) => <label key={option}>
      <input type="radio" name={`predict-${part.id}`} checked={value?.choice === index}
        onChange={() => onChange({ ...value, choice: index })} />
      {option}
    </label>)}
    <textarea value={value?.reason || ""} placeholder="写下你的理由，跑完再回来对照"
      onChange={(event) => onChange({ ...value, reason: event.target.value })} />
  </section>;
}
```

`frontend/src/components/ladder/RunGuide.jsx`：

```jsx
export default function RunGuide({ part }) {
  return <section className="ladder-part__run">
    <h3>跑什么</h3>
    <pre><code>{part.run?.command}</code></pre>
    <p>看什么：{part.run?.expect}</p>
    <h3>对答案</h3>
    <pre><code>{part.compare}</code></pre>
  </section>;
}
```

`frontend/src/components/ladder/DoneCheck.jsx`：

```jsx
export default function DoneCheck({ part, artifact }) {
  const checks = part.done?.checks || [];
  return <section className="ladder-part__done">
    <h3>完成判据</h3>
    <ul>{checks.map((item) => <li key={item}>{item}</li>)}</ul>
    {artifact ? <p>{artifact.ok ? "产物显示已通过。" : "产物显示未通过。"}</p> : <p>还没有产物：运行上面的命令后会在这里出现。</p>}
  </section>;
}
```

- [ ] **Step 4: 把九段接入 `LadderPage.jsx`**

替换 `LadderPage` 的实现（保留 Task 8 的 `STATUS_LABEL` 与加载逻辑），新增 props `initialPart`、`initialCards`，并渲染：

```jsx
import PartBrief from "../components/ladder/PartBrief";
import ScaffoldEditor from "../components/ladder/ScaffoldEditor";
import PredictCheck from "../components/ladder/PredictCheck";
import RunGuide from "../components/ladder/RunGuide";
import DoneCheck from "../components/ladder/DoneCheck";

// 组件内：
const [selected, setSelected] = useState(initialPart || null);
const [prediction, setPrediction] = useState(null);
const [cards] = useState(initialCards || []);

function openPart(id) {
  fetchLadderPart(id).then(setSelected, (err) => setError(err.message));
}

// 渲染顺序（下方原有 h1 / album-prompt / parts 列表之上插入接续卡）
<section className="ladder__resume">
  <p>停在：{data.currentPart || (selected && selected.id) || "尚未开始"}</p>
  <ul>{cards.slice(-3).map((card) => <li key={card.part}>{card.part}：{card.text}</li>)}</ul>
</section>

{selected && <article className="ladder-part">
  <PartBrief part={selected} />
  <ScaffoldEditor part={selected} />
  <PredictCheck part={selected} value={prediction} onChange={setPrediction} />
  <RunGuide part={selected} />
  <DoneCheck part={selected} artifact={selected.artifact} />
</article>}
```

列表项加上点击：`<li key={part.id} onClick={() => openPart(part.id)}>`。

- [ ] **Step 5: 运行测试确认通过**

Run: `cd frontend && node --test tests/ladderPage.test.mjs`
Expected: PASS，4 个用例

- [ ] **Step 6: 提交**

```bash
git add frontend/src/components/ladder frontend/src/pages/LadderPage.jsx frontend/tests/ladderPage.test.mjs
git commit -m "feat(ladder): 接续卡与九段零件视图

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### Task 10: 卡片编辑与相册

**Files:**
- Create: `frontend/src/components/ladder/CardEditor.jsx`
- Create: `frontend/src/components/ladder/GrowthAlbum.jsx`
- Modify: `frontend/src/pages/LadderPage.jsx`
- Test: `frontend/tests/ladderPage.test.mjs`（追加）

**Interfaces:**
- `CardEditor({ part, value, onChange, saved })`：三行模板，字数不设限
- `GrowthAlbum({ prompt, shots })`：按 `part` 排序展示；空相册时写明「h08 之后才有第一张」
- 第一期卡片通过 `run_part.py --note` 落到 artifact；卡片文件同样由学习者手写，平台只读

- [ ] **Step 1: 追加失败测试**

```javascript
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd frontend && node --test tests/ladderPage.test.mjs`
Expected: FAIL，找不到「我以为」

- [ ] **Step 3: 写两个组件**

`frontend/src/components/ladder/CardEditor.jsx`：

```jsx
export default function CardEditor({ part, value, onChange, saved }) {
  return <section className="ladder-part__card">
    <h3>一句话卡片</h3>
    <textarea value={value || ""} placeholder={"我以为……\n实际……\n所以……"}
      onChange={(event) => onChange(event.target.value)} />
    <p className="ladder-part__muted">写到 cards/{part.id}.md，格式见 mylm/README。{saved ? "已保存。" : ""}</p>
    <pre><code>{`我以为……\n实际……\n所以……`}</code></pre>
  </section>;
}
```

`frontend/src/components/ladder/GrowthAlbum.jsx`：

```jsx
export default function GrowthAlbum({ prompt, shots = [] }) {
  const ordered = [...shots].sort((a, b) => a.part.localeCompare(b.part));
  return <section className="ladder__album">
    <h2>成长相册</h2>
    <p>固定提示词：{prompt}</p>
    {ordered.length === 0
      ? <p>还没有快照。h08 跑完后会有第一张：未训练模型的输出。</p>
      : <ol>{ordered.map((shot) => <li key={shot.part}><strong>{shot.part}</strong><pre><code>{shot.text}</code></pre></li>)}</ol>}
  </section>;
}
```

- [ ] **Step 4: 接入页面**

在 `LadderPage.jsx` 中：新增 prop `initialAlbum`；用 `fetchAlbum()` 拉取相册（`initialAlbum` 存在时不拉）；在卡片浮层之后渲染 `<CardEditor>`，在页面底部渲染 `<GrowthAlbum prompt={album.prompt} shots={album.shots} />`。

- [ ] **Step 5: 运行测试确认通过**

Run: `cd frontend && node --test tests/ladderPage.test.mjs`
Expected: PASS，7 个用例

- [ ] **Step 6: 提交**

```bash
git add frontend/src/components/ladder/CardEditor.jsx frontend/src/components/ladder/GrowthAlbum.jsx frontend/src/pages/LadderPage.jsx frontend/tests/ladderPage.test.mjs
git commit -m "feat(ladder): 卡片模板与成长相册

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

### Task 11: 全量回归与文档收尾

**Files:**
- Modify: `docs/continuous-learning.md`（追加一节「学习台」）
- Modify: `learning_workbench/README.md`（指向 `mylm/`）

- [ ] **Step 1: 跑后端全量测试**

Run: `cd backend && python3 -m unittest discover -s tests -v`
Expected: 全部 PASS

- [ ] **Step 2: 跑前端全量测试**

首次执行前先 `cd frontend && npm install`（worktree 无 `node_modules`）。

Run: `cd frontend && node --test "tests/*.test.mjs"`
Expected: 既有 5 个测试文件 + `ladderPage.test.mjs` 全部 PASS

- [ ] **Step 3: 跑前端构建**

Run: `cd frontend && npm run build:offline`
Expected: 构建成功，无新增 warning

- [ ] **Step 4: 手动冒烟**

启动后端与前端（由用户自行启动，不在本计划内执行），打开 `http://localhost:5173/ladder`，确认：
- 首屏显示目标、相册提示词与 30 个零件
- 点 h01 能看到八段（卡片与相册之外的九段均已渲染）
- h01 未写代码时 `python3 mylm/run_part.py h01` 写出 `ok: false` 的 artifact，页面刷新后仍显示「未开始」

- [ ] **Step 5: 文档**

在 `docs/continuous-learning.md` 末尾追加：

```markdown
## 学习台

`/ladder` 是每天一小时的入口：6 个里程碑、30 个零件。零件完成与否由 `learning_workbench/mylm/artifacts/hNN.json` 决定，卡片在 `mylm/cards/`。旧页面与 322 个原小节保留为参考资料，不再作为学习主线。

第一期实现 M1（h01–h05）。M2–M6 的零件顺序已锁定在 `backend/data/ladder/parts.json`，细目由后续里程碑计划补充。
```

`learning_workbench/README.md` 的「开始一次实验」一节前插入：

```markdown
## 先看这里

如果你在跟着每天一小时的阶梯学习，入口是 `mylm/README.md`；`original_course.py` 用于对答案，不是主线。
```

- [ ] **Step 6: 提交**

```bash
git add docs/continuous-learning.md learning_workbench/README.md
git commit -m "docs: 学习台使用说明与入口指向

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

## 自检结果

**规格覆盖**

| 设计文档章节 | 对应任务 |
|---|---|
| 3.2 阶梯 30 零件 | Task 1（数据与校验） |
| 4 仓库布局与隔离规则 | Task 6、7 |
| 5 九段页面结构 | Task 9、10 |
| 6.1 学习台页面 | Task 8、9、10 |
| 6.2 进度来源与四态 | Task 2、8 |
| 6.3 卡片格式 | Task 2（解析）、Task 10（模板） |
| 6.4 AI 四职责 | Task 4、5 |
| 6.5 成长相册 | Task 5（接口）、Task 10（展示） |
| 6.6 旧 322 节 core/lookup | Task 1（映射表）、Task 3（内联与挂链） |
| 8 第一周校准 | 不实现代码；Task 11 手动冒烟后可开始真实使用 |

**已知缺口（有意留给后续计划）**：M2–M6 的 `gap / scaffold / predict / run / done` 细目；卡片通过页面直接写文件的接口（第一期需手动写 `cards/hNN.md`）；教练四动作的前端入口（Task 5 只提供接口）。
