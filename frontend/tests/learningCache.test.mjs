import test from 'node:test';
import assert from 'node:assert/strict';
import { mergeLearningCache, localLearningSnapshot } from '../src/utils/learningCache.js';

const original = { bookId: 'llm', goal: 'build', contentVersion: 3, contentRevision: 'new', currentStepId: 'step_17', steps: [{ step_id: 'step_1' }, { step_id: 'step_17' }], stepDetailCache: { step_17: { action_steps: [{ action: 'original action', detail: 'corrected code' }], refinement: { actions: [{ concise: 'new prose' }] } } }, aiCache: {} };
const fresh = () => ({ activePlanKey: 'original', plans: { original: structuredClone(original) } });

test('v3 restores original v1 action progress and AI cache without replacing authored fixes', () => {
  const local = { activePlanKey: 'original', plans: { original: { currentStepId: 'step_17', steps: [{ title: 'old' }], stepDetailCache: { step_17: { action_steps: [{ detail: 'old bug' }] } }, aiCache: { step_17: { mode: 'autopilot', autopilotIdx: 7, autopilot: { 7: 'preserved detailed explanation' }, exercise: { answer: 'my own explanation' } } } } } };
  const result = mergeLearningCache(fresh(), local).plans.original;
  assert.equal(result.stepDetailCache.step_17.action_steps[0].detail, 'corrected code');
  assert.equal(result.aiCache.step_17.autopilotIdx, 7);
  assert.equal(result.aiCache.step_17.mode, 'autopilot');
  assert.equal(result.aiCache.step_17.autopilot[7], 'preserved detailed explanation');
  assert.equal(result.aiCache.step_17.exercise.answer, 'my own explanation');
  assert.equal(result.contentRevision, 'new');
});

test('retired v2 IDs and their notes are not mapped into the original course', () => {
  const local = { activePlanKey: 'v2', plans: { v2: { bookId: 'llm', goal: 'build', curriculumVersion: 2, aiCache: { step_17: { learning: { note: 'a different lesson' } } } }, other: { bookId: 'another', goal: 'read', aiCache: { step_1: { exercise: { answer: 'keep' } } } } } };
  const result = mergeLearningCache(fresh(), local);
  assert.equal(result.plans.v2, undefined);
  assert.equal(result.activePlanKey, 'original');
  assert.equal(result.plans.original.aiCache.step_17, undefined);
  assert.equal(result.plans.other.aiCache.step_1.exercise.answer, 'keep');
});

test('v2 state under a reused plan key cannot contaminate original action indices', () => {
  const local = { plans: { original: { bookId: 'llm', goal: 'build', curriculumVersion: 2, aiCache: { step_17: { learning: { note: 'wrong numbering' } } } } } };
  assert.deepEqual(mergeLearningCache(fresh(), local).plans.original.aiCache, {});
});

test('newer server notes and answers win over an old browser snapshot', () => {
  const server = fresh();
  server.plans.original.aiCache.step_17 = { learning: { actionIndex: 8, notes: { 8: 'new' }, answers: { 8: 1 }, updatedAt: '2026-10-08T12:00:00Z' } };
  const local = { plans: { original: { aiCache: { step_17: { learning: { actionIndex: 7, notes: { 7: 'old' }, updatedAt: '2026-10-08T10:00:00Z' } } } } } };
  const merged = mergeLearningCache(server, local).plans.original.aiCache.step_17.learning;
  assert.equal(merged.actionIndex, 8);
  assert.deepEqual(merged.notes, { 7: 'old', 8: 'new' });
  assert.deepEqual(merged.answers, { 8: 1 });
});

test('new browser evidence is restored over bundled progress with no timestamp', () => {
  const server = fresh();
  server.plans.original.aiCache.step_17 = { learning: { notes: {} } };
  const local = { plans: { original: { aiCache: { step_17: { learning: { actionIndex: 4, notes: { 4: 'offline observation' }, updatedAt: '2026-10-08T12:00:00Z' } } } } } };
  assert.equal(mergeLearningCache(server, local).plans.original.aiCache.step_17.learning.notes[4], 'offline observation');
});

test('invalid current step cannot replace the restored original selection', () => {
  assert.equal(mergeLearningCache(fresh(), { plans: { original: { currentStepId: 'step_99' } } }).plans.original.currentStepId, 'step_17');
});

test('compact local snapshots preserve learner work without storing authored bodies and legacy long AI text', () => {
  const plans = fresh().plans;
  plans.original.aiCache.step_17 = { autopilot: { 0: 'large old text'.repeat(1000) }, mode: 'autopilot', autopilotIdx: 4, learning: { actionIndex: 4, notes: { 4: 'evidence' } }, exercise: { answer: 'my text' }, refinementExplanations: { 4: 'new answer' } };
  plans.other = { stepDetailCache: { step_1: 'keep other book behavior' } };
  const snapshot = localLearningSnapshot(plans, 'original');
  assert.equal(snapshot.plans.original.stepDetailCache, undefined);
  assert.equal(snapshot.plans.original.aiCache.step_17.autopilot, undefined);
  assert.equal(snapshot.plans.original.aiCache.step_17.learning.notes[4], 'evidence');
  assert.equal(snapshot.plans.original.aiCache.step_17.exercise.answer, 'my text');
  assert.equal(snapshot.plans.original.aiCache.step_17.refinementExplanations[4], 'new answer');
  assert.equal(snapshot.plans.other.stepDetailCache.step_1, 'keep other book behavior');
  assert.ok(plans.original.aiCache.step_17.autopilot, 'snapshot must not delete the in-memory original explanation');
});

test('a stale browser cannot restore retired long prose over the visual lesson', () => {
  const server = fresh();
  server.plans.original.aiCache.step_17 = { autopilotRevision: 'visual', autopilot: {6:'concise authored explanation'} };
  const local = { plans:{ original:{ aiCache:{ step_17:{ autopilot:{6:'old wall of text'},refinementExplanations:{6:'old generated essay'},stuck:'old cached essay',learning:{notes:{6:'my note'},updatedAt:'2026-10-08T12:00:00Z'} } } } } };
  const merged = mergeLearningCache(server,local).plans.original.aiCache.step_17;
  assert.equal(merged.autopilot[6],'concise authored explanation');
  assert.deepEqual(merged.refinementExplanations,{});
  assert.equal(merged.stuck,undefined);
  assert.equal(merged.learning.notes[6],'my note');
});
