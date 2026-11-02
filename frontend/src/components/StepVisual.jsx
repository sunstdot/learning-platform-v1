import LearningVisual from "./LearningVisual";
import TodoCard from "./TodoCard";

// 只在 Task 7 阶段做一次过渡映射；Task 8 之后 LearningVisual 自己按 kind 查表。
const KIND_TO_TYPE = {
  shape_transform: "tensor",
  data_flow: "pipeline",
  state_compare: "training",
  param_sweep: "optimization",
  sequence_step: "attention",
  curve: "evaluation",
  metrics: "classification",
  tokens: "tokens",
};

const REQUIRED_PARAMS = {
  shape_transform: ["shapes"],
  data_flow: ["stages"],
  state_compare: ["steps"],
  param_sweep: ["param", "range"],
  sequence_step: ["sequence"],
  curve: ["series"],
  metrics: ["labels"],
  tokens: ["text"],
};

function missingParams(kind, params) {
  return (REQUIRED_PARAMS[kind] || []).filter((key) => !(params || {})[key]);
}

export default function StepVisual({ visual, todo }) {
  if (!visual) {
    return <TodoCard form={todo?.form} reason={todo?.reason} suggestion={todo?.suggestion} />;
  }
  const type = KIND_TO_TYPE[visual.kind];
  const missing = missingParams(visual.kind, visual.params);
  if (!type || missing.length) {
    return (
      <TodoCard
        form={todo?.form}
        reason={`可视化未生成：${!type ? `未知的演示类型 ${visual.kind}` : `缺少参数 ${missing.join("、")}`}`}
        suggestion={todo?.suggestion || visual.title}
      />
    );
  }
  return <LearningVisual visualization={{ type, title: visual.title, params: visual.params }} />;
}
