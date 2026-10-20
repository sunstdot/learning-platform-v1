import test from 'node:test';
import assert from 'node:assert/strict';
import { initialActionLearning, actionChatContext, actionRefinement, updateActionLearning, mergeActionLearning } from '../src/utils/actionLearning.js';

test('original autopilot index is restored while detail is still loading', () => {
  assert.equal(initialActionLearning({ autopilotIdx: 7 }).actionIndex, 7);
  assert.equal(initialActionLearning({ autopilotIdx: 7 }, 12).actionIndex, 7);
});
test('per-action progress takes precedence and out-of-range indices are clamped', () => {
  const state = initialActionLearning({ autopilotIdx: 7, learning: { actionIndex: 4, notes: { 4: 'observation' }, answers: { 4: 0 } } }, 3);
  assert.equal(state.actionIndex, 2);
  assert.equal(state.notes[4], 'observation');
  assert.equal(state.answers[4], 0);
});
test('refinement is not attached to an unrelated original action title', () => {
  const refinement = { actions: [{ action: 'same title', concise: 'help' }] };
  assert.equal(actionRefinement(refinement, 0, { action: 'different title' }), null);
  assert.equal(actionRefinement(refinement, 0, { action: 'same title' }).concise, 'help');
});
test('v3 chat carries current original action and evidence, without a v2 session ID', () => {
  const learning = { actionIndex: 7, notes: { 7: 'uncertain' } };
  assert.deepEqual(actionChatContext('book', 'step_17', 3, learning), { book_id: 'book', step_id: 'step_17', action_index: 7, content_version: 3, learning_state: learning });
  assert.deepEqual(actionChatContext('other', 'step_1', undefined, learning), {});
});

test('two pages preserve independent observations and do not resave a stale field as new', () => {
  const initial = { notes: { 0: 'old' }, answers: { 0: 0 }, updatedAt: '2026-10-08T10:00:00Z', completedActions: [] };
  const first = updateActionLearning(initial, { notes: { 0: 'new' }, answers: { 0: 1 }, completedActions: [0] }, '2026-10-08T12:00:00Z');
  const second = updateActionLearning(initial, { notes: { 1: 'another section' }, answers: { 1: 2 }, completedActions: [1] }, '2026-10-08T13:00:00Z');
  const merged = mergeActionLearning(first, second);
  assert.deepEqual(merged.notes, { 0: 'new', 1: 'another section' });
  assert.deepEqual(merged.answers, { 0: 1, 1: 2 });
  assert.deepEqual(merged.completedActions, [0, 1]);
  assert.equal(second.fieldUpdatedAt.notes[0], initial.updatedAt);
});
