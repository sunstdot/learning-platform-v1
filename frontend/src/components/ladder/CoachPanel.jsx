import { useState } from "react";
import { postCoach } from "../../api/client";
import MarkdownContent from "../MarkdownContent";

export default function CoachPanel({ part, hasCard }) {
  const [errorText, setErrorText] = useState("");
  const [code, setCode] = useState("");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState("");
  const [error, setError] = useState("");

  async function ask(action) {
    setLoading(action);
    setError("");
    setAnswer("");
    try {
      const result = await postCoach(action, part.id, { error: errorText, code });
      setAnswer(result.answer || "");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading("");
    }
  }

  return <section className="ladder-part__coach-panel">
    <h3>AI 教练</h3>
    <label htmlFor={`coach-error-${part.id}`}>卡住了：贴上报错</label>
    <textarea
      id={`coach-error-${part.id}`}
      value={errorText}
      onChange={(event) => setErrorText(event.target.value)}
      placeholder="只贴当前报错；AI 会给一个最小修改和验证方式。"
    />
    <label htmlFor={`coach-code-${part.id}`}>当前代码（可选）</label>
    <textarea
      id={`coach-code-${part.id}`}
      value={code}
      onChange={(event) => setCode(event.target.value)}
      placeholder="贴上与报错有关的代码，不必贴整个工程。"
    />
    <div className="ladder-part__coach-actions">
      <button type="button" disabled={!errorText.trim() || Boolean(loading)} onClick={() => ask("diagnose")}>
        {loading === "diagnose" ? "正在诊断…" : "诊断这次报错"}
      </button>
      <button type="button" disabled={!hasCard || Boolean(loading)} onClick={() => ask("quiz")}>
        {loading === "quiz" ? "正在出题…" : "用我的卡片出回忆题"}
      </button>
      {part.checkpoint && <button type="button" disabled={!hasCard || Boolean(loading)} onClick={() => ask("teachback")}>
        {loading === "teachback" ? "正在检查…" : "帮我检查里程碑复述"}
      </button>}
    </div>
    {!hasCard && <p className="ladder-part__muted">先保存这一件的卡片，再让 AI 根据你的话出回忆题。</p>}
    {error && <p role="alert">{error}</p>}
    {answer && <div className="ladder-part__coach-answer"><MarkdownContent content={answer} /></div>}
  </section>;
}
