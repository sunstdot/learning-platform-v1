export function markStepCovered(state = {}, stepId) {
  return {
    ...state,
    covered: { ...(state.covered || {}), [stepId]: true },
  };
}

export function unmarkStepCovered(state = {}, stepId) {
  const covered = { ...(state.covered || {}) };
  delete covered[stepId];
  return { ...state, covered };
}

function taughtCodeDefinitions(detail, ai) {
  const texts = [
    ...(detail.action_steps || []).map((item) => item.detail || ""),
    ...Object.values(ai.autopilot || {}).filter((value) => typeof value === "string"),
  ];
  const definitions = new Set();
  for (const text of texts) {
    for (const block of text.matchAll(/```(?:python|py)\s*\n([\s\S]*?)```/g)) {
      for (const line of block[1].split("\n")) {
        const match = line.match(/^(?:async )?def ([A-Za-z_]\w*\([^\n]*?\))\s*:/);
        if (match) definitions.add(match[1].slice(0, 120));
      }
    }
  }
  return [...definitions].slice(0, 16);
}

export function buildLearningContext(steps, currentStepId, state = {}, detailCache = {}, aiCache = {}) {
  const currentIndex = steps.findIndex((step) => step.step_id === currentStepId);
  if (currentIndex < 0) return [];

  const confirmedIndex = steps.findIndex((step) => step.step_id === state.coveredThroughStepId);
  return steps.slice(0, currentIndex).flatMap((step, index) => {
    if (index > confirmedIndex && !state.covered?.[step.step_id]) return [];

    const recent = currentIndex - index <= 3;
    const detail = detailCache[step.step_id] || {};
    const ai = aiCache[step.step_id] || {};
    const actions = detail.action_steps || [];
    const concepts = (detail.knowledge_map || []).map((item) => item.name).filter(Boolean);
    const questions = recent ? (ai.chat || [])
      .filter((message) => message.role === "user")
      .slice(-2)
      .map((message) => message.content?.slice(0, 120))
      .filter(Boolean) : [];

    return [{
      step_id: step.step_id,
      title: step.title,
      status: "covered",
      concepts: (concepts.length ? concepts : step.key_concepts || []).slice(0, recent ? 6 : 4),
      taught_points: recent ? (detail.knowledge_map || [])
        .map((item) => item.quick_explain?.slice(0, 180))
        .filter(Boolean)
        .slice(0, 2) : [],
      taught_actions: recent ? actions.map((item) => item.action).filter(Boolean).slice(0, 5) : [],
      explained_actions: recent ? Object.keys(ai.autopilot || {})
        .filter((key) => ai.autopilot[key] && !String(ai.autopilot[key]).startsWith("加载失败"))
        .map((key) => actions[Number(key)]?.action)
        .filter(Boolean)
        .slice(0, 5) : [],
      code_definitions: recent ? taughtCodeDefinitions(detail, ai) : [],
      artifact: step.deliverable || "",
      past_questions: questions,
    }];
  });
}
