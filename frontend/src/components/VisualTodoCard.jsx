import React, { useState, useRef, useEffect } from "react";
import { Button, Tag, Typography, Input, Space } from "antd";
import {
  VideoCameraAddOutlined,
  CheckCircleOutlined,
  PlusOutlined,
  SlidersOutlined,
  BulbOutlined,
  ExportOutlined,
  CaretDownOutlined,
  CaretRightOutlined,
  PlaySquareOutlined,
} from "@ant-design/icons";

const { Text } = Typography;

const TYPE_META = {
  animation: { label: "教学动画 TODO", readyLabel: "交互动画", pillClass: "td-pill td-pill--amber" },
  interactive: { label: "交互演示 TODO", readyLabel: "交互演示", pillClass: "td-pill td-pill--purple" },
  diagram: { label: "原理图解 TODO", readyLabel: "原理图解", pillClass: "td-pill td-pill--teal" },
};

function resolvePublicUrl(url, embed = false) {
  if (!url) return "";
  const isExternal = /^https?:\/\//i.test(url);
  const base = isExternal
    ? url
    : `${import.meta.env.BASE_URL}${url.replace(/^\//, "")}`;
  if (!embed) return base;
  return base.includes("?") ? `${base}&embed=1` : `${base}?embed=1`;
}

export function VisualTodoItemCard({ item, isDone, onToggleDone }) {
  const meta = TYPE_META[item.type] || TYPE_META.animation;
  const hasEmbed = Boolean(item.embed_url);
  const [expanded, setExpanded] = useState(hasEmbed);
  const [frameHeight, setFrameHeight] = useState(680);
  const iframeRef = useRef(null);
  const observerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (observerRef.current) {
        observerRef.current.disconnect();
        observerRef.current = null;
      }
    };
  }, []);

  const handleFrameLoad = () => {
    const iframe = iframeRef.current;
    if (!iframe) return;
    const updateHeight = () => {
      try {
        const doc = iframe.contentDocument || iframe.contentWindow?.document;
        if (!doc) return;
        const h = Math.max(
          doc.documentElement?.scrollHeight || 0,
          doc.body?.scrollHeight || 0
        );
        if (h > 120) setFrameHeight(h + 8);
      } catch {
        // Ignore cross-origin restrictions if an external embed_url is used
      }
    };
    updateHeight();
    try {
      const doc = iframe.contentDocument || iframe.contentWindow?.document;
      if (doc?.body && typeof ResizeObserver !== "undefined") {
        if (observerRef.current) observerRef.current.disconnect();
        const obs = new ResizeObserver(() => updateHeight());
        obs.observe(doc.body);
        observerRef.current = obs;
      }
    } catch {
      // Ignore
    }
  };

  const resolvedDone = hasEmbed || isDone;
  const embedSrc = hasEmbed ? resolvePublicUrl(item.embed_url, true) : "";
  const standaloneUrl = hasEmbed ? resolvePublicUrl(item.embed_url, false) : "";

  return (
    <div
      className={`visual-todo-card ${
        hasEmbed
          ? "visual-todo-card--ready"
          : resolvedDone
          ? "visual-todo-card--done"
          : ""
      }`}
    >
      <div className="visual-todo-card__header">
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", flex: 1 }}>
          <span
            className={hasEmbed ? "td-pill td-pill--teal" : resolvedDone ? "td-pill td-pill--success" : meta.pillClass}
          >
            {hasEmbed && <PlaySquareOutlined style={{ fontSize: 10 }} />}
            {hasEmbed ? meta.readyLabel : resolvedDone ? "已补充可视化" : meta.label}
          </span>
          {item.trigger_after_action && (
            <span className="td-pill td-pill--mono">
              第 {item.trigger_after_action} 小步
            </span>
          )}
          <Text strong style={{ fontSize: 13.5 }}>{item.title}</Text>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
          {hasEmbed ? (
            <>
              <Button
                size="small"
                icon={expanded ? <CaretDownOutlined /> : <CaretRightOutlined />}
                onClick={() => setExpanded((v) => !v)}
              >
                {expanded ? "收起图解" : "展开图解"}
              </Button>
              <Button
                size="small"
                type="link"
                icon={<ExportOutlined />}
                href={standaloneUrl}
                target="_blank"
                rel="noopener noreferrer"
                style={{ padding: "0 4px" }}
              >
                全屏
              </Button>
            </>
          ) : (
            onToggleDone && (
              <Button
                size="small"
                type={resolvedDone ? "default" : "dashed"}
                icon={<CheckCircleOutlined />}
                onClick={() => onToggleDone(item.id)}
              >
                {resolvedDone ? "已完成" : "标记已做"}
              </Button>
            )
          )}
        </div>
      </div>

      {hasEmbed && expanded && (
        <div className="visual-embed-wrap">
          <iframe
            ref={iframeRef}
            src={embedSrc}
            title={item.title}
            className="visual-embed-frame"
            style={{ height: `${frameHeight}px` }}
            onLoad={handleFrameLoad}
          />
        </div>
      )}

      {!hasEmbed && item.what_to_show && (
        <div className="visual-todo-card__body">
          <Text strong style={{ fontSize: 12, color: "var(--td-text-muted)" }}>画面内容：</Text>
          <span>{item.what_to_show}</span>
        </div>
      )}

      {!hasEmbed && item.interactive_controls && item.interactive_controls.length > 0 && (
        <div className="visual-todo-card__controls">
          <SlidersOutlined style={{ fontSize: 12, color: "var(--td-purple)", marginRight: 4 }} />
          <Text style={{ fontSize: 12, color: "var(--td-text-muted)", marginRight: 6 }}>计划交互控件：</Text>
          {item.interactive_controls.map((ctrl, idx) => (
            <Tag key={idx} color="geekblue" style={{ fontSize: 11, margin: 0 }}>
              {ctrl}
            </Tag>
          ))}
        </div>
      )}

      {item.why_it_helps && (
        <div className="visual-todo-card__why" style={hasEmbed ? { marginTop: 8 } : undefined}>
          <BulbOutlined style={{ color: "#f59e0b", marginRight: 5 }} />
          {item.why_it_helps}
        </div>
      )}
    </div>
  );
}

export default function VisualTodoSection({
  visualTodos = [],
  customTodos = [],
  visualStatus = {},
  onToggleStatus,
  onAddCustomTodo,
  currentActionOrder = null,
}) {
  const [adding, setAdding] = useState(false);
  const [title, setTitle] = useState("");
  const [whatToShow, setWhatToShow] = useState("");

  const allTodos = [...(visualTodos || []), ...(customTodos || [])];

  const handleSave = () => {
    const cleanTitle = title.trim();
    if (!cleanTitle) return;
    onAddCustomTodo?.({
      id: `custom_vis_${Date.now()}`,
      title: cleanTitle,
      type: "interactive",
      trigger_after_action: currentActionOrder,
      what_to_show: whatToShow.trim() || "待补充具体动画演示与交互控件",
      interactive_controls: [],
      why_it_helps: "个人学习标记的可视化需求",
      status: "todo",
    });
    setTitle("");
    setWhatToShow("");
    setAdding(false);
  };

  return (
    <div className="micro-section">
      <div className="micro-section__header">
        <span className="micro-section__icon" style={{ color: "var(--td-warn)", background: "var(--td-warn-light)" }}>
          <VideoCameraAddOutlined />
        </span>
        <span>可视化教学（原理图解 & 待办 TODO）</span>
        <Button
          size="small"
          type="link"
          icon={<PlusOutlined />}
          onClick={() => setAdding((v) => !v)}
          style={{ marginLeft: "auto", padding: 0 }}
        >
          {adding ? "取消" : "记一个可视化想法"}
        </Button>
      </div>

      {adding && (
        <div className="visual-todo-form">
          <Input
            size="small"
            placeholder="可视化标题，如：Zero_grad 清零前后的梯度累积对比动画"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            style={{ marginBottom: 8 }}
          />
          <Input.TextArea
            rows={2}
            placeholder="想展示什么画面或交互控件？（可选）"
            value={whatToShow}
            onChange={(e) => setWhatToShow(e.target.value)}
            style={{ marginBottom: 8 }}
          />
          <Space>
            <Button size="small" type="primary" onClick={handleSave}>保存 TODO</Button>
            <Button size="small" onClick={() => setAdding(false)}>取消</Button>
          </Space>
        </div>
      )}

      {allTodos.length === 0 ? (
        <div className="visual-todo-empty">
          当前步骤暂未自动生成可视化 TODO。你可以点击右上角「记一个可视化想法」，随时为抽象概念留好锚点，后续集中补充动画。
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {allTodos.map((item) => (
            <VisualTodoItemCard
              key={item.id || item.title}
              item={item}
              isDone={Boolean(visualStatus[item.id] ?? (item.status === "done" || item.status === "ready"))}
              onToggleDone={onToggleStatus}
            />
          ))}
        </div>
      )}
    </div>
  );
}
