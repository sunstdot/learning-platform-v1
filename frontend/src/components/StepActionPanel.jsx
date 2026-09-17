import React, { useState } from "react";
import { Button, Typography, Tag, Input, Spin } from "antd";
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
} from "@ant-design/icons";
import { chatWithModel } from "../api/client";
import MarkdownContent from "./MarkdownContent";
import { buildAutopilotPrompt } from "../utils/autopilotPrompt";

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

// ─── Knowledge Map Section ───
function KnowledgeMapSection({ knowledgeMap }) {
  const [expandedId, setExpandedId] = useState(null);
  const [depthMode, setDepthMode] = useState({}); // { k1: "quick" | "full" | "deep" }

  if (!knowledgeMap || knowledgeMap.length === 0) return null;

  const masteryColors = {
    "了解": "default",
    "理解": "processing",
    "能实现": "success",
    "能优化": "warning",
  };

  return (
    <div className="micro-section">
      <div className="micro-section__header">
        <NodeIndexOutlined className="micro-section__icon" style={{ color: "var(--td-purple)" }} />
        <span>知识图谱</span>
        <Text style={{ fontSize: 11, color: "var(--td-text-muted)", marginLeft: "auto" }}>
          按依赖顺序排列，点击展开
        </Text>
      </div>
      <div className="knowledge-map-list">
        {knowledgeMap.map((k) => {
          const isExpanded = expandedId === k.id;
          const depth = depthMode[k.id] || "quick";
          return (
            <div key={k.id} className={`km-card ${isExpanded ? "km-card--expanded" : ""}`}>
              <div className="km-card__header" onClick={() => setExpandedId(isExpanded ? null : k.id)}>
                <span className="km-card__id">{k.id}</span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <Text strong style={{ fontSize: 13 }}>{k.name}</Text>
                  <div style={{ display: "flex", gap: 4, marginTop: 3, flexWrap: "wrap", alignItems: "center" }}>
                    <Tag color={masteryColors[k.mastery] || "default"} style={{ fontSize: 10, margin: 0 }}>
                      {k.mastery}
                    </Tag>
                    {k.time_minutes && (
                      <span style={{ fontSize: 10.5, color: "var(--td-text-muted)" }}>~{k.time_minutes}min</span>
                    )}
                    {k.depends_on && k.depends_on.length > 0 && (
                      <span style={{ fontSize: 10.5, color: "var(--td-text-muted)" }}>
                        依赖: {k.depends_on.join(", ")}
                      </span>
                    )}
                  </div>
                </div>
                <CaretRightOutlined style={{ color: "var(--td-text-muted)", fontSize: 11, transform: isExpanded ? "rotate(90deg)" : "none", transition: "transform 0.2s" }} />
              </div>

              {isExpanded && (
                <div className="km-card__body">
                  {k.book_ref && (
                    <div style={{ fontSize: 11.5, color: "var(--td-text-muted)", marginBottom: 8 }}>
                      <BookOutlined style={{ marginRight: 4 }} /> {k.book_ref}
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
function AutoPilot({ actionSteps, knowledgeMap, stepTitle, stepObjective, autopilotCache, autopilotIdx, onAutopilotUpdate, learningContext }) {
  const [currentIdx, setCurrentIdx] = useState(autopilotIdx || 0);
  const [aiContent, setAiContent] = useState(autopilotCache || {});
  const [loadingIdx, setLoadingIdx] = useState(null);

  const handleExplain = async (idx) => {
    if (aiContent[idx]) return;
    setLoadingIdx(idx);
    try {
      const res = await chatWithModel(
        buildAutopilotPrompt(actionSteps, idx),
        stepTitle,
        stepObjective,
        [],
        learningContext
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
    onAutopilotUpdate(aiContent, idx);
  };

  if (!actionSteps || actionSteps.length === 0) return null;

  const total = actionSteps.length;
  const step = actionSteps[currentIdx];
  const isLast = currentIdx === total - 1;

  // Build a quick lookup for knowledge names
  const kmLookup = {};
  (knowledgeMap || []).forEach((k) => { kmLookup[k.id] = k.name; });

  return (
    <div className="ap-stepper">
      {/* ── Progress bar + counter ── */}
      <div className="ap-stepper__topbar">
        <div className="ap-progress-bar">
          <div
            className="ap-progress-bar__fill"
            style={{ width: `${((currentIdx) / total) * 100}%` }}
          />
        </div>
        <span className="ap-stepper__counter">{currentIdx + 1} / {total}</span>
      </div>

      {/* ── Step dots timeline ── */}
      <div className="ap-dots">
        {actionSteps.map((_, i) => (
          <div
            key={i}
            className={`ap-dot ${i < currentIdx ? "ap-dot--done" : i === currentIdx ? "ap-dot--active" : "ap-dot--future"}`}
            onClick={() => goTo(i)}
            title={actionSteps[i].action}
          >
            {i < currentIdx ? <CheckCircleOutlined style={{ fontSize: 10 }} /> : i + 1}
          </div>
        ))}
      </div>

      {/* ── Current step card ── */}
      <div className="ap-step-card">
        {/* Step title */}
        <div className="ap-step-card__title">
          <div className="ap-step-num">{currentIdx + 1}</div>
          <Text strong style={{ fontSize: 15, flex: 1, lineHeight: 1.4 }}>{step.action}</Text>
        </div>

        {/* Knowledge tags */}
        {step.related_knowledge && step.related_knowledge.length > 0 && (
          <div style={{ display: "flex", gap: 4, flexWrap: "wrap", marginBottom: 10 }}>
            {step.related_knowledge.map((kid) => (
              <Tag key={kid} style={{ fontSize: 10, margin: 0 }} color="purple">
                {kmLookup[kid] || kid}
              </Tag>
            ))}
          </div>
        )}

        {/* Step detail content */}
        {step.detail && (
          <div className="ap-step-card__detail">
            <MarkdownContent content={step.detail} />
          </div>
        )}

        {/* ── AI 详细讲解 section ── */}
        <div className="ap-step-card__ai">
          {!aiContent[currentIdx] && loadingIdx !== currentIdx && (
            <Button
              icon={<RobotOutlined />}
              onClick={() => handleExplain(currentIdx)}
              className="ap-explain-btn"
            >
              AI 详细讲解
            </Button>
          )}
          {loadingIdx === currentIdx && (
            <div className="ap-loading">
              <Spin size="small" />
              <Text style={{ color: "var(--td-text-muted)", fontSize: 13 }}>正在讲解...</Text>
            </div>
          )}
          {aiContent[currentIdx] && (
            <div className="ap-ai-box">
              <div className="ap-ai-box__label">
                <RobotOutlined style={{ color: "var(--td-primary)" }} /> AI 讲解
              </div>
              <div className="ap-ai-box__content">
                <MarkdownContent content={aiContent[currentIdx]} />
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ── Navigation footer ── */}
      <div className="ap-stepper__footer">
        <Button
          onClick={() => goTo(Math.max(0, currentIdx - 1))}
          disabled={currentIdx === 0}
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

// ─── Exercise (unchanged) ───
function StepExercise({ stepTitle, stepObjective, exerciseCache, onExerciseCacheUpdate, learningContext }) {
  const [answer, setAnswer] = useState(exerciseCache?.answer || "");
  const [feedback, setFeedback] = useState(exerciseCache?.feedback || null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    if (!answer.trim() || loading) return;
    setLoading(true);
    try {
      const res = await chatWithModel(
        `请评估我对这个知识点的理解是否正确，并给出反馈。\n\n步骤主题：${stepTitle}\n我的回答：${answer}`,
        stepTitle, stepObjective, [], learningContext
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
        验证理解
      </Text>
      <Text style={{ display: "block", marginBottom: 12, fontSize: 13, color: "var(--td-text-secondary)" }}>
        用自己的话简要描述这一步的核心内容，AI 会帮你检查理解是否正确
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
  learningContext,
  isCovered,
  onMarkCovered,
  onUnmarkCovered,
  canUnmarkCovered,
}) {
  const [mode, setMode] = useState(aiCache?.mode || "idle");
  const [chatMessages, setChatMessages] = useState(aiCache?.chat || []);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);

  // New micro-course fields
  const background = stepDetail?.background;
  const knowledgeMap = stepDetail?.knowledge_map;
  const actionSteps = stepDetail?.action_steps;
  const practice = stepDetail?.practice;
  const selfTest = stepDetail?.self_test;
  const debugGuide = stepDetail?.debug_guide;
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
      const res = await chatWithModel(q, currentStep.title, currentStep.objective || "", chatMessages, learningContext);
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
          {/* Background — always show in idle as a preview */}
          <BackgroundSection background={background} />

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
              <Title level={5} className="autopilot-header" style={{ margin: 0 }}>Auto Pilot 模式</Title>
            </div>
            <Button size="small" onClick={() => switchMode("learning")}>切换到自主学习</Button>
          </div>

          <BackgroundSection background={background} />

          <div className="micro-section">
            <div className="micro-section__header">
              <RocketOutlined className="micro-section__icon" style={{ color: "var(--td-purple)" }} />
              <span>逐步操作</span>
            </div>
            <AutoPilot
              actionSteps={actionSteps}
              knowledgeMap={knowledgeMap}
              stepTitle={currentStep.title}
              stepObjective={currentStep.objective || ""}
              autopilotCache={aiCache?.autopilot || {}}
              autopilotIdx={aiCache?.autopilotIdx || 0}
              onAutopilotUpdate={(content, idx) => {
                onAiCacheUpdate("autopilot", content);
                onAiCacheUpdate("autopilotIdx", idx);
              }}
              learningContext={learningContext}
            />
          </div>

          <KnowledgeMapSection knowledgeMap={knowledgeMap} />

          <PracticeSection practice={practice} />
          <SelfTestSection selfTest={selfTest} />
          <DebugGuideSection debugGuide={debugGuide} />

          <StepExercise
            stepTitle={currentStep.title}
            stepObjective={currentStep.objective || ""}
            exerciseCache={aiCache?.exercise || null}
            onExerciseCacheUpdate={(data) => onAiCacheUpdate("exercise", data)}
            learningContext={learningContext}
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

        <BackgroundSection background={background} />

        <KnowledgeMapSection
          knowledgeMap={knowledgeMap}
          stepTitle={currentStep.title}
          stepObjective={currentStep.objective || ""}
          knowledgeCache={aiCache?.knowledge || {}}
          onKnowledgeCacheUpdate={(k, v) => onAiCacheUpdate("knowledge", { ...(aiCache?.knowledge || {}), [k]: v })}
        />

        {/* Action steps (read-only list in learning mode) */}
        {actionSteps && actionSteps.length > 0 && (
          <div className="micro-section">
            <div className="micro-section__header">
              <PlayCircleOutlined className="micro-section__icon" style={{ color: "var(--td-primary)" }} />
              <span>操作步骤</span>
            </div>
            {actionSteps.map((step, i) => (
              <div key={i} className="content-card" style={{ display: "flex", alignItems: "flex-start", gap: 10, marginBottom: 6 }}>
                <div className="num-circle num-circle--path" style={{ marginTop: 2 }}>{i + 1}</div>
                <div style={{ flex: 1 }}>
                  <Text strong>{step.action}</Text>
                  {step.detail && (
                    <div style={{ color: "var(--td-text-secondary)", fontSize: 13, marginTop: 2, lineHeight: 1.6 }}>
                      <MarkdownContent content={step.detail} />
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        <PracticeSection practice={practice} />
        <SelfTestSection selfTest={selfTest} />
        <DebugGuideSection debugGuide={debugGuide} />

        <StepExercise
          stepTitle={currentStep.title}
          stepObjective={currentStep.objective || ""}
          exerciseCache={aiCache?.exercise || null}
          onExerciseCacheUpdate={(data) => onAiCacheUpdate("exercise", data)}
          learningContext={learningContext}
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
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", justifyContent: "flex-end" }}>
              {isCovered ? (
                <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                  <Tag color="success" style={{ margin: 0 }}>已学过 · 可复习</Tag>
                  {canUnmarkCovered && <Button size="small" type="link" onClick={onUnmarkCovered}>撤销</Button>}
                </div>
              ) : (
                <Button size="small" icon={<CheckCircleOutlined />} onClick={onMarkCovered}
                  disabled={!stepDetail || detailLoading}>
                  标记本步已学过
                </Button>
              )}
              {stepDetail && !detailLoading && (
                <Button size="small" icon={<ReloadOutlined />} onClick={onRegenerate} className="regenerate-btn">
                  重新生成（聚焦新增）
                </Button>
              )}
            </div>
          </div>
          {currentStep.objective && (
            <div className="step-header__objective">{currentStep.objective}</div>
          )}
          {currentStep.deliverable && (
            <div style={{ fontSize: 12.5, color: "var(--td-text-secondary)", marginTop: 6 }}>
              <span style={{ fontWeight: 600, color: "var(--td-primary)" }}>交付物：</span>{currentStep.deliverable}
            </div>
          )}
          {currentStep.bridge_from_previous && (
            <div style={{ fontSize: 12.5, color: "var(--td-text-secondary)", marginTop: 6 }}>
              <span style={{ fontWeight: 600, color: "var(--td-purple)" }}>承接：</span>
              {currentStep.bridge_from_previous}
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
