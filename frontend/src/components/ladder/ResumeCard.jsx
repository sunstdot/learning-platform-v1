export default function ResumeCard({ parts, currentPart, cards, coach }) {
  // 最近三张卡片由后端截好（ladder.py 的 cards[-3:]），这里不再切一次。
  const recent = cards || [];
  const known = (parts || []).find((part) => part.id === currentPart);
  const position = currentPart
    ? (known ? `${currentPart} · ${known.title}` : currentPart)
    : "尚未开始";
  return <section className="ladder__resume">
    {coach && <div className="ladder__coach">
      <h2>教练</h2>
      <p>{coach}</p>
    </div>}
    <p>停在：{position}</p>
    {recent.length > 0 && <ul>{recent.map((card) => <li key={card.part}>{card.part}：{card.text}</li>)}</ul>}
  </section>;
}
