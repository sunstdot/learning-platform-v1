import { useEffect, useState } from "react";
import { fetchLadder } from "../api/client";

const STATUS_LABEL = { done: "已完成", card_only: "只写了卡片", skipped: "已跳过", todo: "未开始" };

export default function LadderPage({ initialData }) {
  const [data, setData] = useState(initialData || null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (initialData) return;
    let alive = true;
    fetchLadder().then(
      (value) => { if (alive) setData(value); },
      (err) => { if (alive) setError(err.message); },
    );
    return () => { alive = false; };
  }, [initialData]);

  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p>正在读取阶梯…</p>;

  return <main className="ladder">
    <h1>{data.goal}</h1>
    <p className="ladder__album-prompt">{data.album_prompt}</p>
    <ul className="ladder__parts">
      {(data.parts || []).map((part) => <li key={part.id} data-status={part.status}>
        <span>{part.id} · {part.title}</span>
        <span>{STATUS_LABEL[part.status] || part.status}</span>
      </li>)}
    </ul>
  </main>;
}
