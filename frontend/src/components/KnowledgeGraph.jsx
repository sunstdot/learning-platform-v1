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
import { Tag, Typography } from "antd";

const { Text } = Typography;

const NODE_COLORS = {
  article: "#e6f4ff",
  topic: "#f6ffed",
  source: "#fff7e6",
  concept: "#f9f0ff",
  file: "#e6f4ff",
};

const NODE_BORDER = {
  article: "#91caff",
  topic: "#95de64",
  source: "#ffc069",
  concept: "#d3adf7",
  file: "#91caff",
};

function ArticleNode({ data }) {
  return (
    <div
      style={{
        background: NODE_COLORS[data.type] || "#f5f5f5",
        border: `1.5px solid ${NODE_BORDER[data.type] || "#d9d9d9"}`,
        borderRadius: 8,
        padding: "10px 14px",
        minWidth: 160,
        maxWidth: 220,
        boxShadow: "0 1px 4px rgba(0,0,0,0.08)",
        cursor: "pointer",
      }}
    >
      <Text
        strong
        style={{ fontSize: 12.5, display: "block", marginBottom: 4, lineHeight: 1.4 }}
      >
        {data.label}
      </Text>
      {data.summary && (
        <Text
          style={{
            fontSize: 11,
            color: "#666",
            display: "block",
            lineHeight: 1.5,
            marginBottom: 6,
          }}
        >
          {data.summary.slice(0, 80)}
          {data.summary.length > 80 ? "…" : ""}
        </Text>
      )}
      {data.tags?.length > 0 && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 3 }}>
          {data.tags.slice(0, 3).map((t) => (
            <Tag key={t} style={{ fontSize: 10, margin: 0, padding: "0 4px" }}>
              {t}
            </Tag>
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
        nodeColor={(n) => NODE_COLORS[n.data?.type] || "#eee"}
        style={{ background: "#fafafa" }}
      />
      <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#e0e0e0" />
    </ReactFlow>
  );
}
