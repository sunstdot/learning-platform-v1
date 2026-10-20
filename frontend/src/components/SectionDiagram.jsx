import { useId } from 'react';

function lines(text, size = 22) {
  const chars = Array.from(String(text || ''));
  const result = []; let line = '', width = 0;
  for (const char of chars) {
    const units = char.codePointAt(0) > 255 ? 2 : 1;
    if (width + units > size) { result.push(line); line = ''; width = 0; }
    line += char; width += units;
  }
  if (line) result.push(line);
  return result;
}

export default function SectionDiagram({ diagram }) {
  const id = useId().replace(/[^a-zA-Z0-9]/g, '');
  if (!diagram?.nodes?.length) return null;
  const width = diagram.nodes.length * 240 - 40;
  return <figure className="section-diagram">
    <figcaption>{diagram.title}</figcaption>
    <div className="section-diagram__canvas">
      <svg viewBox={`0 0 ${width} 220`} role="img" aria-labelledby={`${id}-title ${id}-description`}>
        <title id={`${id}-title`}>{diagram.title}</title>
        <desc id={`${id}-description`}>{diagram.nodes.map((n) => `${n.label}：${n.detail}`).join('；')}。{diagram.takeaway}</desc>
        <defs><marker id={`${id}-arrow`} markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="var(--td-primary)" /></marker></defs>
        {diagram.edges.map((edge, i) => {
          const start = edge.from * 240 + 184, end = edge.to * 240 + 16;
          const adjacent = edge.to === edge.from + 1;
          const path = adjacent ? `M${start},118 H${end - 3}` : `M${start - 20},80 C${start - 20},20 ${end + 20},20 ${end + 20},80`;
          return <g key={i} className="section-diagram__edge"><path d={path} markerEnd={`url(#${id}-arrow)`} /></g>;
        })}
        {diagram.edges.map((edge, i) => {
          const x = (edge.from * 240 + 184 + edge.to * 240 + 16) / 2;
          const y = edge.to === edge.from + 1 ? 44 : 14;
          const label = lines(edge.label, 18);
          return <g key={i} className="section-diagram__edge">
            <rect x={x - 58} y={y - 12} width="116" height={label.length * 17} fill="var(--td-surface)" />
            <text x={x} y={y} textAnchor="middle">{label.map((line, j) => <tspan key={j} x={x} dy={j ? 17 : 0}>{line}</tspan>)}</text>
          </g>;
        })}
        {diagram.nodes.map((node, i) => <g key={i} transform={`translate(${i * 240 + 16},80)`}>
          <rect width="168" height="124" rx="6" className="section-diagram__node" />
          <text x="84" y="24" textAnchor="middle" className="section-diagram__label">{lines(node.label).map((line, j) => <tspan key={j} x="84" dy={j ? 17 : 0}>{line}</tspan>)}</text>
          <text x="84" y={lines(node.label).length > 1 ? 63 : 49} textAnchor="middle" className="section-diagram__detail">{lines(node.detail, 26).map((line, j) => <tspan key={j} x="84" dy={j ? 16 : 0}>{line}</tspan>)}</text>
        </g>)}
      </svg>
    </div>
    <p>{diagram.takeaway}</p>
  </figure>;
}
