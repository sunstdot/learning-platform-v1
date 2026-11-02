import { useState } from "react";

function LossCurve({ history }) {
  const points = (history || []).filter((item) => Number.isFinite(item?.loss));
  if (!points.length) return null;
  const width = 640;
  const height = 180;
  const padding = 24;
  const losses = points.map((item) => item.loss);
  const min = Math.min(...losses);
  const max = Math.max(...losses);
  const range = max - min || 1;
  const coordinates = points.map((item, index) => {
    const x = padding + index / Math.max(points.length - 1, 1) * (width - padding * 2);
    const y = height - padding - (item.loss - min) / range * (height - padding * 2);
    return `${x},${y}`;
  }).join(" ");
  return <figure className="training-evidence__curve">
    <figcaption>真实 loss 曲线 · 最低 {min.toFixed(3)} · 最高 {max.toFixed(3)}</figcaption>
    <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`真实 loss 曲线，从 ${points[0].loss} 到 ${points.at(-1).loss}`}>
      <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} />
      <line x1={padding} y1={padding} x2={padding} y2={height - padding} />
      <polyline points={coordinates} />
    </svg>
  </figure>;
}

function TrainingEvidence({ checks }) {
  return <>
    <ol className="training-evidence__stages" aria-label="训练循环四步">
      <li>zero_grad<small>清除旧梯度</small></li>
      <li>forward / loss<small>预测并比较目标</small></li>
      <li>backward<small>写入本轮梯度</small></li>
      <li>step<small>更新模型参数</small></li>
    </ol>
    <div className="training-evidence__batch">
      <div><strong>输入 token</strong><code>{(checks.input_ids || []).join(" → ")}</code></div>
      <div><strong>目标 token</strong><code>{(checks.target_ids || []).join(" → ")}</code></div>
    </div>
    <dl className="training-evidence__numbers">
      <div><dt>参数最大变化</dt><dd>{checks.parameter_max_change}</dd></div>
      <div><dt>梯度范数</dt><dd>{checks.gradient_norm}</dd></div>
      <div><dt>实际更新次数</dt><dd>{checks.history?.length || 0}</dd></div>
    </dl>
    <LossCurve history={checks.history} />
  </>;
}

function M1Evidence({ partId, checks }) {
  if (partId === "h01") return <>
    <h4>字符与编号</h4>
    <div className="vocab-evidence">{(checks.vocab_entries || []).map((entry) => <span key={entry.token}>
      <strong>{entry.token}</strong><code>{entry.id}</code>
    </span>)}</div>
  </>;
  if (partId === "h02") return <>
    <h4>特殊符号的实际编号</h4>
    <div className="vocab-evidence">{Object.entries(checks.special_ids || {}).map(([token, id]) => <span key={token}>
      <strong>{token}</strong><code>{id}</code>
    </span>)}</div>
  </>;
  if (partId === "h03") return <div className="roundtrip-evidence">
    <div><strong>原文</strong><code>{checks.sample_text}</code></div>
    <div><strong>编码后</strong><code>{(checks.encoded || []).join(" → ")}</code></div>
    <div><strong>解码后</strong><code>{checks.decoded}</code></div>
  </div>;
  return <dl className="training-evidence__numbers">
    <div><dt>真实测试结果</dt><dd>{checks.tests_run} 项</dd></div>
    <div><dt>失败</dt><dd>{checks.failures}</dd></div>
    <div><dt>错误</dt><dd>{checks.errors}</dd></div>
  </dl>;
}

export default function PartEvidence({ part, artifact, onRefresh }) {
  const [refreshing, setRefreshing] = useState(false);
  const [refreshError, setRefreshError] = useState("");
  const checks = artifact?.checks || {};

  async function refresh() {
    setRefreshing(true);
    setRefreshError("");
    try {
      await onRefresh?.();
    } catch (err) {
      setRefreshError(err.message);
    } finally {
      setRefreshing(false);
    }
  }

  return <section className="ladder-part__evidence">
    <h3>这次运行的证据</h3>
    {onRefresh && <button type="button" onClick={refresh} disabled={refreshing}>
      {refreshing ? "正在读取…" : "刷新运行结果"}
    </button>}
    {refreshError && <p role="alert">{refreshError}</p>}
    {!artifact && <p className="ladder-part__muted">运行上面的命令后，这里只展示你这次得到的结果。</p>}
    {artifact?.skipped && <p className="ladder-part__muted">这一件已跳过，没有运行证据。</p>}
    {artifact && !artifact.skipped && !artifact.ok && <p className="ladder-part__muted">
      这次还没有通过{checks.reason ? `：${checks.reason}` : "。先对照完成判据检查。"}
    </p>}
    {artifact?.ok && part?.id === "h22" && <TrainingEvidence checks={checks} />}
    {artifact?.ok && ["h01", "h02", "h03", "h04", "h05"].includes(part?.id) && <M1Evidence partId={part.id} checks={checks} />}
  </section>;
}
