export default function GrowthAlbum({ prompt, shots = [], failed }) {
  const ordered = [...shots].sort((a, b) => String(a.part).localeCompare(String(b.part)));
  return <section className="ladder__album">
    <h2>成长相册</h2>
    <p>固定提示词：{prompt}</p>
    {ordered.length === 0
      ? <>
        <p>还没有快照。h08 跑完后会有第一张：未训练模型的输出。</p>
        {failed && <p role="status">相册读取失败，稍后重试</p>}
      </>
      : <ol>{ordered.map((shot) => <li key={shot.part}>
        <strong>{shot.part}</strong>
        <pre><code>{shot.text}</code></pre>
      </li>)}</ol>}
  </section>;
}
