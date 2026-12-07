import React, { useState, useEffect, useCallback, useRef } from "react";
import { Link } from "react-router-dom";
import { Layout, Typography, Button, message, Modal, Spin } from "antd";
import {
  PlusOutlined,
  HistoryOutlined,
  DeleteOutlined,
  CompassOutlined,
  BarChartOutlined,
  RadarChartOutlined,
  ArrowRightOutlined,
} from "@ant-design/icons";
import { fetchBooks, generateSteps, getStepDetail, chatWithModel, saveCacheToFile, loadCacheFromFile, regenerateRadar } from "../api/client";
import BookUpload from "../components/BookUpload";
import GoalInput from "../components/GoalInput";
import StepNavigation from "../components/StepNavigation";
import StepActionPanel from "../components/StepActionPanel";
import KnowledgePanel from "../components/KnowledgePanel";
import MarkdownContent from "../components/MarkdownContent";


// --- debounce helper ---
let _saveTimer = null;
function debouncedSaveCache(plans, activePlanKey) {
  clearTimeout(_saveTimer);
  _saveTimer = setTimeout(() => {
    saveCacheToFile(plans, activePlanKey).catch(() => { });
  }, 800);
}

function makePlanKey(bookId, goal) {
  return `${bookId}__${goal}`;
}

export default function LearningPage() {
  const [books, setBooks] = useState([]);
  const [showUpload, setShowUpload] = useState(false);

  // All saved plans: { [planKey]: { bookId, bookTitle, goal, steps, stepDetailCache, aiCache, currentStepId, createdAt } }
  const [plans, setPlans] = useState({});
  const [activePlanKey, setActivePlanKey] = useState(null);
  const [cacheLoaded, setCacheLoaded] = useState(false);

  const [stepsLoading, setStepsLoading] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");

  // Current plan state (derived from plans + activePlanKey)
  const [steps, setSteps] = useState([]);
  const [currentStep, setCurrentStep] = useState(null);
  const [stepDetail, setStepDetail] = useState(null);
  const [activeBookId, setActiveBookId] = useState(null);
  const [activeGoal, setActiveGoal] = useState("");
  const [stepDetailCache, setStepDetailCache] = useState({});
  const [aiCache, setAiCache] = useState({});
  const [completedSteps, setCompletedSteps] = useState({});

  // Right panel resizable
  const RIGHT_MIN = 260;
  const RIGHT_MAX = 600;
  const RIGHT_DEFAULT = 330;
  const [rightWidth, setRightWidth] = useState(RIGHT_DEFAULT);
  const isDragging = useRef(false);

  useEffect(() => {
    const handleMouseMove = (e) => {
      if (!isDragging.current) return;
      const newWidth = window.innerWidth - e.clientX;
      setRightWidth(Math.min(RIGHT_MAX, Math.max(RIGHT_MIN, newWidth)));
    };
    const handleMouseUp = () => {
      if (isDragging.current) {
        isDragging.current = false;
        document.body.style.cursor = "";
        document.body.style.userSelect = "";
      }
    };
    window.addEventListener("mousemove", handleMouseMove);
    window.addEventListener("mouseup", handleMouseUp);
    return () => {
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("mouseup", handleMouseUp);
    };
  }, []);

  const startDragRight = useCallback((e) => {
    e.preventDefault();
    isDragging.current = true;
    document.body.style.cursor = "col-resize";
    document.body.style.userSelect = "none";
  }, []);

  // "I'm stuck" modal
  const [stuckLoading, setStuckLoading] = useState(false);
  const [stuckAnswer, setStuckAnswer] = useState(null);

  // --- Load from file cache on mount ---
  useEffect(() => {
    fetchBooks().then((bks) => setBooks(bks)).catch(() => { });

    loadCacheFromFile().then((cached) => {
      if (cached?.plans) setPlans(cached.plans);
      if (cached?.activePlanKey) setActivePlanKey(cached.activePlanKey);
      if (cached?.activePlanKey && cached.plans?.[cached.activePlanKey]) {
        restorePlan(cached.plans[cached.activePlanKey], cached.activePlanKey);
      }
      setCacheLoaded(true);
    }).catch(() => {
      setCacheLoaded(true);
    });
  }, []);

  // --- Persist cache to file whenever plans change (only after initial load) ---
  useEffect(() => {
    if (!cacheLoaded) return;
    debouncedSaveCache(plans, activePlanKey);
  }, [plans, activePlanKey, cacheLoaded]);

  // --- Save current plan state back into plans ---
  const savePlanState = useCallback(() => {
    if (!activePlanKey || steps.length === 0) return;
    setPlans((prev) => ({
      ...prev,
      [activePlanKey]: {
        ...(prev[activePlanKey] || {}),
        bookId: activeBookId,
        goal: activeGoal,
        steps,
        stepDetailCache,
        aiCache,
        completedSteps,
        currentStepId: currentStep?.step_id || null,
      },
    }));
  }, [activePlanKey, activeBookId, activeGoal, steps, stepDetailCache, aiCache, completedSteps, currentStep]);

  // Auto-save current plan on changes
  useEffect(() => {
    savePlanState();
  }, [steps, stepDetailCache, aiCache, completedSteps, currentStep, savePlanState]);

  // Auto-fetch step detail if restored from cache but detail is missing
  useEffect(() => {
    if (cacheLoaded && currentStep && !stepDetail && !detailLoading && activeBookId) {
      handleStepSelect(currentStep);
    }
  }, [cacheLoaded]);

  // --- Restore a plan ---
  const restorePlan = (plan, key) => {
    setActivePlanKey(key);
    setActiveBookId(plan.bookId);
    setActiveGoal(plan.goal);
    setSteps(plan.steps || []);
    setStepDetailCache(plan.stepDetailCache || {});
    setAiCache(plan.aiCache || {});
    setCompletedSteps(plan.completedSteps || {});

    if (plan.currentStepId && plan.steps) {
      const step = plan.steps.find((s) => s.step_id === plan.currentStepId);
      if (step) {
        setCurrentStep(step);
        setStepDetail(plan.stepDetailCache?.[step.step_id] || null);
      } else {
        setCurrentStep(null);
        setStepDetail(null);
      }
    } else {
      setCurrentStep(null);
      setStepDetail(null);
    }
  };

  const updateAiCache = useCallback((stepId, key, value) => {
    setAiCache((prev) => ({
      ...prev,
      [stepId]: {
        ...(prev[stepId] || {}),
        [key]: value,
      },
    }));
  }, []);

  const refreshBooks = useCallback(() => {
    fetchBooks().then((bks) => {
      setBooks(bks);
    }).catch(() => { });
  }, []);

  const handleBookParsed = useCallback(
    (result) => {
      refreshBooks();
      message.success(`已解析 ${result.title}，共 ${result.chunks?.length || 0} 个内容块`);
    },
    [refreshBooks]
  );

  const handleGenerateSteps = useCallback(
    async (goal, bookId) => {
      if (!bookId) {
        message.warning("请先选择一本书籍");
        return;
      }

      // Check if this plan already exists in cache
      const key = makePlanKey(bookId, goal);
      if (plans[key] && plans[key].steps?.length > 0) {
        restorePlan(plans[key], key);
        message.info("从缓存加载了已有的学习计划");
        return;
      }

      const bookTitle = books.find((b) => b.book_id === bookId)?.title || bookId;

      setStepsLoading(true);
      setSteps([]);
      setCurrentStep(null);
      setStepDetail(null);
      setActiveBookId(bookId);
      setActiveGoal(goal);
      setStepDetailCache({});
      setAiCache({});
      setCompletedSteps({});
      setActivePlanKey(key);
      setStatusMsg("正在分析学习目标...");

      try {
        await generateSteps(goal, bookId, (event, data) => {
          if (event === "status") {
            setStatusMsg(typeof data === "string" ? data : data.toString());
          } else if (event === "steps") {
            const newSteps = Array.isArray(data) ? data : [];
            setSteps(newSteps);
            setStatusMsg("");
            // Save new plan immediately
            setPlans((prev) => ({
              ...prev,
              [key]: {
                bookId,
                bookTitle,
                goal,
                steps: newSteps,
                stepDetailCache: {},
                aiCache: {},
                completedSteps: {},
                currentStepId: null,
                createdAt: Date.now(),
              },
            }));
          } else if (event === "error") {
            message.error("生成步骤失败: " + (typeof data === "string" ? data : JSON.stringify(data)));
            setStatusMsg("");
          }
        });
      } catch (err) {
        message.error("生成步骤失败: " + err.message);
      } finally {
        setStepsLoading(false);
        setStatusMsg("");
      }
    },
    [books, plans]
  );

  const getPriorStepsFor = useCallback(
    (stepId) => {
      const idx = steps.findIndex((s) => s.step_id === stepId);
      if (idx <= 0) return [];
      return steps.slice(0, idx).map((s) => ({
        step_id: s.step_id,
        title: s.title,
        deliverable: s.deliverable,
        key_concepts: s.key_concepts || [],
      }));
    },
    [steps]
  );

  const toggleStepCompleted = useCallback((stepId) => {
    setCompletedSteps((prev) => ({
      ...prev,
      [stepId]: !prev[stepId],
    }));
  }, []);

  const handleStepSelect = useCallback(
    async (step) => {
      setCurrentStep(step);

      if (stepDetailCache[step.step_id]) {
        setStepDetail(stepDetailCache[step.step_id]);
        return;
      }

      setDetailLoading(true);
      setStepDetail(null);
      setStatusMsg("正在编排步骤内容...");

      try {
        const priorSteps = getPriorStepsFor(step.step_id);
        await getStepDetail(step, activeBookId, (event, data) => {
          if (event === "status") {
            setStatusMsg(typeof data === "string" ? data : data.toString());
          } else if (event === "result") {
            // Main content (action_steps, knowledge_map, etc.) arrives first
            setStepDetail(data);
            setStepDetailCache((prev) => ({ ...prev, [step.step_id]: data }));
            setStatusMsg("");
          } else if (event === "radar") {
            // Radar arrives later — merge into existing stepDetail
            setStepDetail((prev) => prev ? { ...prev, learning_radar: data } : prev);
            setStepDetailCache((prev) => ({
              ...prev,
              [step.step_id]: prev[step.step_id]
                ? { ...prev[step.step_id], learning_radar: data }
                : prev[step.step_id],
            }));
          } else if (event === "error") {
            message.error("加载步骤详情失败: " + (typeof data === "string" ? data : JSON.stringify(data)));
            setStatusMsg("");
          }
        }, "normal", priorSteps);
      } catch (err) {
        message.error("加载步骤详情失败: " + err.message);
      } finally {
        setDetailLoading(false);
        setStatusMsg("");
      }
    },
    [activeBookId, stepDetailCache, getPriorStepsFor]
  );

  // Regenerate step detail with incremental detail
  const handleRegenerateStep = useCallback(
    async () => {
      if (!currentStep || !activeBookId) return;

      setDetailLoading(true);
      setStepDetail(null);
      setStatusMsg("正在重新生成增量微课...");

      // Clear stale autopilot cache while preserving user's checkpoint note & custom visual TODOs
      setAiCache((prev) => {
        const existing = prev[currentStep.step_id] || {};
        return {
          ...prev,
          [currentStep.step_id]: {
            ...existing,
            autopilot: {},
            autopilotIdx: 0,
            checkedSubSteps: {},
          },
        };
      });

      try {
        const priorSteps = getPriorStepsFor(currentStep.step_id);
        await getStepDetail(currentStep, activeBookId, (event, data) => {
          if (event === "status") {
            setStatusMsg(typeof data === "string" ? data : data.toString());
          } else if (event === "result") {
            setStepDetail(data);
            setStepDetailCache((prev) => ({ ...prev, [currentStep.step_id]: data }));
            setStatusMsg("");
          } else if (event === "radar") {
            setStepDetail((prev) => prev ? { ...prev, learning_radar: data } : prev);
            setStepDetailCache((prev) => ({
              ...prev,
              [currentStep.step_id]: prev[currentStep.step_id]
                ? { ...prev[currentStep.step_id], learning_radar: data }
                : prev[currentStep.step_id],
            }));
          } else if (event === "error") {
            message.error("重新生成失败: " + (typeof data === "string" ? data : JSON.stringify(data)));
            setStatusMsg("");
          }
        }, "detailed", priorSteps);
      } catch (err) {
        message.error("重新生成失败: " + err.message);
      } finally {
        setDetailLoading(false);
        setStatusMsg("");
      }
    },
    [currentStep, activeBookId, getPriorStepsFor]
  );

  // "I'm stuck" handler — with cache
  const handleStuck = useCallback(async () => {
    if (!currentStep) return;
    const stepId = currentStep.step_id;
    const cached = aiCache[stepId]?.stuck;
    if (cached) {
      setStuckAnswer(cached);
      return;
    }
    setStuckLoading(true);
    setStuckAnswer(null);
    try {
      const res = await chatWithModel(
        `我在学习这一步的时候卡住了，请用最简单的方式帮我理解，然后一步步带我做。\n\n步骤：${currentStep.title}\n目标：${currentStep.objective || ""}`,
        currentStep.title,
        currentStep.objective || ""
      );
      setStuckAnswer(res.answer);
      updateAiCache(stepId, "stuck", res.answer);
    } catch (err) {
      setStuckAnswer("获取帮助失败: " + err.message);
    } finally {
      setStuckLoading(false);
    }
  }, [currentStep, aiCache, updateAiCache]);

  // --- Regenerate radar for current step ---
  const handleRegenerateRadar = useCallback(async () => {
    if (!currentStep) return;
    const knowledgeMap = stepDetail?.knowledge_map || [];
    try {
      const res = await regenerateRadar(currentStep, knowledgeMap);
      if (res?.learning_radar) {
        // Merge new radar into existing stepDetail
        setStepDetail((prev) => prev ? { ...prev, learning_radar: res.learning_radar } : prev);
        // Update stepDetail cache so it persists
        setStepDetailCache((prev) => ({
          ...prev,
          [currentStep.step_id]: {
            ...(prev[currentStep.step_id] || {}),
            learning_radar: res.learning_radar,
          },
        }));
        message.success("学习雷达已更新");
      }
    } catch (err) {
      message.error("重新生成失败: " + err.message);
    }
  }, [currentStep, stepDetail]);

  // --- Delete a saved plan ---
  const handleDeletePlan = (key) => {
    setPlans((prev) => {
      const next = { ...prev };
      delete next[key];
      return next;
    });
    if (key === activePlanKey) {
      setActivePlanKey(null);
      setSteps([]);
      setCurrentStep(null);
      setStepDetail(null);
      setActiveBookId(null);
      setActiveGoal("");
      setStepDetailCache({});
      setAiCache({});
      setCompletedSteps({});
    }
    message.success("已删除");
  };

  // --- Build history plan list ---
  const planEntries = Object.entries(plans)
    .filter(([, p]) => p.steps?.length > 0)
    .sort((a, b) => (b[1].createdAt || 0) - (a[1].createdAt || 0));

  const currentStepId = currentStep?.step_id;
  const currentAiCache = currentStepId ? (aiCache[currentStepId] || {}) : {};

  return (
    <Layout className="app-layout">
      {/* Header */}
      <header className="td-header">
        <div className="td-logo">
          <div className="td-logo-icon" aria-hidden="true">
            <svg width="18" height="18" viewBox="0 0 20 20" fill="none">
              <path d="M3 5.5L10 2.5L17 5.5L10 8.5L3 5.5Z" fill="currentColor" fillOpacity="0.95" />
              <path d="M3 10L10 13L17 10" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" strokeOpacity="0.88" />
              <path d="M5 14.2L10 16.5L15 14.2" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" strokeOpacity="0.65" />
            </svg>
          </div>
          <div className="td-logo-brand">
            <span className="td-logo-text">TopDown</span>
            <span className="td-logo-badge">Studio</span>
          </div>
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <GoalInput
            books={books}
            onStepsGenerated={handleGenerateSteps}
            loading={stepsLoading}
          />
        </div>
        <div className="header-actions">
          {activeBookId && (
            <Link to={`/knowledge-map/${activeBookId}`}>
              <Button icon={<BarChartOutlined />} size="small">
                概念图谱
              </Button>
            </Link>
          )}
          <Button
            className="upload-btn"
            icon={<PlusOutlined />}
            size="small"
            onClick={() => setShowUpload(true)}
          >
            上传书籍
          </Button>
        </div>
      </header>

      <div className="three-panel">
        {/* Left: Steps */}
        <aside className="left-panel">
          <div className="left-panel__scroll">
            {/* History plans switcher */}
            {planEntries.length > 0 && (
              <div className="sidebar-section">
                <div className="sidebar-section__head">
                  <span className="step-nav-title" style={{ padding: 0 }}>
                    <HistoryOutlined style={{ marginRight: 5 }} /> 学习计划
                  </span>
                  <span style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, color: "var(--td-text-faint)" }}>
                    {planEntries.length}
                  </span>
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                  {planEntries.map(([key, plan]) => {
                    const isPlanActive = key === activePlanKey;
                    return (
                      <div
                        key={key}
                        onClick={() => restorePlan(plan, key)}
                        className={`plan-item ${isPlanActive ? "plan-item--active" : ""}`}
                      >
                        <span
                          style={{
                            width: 6,
                            height: 6,
                            borderRadius: "50%",
                            background: isPlanActive ? "var(--td-primary)" : "var(--td-border-strong)",
                            flexShrink: 0,
                          }}
                        />
                        <div style={{ flex: 1, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {plan.goal}
                        </div>
                        <DeleteOutlined
                          className="plan-item__delete"
                          onClick={(e) => { e.stopPropagation(); handleDeletePlan(key); }}
                        />
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            <div className="step-nav-title">
              <span>行动步骤</span>
              {steps.length > 0 && (
                <span style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, color: "var(--td-text-faint)" }}>
                  {steps.length} STEPS
                </span>
              )}
            </div>
            {activeGoal && steps.length > 0 && (
              <div className="step-nav-goal">{activeGoal}</div>
            )}
            <StepNavigation
              steps={steps}
              currentStepId={currentStep?.step_id}
              completedSteps={completedSteps}
              onStepSelect={handleStepSelect}
              loading={stepsLoading}
            />
          </div>
        </aside>

        {/* Center: Step Action Panel */}
        <main className="center-panel">
          {statusMsg && (
            <div style={{ padding: "16px 28px 0" }}>
              <div style={{ maxWidth: 1140, margin: "0 auto" }}>
                <div className="status-msg">{statusMsg}</div>
              </div>
            </div>
          )}

          {!currentStep && !stepsLoading && (
            <div style={{ padding: "0 24px" }}>
              <div className="td-empty-hero">
                <div className="td-empty-hero__icon">
                  <CompassOutlined />
                </div>
                <div className="td-empty-hero__title">
                  {steps.length === 0 ? "以终为始，拆解你的下一项硬核技能" : "选择左侧步骤，开始沉浸学习"}
                </div>
                <div className="td-empty-hero__desc">
                  {steps.length === 0
                    ? "在顶部栏选择一本技术教材并输入你想完成的项目目标，TopDown 会为你生成可落地的增量式微课路径。"
                    : "每一步都包含原书阅读坐标、知识点依赖图、增量实操指引与即时 AI 反馈。"}
                </div>
                {steps.length > 0 && (
                  <Button
                    type="primary"
                    icon={<ArrowRightOutlined />}
                    style={{ marginTop: 18 }}
                    onClick={() => handleStepSelect(steps[0])}
                  >
                    进入第 1 步：{steps[0].title}
                  </Button>
                )}
              </div>
            </div>
          )}

          {currentStep && (
            <StepActionPanel
              key={currentStepId}
              currentStep={currentStep}
              stepDetail={stepDetail}
              detailLoading={detailLoading}
              aiCache={currentAiCache}
              onAiCacheUpdate={(key, value) => updateAiCache(currentStepId, key, value)}
              onRegenerate={handleRegenerateStep}
              priorSteps={getPriorStepsFor(currentStepId)}
              isCompleted={Boolean(completedSteps[currentStepId])}
              onToggleComplete={() => toggleStepCompleted(currentStepId)}
            />
          )}
        </main>

        {/* Right: Knowledge Tools */}
        <div
          className="resize-handle-right"
          onMouseDown={startDragRight}
        />
        <aside className="right-panel" style={{ width: rightWidth, minWidth: rightWidth }}>
          {currentStep ? (
            <KnowledgePanel
              key={currentStepId}
              learningRadar={stepDetail?.learning_radar}
              loading={detailLoading}
              stepTitle={currentStep.title}
              onStuck={handleStuck}
              onRegenerate={handleRegenerateRadar}
              radarCache={currentAiCache.radar || {}}
              onRadarCacheUpdate={(key, value) => {
                const prev = aiCache[currentStepId]?.radar || {};
                updateAiCache(currentStepId, "radar", { ...prev, [key]: value });
              }}
            />
          ) : (
            <div style={{ textAlign: "center", padding: "56px 16px" }}>
              <div
                style={{
                  width: 38,
                  height: 38,
                  borderRadius: 10,
                  background: "var(--td-surface-alt)",
                  border: "1px solid var(--td-border)",
                  color: "var(--td-text-muted)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  margin: "0 auto 12px",
                  fontSize: 16,
                }}
              >
                <RadarChartOutlined />
              </div>
              <div style={{ fontSize: 13, fontWeight: 600, color: "var(--td-text-secondary)", marginBottom: 4 }}>
                学习雷达
              </div>
              <div style={{ fontSize: 12, color: "var(--td-text-muted)", lineHeight: 1.55 }}>
                选定行动步骤后，这里会为你呈现领域专家、延伸文献与核心概念速查
              </div>
            </div>
          )}
        </aside>
      </div>

      {/* "I'm stuck" Modal */}
      <Modal
        title="AI 导师来帮你疏通卡点"
        open={stuckLoading || stuckAnswer !== null}
        onCancel={() => { setStuckAnswer(null); setStuckLoading(false); }}
        footer={null}
        width={640}
      >
        {stuckLoading ? (
          <div style={{ textAlign: "center", padding: 48, display: "flex", flexDirection: "column", alignItems: "center", gap: 12 }}>
            <Spin />
            <Typography.Text style={{ color: "var(--td-text-muted)", fontSize: 13 }}>正在用最通俗的直觉拆解你的问题...</Typography.Text>
          </div>
        ) : (
          <MarkdownContent content={stuckAnswer} />
        )}
      </Modal>

      <BookUpload
        open={showUpload}
        onClose={() => setShowUpload(false)}
        onBookParsed={handleBookParsed}
      />
    </Layout>
  );
}
