function shellQuote(value) {
  return `'${String(value).replaceAll("'", `'"'"'`)}'`;
}

export default function RunGuide({ part, prediction }) {
  const base = part?.run?.command || "";
  const reason = prediction?.reason?.trim() || "";
  const hasPrediction = Number.isInteger(prediction?.choice) && reason.length > 0;
  const command = hasPrediction
    ? `${base} --choice ${prediction.choice} --note ${shellQuote(reason)}`
    : base;
  return <section className="ladder-part__run">
    <h3>跑什么</h3>
    {command && <pre><code>{command}</code></pre>}
    {part?.predict && <p className="ladder-part__muted">
      {hasPrediction ? "已把这次预测带进命令，运行后会保存到产物。" : "先完成上面的预测和理由，命令会自动带上它们。"}
    </p>}
    {part?.run?.expect && <p>看什么：{part.run.expect}</p>}
    <h3>对答案</h3>
    {part?.compare && <pre><code>{part.compare}</code></pre>}
  </section>;
}
