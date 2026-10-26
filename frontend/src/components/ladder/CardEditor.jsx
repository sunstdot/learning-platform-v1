import { useId } from "react";

const TEMPLATE = "我以为……\n实际……\n所以……";

export default function CardEditor({ part, value, onChange }) {
  const id = useId();
  return <section className="ladder-part__card">
    <h3>一句话卡片</h3>
    <p className="ladder-part__muted">
      切换零件会清空这里的草稿，写完后请复制到 cards/{part?.id}.md。
    </p>
    <label htmlFor={`${id}-card`}>你的卡片</label>
    <textarea
      id={`${id}-card`}
      value={value || ""}
      placeholder="在这里写，然后复制到文件。"
      onChange={(event) => onChange?.(event.target.value)}
    />
    <pre><code>{TEMPLATE}</code></pre>
    <p className="ladder-part__muted">格式见 mylm/README。</p>
  </section>;
}
