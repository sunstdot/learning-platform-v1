# Ladder h22 Vertical Slice and M1 Learning Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make h22 a complete one-hour learning sample driven by a real next-token training run, then reuse its prediction, evidence, card-saving, and AI-coach loop across h01–h05.

**Architecture:** Keep the fixed 30-part ladder and local-only code execution. A learner-owned tiny next-token model in `mylm/train.py` supplies real h22 artifacts; React renders those artifacts without executing code. Shared card persistence and coach components reuse the existing FastAPI routes and local `mylm/` state.

**Tech Stack:** Python 3, PyTorch, FastAPI, unittest, React 19, Vite, node:test.

**Spec:** `docs/superpowers/specs/2026-10-26-topdown-build-llm-design.md`

## Global Constraints

- Keep h01–h30 IDs, order, milestones, and checkpoint positions unchanged.
- Learner code runs only locally through `python3 mylm/run_part.py hNN`; the server never executes learner code.
- `mylm/` must not import the reference `model.py`, `training.py`, or `lora.py`.
- h22 uses a real token-classification model and real input/target batches, not the scalar `(w-3)^2` demonstration.
- Core visual evidence must come from the current artifact; never invent an ideal loss curve or a successful result.
- Prediction is saved by including its choice and reason in the generated local command.
- Existing uncommitted changes in `LadderPage.jsx`, `ladderPage.test.mjs`, and `App.css` must be preserved.
- Do not modify `plans.json`, cached step JSON, or the two curriculum JSON files.
- Do not add a dependency for charts; use accessible HTML and inline SVG.
- Do not commit or push unless the user separately asks for a git mutation.

---

### Task 1: h22 learner-owned training scaffold and real artifact

**Files:**
- Create: `learning_workbench/mylm/train.py`
- Create: `learning_workbench/mylm/test_train.py`
- Modify: `learning_workbench/mylm/run_part.py`
- Modify: `learning_workbench/mylm/test_run_part.py`

**Interfaces:**
- Produces: `TinyNextTokenModel(vocab_size)`, `make_batch()`, `train_batch(model, optimizer, inputs, targets)`, and `run_training_demo()`.
- `train_batch` is the learner fill-in; it returns a detached scalar loss tensor.
- `run_training_demo()` returns JSON-safe checks containing `history`, `parameter_max_change`, `gradient_norm`, `parameter_updated`, `loss_decreased`, `input_ids`, and `target_ids`.
- `run_part.CHECKS["h22"]` calls the demo and preserves the existing artifact schema.

- [ ] **Step 1: Write failing h22 tests**

Add tests that keep the unfilled scaffold red and prove the green path with a test-supplied four-line implementation:

```python
def reference_train_batch(model, optimizer, inputs, targets):
    optimizer.zero_grad(set_to_none=True)
    loss = F.cross_entropy(model(inputs).flatten(0, 1), targets.flatten())
    loss.backward()
    optimizer.step()
    return loss.detach()


def test_h22_records_real_parameter_updates_and_loss_history(self):
    with mock.patch.object(run_part.train, "train_batch", side_effect=reference_train_batch):
        result = run_part.CHECKS["h22"]()
    self.assertTrue(result["ok"])
    self.assertTrue(result["checks"]["parameter_updated"])
    self.assertTrue(result["checks"]["loss_decreased"])
    self.assertGreater(result["checks"]["parameter_max_change"], 0)
    self.assertGreater(result["checks"]["gradient_norm"], 0)
    self.assertGreater(len(result["checks"]["history"]), 1)
    self.assertNotEqual(result["checks"]["input_ids"], result["checks"]["target_ids"])


def test_h22_fails_closed_while_training_loop_is_unwritten(self):
    result = run_part.CHECKS["h22"]()
    self.assertFalse(result["ok"])
    self.assertIn("reason", result["checks"])
```

Also replace the registration assertion with `{"h01", "h02", "h03", "h04", "h05", "h22"}` and verify `run("h22", choice=0, note="backward 只算梯度")` writes the prediction into `h22.json` in a temporary directory.

- [ ] **Step 2: Run the tests and verify the new behavior is absent**

Run:

```bash
cd learning_workbench
python3 -m unittest mylm.test_train mylm.test_run_part -v
```

Expected: import failure because `mylm.train` does not exist; no existing h01–h05 test is rewritten to hide the failure.

- [ ] **Step 3: Implement the minimal real model and training demo**

Create `train.py` with a fixed deterministic token batch and a learner-owned bigram next-token model. The model performs real `vocab_size`-way classification at every sequence position:

```python
import math
import torch
from torch import nn
from torch.nn import functional as F


class TinyNextTokenModel(nn.Module):
    def __init__(self, vocab_size):
        super().__init__()
        self.token_scores = nn.Embedding(vocab_size, vocab_size)

    def forward(self, inputs):
        return self.token_scores(inputs)


def make_batch():
    ids = torch.tensor([0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 4, 0, 1, 2, 4])
    return ids[:-1].repeat(4, 1), ids[1:].repeat(4, 1)


def train_batch(model, optimizer, inputs, targets):
    raise NotImplementedError("补全 zero_grad、前向与 loss、backward、step")
```

`run_training_demo()` must seed torch, evaluate the initial loss, snapshot a parameter, call `train_batch` once to capture finite gradient evidence, then run 40 total updates with AdamW. Record each actual loss as `{step, loss}` and return `ok` only when the parameter changed, the gradient is finite and nonzero, and the final loss is below the initial loss on this fixed demo. Convert every tensor and float to JSON-safe values.

Register h22 and remove the obsolete comment claiming only five runnable parts:

```python
from mylm import tokenizer, train

CHECKS = {"h01": _check_h01, "h02": _check_h02, "h03": _check_h03,
          "h04": _check_h04, "h05": _check_h05, "h22": lambda: train.run_training_demo()}
```

- [ ] **Step 4: Verify both red scaffold and green completion paths**

Run:

```bash
cd learning_workbench
python3 -m unittest mylm.test_train mylm.test_run_part -v
python3 mylm/run_part.py h22 --choice 0 --note "backward 只计算梯度"
```

Expected: unit tests pass; the real unfilled scaffold writes `ok: false` with `未实现`, never a fabricated success. The green test path contains 40 real history points and nonzero parameter change.

---

### Task 2: Complete h22 content and render real run evidence

**Files:**
- Modify: `backend/data/ladder/parts.json`
- Modify: `backend/services/ladder.py`
- Modify: `backend/tests/test_ladder.py`
- Create: `frontend/src/components/ladder/PartEvidence.jsx`
- Modify: `frontend/src/components/ladder/RunGuide.jsx`
- Modify: `frontend/src/pages/LadderPage.jsx`
- Modify: `frontend/src/App.css`
- Modify: `frontend/tests/ladderPage.test.mjs`

**Interfaces:**
- Consumes: h22 `artifact.checks` from Task 1 and the existing `prediction` state in `PartDetail`.
- Produces: `PartEvidence({ part, artifact })` and `RunGuide({ part, prediction })`.
- `RunGuide` renders a copyable command with `--choice` and `--note` only after both prediction fields exist.

- [ ] **Step 1: Add failing backend and frontend contract tests**

Backend: validate full fields for h22 as well as M1 and assert the h22 detail contains its command and completion checks.

Frontend: render an h22 artifact with two history points and assert the page contains an accessible loss chart, actual parameter change, and input/target evidence. Add a prediction-to-command test:

```jsx
const html = renderToStaticMarkup(createElement(RunGuide, {
  part: { run: { command: 'python3 mylm/run_part.py h22', expect: '参数改变' } },
  prediction: { choice: 0, reason: "backward 只算梯度" },
}));
assert.match(html, /--choice 0/);
assert.match(html, /backward 只算梯度/);
```

Also assert an empty prediction does not append incomplete flags.

- [ ] **Step 2: Run the focused tests and confirm failure**

Run:

```bash
cd backend && python3 -m unittest tests.test_ladder -v
cd ../frontend && node --test tests/ladderPage.test.mjs
```

Expected: h22 completeness and evidence assertions fail; existing nine-section ordering remains intact.

- [ ] **Step 3: Fill h22 and implement shared evidence rendering**

Give h22 complete `gap`, `files`, `write_lines`, `scaffold`, `predict`, `run`, `compare`, and `done` fields. Its prediction asks whether `backward()` changes gradients, parameters, or both; the correct answer is gradients only. Its run command is `python3 mylm/run_part.py h22`; comparison is `original_course.py 17`.

Extend validation so any part listed in a `COMPLETE_PART_IDS = {"h01", "h02", "h03", "h04", "h05", "h22"}` set requires all nine fields, replacing the M1-only special case without weakening existing checks.

Implement `PartEvidence` so h22 renders:
- four stages `zero_grad → forward/loss → backward → step`;
- the actual first input row and shifted target row;
- `parameter_max_change` and `gradient_norm` from the artifact;
- an inline SVG polyline whose points are computed from `history`, with min/max labels and `role="img"`.

For missing, skipped, or failed artifacts, show only the real reason or an empty state; do not draw demo values. Render `PartEvidence` after `RunGuide` and before the card editor.

Implement shell-safe single-quote escaping in `RunGuide` and pass `prediction` from `PartDetail`. Preserve the existing static base command before a prediction is made.

- [ ] **Step 4: Run backend and frontend verification**

Run:

```bash
cd backend && python3 -m unittest tests.test_ladder -v
cd ../frontend && node --test tests/ladderPage.test.mjs && npm run build
```

Expected: all focused tests and the production build pass; h22 shows all nine sections and only artifact-derived evidence.

---

### Task 3: Save cards and connect the existing AI coach actions

**Files:**
- Modify: `backend/services/learner_state.py`
- Modify: `backend/services/ladder.py`
- Modify: `backend/routers/ladder.py`
- Modify: `backend/tests/test_learner_state.py`
- Modify: `frontend/src/api/client.js`
- Modify: `frontend/src/components/ladder/CardEditor.jsx`
- Create: `frontend/src/components/ladder/CoachPanel.jsx`
- Modify: `frontend/src/pages/LadderPage.jsx`
- Modify: `frontend/tests/ladderPage.test.mjs`
- Modify: `learning_workbench/mylm/README.md`

**Interfaces:**
- Produces: `learner_state.write_card(part_id, text, milestone, mylm_dir=None)` returning `{card, card_meta}`.
- Produces: `PUT /api/ladder/parts/{part_id}/card` with body `{text: string}`.
- Produces: `saveLadderCard(partId, text)` and `CoachPanel({ part, hasCard })`.
- `part_detail` includes the currently saved `card` so revisiting a part restores it.

- [ ] **Step 1: Write failing persistence and UI tests**

Backend tests use a temporary `mylm` directory:

```python
saved = learner_state.write_card("h22", "我以为 backward 会改参数。\n实际只写梯度。\n所以还要 step。", "M5", self.root)
state = learner_state.read_part_state(self.root)["h22"]
self.assertEqual(state["status"], "card_only")
self.assertEqual(state["card_meta"]["milestone"], "M5")
self.assertIn("所以还要 step", state["card"])
```

Test blank text and invalid part IDs raise `ValueError`; verify saved metadata includes `part`, `milestone`, `at`, and `skipped: false`.

Frontend tests assert the card editor has a save action, displays its saved state, and the coach panel exposes diagnose and quiz actions only under the correct conditions. Checkpoint parts expose teachback; ordinary parts do not.

- [ ] **Step 2: Run focused tests and verify failure**

Run:

```bash
cd backend && python3 -m unittest tests.test_learner_state -v
cd ../frontend && node --test tests/ladderPage.test.mjs
```

Expected: `write_card` and the new UI controls are missing.

- [ ] **Step 3: Implement atomic local card saving and coach UI**

Validate `part_id` against `PART_IDS`, strip and require nonempty text, cap input at 4000 characters, create only the known `cards/` directory, and replace a temporary file atomically. Write the existing frontmatter shape and return the saved body and metadata.

Add a Pydantic `CardRequest`, call `ladder.part_detail` to validate the part and obtain its milestone, and return the saved card. Add `saveLadderCard` through the existing `postJSON` helper style but using PUT.

`CardEditor` receives an async `onSave`; it shows saving, saved, and error states without clearing the draft. `PartDetail` initializes and fetches existing card text, then supplies the save callback.

`CoachPanel` uses existing `postCoach`:
- diagnose requires nonempty error text and accepts optional current code;
- quiz is enabled only when a saved card exists;
- teachback appears only for `checkpoint: true`;
- render returned Markdown and actual errors; never insert a canned AI answer.

Update the README with save behavior and h22 instructions, including the deliberately unfilled `train_batch` and the real artifacts it produces.

- [ ] **Step 4: Run persistence, coach, and frontend tests**

Run:

```bash
cd backend && python3 -m unittest tests.test_learner_state tests.test_ladder tests.test_ladder_coach -v
cd ../frontend && node --test tests/ladderPage.test.mjs && npm run build
```

Expected: cards survive rereading, coach request contracts remain unchanged, and all UI tests pass.

---

### Task 4: Bring h01–h05 up to the same evidence standard

**Files:**
- Modify: `learning_workbench/mylm/run_part.py`
- Modify: `learning_workbench/mylm/test_run_part.py`
- Modify: `frontend/src/components/ladder/PartEvidence.jsx`
- Modify: `frontend/tests/ladderPage.test.mjs`
- Modify: `docs/continuous-learning.md`
- Modify: `learning_workbench/mylm/README.md`

**Interfaces:**
- Consumes: existing h01–h05 checks and shared prediction/card/coach UI.
- Produces: artifact-specific real `vocab_entries`, `special_ids`, `sample_text`, `encoded`, and `decoded` fields where relevant.
- h04/h05 continue to use actual test counts rather than adding a cosmetic diagram.

- [ ] **Step 1: Write failing real-evidence tests**

Use controlled vocabularies and tokenizer doubles so tests do not depend on learner progress:

```python
with mock.patch.object(run_part.tokenizer, "build_vocab", return_value=FULL_VOCAB), \
     mock.patch.object(run_part.tokenizer.Tokenizer, "encode", return_value=[0, 1, 2]), \
     mock.patch.object(run_part.tokenizer.Tokenizer, "decode", return_value="我在学"):
    result = run_part._check_h03()
self.assertEqual(result["checks"]["encoded"], [0, 1, 2])
self.assertEqual(result["checks"]["decoded"], "我在学")
```

Require h01 vocabulary entries to reflect the actual returned map and h02 special IDs to reflect the actual special-token IDs. Frontend tests verify h01–h03 render those exact artifact values and h04/h05 render real test counts.

- [ ] **Step 2: Run tests and verify missing evidence**

Run:

```bash
cd learning_workbench && python3 -m unittest mylm.test_run_part -v
cd ../frontend && node --test tests/ladderPage.test.mjs
```

Expected: new evidence fields and views fail without changing existing completion semantics.

- [ ] **Step 3: Add only useful M1 evidence**

Enrich existing check dictionaries without changing any `ok` formula:
- h01: sorted real character/ID entries and vocabulary size;
- h02: actual `<unk>`/`<eot>` IDs and coverage evidence;
- h03: original sample, encoded IDs, and decoded text;
- h04/h05: retain actual suite counts and failures.

Extend `PartEvidence` with compact vocabulary, special-token, and encode/decode views. Do not add a diagram to h04/h05 merely for uniformity; their green test evidence is already the meaningful feedback.

Update documentation to say h01–h05 and h22 are complete samples, while h06–h21 and h23–h30 remain unfinished. Document that prediction, card saving, and coach actions are shared across completed parts.

- [ ] **Step 4: Run complete project verification**

Run:

```bash
cd learning_workbench && python3 -m unittest discover -s tests -v && python3 -m unittest mylm.test_run_part mylm.test_train mylm.test_tokenizer -v
cd ../backend && python3 -m unittest discover -s tests -v
cd ../frontend && node --test tests/*.test.mjs && npm run lint && npm run build
```

Expected: all existing and new tests pass, lint passes, and the production build succeeds. If unrelated pre-existing failures appear, record them separately rather than weakening tests.

- [ ] **Step 5: Exercise the user-facing h22 and M1 scenarios**

Start the normal app with `bash start.sh`; verify `/ladder/h22` and `/ladder/h01` through `/ladder/h05` against the running backend. Confirm the real unfilled h22 command produces an honest failed artifact, the test-supplied completed loop produces a green artifact only in a temporary test directory, prediction flags appear in the displayed command, cards persist after route changes, and coach failures remain non-destructive.

Inspect `git status --short` and remove only generated artifacts or logs created by this verification. Do not delete the learner's pre-existing artifacts, cards, cache changes, or unrelated files.
