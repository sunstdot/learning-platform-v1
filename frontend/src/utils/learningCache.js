import { mergeActionLearning } from './actionLearning.js';

const updatedAt = (learning) => Date.parse(learning?.updatedAt) || 0;

function mergeStepState(server = {}, local = {}) {
  const useLocal = !server.learning || updatedAt(local.learning) > updatedAt(server.learning);
  const merged = useLocal ? { ...server, ...local } : { ...local, ...server };
  if (server.autopilot || local.autopilot) {
    merged.autopilot = server.autopilotRevision ? server.autopilot : { ...server.autopilot, ...local.autopilot };
  }
  if (server.autopilotRevision && server.autopilotRevision !== local.autopilotRevision) {
    merged.autopilotRevision = server.autopilotRevision;
    merged.refinementExplanations = server.refinementExplanations || {};
    delete merged.stuck;
  }
  if (server.learning || local.learning) {
    merged.learning = mergeActionLearning(server.learning, local.learning);
  }
  return merged;
}

// Original action indices are stable in content v3. The retired v2 numbering is unrelated.
export function mergeLearningCache(fresh, local) {
  const installed = Object.values(fresh.plans || {}).filter((plan) => plan?.contentVersion === 3);
  const retired = (plan) => plan?.curriculumVersion === 2 && installed.some((course) =>
    course.bookId === plan.bookId && course.goal === plan.goal
  );
  const freshPlans = Object.fromEntries(Object.entries(fresh.plans || {}).filter(([, plan]) => !retired(plan)));
  const localPlans = Object.fromEntries(Object.entries(local?.plans || {}).filter(([, plan]) => !retired(plan)));
  const plans = { ...localPlans, ...freshPlans };

  for (const [key, plan] of Object.entries(freshPlans)) {
    const saved = localPlans[key];
    if (!saved || (plan.contentVersion === 3 && saved.curriculumVersion === 2)) continue;
    const aiCache = { ...plan.aiCache };
    for (const [stepId, cache] of Object.entries(saved.aiCache || {})) {
      aiCache[stepId] = mergeStepState(aiCache[stepId], cache);
    }
    plans[key] = {
      ...plan,
      aiCache,
      // Current authored actions, fixes and references come from the server/bundle.
      stepDetailCache: plan.contentVersion === 3
        ? plan.stepDetailCache
        : { ...plan.stepDetailCache, ...saved.stepDetailCache },
      currentStepId: plan.steps?.some((step) => step.step_id === saved.currentStepId)
        ? saved.currentStepId : plan.currentStepId,
    };
  }
  return { ...fresh, plans, activePlanKey: plans[local?.activePlanKey] ? local.activePlanKey : fresh.activePlanKey };
}

// The original AI explanations are large and already backed up on the server.
// Keep local storage available for the learner's evidence instead of duplicating the book.
export function localLearningSnapshot(plans, activePlanKey) {
  const compact = Object.fromEntries(Object.entries(plans).map(([key, plan]) => {
    if (plan?.contentVersion !== 3) return [key, plan];
    const result = { ...plan };
    delete result.stepDetailCache;
    result.aiCache = Object.fromEntries(Object.entries(plan.aiCache || {}).map(([stepId, state]) => {
      const saved = { ...state };
      delete saved.autopilot;
      delete saved.knowledge;
      return [stepId, saved];
    }));
    return [key, result];
  }));
  return { plans: compact, activePlanKey };
}
