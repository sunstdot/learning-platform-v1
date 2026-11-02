import { useId, useState } from "react";

const TEMPLATE = "我以为……\n实际……\n所以……";

export default function CardEditor({ part, value, onChange, onSave }) {
  const id = useId();
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");

  async function save() {
    setStatus("saving");
    setError("");
    try {
      await onSave?.(value);
      setStatus("saved");
    } catch (err) {
      setStatus("idle");
      setError(err.message);
    }
  }

  return <section className="ladder-part__card">
    <h3>一句话卡片</h3>
    <p className="ladder-part__muted">保存到 cards/{part?.id}.md，下次回来和 AI 回忆题都会使用它。</p>
    <label htmlFor={`${id}-card`}>你的卡片</label>
    <textarea
      id={`${id}-card`}
      value={value || ""}
      placeholder="我以为……实际……所以……"
      onChange={(event) => { onChange?.(event.target.value); setStatus("idle"); }}
    />
    <pre><code>{TEMPLATE}</code></pre>
    <button type="button" onClick={save} disabled={status === "saving" || !value?.trim()}>
      {status === "saving" ? "正在保存…" : "保存卡片"}
    </button>
    {status === "saved" && <p role="status">已保存到 cards/{part?.id}.md。</p>}
    {error && <p role="alert">{error}</p>}
  </section>;
}
