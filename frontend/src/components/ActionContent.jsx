import { useEffect, useId, useRef, useState } from "react";
import { Alert, Button, Input, Radio, Spin } from "antd";
import { BookOutlined, DownloadOutlined, RobotOutlined } from "@ant-design/icons";
import { chatWithModel, getCurriculumSource, getWorkbenchURL } from "../api/client";
import MarkdownContent from "./MarkdownContent";
import LearningVisual from "./LearningVisual";
import SectionDiagram from "./SectionDiagram";
import "./ActionRefinement.css";

function SourceExcerpt({ bookId, reference }) {
  const [result, setResult] = useState({ loading: true });
  const [attempt, setAttempt] = useState(0);
  const chunkId = reference.chunk_id;

  useEffect(() => {
    let active = true;
    getCurriculumSource(bookId, chunkId).then(
      (source) => { if (active) setResult({ source }); },
      (error) => { if (active) setResult({ error: error.message }); },
    );
    return () => { active = false; };
  }, [bookId, chunkId, attempt]);

  return <section className="action-refinement__source">
    <h4><BookOutlined /> 原书：{reference.title}</h4>
    {result.loading && <div role="status"><Spin size="small" /> 正在加载原书内容…</div>}
    {result.error && <Alert type="error" title="原书内容加载失败" description={result.error} action={<Button onClick={() => { setResult({ loading: true }); setAttempt((value) => value + 1); }}>重试</Button>} />}
    {result.source && <MarkdownContent content={result.source.content} />}
    {(result.source?.url || reference.url) && <a href={result.source?.url || reference.url} target="_blank" rel="noreferrer">在原书中查看完整上下文</a>}
  </section>;
}

export default function ActionContent({ action, index, refinement, bookId, stepTitle, stepObjective,
  learning, onLearningUpdate, savedExplanation, correctedExplanation, onExplanationUpdate, chatContext }) {
  const [explaining, setExplaining] = useState(false);
  const [explainError, setExplainError] = useState("");
  const alive = useRef(true);
  const id = useId();
  const key = String(index);
  const check = refinement?.check;
  const answer = learning.answers?.[key];
  const detail = refinement?.detail_override || action.detail;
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
        `请用150至250字补充一个当前机制的小例子，沿用前文术语和现有代码，不重复正文或生活类比。说明输入、一次变化和观察结果；不要重新讲一整课或重写完整工程。\n\n当前小节：${action.action}\n${refinement?.concise || ""}\n当前正文：${detail || ""}`,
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
    {refinement?.concise && <div className="ap-step-card__detail"><MarkdownContent content={refinement.concise} /></div>}
    {!refinement && detail && <div className="ap-step-card__detail"><MarkdownContent content={detail} /></div>}
    {refinement && <div className="action-refinement">
      <SectionDiagram diagram={refinement.illustration} />
      {refinement.visualization && <LearningVisual visualization={refinement.visualization} />}
      {detail && <section className="action-refinement__instructions"><h4>本节操作与完整代码</h4><MarkdownContent content={detail} /></section>}
      <div className="action-refinement__sources">
        {(refinement.source_refs || []).map((reference) => <SourceExcerpt key={`${bookId}:${reference.chunk_id}`} bookId={bookId} reference={reference} />)}
      </div>
      {refinement.expected && <div className="action-refinement__expected"><strong>观察什么</strong><MarkdownContent content={refinement.expected} /></div>}
      {refinement.workbench && <div className="action-refinement__workbench">
        <strong>补充实验</strong><p>{refinement.workbench.focus}</p>
        <pre><code>{refinement.workbench.command}</code></pre>
        <a href={getWorkbenchURL()} download><DownloadOutlined /> 下载同一份代码工程</a>
        <p className="action-refinement__muted">在解压目录按 README 安装后运行。小模型实验用于观察机制，不能替代本课原书模型、预训练权重或评估要求。</p>
      </div>}
      {check && <div className="action-refinement__check">
        <strong id={`${id}-check`}>{check.question}</strong>
        <Radio.Group aria-labelledby={`${id}-check`} value={answer} onChange={(event) => onLearningUpdate({ actionIndex: index, answers: { [key]: event.target.value } })}>
          {check.options.map((option, optionIndex) => <Radio key={optionIndex} value={optionIndex}>{option}</Radio>)}
        </Radio.Group>
        {answer !== undefined && <div aria-live="polite" className="action-refinement__expected"><strong>{answer === check.answer ? "判断一致" : "再对照一下"} · 参考答案：{check.options[check.answer]}</strong><MarkdownContent content={check.explanation} /></div>}
      </div>}
      <div className="action-refinement__note">
        <label htmlFor={`${id}-note`}>本小节的观察与疑问</label>
        <Input.TextArea id={`${id}-note`} value={learning.notes?.[key] || ""} onChange={(event) => onLearningUpdate({ actionIndex: index, notes: { [key]: event.target.value } })} autoSize={{ minRows: 2, maxRows: 8 }} placeholder="记下实际观察、自己的解释或还没弄懂的地方" />
        <span className="action-refinement__muted">笔记、回答和当前位置自动保存；已读不代表掌握。</span>
      </div>
    </div>}
    <div className="ap-step-card__ai">
      {explanation && <div className="ap-ai-box"><MarkdownContent content={explanation} /></div>}
      {!explanation && <Button icon={<RobotOutlined />} loading={explaining} onClick={explain} className="ap-explain-btn">{explainError ? "重试补充例子" : refinement ? "再举一个小例子" : "AI 详细讲解"}</Button>}
      {explainError && <Alert type="error" showIcon title="暂时无法获取讲解" description={explainError} />}
    </div>
  </>;
}
