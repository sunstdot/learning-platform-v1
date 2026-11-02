import MarkdownContent from "../MarkdownContent";
import SectionDiagram from "../SectionDiagram";
import LearningVisual from "../LearningVisual";

function refKey(ref, index) {
  return ref.id || `${ref.step_id}-${ref.action_order}-${index}`;
}

export default function PartBrief({ part }) {
  const refs = part?.refs || [];
  const core = refs.filter((ref) => ref.role === "core");
  const lookup = refs.filter((ref) => ref.role === "lookup");
  return <section className="ladder-part__brief">
    <h3>今天的产物</h3>
    {part?.product && <p>{part.product}</p>}
    <h3>为什么现在做它</h3>
    {part?.gap && <p>{part.gap}</p>}
    <h3>只读这一段</h3>
    {core.map((ref, index) => <article key={refKey(ref, index)} className="ladder-part__ref">
      <h4>{ref.action}</h4>
      <MarkdownContent content={ref.concise} />
      {part?.id !== "h22" && ref.illustration && <SectionDiagram diagram={ref.illustration} />}
      {part?.id !== "h22" && ref.visualization && <LearningVisual visualization={ref.visualization} />}
      {ref.expected && <p className="ladder-part__expected">观察：{ref.expected}</p>}
      {(ref.source_refs || []).map((source, sourceIndex) => <a
        key={source.chunk_id || `${sourceIndex}-${source.url}`}
        href={source.url}
        target="_blank"
        rel="noreferrer"
      >在原书中查看 {source.title}</a>)}
    </article>)}
    {lookup.map((ref, index) => <a
      key={refKey(ref, index)}
      href={ref.url}
      target="_blank"
      rel="noreferrer"
    >延伸：{ref.title || ref.action}</a>)}
  </section>;
}
