import { useEffect, useRef, useState } from "react";
import { fetchLadder, fetchLadderPart, fetchAlbum, postCoach } from "../api/client";
import PartBrief from "../components/ladder/PartBrief";
import ScaffoldEditor from "../components/ladder/ScaffoldEditor";
import PredictCheck from "../components/ladder/PredictCheck";
import RunGuide from "../components/ladder/RunGuide";
import DoneCheck from "../components/ladder/DoneCheck";
import ResumeCard from "../components/ladder/ResumeCard";
import CardEditor from "../components/ladder/CardEditor";
import GrowthAlbum from "../components/ladder/GrowthAlbum";

const STATUS_LABEL = { done: "已完成", card_only: "只写了卡片", skipped: "已跳过", todo: "未开始" };

export default function LadderPage({ initialData, initialPart, initialCards, initialAlbum, initialCoach }) {
  const [data, setData] = useState(initialData || null);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(initialPart || null);
  const [prediction, setPrediction] = useState(null);
  const [card, setCard] = useState("");
  const [album, setAlbum] = useState(initialAlbum || null);
  const [coach, setCoach] = useState(initialCoach || "");
  const partRequest = useRef(0);
  const detailRef = useRef(null);
  // 点击零件后，详情在列表上方出现；视口停在原地的用户需要一个明确的落点。
  const pendingScroll = useRef(false);

  useEffect(() => {
    if (!selected || !pendingScroll.current) return;
    pendingScroll.current = false;
    if (detailRef.current && detailRef.current.scrollIntoView) {
      detailRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [selected]);

  useEffect(() => {
    if (initialData) return;
    let alive = true;
    fetchLadder().then(
      (value) => { if (alive) setData(value); },
      (err) => { if (alive) setError(err.message); },
    );
    return () => { alive = false; };
  }, [initialData]);

  useEffect(() => {
    if (initialAlbum) return;
    let alive = true;
    fetchAlbum().then(
      (value) => { if (alive) setAlbum(value); },
      () => { if (alive) setAlbum({ shots: [], failed: true }); },
    );
    return () => { alive = false; };
  }, [initialAlbum]);

  // 教练的接续动作：页面打开时一次，用当前零件的上下文重建「我停在哪」。
  // 第一期只做这一件事；diagnose / quiz / teachback 三个动作的入口留到第二阶段，
  // 后端接口（/api/ladder/coach）已经就绪，届时接上即可。
  const resumePart = (data && data.current_part) || null;
  useEffect(() => {
    if (initialData || !resumePart) return;
    let alive = true;
    postCoach("resume", resumePart).then(
      (value) => { if (alive) setCoach((value && value.answer) || ""); },
      // 教练失败不打扰学习者：接续卡退回静态文案，页面不出错。
      () => { if (alive) setCoach(""); },
    );
    return () => { alive = false; };
  }, [initialData, resumePart]);

  function openPart(id) {
    partRequest.current += 1;
    const request = partRequest.current;
    pendingScroll.current = true;
    setPrediction(null);
    setCard("");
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
    <ResumeCard parts={parts} currentPart={data.current_part || (selected && selected.id)} cards={cards} coach={coach} />
    <h1>{data.goal}</h1>
    <p className="ladder__album-prompt">{data.album_prompt}</p>
    {selected && <article className="ladder-part" ref={detailRef}>
      <h2>{selected.id} · {selected.title}</h2>
      <PartBrief part={selected} />
      <ScaffoldEditor part={selected} />
      <PredictCheck part={selected} value={prediction} onChange={setPrediction} />
      <RunGuide part={selected} />
      <CardEditor part={selected} value={card} onChange={setCard} />
      <DoneCheck part={selected} artifact={selected.artifact} />
    </article>}
    <ul className="ladder__parts">
      {parts.map((part) => <li key={part.id} data-status={part.status}>
        <button type="button" onClick={() => openPart(part.id)} aria-pressed={selected && selected.id === part.id}>
          <span>{part.id} · {part.title}</span>
          <span>{STATUS_LABEL[part.status] || part.status}</span>
        </button>
      </li>)}
    </ul>
    {album && <GrowthAlbum prompt={album.prompt || data.album_prompt} shots={album.shots || []} failed={album.failed} />}
  </main>;
}
