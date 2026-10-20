export function initialActionLearning(cache = {}, actionCount) {
  const saved = cache.learning || {};
  const candidate = saved.actionIndex ?? cache.autopilotIdx ?? 0;
  return {
    ...saved,
    actionIndex: Math.max(0, Math.min(Number.isInteger(candidate) ? candidate : 0, actionCount > 0 ? actionCount - 1 : Infinity)),
    answers: saved.answers || {},
    notes: saved.notes || {},
    completedActions: saved.completedActions || [],
  };
}

export function actionRefinement(refinement, index, action) {
  const entry = refinement?.actions?.[index];
  return entry?.action === action?.action ? entry : null;
}

export function actionChatContext(bookId, stepId, contentVersion, learning) {
  if (contentVersion !== 3) return {};
  return { book_id: bookId, step_id: stepId, action_index: learning.actionIndex, content_version: 3, learning_state: learning };
}

export function updateActionLearning(previous, patch, now = new Date().toISOString()) {
  const fieldUpdatedAt = {};
  for (const field of ['notes', 'answers']) {
    fieldUpdatedAt[field] = Object.fromEntries(Object.keys(previous[field] || {}).map((key) =>
      [key, previous.fieldUpdatedAt?.[field]?.[key] || previous.updatedAt || '1970-01-01T00:00:00Z']
    ));
    for (const key of Object.keys(patch[field] || {})) fieldUpdatedAt[field][key] = now;
  }
  return { ...previous, ...patch, notes: { ...previous.notes, ...patch.notes },
    answers: { ...previous.answers, ...patch.answers }, fieldUpdatedAt, updatedAt: now };
}

export function mergeActionLearning(server = {}, local = {}) {
  const time = (value) => Date.parse(value) || 0;
  const merged = time(local.updatedAt) > time(server.updatedAt) ? { ...server, ...local } : { ...local, ...server };
  const fieldUpdatedAt = {};
  for (const field of ['notes', 'answers']) {
    if (!(field in server) && !(field in local)) continue;
    const before = server[field] || {}, after = local[field] || {};
    merged[field] = {}; fieldUpdatedAt[field] = {};
    for (const key of new Set([...Object.keys(before), ...Object.keys(after)])) {
      const serverTime = server.fieldUpdatedAt?.[field]?.[key] || server.updatedAt || '';
      const localTime = local.fieldUpdatedAt?.[field]?.[key] || local.updatedAt || '';
      const useLocal = key in after && (!(key in before) || time(localTime) > time(serverTime));
      merged[field][key] = useLocal ? after[key] : before[key];
      fieldUpdatedAt[field][key] = useLocal ? localTime : serverTime;
    }
  }
  if (server.fieldUpdatedAt || local.fieldUpdatedAt) merged.fieldUpdatedAt = fieldUpdatedAt;
  if (server.completedActions || local.completedActions) merged.completedActions = [...new Set([...(server.completedActions || []), ...(local.completedActions || [])])];
  return merged;
}
