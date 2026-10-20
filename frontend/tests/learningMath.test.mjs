import test from 'node:test';
import assert from 'node:assert/strict';
import { softmax, attentionWeights, normalize, gradientExample, matmul, adamWExample } from '../src/utils/learningMath.js';

test('softmax stays normalized for large logits and top-k sampling', () => {
  for (const temperature of [0.2, 1, 2]) {
    const probabilities = softmax([1002, 1001, 1000], temperature, 2);
    assert.ok(Math.abs(probabilities.reduce((a, b) => a + b, 0) - 1) < 1e-10);
    assert.equal(probabilities[2], 0);
    assert.ok(probabilities.every(Number.isFinite));
  }
  assert.ok(softmax([2, 1, 0], 0.2)[0] > softmax([2, 1, 0], 2)[0]);
});

test('causal attention gives future tokens zero weight even with enormous future scores', () => {
  const weights = attentionWeights([1, 2, 999, 998], 1, true);
  assert.equal(weights[2], 0);
  assert.equal(weights[3], 0);
  assert.ok(Math.abs(weights[0] + weights[1] - 1) < 1e-10);
  assert.ok(attentionWeights([1, 2, 9, 8], 1, false)[2] > 0);
});

test('normalization removes common scale and offset', () => {
  const original = normalize([1, 2, 3, 4]);
  const changed = normalize([13, 16, 19, 22]);
  assert.ok(original.every((v, i) => Math.abs(v - changed[i]) < 1e-4));
  assert.ok(Math.abs(original.reduce((a, b) => a + b, 0)) < 1e-10);
});

test('computing a gradient does not update a weight; explicit small step reduces loss', () => {
  const before = gradientExample(1, 0);
  const after = gradientExample(1, 0.1);
  assert.equal(before.nextWeight, 1);
  assert.equal(before.gradient, -4);
  assert.equal(after.nextWeight, 1.4);
  assert.ok(after.nextLoss < after.loss);
  assert.equal(gradientExample(1, 1.5).nextLoss > before.loss, true);
});

test('matrix multiplication combines inner dimensions and preserves row/output dimensions', () => {
  assert.deepEqual(matmul([[1, 2, 3], [4, 5, 6]], [[1, 0], [0, 1], [1, 1]]), [[4, 5], [10, 11]]);
});

test('AdamW example uses bias-corrected moments and decoupled weight decay', () => {
  const first = adamWExample(1, -4);
  assert.ok(Math.abs(first.weight - 1.09899999975) < 1e-10);
  assert.equal(first.state.step, 1);
  assert.ok(Math.abs(first.state.m + 0.4) < 1e-10);
  assert.ok(Math.abs(adamWExample(1, 0).weight - 0.999) < 1e-10);
  assert.equal(adamWExample(first.weight, 2 * (first.weight - 3), first.state).state.step, 2);
});
