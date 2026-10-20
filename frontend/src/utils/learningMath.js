export function softmax(logits, temperature = 1, topK = logits.length) {
  const kept = logits.map((value, index) => ({ value, index }))
    .sort((a, b) => b.value - a.value).slice(0, topK);
  const max = kept[0].value;
  const exps = logits.map((value, index) => kept.some((item) => item.index === index)
    ? Math.exp((value - max) / temperature) : 0);
  const total = exps.reduce((sum, value) => sum + value, 0);
  return exps.map((value) => value / total);
}

export function attentionWeights(scores, queryIndex, causal = true) {
  return softmax(scores.map((score, index) => causal && index > queryIndex ? -Infinity : score));
}

export function normalize(values) {
  const mean = values.reduce((sum, value) => sum + value, 0) / values.length;
  const variance = values.reduce((sum, value) => sum + (value - mean) ** 2, 0) / values.length;
  return values.map((value) => (value - mean) / Math.sqrt(variance + 1e-5));
}

// Same scalar example as lesson 4: loss = (w - 3)^2.
export function gradientExample(weight, learningRate) {
  const loss = (weight - 3) ** 2;
  const gradient = 2 * (weight - 3);
  const nextWeight = weight - learningRate * gradient;
  return { loss, gradient, nextWeight, nextLoss: (nextWeight - 3) ** 2 };
}

export function matmul(left, right) {
  return left.map((row) => right[0].map((_, column) =>
    row.reduce((sum, value, index) => sum + value * right[index][column], 0)
  ));
}

// One scalar AdamW update, matching torch.optim.AdamW's default betas and eps.
export function adamWExample(weight, gradient, state = { step: 0, m: 0, v: 0 }) {
  const step = state.step + 1;
  const m = 0.9 * state.m + 0.1 * gradient;
  const v = 0.999 * state.v + 0.001 * gradient ** 2;
  const nextWeight = weight * (1 - 0.1 * 0.01) - 0.1 * (m / (1 - 0.9 ** step)) / (Math.sqrt(v / (1 - 0.999 ** step)) + 1e-8);
  return { weight: nextWeight, state: { step, m, v } };
}
