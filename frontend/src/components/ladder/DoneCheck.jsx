function formatValue(value) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function verdict(artifact) {
  if (artifact.skipped) return "已跳过（留了原因）";
  return artifact.ok ? "已通过" : "未通过";
}

const EVIDENCE_KEYS = new Set([
  "history", "input_ids", "target_ids", "parameter_max_change", "gradient_norm",
  "vocab_entries", "special_ids", "sample_text", "encoded", "decoded",
]);

export default function DoneCheck({ part, artifact }) {
  const checks = part?.done?.checks || [];
  const machine = artifact && artifact.checks && typeof artifact.checks === "object"
    ? Object.entries(artifact.checks).filter(([key]) => !EVIDENCE_KEYS.has(key))
    : [];
  return <section className="ladder-part__done">
    <h3>完成判据</h3>
    {checks.length > 0 && <ul>{checks.map((item, index) => <li key={`${index}-${item}`}>{item}</li>)}</ul>}
    {artifact
      ? <>
        <p className="ladder-part__verdict">产物显示{verdict(artifact)}。</p>
        {artifact.note && <p className="ladder-part__note">你的说明：{artifact.note}</p>}
        {machine.length > 0 && <dl className="ladder-part__checks">
          {machine.map(([key, value]) => <div key={key}>
            <dt>{key}</dt>
            <dd>{formatValue(value)}</dd>
          </div>)}
        </dl>}
      </>
      : <p>还没有产物：运行上面的命令后会在这里出现。</p>}
  </section>;
}
