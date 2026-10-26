export default function ScaffoldEditor({ part }) {
  const files = part?.files || [];
  const summary = [
    files.length ? `文件：${files.join("、")}` : "",
    part?.write_lines ? `约 ${part.write_lines} 行` : "",
  ].filter(Boolean).join("；");
  return <section className="ladder-part__scaffold">
    <h3>你写这几行</h3>
    {summary && <p>{summary}。</p>}
    {part?.scaffold && <p>{part.scaffold}</p>}
  </section>;
}
