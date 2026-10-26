export default function RunGuide({ part }) {
  return <section className="ladder-part__run">
    <h3>跑什么</h3>
    {part?.run?.command && <pre><code>{part.run.command}</code></pre>}
    {part?.run?.expect && <p>看什么：{part.run.expect}</p>}
    <h3>对答案</h3>
    {part?.compare && <pre><code>{part.compare}</code></pre>}
  </section>;
}
