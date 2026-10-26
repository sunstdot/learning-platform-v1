export default function ResumeCard({ parts, currentPart, cards }) {
  const recent = (cards || []).slice(-3);
  const known = (parts || []).find((part) => part.id === currentPart);
  const position = currentPart
    ? (known ? `${currentPart} · ${known.title}` : currentPart)
    : "尚未开始";
  return <section className="ladder__resume">
    <p>停在：{position}</p>
    {recent.length > 0 && <ul>{recent.map((card) => <li key={card.part}>{card.part}：{card.text}</li>)}</ul>}
  </section>;
}
