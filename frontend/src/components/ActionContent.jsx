import { useEffect, useId, useRef, useState } from "react";
import { Alert, Button, Input, Radio } from "antd";
import { RobotOutlined } from "@ant-design/icons";
import { chatWithModel } from "../api/client";
import MarkdownContent from "./MarkdownContent";
import LearningVisual from "./LearningVisual";
import SectionDiagram from "./SectionDiagram";
import StepVisual from "./StepVisual";
import BookLocator from "./BookLocator";
import "./ActionRefinement.css";

const has = (object, key) => Boolean(object) && Object.prototype.hasOwnProperty.call(object, key);

// 一个小节的线性动线：前置提醒 → 正文 → 演示或 TODO → 原书定位 → 新概念 → 观察 → 检查题 → 笔记。
// 全部常驻可见，整页不存在任何点击才出现的段落。
// 兼容两代数据：v4 扁平小节有 body / visual / todo / quote / new_concepts / verify；
// 旧 v3 小节只有 concise / illustration / visualization / expected / check / source_refs。
export default function ActionContent({ action, index, refinement, bookId, stepTitle, stepObjective,
  learning, onLearningUpdate, savedExplanation, correctedExplanation, onExplanationUpdate, chatContext }) {
  const [explaining, setExplaining] = useState(false);
  const [explainError, setExplainError] = useState("");
  const alive = useRef(true);
  const id = useId();
  const key = String(index);

  const v4 = has(refinement, "body") || has(refinement, "todo") || has(refinement, "verify");
  // 旧 v3 小节既没有 body 也没有 todo/verify：它们只有 concise 转述，操作步骤在 detail 里，必须继续显示。
  // v4 小节的内容由 body + quote 承载，detail 不再整段渲染。legacy 必须由 v4 取反，
  // 否则只有 todo 没有 body 的小节会同时命中两条分支。
  const legacy = !v4;
  const body = refinement?.body || refinement?.concise || "";
  const detail = refinement?.detail_override || action.detail || "";
  const check = refinement?.verify || refinement?.check || null;
  const observable = refinement?.observable || refinement?.expected || "";
  const answer = learning.answers?.[key];
  const explanation = refinement ? correctedExplanation : savedExplanation;

  useEffect(() => {
    alive.current = true;
    return () => { alive.current = false; };
  }, []);

  async function explain() {
    if (explaining) return;
    onLearningUpdate({ actionIndex: index });
    setExplaining(true);
    setExplainError("");
    try {
      const result = await chatWithModel(
        `请用150至250字补充一个当前机制的小例子，沿用前文术语和现有代码，不重复正文或生活类比。说明输入、一次变化和观察结果；不要重新讲一整课或重写完整工程。\n\n当前小节：${action.action}\n当前正文：${body}`,
        stepTitle, stepObjective, [],
        { ...chatContext, ...(chatContext?.content_version === 3 ? { action_index: index, learning_state: { ...learning, actionIndex: index } } : {}) },
      );
      if (alive.current) onExplanationUpdate(index, result.answer);
    } catch (error) {
      if (alive.current) setExplainError(error.message);
    } finally {
      if (alive.current) setExplaining(false);
    }
  }

  return <>
    {refinement && <div className="action-refinement">
      {refinement.recall?.length > 0 && <div className="action-refinement__recall">
        {refinement.recall.map((item, itemIndex) => <p key={item.id || itemIndex}>{item.line}</p>)}
      </div>}
      {body && <div className="ap-step-card__detail"><MarkdownContent content={body} /></div>}
      {legacy && detail && <section className="action-refinement__instructions">
        <h4>本节操作与完整代码</h4>
        <MarkdownContent content={detail} />
      </section>}
      {v4
        ? <StepVisual visual={refinement.visual} todo={refinement.todo} />
        : <>{refinement.illustration && <SectionDiagram diagram={refinement.illustration} />}
          {refinement.visualization && <LearningVisual visualization={refinement.visualization} />}</>}
      {refinement.quote && <BookLocator bookId={bookId} quote={refinement.quote} />}
      {refinement.new_concepts?.length > 0 && <div className="action-refinement__concepts">
        {refinement.new_concepts.map((concept) => <section key={concept.id}>
          <strong>{concept.name}</strong>
          <p>{concept.plain}</p>
        </section>)}
      </div>}
      {observable && <div className="action-refinement__expected"><strong>观察什么</strong><MarkdownContent content={observable} /></div>}
      {check?.options?.length > 0 && <div className="action-refinement__check">
        <strong id={`${id}-check`}>{check.question}</strong>
        <Radio.Group aria-labelledby={`${id}-check`} value={answer} onChange={(event) => onLearningUpdate({ actionIndex: index, answers: { [key]: event.target.value } })}>
          {check.options.map((option, optionIndex) => <Radio key={optionIndex} value={optionIndex}>{option}</Radio>)}
        </Radio.Group>
        <div aria-live="polite" className="action-refinement__expected">
          <strong>答案：{check.options[check.answer]}</strong>
          <MarkdownContent content={check.explanation} />
        </div>
      </div>}
      <div className="action-refinement__note">
        <label htmlFor={`${id}-note`}>本小节的观察与疑问</label>
        <Input.TextArea id={`${id}-note`} value={learning.notes?.[key] || ""} onChange={(event) => onLearningUpdate({ actionIndex: index, notes: { [key]: event.target.value } })} autoSize={{ minRows: 2, maxRows: 8 }} placeholder="记下实际观察、自己的解释或还没弄懂的地方" />
        <span className="action-refinement__muted">笔记、回答和当前位置自动保存；已读不代表掌握。</span>
      </div>
    </div>}
    {!refinement && detail && <div className="ap-step-card__detail"><MarkdownContent content={detail} /></div>}
    <div className="ap-step-card__ai">
      {explanation && <div className="ap-ai-box"><MarkdownContent content={explanation} /></div>}
      {!explanation && <Button icon={<RobotOutlined />} loading={explaining} onClick={explain} className="ap-explain-btn">{explainError ? "重试补充例子" : refinement ? "再举一个小例子" : "AI 详细讲解"}</Button>}
      {explainError && <Alert type="error" showIcon title="暂时无法获取讲解" description={explainError} />}
    </div>
  </>;
}
