import React, { useState } from "react";
import { Button, Typography, Tag, Input, Spin, Checkbox } from "antd";
import {
  PlayCircleOutlined,
  RocketOutlined,
  BookOutlined,
  RobotOutlined,
  CheckCircleOutlined,
  SendOutlined,
  ArrowRightOutlined,
  BulbOutlined,
  ExperimentOutlined,
  BugOutlined,
  ReloadOutlined,
  CaretRightOutlined,
  NodeIndexOutlined,
  TrophyOutlined,
  ThunderboltOutlined,
  ClockCircleOutlined,
} from "@ant-design/icons";
import { chatWithModel } from "../api/client";
import MarkdownContent from "./MarkdownContent";
import RelatedReading from "./RelatedReading";
import VisualTodoSection, { VisualTodoItemCard } from "./VisualTodoCard";

const { Title, Text } = Typography;

// ─── Background Section ───
function BackgroundSection({ background }) {
  if (!background) return null;
  return (
    <div className="micro-section micro-section--bg">
      <div className="micro-section__header">
        <BulbOutlined className="micro-section__icon" style={{ color: "#f59e0b" }} />
        <span>为什么要学这个？</span>
      </div>
      <div className="micro-section__body">
        {background.problem && (
          <div className="bg-item">
            <Text strong style={{ fontSize: 12.5, color: "var(--td-primary)" }}>要解决的问题</Text>
            <div style={{ marginTop: 4 }}>{background.problem}</div>
          </div>
        )}
        {background.difficulty_without && (
          <div className="bg-item">
            <Text strong style={{ fontSize: 12.5, color: "#ef4444" }}>没有它会怎样</Text>
            <div style={{ marginTop: 4 }}>{background.difficulty_without}</div>
          </div>
        )}
        {background.analogy && (
          <div className="bg-item bg-item--analogy">
            <Text strong style={{ fontSize: 12.5, color: "var(--td-purple)" }}>直觉类比</Text>
            <div style={{ marginTop: 4 }}>{background.analogy}</div>
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Knowledge Map Section (compact flow + inline book_ref) ───
function KnowledgeMapSection({ knowledgeMap, priorSteps = [], highlightedId = null }) {
  const [expandedId, setExpandedId] = useState(null);
  const [depthMode, setDepthMode] = useState({}); // { k1: "quick" | "full" | "deep" }

  if (!knowledgeMap || knowledgeMap.length === 0) return null;

  const activeExpandedId = expandedId ?? highlightedId;

  const masteryColors = {
    "了解": "default",
    "理解": "processing",
    "能实现": "success",
    "能优化": "warning",
  };

  const recentPrior = priorSteps.slice(-2);

  return (
    <div className="micro-section" id="knowledge-map-section">
      <div className="micro-section__header">
        <NodeIndexOutlined className="micro-section__icon" style={{ color: "var(--td-purple)" }} />
        <span>本步知识导航（按依赖顺序）</span>
        <Text style={{ fontSize: 11, color: "var(--td-text-muted)", marginLeft: "auto" }}>
          点击节点查看「大白话 + 对应原书」
        </Text>
      </div>

      {/* 前置 -> 本步核心 流向提示 */}
      {recentPrior.length > 0 && (
        <div className="km-flow-banner">
          <span className="km-flow-banner__label">已学前置：</span>
          {recentPrior.map((p) => (
            <Tag key={p.step_id} style={{ fontSize: 11, margin: 0 }}>
              {p.step_id?.replace("step_", "Step ")} {p.title}
            </Tag>
          ))}
          <ArrowRightOutlined style={{ fontSize: 11, color: "var(--td-text-muted)" }} />
          <span className="km-flow-banner__label" style={{ color: "var(--td-purple)" }}>本步解锁 {knowledgeMap.length} 个核心点</span>
        </div>
      )}

      <div className="knowledge-map-list">
        {knowledgeMap.map((k) => {
          const isExpanded = activeExpandedId === k.id;
          const depth = depthMode[k.id] || "quick";
          return (
            <div key={k.id} className={`km-card ${isExpanded ? "km-card--expanded" : ""}`}>
              <div className="km-card__header" onClick={() => setExpandedId(isExpanded ? null : k.id)}>
                <span className="km-card__id">{k.id}</span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                    <Text strong style={{ fontSize: 13 }}>{k.name}</Text>
                    {k.book_ref && (
                      <Tag color="teal" icon={<BookOutlined />} style={{ fontSize: 10.5, margin: 0 }}>
                        {k.book_ref}
                      </Tag>
                    )}
                  </div>
                  <div style={{ display: "flex", gap: 4, marginTop: 3, flexWrap: "wrap", alignItems: "center" }}>
                    <Tag color={masteryColors[k.mastery] || "default"} style={{ fontSize: 10, margin: 0 }}>
                      {k.mastery}
                    </Tag>
                    {k.time_minutes && (
                      <span style={{ fontSize: 10.5, color: "var(--td-text-muted)" }}>~{k.time_minutes}min</span>
                    )}
                    {k.depends_on && k.depends_on.length > 0 && (
                      <span style={{ fontSize: 10.5, color: "var(--td-text-muted)" }}>
                        前置: {k.depends_on.join(", ")}
                      </span>
                    )}
                  </div>
                  {!isExpanded && k.quick_explain && (
                    <div style={{ fontSize: 12, color: "var(--td-text-muted)", marginTop: 4, lineHeight: 1.5 }}>
                      {k.quick_explain}
                    </div>
                  )}
                </div>
                <CaretRightOutlined style={{ color: "var(--td-text-muted)", fontSize: 11, transform: isExpanded ? "rotate(90deg)" : "none", transition: "transform 0.2s" }} />
              </div>

              {isExpanded && (
                <div className="km-card__body">
                  {k.why_now && (
                    <div className="km-why-now">
                      <BookOutlined style={{ marginRight: 5, color: "var(--td-primary)" }} />
                      <Text strong style={{ fontSize: 12 }}>为什么要看这一节：</Text>
                      <span style={{ fontSize: 12.5 }}>{k.why_now}</span>
                    </div>
                  )}
                  {/* Depth toggle */}
                  <div className="depth-toggle">
                    {["quick", "full", "deep"].map((d) => (
                      <Button
                        key={d}
                        size="small"
                        type={depth === d ? "primary" : "default"}
                        onClick={(e) => { e.stopPropagation(); setDepthMode((prev) => ({ ...prev, [k.id]: d })); }}
                      >
                        {{ quick: "3分钟精华", full: "完整讲解", deep: "深入方向" }[d]}
                      </Button>
                    ))}
                  </div>
                  <div className="km-content">
                    {depth === "quick" && <MarkdownContent content={k.quick_explain} />}
                    {depth === "full" && <MarkdownContent content={k.full_explain} />}
                    {depth === "deep" && (
                      <div style={{ color: "var(--td-text-secondary)", lineHeight: 1.7 }}>
                        {k.deep_direction || "暂无延伸方向"}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ─── Action Steps (Auto Pilot) — Stepper UI ───
function AutoPilot({
  actionSteps,
  knowledgeMap,
  stepTitle,
  stepObjective,
  chapterRefs = [],
  priorSteps = [],
  visualTodos = [],
  customVisualTodos = [],
  visualStatus = {},
  onToggleVisualStatus,
  checkedSubSteps = {},
  onToggleSubStep,
  autopilotCache,
  autopilotIdx,
  onAutopilotUpdate,
}) {
  const [currentIdx, setCurrentIdx] = useState(autopilotIdx || 0);
  const [aiContent, setAiContent] = useState(autopilotCache || {});
  const [loadingIdx, setLoadingIdx] = useState(null);
  const [openConceptId, setOpenConceptId] = useState(null);

  const handleExplain = async (idx, action, forceRegen = false) => {
    if (aiContent[idx] && !forceRegen) return;
    setLoadingIdx(idx);
    try {
      let previousStepsContext = "";
      if (idx > 0) {
        const prevList = actionSteps
          .slice(0, idx)
          .map((s, i) => `步骤${i + 1}：${s.action}${s.detail ? ` — ${s.detail}` : ""}`)
          .join("\n");
        previousStepsContext = `学生在本大步中已经按顺序完成了以下子步骤：\n${prevList}\n\n去重硬性规则：\n- 禁止重复上面子步骤或前序大步已讲过的概念与代码，涉及时只用括号一句话带过（例如："GPTModel 前面已建好，这里直接 import 调用"）\n- 严禁再贴一遍完整的 LayerNorm / MultiHeadAttention / TransformerBlock / GPTModel / DataLoader 定义\n- 重点只写这一小步真正新增的 10-30 行代码和 1 个新直觉\n\n`;
      }

      const curStep = actionSteps[idx] || {};
      const relatedIds = curStep.related_knowledge || [];
      const kmById = {};
      (knowledgeMap || []).forEach((k) => { kmById[k.id] = k; });
      const matchedKm = relatedIds.map((id) => kmById[id]).filter(Boolean);
      const kmHint = matchedKm.length > 0
        ? `本小步关联知识点与原书位置：\n${matchedKm.map((k) => `- ${k.name}（原书参考：${k.book_ref || "无"}）：${k.quick_explain || ""}`).join("\n")}\n\n`
        : "";
      const bookTip = curStep.book_tip ? `\n原书位置提示：${curStep.book_tip}` : "";

      const res = await chatWithModel(
        `${previousStepsContext}${kmHint}请按**增量微课**结构解释这个操作子步骤（总篇幅精简高密度，控制在 800-1500 字内，拒绝注水和重复样板）：

### 1. 这小步新增了什么（1-2句话）
直接说清本步在「文字接龙工厂流水线」里新加了哪个零件，如果删掉它会出什么问题。

### 2. 通俗直觉 + 极小数字例子
只讲本步首次出现的新概念（专业词后用括号附一句人话），并用 2-3 个数字手算一遍输入→输出变化。

### 3. 本步增量代码（仅展示新增/修改的 10-30 行，带中文注释）
假设前序模块均已存在并可直接导入，不要粘贴前序步骤的整套类定义。

### 4. 原书翻页指引
一句话告诉学习者：对应原书哪一节/哪个 Listing，现在先看哪几段最有用。

操作步骤：
${action}${bookTip}`,
        stepTitle,
        stepObjective,
        [],
        priorSteps,
        chapterRefs
      );
      const newContent = { ...aiContent, [idx]: res.answer };
      setAiContent(newContent);
      onAutopilotUpdate(newContent, idx);
    } catch (err) {
      const newContent = { ...aiContent, [idx]: "加载失败: " + err.message };
      setAiContent(newContent);
    } finally {
      setLoadingIdx(null);
    }
  };

  const goTo = (idx) => {
    setCurrentIdx(idx);
    setOpenConceptId(null);
    onAutopilotUpdate(aiContent, idx);
  };

  if (!actionSteps || actionSteps.length === 0) return null;

  const total = actionSteps.length;
  const safeIdx = Math.min(currentIdx, total - 1);
  const step = actionSteps[safeIdx];
  const isLast = safeIdx === total - 1;

  // Build a quick lookup for knowledge objects
  const kmById = {};
  (knowledgeMap || []).forEach((k) => { kmById[k.id] = k; });
  const activeConcept = openConceptId ? kmById[openConceptId] : null;

  // Visual TODOs attached right after this sub-step
  const inlineVisuals = [...(visualTodos || []), ...(customVisualTodos || [])].filter(
    (v) => Number(v.trigger_after_action) === safeIdx + 1
  );

  return (
    <div className="ap-stepper">
      {/* ── Progress bar + counter ── */}
      <div className="ap-stepper__topbar">
        <div className="ap-progress-bar">
          <div
            className="ap-progress-bar__fill"
            style={{ width: `${((safeIdx + 1) / total) * 100}%` }}
          />
        </div>
        <span className="ap-stepper__counter">{safeIdx + 1} / {total}</span>
      </div>

      {/* ── Step dots timeline ── */}
      <div className="ap-dots">
        {actionSteps.map((s, i) => {
          const isChecked = Boolean(checkedSubSteps[i]);
          return (
            <div
              key={i}
              className={`ap-dot ${isChecked ? "ap-dot--done" : i === safeIdx ? "ap-dot--active" : i < safeIdx ? "ap-dot--done" : "ap-dot--future"}`}
              onClick={() => goTo(i)}
              title={s.action}
            >
              {isChecked || i < safeIdx ? <CheckCircleOutlined style={{ fontSize: 10 }} /> : i + 1}
            </div>
          );
        })}
      </div>

      {/* ── Current step card ── */}
      <div className="ap-step-card">
        {/* Step title + sub-step checkbox */}
        <div className="ap-step-card__title">
          <div className="ap-step-num">{safeIdx + 1}</div>
          <Text strong style={{ fontSize: 15, flex: 1, lineHeight: 1.4 }}>{step.action}</Text>
          {onToggleSubStep && (
            <Checkbox
              checked={Boolean(checkedSubSteps[safeIdx])}
              onChange={() => onToggleSubStep(safeIdx)}
            >
              <span style={{ fontSize: 12, color: "var(--td-text-muted)" }}>已完成</span>
            </Checkbox>
          )}
        </div>

        {/* Book tip inline */}
        {step.book_tip && (
          <div className="ap-book-tip">
            <BookOutlined style={{ color: "var(--td-primary)", marginRight: 6 }} />
            <span>{step.book_tip}</span>
          </div>
        )}

        {/* Clickable Knowledge capsules */}
        {step.related_knowledge && step.related_knowledge.length > 0 && (
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 10, alignItems: "center" }}>
            <span style={{ fontSize: 11, color: "var(--td-text-muted)" }}>点击概念胶囊速查：</span>
            {step.related_knowledge.map((kid) => {
              const km = kmById[kid];
              const isOpen = openConceptId === kid;
              return (
                <Tag
                  key={kid}
                  style={{ fontSize: 11, margin: 0, cursor: "pointer" }}
                  color={isOpen ? "purple" : "geekblue"}
                  onClick={() => setOpenConceptId(isOpen ? null : kid)}
                >
                  {km ? `${km.name}${km.book_ref ? ` · ${km.book_ref}` : ""}` : kid}
                </Tag>
              );
            })}
          </div>
        )}

        {/* Expanded inline concept capsule */}
        {activeConcept && (
          <div className="ap-concept-capsule">
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 4 }}>
              <Text strong style={{ fontSize: 13, color: "var(--td-purple)" }}>
                {activeConcept.id}: {activeConcept.name}
              </Text>
              {activeConcept.book_ref && (
                <Tag color="teal" icon={<BookOutlined />} style={{ margin: 0, fontSize: 11 }}>
                  {activeConcept.book_ref}
                </Tag>
              )}
            </div>
            {activeConcept.why_now && (
              <div style={{ fontSize: 12, color: "var(--td-primary-hover)", marginBottom: 4 }}>
                {activeConcept.why_now}
              </div>
            )}
            <MarkdownContent content={activeConcept.quick_explain || activeConcept.full_explain} />
          </div>
        )}

        {/* Step detail content */}
        {step.detail && (
          <div className="ap-step-card__detail">
            <MarkdownContent content={step.detail} />
          </div>
        )}

        {/* Inline Visual TODO anchored to this sub-step */}
        {inlineVisuals.length > 0 && (
          <div style={{ display: "flex", flexDirection: "column", gap: 8, marginBottom: 12 }}>
            {inlineVisuals.map((v) => (
              <VisualTodoItemCard
                key={v.id || v.title}
                item={v}
                isDone={Boolean(visualStatus[v.id] ?? (v.status === "done"))}
                onToggleDone={onToggleVisualStatus}
              />
            ))}
          </div>
        )}

        {/* ── AI 详细讲解 section ── */}
        <div className="ap-step-card__ai">
          {!aiContent[safeIdx] && loadingIdx !== safeIdx && (
            <Button
              icon={<RobotOutlined />}
              onClick={() => handleExplain(safeIdx, step.action + (step.detail ? ": " + step.detail : ""))}
              className="ap-explain-btn"
            >
              AI 增量讲解（直觉 + 极小例子 + 核心代码）
            </Button>
          )}
          {loadingIdx === safeIdx && (
            <div className="ap-loading">
              <Spin size="small" />
              <Text style={{ color: "var(--td-text-muted)", fontSize: 13 }}>正在生成精简增量讲解...</Text>
            </div>
          )}
          {aiContent[safeIdx] && loadingIdx !== safeIdx && (
            <div className="ap-ai-box">
              <div className="ap-ai-box__label" style={{ justifyContent: "space-between" }}>
                <span style={{ display: "flex", alignItems: "center", gap: 5 }}>
                  <RobotOutlined style={{ color: "var(--td-primary)" }} /> AI 讲解
                </span>
                <Button
                  size="small"
                  type="text"
                  icon={<ReloadOutlined />}
                  onClick={() => handleExplain(safeIdx, step.action + (step.detail ? ": " + step.detail : ""), true)}
                  style={{ fontSize: 11, color: "var(--td-text-muted)" }}
                >
                  用精简版重新生成此小步
                </Button>
              </div>
              <div className="ap-ai-box__content">
                <MarkdownContent content={aiContent[safeIdx]} />
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ── Navigation footer ── */}
      <div className="ap-stepper__footer">
        <Button
          onClick={() => goTo(Math.max(0, safeIdx - 1))}
          disabled={safeIdx === 0}
          icon={<CaretRightOutlined style={{ transform: "rotate(180deg)" }} />}
        >
          上一步
        </Button>

        {!isLast ? (
          <Button
            type="primary"
            icon={<ArrowRightOutlined />}
            onClick={() => goTo(currentIdx + 1)}
          >
            下一步
          </Button>
        ) : (
          <Tag color="success" style={{ padding: "4px 12px", fontSize: 13 }}>
            <CheckCircleOutlined /> 全部完成
          </Tag>
        )}
      </div>
    </div>
  );
}

// ─── Practice Section ───
function PracticeSection({ practice }) {
  if (!practice || practice.length === 0) return null;
  const levelIcons = {
    "复现": "1",
    "探索": "2",
    "巩固": "3",
    "检验": "4",
    "创新": "5",
  };
  const levelColors = {
    "复现": "var(--td-primary)",
    "探索": "#3b82f6",
    "巩固": "#f59e0b",
    "检验": "var(--td-purple)",
    "创新": "#ef4444",
  };

  return (
    <div className="micro-section">
      <div className="micro-section__header">
        <ExperimentOutlined className="micro-section__icon" style={{ color: "var(--td-primary)" }} />
        <span>动手实践</span>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {practice.map((p, i) => (
          <div key={i} className="practice-card">
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <div className="practice-level" style={{ background: levelColors[p.level] || "var(--td-primary)" }}>
                {levelIcons[p.level] || i + 1}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <Tag color={levelColors[p.level]} style={{ fontSize: 10, margin: 0 }}>{p.level}</Tag>
                  <Text style={{ fontSize: 13 }}>{p.task}</Text>
                </div>
                {p.hint && (
                  <div style={{ fontSize: 12, color: "var(--td-text-muted)", marginTop: 3, paddingLeft: 0 }}>
                    {p.hint}
                  </div>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Self Test Section ───
function SelfTestSection({ selfTest }) {
  const [revealed, setRevealed] = useState({});

  if (!selfTest) return null;

  // LLM-generated data can occasionally emit a single object (or an indexed
  // map) where a list is expected. Coerce defensively so a malformed step
  // can't crash the whole panel.
  const toArray = (v) => {
    if (Array.isArray(v)) return v;
    if (v && typeof v === "object") return v.question ? [v] : Object.values(v);
    return [];
  };

  const allQuestions = [
    ...toArray(selfTest.concept).map((q, i) => ({ ...q, type: "概念", key: `c${i}` })),
    ...toArray(selfTest.code).map((q, i) => ({ ...q, type: "代码", key: `d${i}` })),
    ...toArray(selfTest.open).map((q, i) => ({ ...q, type: "开放", key: `o${i}`, answer: q.thinking_direction })),
  ];

  if (allQuestions.length === 0) return null;

  const typeColors = { "概念": "processing", "代码": "purple", "开放": "warning" };

  return (
    <div className="micro-section">
      <div className="micro-section__header">
        <TrophyOutlined className="micro-section__icon" style={{ color: "#f59e0b" }} />
        <span>自测检验</span>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {allQuestions.map((q) => (
          <div key={q.key} className="selftest-card">
            <div style={{ display: "flex", alignItems: "flex-start", gap: 6 }}>
              <Tag color={typeColors[q.type] || "default"} style={{ fontSize: 10, margin: 0, flexShrink: 0 }}>{q.type}</Tag>
              <Text style={{ fontSize: 13, flex: 1 }}>{q.question}</Text>
            </div>
            {!revealed[q.key] ? (
              <Button size="small" type="link" onClick={() => setRevealed((prev) => ({ ...prev, [q.key]: true }))}
                style={{ padding: 0, marginTop: 6 }}
              >
                查看答案
              </Button>
            ) : (
              <div className="selftest-answer">
                <MarkdownContent content={q.answer} />
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Debug Guide Section ───
function DebugGuideSection({ debugGuide }) {
  if (!debugGuide) return null;
  const bugs = debugGuide.common_bugs || [];
  const checklist = debugGuide.performance_checklist || [];
  if (bugs.length === 0 && checklist.length === 0) return null;

  return (
    <div className="micro-section">
      <div className="micro-section__header">
        <BugOutlined className="micro-section__icon" style={{ color: "#ef4444" }} />
        <span>调试指南</span>
      </div>
      {bugs.length > 0 && (
        <div style={{ marginBottom: 12 }}>
          {bugs.map((b, i) => (
            <div key={i} className="debug-card">
              <div style={{ fontSize: 12.5 }}>
                <Text strong style={{ color: "#ef4444" }}>症状：</Text>{b.symptom}
              </div>
              <div style={{ fontSize: 12.5, marginTop: 3 }}>
                <Text strong style={{ color: "var(--td-text)" }}>原因：</Text>{b.cause}
              </div>
              <div style={{ fontSize: 12.5, marginTop: 3 }}>
                <Text strong style={{ color: "var(--td-success)" }}>修复：</Text>{b.fix}
              </div>
            </div>
          ))}
        </div>
      )}
      {checklist.length > 0 && (
        <div>
          <Text strong style={{ fontSize: 12.5, display: "block", marginBottom: 6 }}>检查清单</Text>
          {checklist.map((c, i) => (
            <div key={i} style={{ fontSize: 12.5, color: "var(--td-text-secondary)", paddingLeft: 8, marginBottom: 3 }}>
              {c}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ─── Micro Experiments ("改一行看变化") ───
function MicroExperimentSection({ experiments = [] }) {
  if (!experiments || experiments.length === 0) return null;
  return (
    <div className="micro-section">
      <div className="micro-section__header">
        <ThunderboltOutlined className="micro-section__icon" style={{ color: "#f59e0b" }} />
        <span>10分钟「改一行看变化」破坏性小实验</span>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {experiments.map((exp, i) => (
          <div key={i} className="micro-exp-card">
            <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 4 }}>{exp.title}</div>
            <div style={{ fontSize: 12.5, color: "var(--td-text-secondary)", lineHeight: 1.6 }}>
              <div><Text strong>改动：</Text>{exp.change_what}</div>
              <div><Text strong>现象：</Text>{exp.expected_effect}</div>
              <div><Text strong style={{ color: "var(--td-primary-hover)" }}>揭示原理：</Text>{exp.why_it_matters}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Study Checkpoint Bar (1h/day resume hook + completion toggle) ───
function CheckpointBar({
  totalSubSteps = 0,
  checkedSubSteps = {},
  checkpointNote = "",
  onSaveNote,
  isCompleted = false,
  onToggleComplete,
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(checkpointNote || "");
  const doneCount = Object.values(checkedSubSteps || {}).filter(Boolean).length;

  return (
    <div className="checkpoint-bar">
      <div className="checkpoint-bar__top">
        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", flex: 1 }}>
          <ClockCircleOutlined style={{ color: "var(--td-primary)" }} />
          <Text strong style={{ fontSize: 12.5 }}>今日 1 小时断点备忘</Text>
          {totalSubSteps > 0 && (
            <Tag color={doneCount === totalSubSteps ? "success" : "processing"} style={{ margin: 0, fontSize: 11 }}>
              小步打卡 {doneCount} / {totalSubSteps}
            </Tag>
          )}
        </div>
        <div style={{ display: "flex", gap: 6 }}>
          <Button size="small" onClick={() => { setDraft(checkpointNote || ""); setEditing((v) => !v); }}>
            {editing ? "取消" : checkpointNote ? "修改断点" : "记断点备忘"}
          </Button>
          {onToggleComplete && (
            <Button
              size="small"
              type={isCompleted ? "default" : "primary"}
              icon={<CheckCircleOutlined />}
              onClick={onToggleComplete}
            >
              {isCompleted ? "已完成 ✓" : "打卡完成本步"}
            </Button>
          )}
        </div>
      </div>

      {!editing && checkpointNote && (
        <div className="checkpoint-bar__note">
          上次学习留痕：{checkpointNote}
        </div>
      )}

      {editing && (
        <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
          <Input
            size="small"
            placeholder="记一句下次从哪继续（如：已看懂 zero_grad，下次跑通 Listing 5.3）"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onPressEnter={() => { onSaveNote?.(draft); setEditing(false); }}
          />
          <Button size="small" type="primary" onClick={() => { onSaveNote?.(draft); setEditing(false); }}>
            保存
          </Button>
        </div>
      )}
    </div>
  );
}

// ─── Exercise (unchanged) ───
function StepExercise({ stepTitle, stepObjective, priorSteps = [], chapterRefs = [], exerciseCache, onExerciseCacheUpdate }) {
  const [answer, setAnswer] = useState(exerciseCache?.answer || "");
  const [feedback, setFeedback] = useState(exerciseCache?.feedback || null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    if (!answer.trim() || loading) return;
    setLoading(true);
    try {
      const res = await chatWithModel(
        `请评估我对这个知识点的理解是否正确，并给出反馈。\n\n步骤主题：${stepTitle}\n我的回答：${answer}`,
        stepTitle,
        stepObjective,
        [],
        priorSteps,
        chapterRefs
      );
      setFeedback(res.answer);
      onExerciseCacheUpdate({ answer, feedback: res.answer });
    } catch (err) {
      setFeedback("评估失败: " + err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="exercise-block">
      <Text strong style={{ display: "block", marginBottom: 8, fontFamily: "var(--font-heading)" }}>
        <CheckCircleOutlined style={{ color: "var(--td-success)", marginRight: 6 }} />
        验证理解（费曼自检）
      </Text>
      <Text style={{ display: "block", marginBottom: 12, fontSize: 13, color: "var(--td-text-secondary)" }}>
        用 2-3 句话用大白话复述这一步解决了什么问题，AI 会帮你检查理解是否准确
      </Text>
      <div style={{ display: "flex", gap: 8 }}>
        <Input.TextArea rows={2} placeholder={`用一句话描述：${stepTitle}`}
          value={answer} onChange={(e) => setAnswer(e.target.value)} disabled={loading}
        />
        <Button type="primary" icon={<SendOutlined />} onClick={handleSubmit}
          loading={loading} style={{ alignSelf: "flex-end" }}
        >
          提交
        </Button>
      </div>
      {feedback && (
        <div className="ai-content-box ai-content-box--success" style={{ marginTop: 12 }}>
          <Text style={{ fontSize: 12, color: "var(--td-text-muted)" }}><RobotOutlined /> AI 反馈</Text>
          <div style={{ marginTop: 6 }}><MarkdownContent content={feedback} /></div>
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════
// Main Component
// ═══════════════════════════════════════════
export default function StepActionPanel({
  currentStep,
  stepDetail,
  detailLoading,
  aiCache,
  onAiCacheUpdate,
  onRegenerate,
  priorSteps = [],
  isCompleted = false,
  onToggleComplete,
}) {
  const [mode, setMode] = useState(aiCache?.mode || "idle");
  const [chatMessages, setChatMessages] = useState(aiCache?.chat || []);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);

  // Micro-course fields
  const background = stepDetail?.background;
  const knowledgeMap = stepDetail?.knowledge_map;
  const actionSteps = stepDetail?.action_steps;
  const practice = stepDetail?.practice;
  const selfTest = stepDetail?.self_test;
  const debugGuide = stepDetail?.debug_guide;
  const relatedReading = stepDetail?.related_reading;
  const bookExcerpts = stepDetail?.book_excerpts || [];
  const visualTodos = stepDetail?.visual_todos || [];
  const microExperiments = stepDetail?.micro_experiments || [];

  const checkedSubSteps = aiCache?.checkedSubSteps || {};
  const visualStatus = aiCache?.visualStatus || {};
  const customVisualTodos = aiCache?.customVisualTodos || [];
  const checkpointNote = aiCache?.checkpointNote || "";

  const toggleSubStep = (idx) => {
    const next = { ...checkedSubSteps, [idx]: !checkedSubSteps[idx] };
    onAiCacheUpdate("checkedSubSteps", next);
  };

  const toggleVisualStatus = (vid) => {
    const cur = visualStatus[vid];
    onAiCacheUpdate("visualStatus", { ...visualStatus, [vid]: !cur });
  };

  const addCustomVisualTodo = (todo) => {
    onAiCacheUpdate("customVisualTodos", [...customVisualTodos, todo]);
  };

  const switchMode = (newMode) => {
    setMode(newMode);
    onAiCacheUpdate("mode", newMode);
  };

  const handleChatSend = async () => {
    const q = chatInput.trim();
    if (!q || chatLoading) return;
    const newMsgs = [...chatMessages, { role: "user", content: q }];
    setChatMessages(newMsgs);
    setChatInput("");
    setChatLoading(true);
    try {
      const res = await chatWithModel(
        q,
        currentStep.title,
        currentStep.objective || "",
        chatMessages,
        priorSteps,
        currentStep.chapter_refs || []
      );
      const finalMsgs = [...newMsgs, { role: "assistant", content: res.answer }];
      setChatMessages(finalMsgs);
      onAiCacheUpdate("chat", finalMsgs);
    } catch (err) {
      const finalMsgs = [...newMsgs, { role: "assistant", content: "回答失败: " + err.message }];
      setChatMessages(finalMsgs);
      onAiCacheUpdate("chat", finalMsgs);
    } finally {
      setChatLoading(false);
    }
  };

  // ─── Render mode content ───
  const renderModeContent = () => {
    // --- IDLE ---
    if (mode === "idle") {
      return (
        <div className="fade-in">
          <BackgroundSection background={background} />
          <RelatedReading
            relatedReading={relatedReading}
            chapterRefs={currentStep.chapter_refs || []}
            bookExcerpts={bookExcerpts}
          />

          <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 24 }}>
            <Button type="primary" size="large" icon={<PlayCircleOutlined />}
              onClick={() => switchMode("learning")} disabled={detailLoading} block className="action-card-primary"
            >
              开始自主学习
            </Button>
            <Button size="large" icon={<RocketOutlined />}
              onClick={() => switchMode("autopilot")} disabled={detailLoading} block className="action-card-autopilot"
            >
              带我做完这个步骤（Auto Pilot）
            </Button>
          </div>
        </div>
      );
    }

    // --- AUTOPILOT ---
    if (mode === "autopilot") {
      return (
        <div className="fade-in">
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 14 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <RocketOutlined style={{ color: "var(--td-purple)", fontSize: 18 }} />
              <Title level={5} className="autopilot-header" style={{ margin: 0 }}>Auto Pilot 增量微课</Title>
            </div>
            <Button size="small" onClick={() => switchMode("learning")}>切换到自主学习</Button>
          </div>

          <CheckpointBar
            totalSubSteps={(actionSteps || []).length}
            checkedSubSteps={checkedSubSteps}
            checkpointNote={checkpointNote}
            onSaveNote={(note) => onAiCacheUpdate("checkpointNote", note)}
            isCompleted={isCompleted}
            onToggleComplete={onToggleComplete}
          />

          <BackgroundSection background={background} />

          {/* 原书阅读坐标置顶，做之前就知道看书哪一节 */}
          <RelatedReading
            relatedReading={relatedReading}
            chapterRefs={currentStep.chapter_refs || []}
            bookExcerpts={bookExcerpts}
          />

          {/* 知识导航前置为"先修 -> 本步核心"流 */}
          <KnowledgeMapSection knowledgeMap={knowledgeMap} priorSteps={priorSteps} />

          <div className="micro-section">
            <div className="micro-section__header">
              <RocketOutlined className="micro-section__icon" style={{ color: "var(--td-purple)" }} />
              <span>逐步操作（只聚焦本步新增）</span>
            </div>
            <AutoPilot
              actionSteps={actionSteps}
              knowledgeMap={knowledgeMap}
              stepTitle={currentStep.title}
              stepObjective={currentStep.objective || ""}
              chapterRefs={currentStep.chapter_refs || []}
              priorSteps={priorSteps}
              visualTodos={visualTodos}
              customVisualTodos={customVisualTodos}
              visualStatus={visualStatus}
              onToggleVisualStatus={toggleVisualStatus}
              checkedSubSteps={checkedSubSteps}
              onToggleSubStep={toggleSubStep}
              autopilotCache={aiCache?.autopilot || {}}
              autopilotIdx={aiCache?.autopilotIdx || 0}
              onAutopilotUpdate={(content, idx) => {
                onAiCacheUpdate("autopilot", content);
                onAiCacheUpdate("autopilotIdx", idx);
              }}
            />
          </div>

          <VisualTodoSection
            visualTodos={visualTodos}
            customTodos={customVisualTodos}
            visualStatus={visualStatus}
            onToggleStatus={toggleVisualStatus}
            onAddCustomTodo={addCustomVisualTodo}
            currentActionOrder={(aiCache?.autopilotIdx || 0) + 1}
          />

          <MicroExperimentSection experiments={microExperiments} />
          <PracticeSection practice={practice} />
          <SelfTestSection selfTest={selfTest} />
          <DebugGuideSection debugGuide={debugGuide} />

          <StepExercise
            stepTitle={currentStep.title}
            stepObjective={currentStep.objective || ""}
            priorSteps={priorSteps}
            chapterRefs={currentStep.chapter_refs || []}
            exerciseCache={aiCache?.exercise || null}
            onExerciseCacheUpdate={(data) => onAiCacheUpdate("exercise", data)}
          />
        </div>
      );
    }

    // --- LEARNING ---
    return (
      <div className="fade-in">
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 14 }}>
          <div className="section-label">
            <PlayCircleOutlined className="section-label__icon" />
            自主学习
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            <Button size="small" type="link" onClick={() => switchMode("autopilot")} icon={<RocketOutlined />}>
              Auto Pilot
            </Button>
            <Button size="small" type="link" onClick={() => switchMode("idle")}>返回</Button>
          </div>
        </div>

        <CheckpointBar
          totalSubSteps={(actionSteps || []).length}
          checkedSubSteps={checkedSubSteps}
          checkpointNote={checkpointNote}
          onSaveNote={(note) => onAiCacheUpdate("checkpointNote", note)}
          isCompleted={isCompleted}
          onToggleComplete={onToggleComplete}
        />

        <BackgroundSection background={background} />

        <RelatedReading
          relatedReading={relatedReading}
          chapterRefs={currentStep.chapter_refs || []}
          bookExcerpts={bookExcerpts}
        />

        <KnowledgeMapSection knowledgeMap={knowledgeMap} priorSteps={priorSteps} />

        {/* Action steps (with checkboxes in learning mode) */}
        {actionSteps && actionSteps.length > 0 && (
          <div className="micro-section">
            <div className="micro-section__header">
              <PlayCircleOutlined className="micro-section__icon" style={{ color: "var(--td-primary)" }} />
              <span>操作步骤</span>
            </div>
            {actionSteps.map((step, i) => {
              const inlineEmbeds = [...(visualTodos || []), ...(customVisualTodos || [])].filter(
                (v) => Number(v.trigger_after_action) === i + 1 && v.embed_url
              );
              return (
                <div key={i} className="content-card" style={{ display: "flex", alignItems: "flex-start", gap: 10, marginBottom: 6 }}>
                  <div className="num-circle num-circle--path" style={{ marginTop: 2 }}>{i + 1}</div>
                  <div style={{ flex: 1 }}>
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
                      <Text strong>{step.action}</Text>
                      <Checkbox checked={Boolean(checkedSubSteps[i])} onChange={() => toggleSubStep(i)} />
                    </div>
                    {step.book_tip && (
                      <div style={{ fontSize: 12, color: "var(--td-primary-hover)", marginTop: 2 }}>
                        <BookOutlined style={{ marginRight: 4 }} />{step.book_tip}
                      </div>
                    )}
                    {step.detail && (
                      <div style={{ color: "var(--td-text-secondary)", fontSize: 13, marginTop: 2, lineHeight: 1.6 }}>
                        <MarkdownContent content={step.detail} />
                      </div>
                    )}
                    {inlineEmbeds.length > 0 && (
                      <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 10 }}>
                        {inlineEmbeds.map((v) => (
                          <VisualTodoItemCard
                            key={v.id || v.title}
                            item={v}
                            isDone={Boolean(visualStatus[v.id] ?? (v.status === "done" || v.status === "ready"))}
                            onToggleDone={toggleVisualStatus}
                          />
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        <VisualTodoSection
          visualTodos={visualTodos}
          customTodos={customVisualTodos}
          visualStatus={visualStatus}
          onToggleStatus={toggleVisualStatus}
          onAddCustomTodo={addCustomVisualTodo}
        />

        <MicroExperimentSection experiments={microExperiments} />
        <PracticeSection practice={practice} />
        <SelfTestSection selfTest={selfTest} />
        <DebugGuideSection debugGuide={debugGuide} />

        <StepExercise
          stepTitle={currentStep.title}
          stepObjective={currentStep.objective || ""}
          priorSteps={priorSteps}
          chapterRefs={currentStep.chapter_refs || []}
          exerciseCache={aiCache?.exercise || null}
          onExerciseCacheUpdate={(data) => onAiCacheUpdate("exercise", data)}
        />
      </div>
    );
  };

  return (
    <div className="step-panel-container">
      <div className="step-panel-content">
        {/* Step header */}
        <div style={{ marginBottom: 20 }}>
          <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 12 }}>
            <Title level={4} className="step-header__title" style={{ marginBottom: 2, flex: 1 }}>
              Step {currentStep.step_id?.replace("step_", "")}: {currentStep.title}
            </Title>
            {stepDetail && !detailLoading && (
              <Button size="small" icon={<ReloadOutlined />} onClick={onRegenerate} className="regenerate-btn">
                重新生成（更详细）
              </Button>
            )}
          </div>
          {currentStep.objective && (
            <div className="step-header__objective">{currentStep.objective}</div>
          )}
          {currentStep.deliverable && (
            <div style={{ fontSize: 12.5, color: "var(--td-text-secondary)", marginTop: 6 }}>
              <span style={{ fontWeight: 600, color: "var(--td-primary)" }}>交付物：</span>{currentStep.deliverable}
            </div>
          )}
          {currentStep.key_concepts && currentStep.key_concepts.length > 0 && (
            <div style={{ display: "flex", flexWrap: "wrap", gap: 4, marginTop: 8 }}>
              {currentStep.key_concepts.map((c, i) => (
                <Tag key={i} color="var(--td-primary)" style={{ fontSize: 11, margin: 0 }}>{c}</Tag>
              ))}
            </div>
          )}
        </div>

        {renderModeContent()}

        {/* Chat messages */}
        {mode !== "idle" && (
          <div style={{ marginTop: 28, borderTop: "1px solid var(--td-border-light)", paddingTop: 20 }}>
            {chatMessages.length > 0 && (
              <div style={{ marginBottom: 14 }}>
                <div className="section-label" style={{ marginBottom: 12 }}>
                  <RobotOutlined className="section-label__icon" />
                  AI 对话
                </div>
                {chatMessages.map((msg, i) => (
                  <div key={i} className={`chat-msg ${msg.role === "user" ? "chat-msg--user" : "chat-msg--assistant"}`}>
                    {msg.role === "user" ? (
                      <div style={{ lineHeight: 1.6 }}>{msg.content}</div>
                    ) : (
                      <MarkdownContent content={msg.content} />
                    )}
                  </div>
                ))}
                {chatLoading && (
                  <div style={{ padding: 8 }}>
                    <Spin size="small" /> <Text style={{ color: "var(--td-text-muted)" }}>思考中...</Text>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Fixed chat input */}
      {mode !== "idle" && (
        <div className="chat-input-fixed">
          <RobotOutlined style={{ color: "var(--td-primary)", fontSize: 16, flexShrink: 0 }} />
          <Input placeholder="有什么不明白的？直接问 AI..."
            value={chatInput} onChange={(e) => setChatInput(e.target.value)}
            onPressEnter={handleChatSend} disabled={chatLoading} style={{ flex: 1 }}
          />
          <Button type="primary" icon={<SendOutlined />} onClick={handleChatSend} loading={chatLoading}>
            发送
          </Button>
        </div>
      )}
    </div>
  );
}
