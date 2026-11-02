import { useEffect, useRef, useState } from "react";
import { Link, useInRouterContext, useParams } from "react-router-dom";
import { fetchLadder, fetchLadderPart, fetchAlbum, postCoach, saveLadderCard } from "../api/client";
import PartBrief from "../components/ladder/PartBrief";
import ScaffoldEditor from "../components/ladder/ScaffoldEditor";
import PredictCheck from "../components/ladder/PredictCheck";
import RunGuide from "../components/ladder/RunGuide";
import PartEvidence from "../components/ladder/PartEvidence";
import DoneCheck from "../components/ladder/DoneCheck";
import ResumeCard from "../components/ladder/ResumeCard";
import CardEditor from "../components/ladder/CardEditor";
import CoachPanel from "../components/ladder/CoachPanel";
import GrowthAlbum from "../components/ladder/GrowthAlbum";

const STATUS_LABEL = { done: "已完成", card_only: "只写了卡片", skipped: "已跳过", todo: "未开始" };

// react-router 的 hooks 在没有 Router 的渲染里会抛错（node:test 的 SSR 就是这种）。
// 包一层，让组件在两种环境下都能渲染。
function useRouterParams() {
  try {
    return useParams() || {};
  } catch {
    return {};
  }
}

// Link 同理：没有 Router 上下文时退回普通 <a>。
function NavLink({ to, children }) {
  const inRouter = useInRouterContext();
  return inRouter ? <Link to={to}>{children}</Link> : <a href={to}>{children}</a>;
}

// 单个零件的正文。父组件按 partId 给 key，换零件时整个组件重新挂载，
// 预测和卡片草稿自然清空，不必在 effect 里手动重置状态。
function PartDetail({ partId, initialPart }) {
  const [selected, setSelected] = useState(initialPart || null);
  const [prediction, setPrediction] = useState(null);
  const [card, setCard] = useState(initialPart?.card || "");
  const [hasCard, setHasCard] = useState(Boolean(initialPart?.card));
  const [error, setError] = useState("");
  const request = useRef(0);

  useEffect(() => {
    if (initialPart) return undefined;
    request.current += 1;
    const mine = request.current;
    fetchLadderPart(partId).then(
      (value) => {
        if (mine !== request.current) return;
        setSelected(value);
        setCard(value.card || "");
        setHasCard(Boolean(value.card));
      },
      (err) => { if (mine === request.current) setError(err.message); },
    );
    return () => { request.current += 1; };
  }, [partId, initialPart]);

  async function saveCard(text) {
    await saveLadderCard(partId, text);
    setHasCard(true);
  }

  async function refreshPart() {
    const value = await fetchLadderPart(partId);
    setSelected(value);
  }

  if (error) {
    return <main className="ladder">
      <p role="alert">{error}</p>
      <NavLink to="/ladder">← 返回阶梯</NavLink>
    </main>;
  }

  return <main className="ladder ladder--part">
    <nav className="ladder__back"><NavLink to="/ladder">← 返回阶梯</NavLink></nav>
    {!selected ? <p>正在读取 {partId}…</p> : <article className="ladder-part">
      <h1 className="ladder-part__title">{selected.id} · {selected.title}</h1>
      <PartBrief part={selected} />
      <ScaffoldEditor part={selected} />
      <PredictCheck part={selected} value={prediction} onChange={setPrediction} />
      <RunGuide part={selected} prediction={prediction} />
      <PartEvidence part={selected} artifact={selected.artifact} onRefresh={refreshPart} />
      <CardEditor part={selected} value={card} onChange={setCard} onSave={saveCard} />
      <CoachPanel part={selected} hasCard={hasCard} />
      <DoneCheck part={selected} artifact={selected.artifact} />
    </article>}
  </main>;
}

export default function LadderPage({ initialData, initialPart, initialCards, initialAlbum, initialCoach, partId }) {
  // 路由参数优先：/ladder/h01 只显示那一件，/ladder 只显示目录。
  // partId 也接受 prop，测试就不必包一层 Router。
  const params = useRouterParams();
  const routePartId = partId !== undefined ? partId : (params && params.partId) || null;

  const [data, setData] = useState(initialData || null);
  const [error, setError] = useState("");
  const [album, setAlbum] = useState(initialAlbum || null);
  const [coach, setCoach] = useState(initialCoach || "");

  // 学习台是普通长页面，滚动交给浏览器。全局样式给 html/#root 设了 overflow:hidden，
  // 这里进入路由时同时给 html 和 body 加标记临时放开，离开时恢复，别的页面不受影响。
  // html 必须一起放开：根元素的 overflow 会传播到视口，只改 body 页面仍然滚不动。
  useEffect(() => {
    document.documentElement.classList.add("ladder-route");
    document.body.classList.add("ladder-route");
    return () => {
      document.documentElement.classList.remove("ladder-route");
      document.body.classList.remove("ladder-route");
    };
  }, []);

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

  // 接续只在目录页请求一次；零件页的 diagnose / quiz / teachback 由 CoachPanel 触发。
  const resumePart = (data && data.current_part) || null;
  useEffect(() => {
    if (initialData || !resumePart || routePartId) return undefined;
    let alive = true;
    postCoach("resume", resumePart).then(
      (value) => { if (alive) setCoach((value && value.answer) || ""); },
      // 教练失败不打扰学习者：接续卡退回静态文案，页面不出错。
      () => { if (alive) setCoach(""); },
    );
    return () => { alive = false; };
  }, [initialData, resumePart, routePartId]);

  if (routePartId) {
    return <PartDetail key={routePartId} partId={routePartId} initialPart={initialPart} />;
  }

  if (error) return <main className="ladder"><p role="alert">{error}</p></main>;
  if (!data) return <main className="ladder"><p>正在读取阶梯…</p></main>;

  const parts = data.parts || [];
  const cards = initialCards || data.cards || [];

  return <main className="ladder">
    <ResumeCard parts={parts} currentPart={data.current_part} cards={cards} coach={coach} />
    <h1>{data.goal}</h1>
    <p className="ladder__album-prompt">{data.album_prompt}</p>
    <ul className="ladder__parts">
      {parts.map((part) => <li key={part.id} data-status={part.status}>
        <NavLink to={`/ladder/${part.id}`}>
          <span>{part.id} · {part.title}</span>
          <span>{STATUS_LABEL[part.status] || part.status}</span>
        </NavLink>
      </li>)}
    </ul>
    {album && <GrowthAlbum prompt={album.prompt || data.album_prompt} shots={album.shots || []} failed={album.failed} />}
  </main>;
}
