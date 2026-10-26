export default function DoneCheck({ part, artifact }) {
  const checks = part?.done?.checks || [];
  return <section className="ladder-part__done">
    <h3>完成判据</h3>
    {checks.length > 0 && <ul>{checks.map((item, index) => <li key={`${index}-${item}`}>{item}</li>)}</ul>}
    {artifact
      ? <p>{artifact.ok ? "产物显示已通过。" : "产物显示未通过。"}</p>
      : <p>还没有产物：运行上面的命令后会在这里出现。</p>}
  </section>;
}
