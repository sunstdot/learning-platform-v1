import { useEffect, useRef, useState } from "react";
import { fetchLadder, fetchLadderPart } from "../api/client";
import PartBrief from "../components/ladder/PartBrief";
import ScaffoldEditor from "../components/ladder/ScaffoldEditor";
import PredictCheck from "../components/ladder/PredictCheck";
import RunGuide from "../components/ladder/RunGuide";
import DoneCheck from "../components/ladder/DoneCheck";
import ResumeCard from "../components/ladder/ResumeCard";

const STATUS_LABEL = { done: "已完成", card_only: "只写了卡片", skipped: "已跳过", todo: "未开始" };

export default function LadderPage({ initialData, initialPart, initialCards }) {
  const [data, setData] = useState(initialData || null);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(initialPart || null);
  const [prediction, setPrediction] = useState(null);
  const partRequest = useRef(0);

  useEffect(() => {
    if (initialData) return;
    let alive = true;
    fetchLadder().then(
      (value) => { if (alive) setData(value); },
      (err) => { if (alive) setError(err.message); },
    );
    return () => { alive = false; };
  }, [initialData]);

  function openPart(id) {
    partRequest.current += 1;
    const request = partRequest.current;
    setPrediction(null);
    fetchLadderPart(id).then(
      (value) => { if (request === partRequest.current) setSelected(value); },
      (err) => { if (request === partRequest.current) setError(err.message); },
    );
  }

  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p>正在读取阶梯…</p>;

  const parts = data.parts || [];
  const cards = initialCards || data.cards || [];

  return <main className="ladder">
    <ResumeCard parts={parts} currentPart={data.current_part || (selected && selected.id)} cards={cards} />
    <h1>{data.goal}</h1>
    <p className="ladder__album-prompt">{data.album_prompt}</p>
    <ul className="ladder__parts">
      {parts.map((part) => <li key={part.id} data-status={part.status}>
        <button type="button" onClick={() => openPart(part.id)}>
          <span>{part.id} · {part.title}</span>
          <span>{STATUS_LABEL[part.status] || part.status}</span>
        </button>
      </li>)}
    </ul>
    {selected && <article className="ladder-part">
      <h2>{selected.id} · {selected.title}</h2>
      <PartBrief part={selected} />
      <ScaffoldEditor part={selected} />
      <PredictCheck part={selected} value={prediction} onChange={setPrediction} />
      <RunGuide part={selected} />
      <DoneCheck part={selected} artifact={selected.artifact} />
    </article>}
  </main>;
}
