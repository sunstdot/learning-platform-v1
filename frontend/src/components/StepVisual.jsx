import LearningVisual from "./LearningVisual";
import TodoCard from "./TodoCard";

// 与 backend/services/visual_specs.py 的 VISUAL_KINDS 一一对应：kind 的必填参数。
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

const hasOwn = (object, key) => Object.prototype.hasOwnProperty.call(object, key);

// 与后端一致：只看 key 是否存在（`VISUAL_KINDS[kind] - set(params)`），不看值的真假——空数组、0、空串都算已给。
function missingParams(kind, params) {
  const required = REQUIRED_PARAMS[kind] || [];
  const source = params && typeof params === "object" ? params : {};
  return required.filter((key) => !hasOwn(source, key));
}

export default function StepVisual({ visual, todo }) {
  if (!visual) {
    return <TodoCard form={todo?.form} reason={todo?.reason} suggestion={todo?.suggestion} />;
  }
  const missing = missingParams(visual.kind, visual.params);
  if (!hasOwn(REQUIRED_PARAMS, visual.kind) || missing.length) {
    return (
      <TodoCard
        form={todo?.form}
        reason={`可视化未生成：${!hasOwn(REQUIRED_PARAMS, visual.kind) ? `未知的演示类型 ${visual.kind}` : `缺少参数 ${missing.join("、")}`}`}
        suggestion={todo?.suggestion || visual.title}
      />
    );
  }
  // kind 原样透传，由 LearningVisual 自己完成 kind → 组件的映射。
  return <LearningVisual visualization={{ ...visual }} />;
}
