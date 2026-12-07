import { useMemo } from "react";
import {
  ReactFlow,
  MiniMap,
  Controls,
  Background,
  BackgroundVariant,
  useNodesState,
  useEdgesState,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { Typography } from "antd";

const { Text } = Typography;

const NODE_ACCENTS = {
  article: "#0f766e",
  topic: "#15803d",
  source: "#b45309",
  concept: "#6d28d9",
  file: "#0f766e",
};

function ArticleNode({ data }) {
  const accent = NODE_ACCENTS[data.type] || "#6b7572";
  return (
    <div
      style={{
        background: "var(--td-surface)",
        border: "1px solid var(--td-border)",
        borderTop: `3px solid ${accent}`,
        borderRadius: 10,
        padding: "11px 14px",
        minWidth: 170,
        maxWidth: 230,
        boxShadow: "var(--td-shadow-sm)",
        cursor: "pointer",
      }}
    >
      <Text
        strong
        style={{ fontSize: 12.5, display: "block", marginBottom: 4, lineHeight: 1.4, color: "var(--td-text)" }}
      >
        {data.label}
      </Text>
      {data.summary && (
        <Text
          style={{
            fontSize: 11,
            color: "var(--td-text-muted)",
            display: "block",
            lineHeight: 1.5,
            marginBottom: 7,
          }}
        >
          {data.summary.slice(0, 80)}
          {data.summary.length > 80 ? "…" : ""}
        </Text>
      )}
      {data.tags?.length > 0 && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
          {data.tags.slice(0, 3).map((t) => (
            <span key={t} className="td-pill" style={{ fontSize: 10, padding: "0 6px" }}>
              {t}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

const nodeTypes = { article: ArticleNode };

function buildNodesAndEdges(graph) {
  if (!graph?.nodes?.length) return { nodes: [], edges: [] };

  const COLS = 5;
  const COL_GAP = 280;
  const ROW_GAP = 180;

  const sorted = [...graph.nodes].sort((a, b) => {
    const order = { topic: 0, concept: 1, article: 2, file: 2, source: 3 };
    return (order[a.type] ?? 9) - (order[b.type] ?? 9);
  });

  const rfNodes = sorted.map((n, i) => ({
    id: n.id,
    type: "article",
    position: {
      x: (i % COLS) * COL_GAP,
      y: Math.floor(i / COLS) * ROW_GAP,
    },
    data: {
      label: n.name,
      summary: n.summary || "",
      tags: n.tags || [],
      type: n.type,
    },
  }));

  const rfEdges = (graph.edges || []).slice(0, 120).map((e, i) => ({
    id: `e-${i}`,
    source: e.source,
    target: e.target,
    label: e.type,
    type: "default",
    style: { stroke: "#b0b0b0", strokeWidth: 1 },
    labelStyle: { fontSize: 9, fill: "#aaa" },
    animated: e.type === "related",
  }));

  return { nodes: rfNodes, edges: rfEdges };
}

export default function KnowledgeGraph({ graph }) {
  const { nodes: initNodes, edges: initEdges } = useMemo(
    () => buildNodesAndEdges(graph),
    [graph]
  );

  const [nodes, , onNodesChange] = useNodesState(initNodes);
  const [edges, , onEdgesChange] = useEdgesState(initEdges);

  if (!graph?.nodes?.length) {
    return (
      <div style={{ padding: 40, textAlign: "center", color: "#999" }}>
        图谱数据为空
      </div>
    );
  }

  return (
    <ReactFlow
      nodes={nodes}
      edges={edges}
      nodeTypes={nodeTypes}
      onNodesChange={onNodesChange}
      onEdgesChange={onEdgesChange}
      fitView
      fitViewOptions={{ padding: 0.15 }}
      minZoom={0.2}
      maxZoom={2}
    >
      <Controls />
      <MiniMap
        nodeColor={(n) => NODE_ACCENTS[n.data?.type] || "#96a09d"}
        style={{ background: "var(--td-surface-alt)", border: "1px solid var(--td-border)", borderRadius: 8 }}
      />
      <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#d5dbd8" />
    </ReactFlow>
  );
}
