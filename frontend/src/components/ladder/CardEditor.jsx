import { useId } from "react";

const TEMPLATE = "我以为……\n实际……\n所以……";

export default function CardEditor({ part, value, onChange, saved }) {
  const id = useId();
  return <section className="ladder-part__card">
    <h3>一句话卡片</h3>
    <label htmlFor={`${id}-card`}>你的卡片</label>
    <textarea
      id={`${id}-card`}
      value={value || ""}
      placeholder={TEMPLATE}
      onChange={(event) => onChange?.(event.target.value)}
    />
    <pre><code>{TEMPLATE}</code></pre>
    <p className="ladder-part__muted">
      写到 cards/{part?.id}.md，格式见 mylm/README。{saved ? "已保存。" : ""}
    </p>
  </section>;
}
