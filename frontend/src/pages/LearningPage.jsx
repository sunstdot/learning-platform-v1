import React, { useState, useEffect, useCallback, useRef } from "react";
import { Link } from "react-router-dom";
import { Layout, Typography, Button, message, Empty, Modal, Alert } from "antd";
import {
  PlusOutlined,
  BookOutlined,
  HistoryOutlined,
  DeleteOutlined,
  FolderOutlined,
  BarChartOutlined,
  ExperimentOutlined,
} from "@ant-design/icons";
import { fetchBooks, generateSteps, getStepDetail, chatWithModel, saveCacheToFile, loadCacheFromFile, regenerateRadar, persistCacheLocally } from "../api/client";
import BookUpload from "../components/BookUpload";
import GoalInput from "../components/GoalInput";
import StepNavigation from "../components/StepNavigation";
import StepActionPanel from "../components/StepActionPanel";
import KnowledgePanel from "../components/KnowledgePanel";
import MarkdownContent from "../components/MarkdownContent";

const { Text } = Typography;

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
  const [saveError, setSaveError] = useState("");
  const detailRequest = useRef(0);
  const detailAttempt = useRef("");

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
    const localSaved = persistCacheLocally(plans, activePlanKey);
    if (!localSaved) setSaveError("浏览器存储不可用，记录暂未保存在本机。请检查存储空间或隐私设置。");
    const timer = setTimeout(() => {
      saveCacheToFile(plans, activePlanKey).then(() => setSaveError("")).catch((error) => {
        setSaveError(`${localSaved ? "本机已保留记录，但服务器同步失败。" : "记录保存失败。"}${error.message}`);
      });
    }, 800);
    return () => clearTimeout(timer);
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
        currentStepId: currentStep?.step_id || null,
      },
    }));
  }, [activePlanKey, activeBookId, activeGoal, steps, stepDetailCache, aiCache, currentStep]);

  // Auto-save current plan on changes
  useEffect(() => {
    savePlanState();
  }, [steps, stepDetailCache, aiCache, currentStep, savePlanState]);

  // --- Restore a plan ---
  const restorePlan = (plan, key) => {
    detailRequest.current += 1;
    detailAttempt.current = "";
    setStuckLoading(false);
    setStuckAnswer(null);
    setDetailLoading(false);
    setStatusMsg("");
    setActivePlanKey(key);
    setActiveBookId(plan.bookId);
    setActiveGoal(plan.goal);
    setSteps(plan.steps || []);
    setStepDetailCache(plan.stepDetailCache || {});
    setAiCache(plan.aiCache || {});

    const restoredStepId = plan.currentStepId || (plan.contentVersion === 3 ? plan.steps?.[0]?.step_id : null);
    if (restoredStepId && plan.steps) {
      const step = plan.steps.find((s) => s.step_id === restoredStepId);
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
        [key]: typeof value === "function" ? value(prev[stepId]?.[key]) : value,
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
      const existing = Object.entries(plans).find(([, plan]) => plan.bookId === bookId && plan.goal === goal && plan.contentVersion === 3);
      const key = existing?.[0] || makePlanKey(bookId, goal);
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
      setActivePlanKey(key);
      setStatusMsg("正在分析学习目标...");

      try {
        await generateSteps(goal, bookId, (event, data) => {
          if (event === "status") {
            setStatusMsg(typeof data === "string" ? data : data.toString());
          } else if (event === "steps") {
            const newSteps = Array.isArray(data) ? data : [];
            const contentVersion = newSteps[0]?.content_version;
            setSteps(newSteps);
            setStatusMsg("");
            // Save new plan immediately
            setPlans((prev) => ({
              ...prev,
              [key]: {
                bookId,
                bookTitle,
                goal,
                ...(contentVersion === 3 ? { contentVersion: 3, contentRevision: newSteps[0]?.content_revision } : {}),
                steps: newSteps,
                stepDetailCache: {},
                aiCache: {},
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

  const handleStepSelect = useCallback(
    async (step) => {
      const requestId = ++detailRequest.current;
      setCurrentStep(step);
      setStatusMsg("");

      if (stepDetailCache[step.step_id]) {
        setStepDetail(stepDetailCache[step.step_id]);
        setDetailLoading(false);
        return;
      }

      setDetailLoading(true);
      setStepDetail(null);
      setStatusMsg("正在编排步骤内容...");

      try {
        await getStepDetail(step, activeBookId, (event, data) => {
          if (requestId !== detailRequest.current) return;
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
        });
      } catch (err) {
        if (requestId === detailRequest.current) message.error("加载步骤详情失败: " + err.message);
      } finally {
        if (requestId === detailRequest.current) { setDetailLoading(false); setStatusMsg(""); }
      }
    },
    [activeBookId, stepDetailCache]
  );

  useEffect(() => {
    if (!cacheLoaded || !currentStep || stepDetail || detailLoading || !activeBookId) return;
    const key = `${activePlanKey}:${currentStep.step_id}`;
    if (detailAttempt.current === key) return;
    detailAttempt.current = key;
    handleStepSelect(currentStep);
  }, [cacheLoaded, currentStep, stepDetail, detailLoading, activeBookId, activePlanKey, handleStepSelect]);

  // Regenerate step detail with more detail
  const handleRegenerateStep = useCallback(
    async () => {
      if (!currentStep || !activeBookId) return;

      const requestId = ++detailRequest.current;
      setDetailLoading(true);
      setStepDetail(null);
      setStatusMsg("正在重新生成更详细的内容...");

      // Clear old aiCache for this step (autopilot content will be stale)
      setAiCache((prev) => {
        if (stepDetail?.content_version === 3) return prev;
        const { learning, mode, autopilotIdx } = prev[currentStep.step_id] || {};
        return { ...prev, [currentStep.step_id]: { learning, mode, autopilotIdx } };
      });

      try {
        await getStepDetail(currentStep, activeBookId, (event, data) => {
          if (requestId !== detailRequest.current) return;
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
        }, "detailed");
      } catch (err) {
        if (requestId === detailRequest.current) message.error("重新生成失败: " + err.message);
      } finally {
        if (requestId === detailRequest.current) { setDetailLoading(false); setStatusMsg(""); }
      }
    },
    [currentStep, activeBookId, stepDetail]
  );

  // "I'm stuck" handler — with cache
  const handleStuck = useCallback(async () => {
    if (!currentStep) return;
    const stepId = currentStep.step_id;
    const cached = aiCache[stepId]?.stuck;
    if (cached && stepDetail?.content_version !== 3) {
      setStuckAnswer(cached);
      return;
    }
    const requestId = detailRequest.current;
    setStuckLoading(true);
    setStuckAnswer(null);
    try {
      const res = await chatWithModel(
        `我在学习这一步的时候卡住了，请用最简单的方式帮我理解，然后一步步带我做。\n\n步骤：${currentStep.title}\n目标：${currentStep.objective || ""}`,
        currentStep.title,
        currentStep.objective || "", [],
        stepDetail?.content_version === 3 ? { book_id: activeBookId, step_id: stepId, content_version: 3,
          action_index: aiCache[stepId]?.learning?.actionIndex ?? aiCache[stepId]?.autopilotIdx ?? 0,
          learning_state: aiCache[stepId]?.learning || {} } : {}
      );
      if (requestId !== detailRequest.current) return;
      setStuckAnswer(res.answer);
      updateAiCache(stepId, "stuck", res.answer);
    } catch (err) {
      if (requestId === detailRequest.current) setStuckAnswer("获取帮助失败: " + err.message);
    } finally {
      if (requestId === detailRequest.current) setStuckLoading(false);
    }
  }, [currentStep, aiCache, updateAiCache, activeBookId, stepDetail]);

  // --- Regenerate radar for current step ---
  const handleRegenerateRadar = useCallback(async () => {
    if (!currentStep) return;
    const knowledgeMap = stepDetail?.knowledge_map || [];
    const requestId = detailRequest.current;
    try {
      const res = await regenerateRadar(currentStep, knowledgeMap);
      if (requestId !== detailRequest.current) return;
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
          <div className="td-logo-icon">
            <BookOutlined />
          </div>
          <span className="td-logo-text">TopDown</span>
        </div>
        <div style={{ flex: 1 }}>
          <GoalInput
            books={books}
            onStepsGenerated={handleGenerateSteps}
            loading={stepsLoading}
          />
        </div>
        {activeBookId && (
          <Link to={`/knowledge-map/${activeBookId}`}>
            <Button icon={<BarChartOutlined />} size="small">
              概念图谱
            </Button>
          </Link>
        )}
        <Link to="/ladder">
          <Button icon={<ExperimentOutlined />} size="small">
            学习台
          </Button>
        </Link>
        <Button
          className="upload-btn"
          icon={<PlusOutlined />}
          onClick={() => setShowUpload(true)}
        >
          上传书籍
        </Button>
      </header>

      <div className="three-panel">
        {/* Left: Steps */}
        <div className="left-panel" style={{ padding: "18px 0" }}>
          {/* History plans switcher */}
          {planEntries.length > 0 && (
            <div style={{ padding: "0 14px 12px", borderBottom: "1px solid var(--td-border-light)", marginBottom: 12 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
                <span className="step-nav-title" style={{ padding: 0, marginBottom: 0 }}>
                  <HistoryOutlined style={{ marginRight: 4 }} /> 学习计划
                </span>
                <Text style={{ fontSize: 11, color: "var(--td-text-muted)" }}>
                  {planEntries.length} 个
                </Text>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                {planEntries.map(([key, plan]) => (
                  <div
                    key={key}
                    onClick={() => restorePlan(plan, key)}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 8,
                      padding: "6px 10px",
                      borderRadius: "var(--td-radius-sm)",
                      cursor: "pointer",
                      fontSize: 12,
                      background: key === activePlanKey ? "var(--td-primary-bg)" : "transparent",
                      border: key === activePlanKey ? "1px solid var(--td-primary-border)" : "1px solid transparent",
                      transition: "all 0.15s",
                    }}
                  >
                    <FolderOutlined style={{
                      color: key === activePlanKey ? "var(--td-primary)" : "var(--td-text-muted)",
                      flexShrink: 0,
                    }} />
                    <div style={{ flex: 1, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      <span style={{ fontWeight: key === activePlanKey ? 600 : 400 }}>
                        {plan.goal}
                      </span>
                    </div>
                    <DeleteOutlined
                      onClick={(e) => { e.stopPropagation(); handleDeletePlan(key); }}
                      style={{ color: "var(--td-text-muted)", fontSize: 11, flexShrink: 0, opacity: 0.6 }}
                    />
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="step-nav-title">
            行动步骤 {steps.length > 0 && `(${steps.length})`}
          </div>
          {activeGoal && steps.length > 0 && (
            <div className="step-nav-goal">{activeGoal}</div>
          )}
          <StepNavigation
            steps={steps}
            currentStepId={currentStep?.step_id}
            onStepSelect={handleStepSelect}
            loading={stepsLoading}
          />
        </div>

        {/* Center: Step Action Panel */}
        <div className="center-panel">
          {saveError && <Alert style={{ margin: "10px 20px 0" }} type="warning" showIcon title="学习记录保存提示" description={saveError} action={<Button size="small" onClick={() => saveCacheToFile(plans, activePlanKey).then(() => setSaveError("")).catch((error) => setSaveError(error.message))}>重试</Button>} />}
          {statusMsg && (
            <div style={{ padding: "14px 36px 0" }} className="status-msg">{statusMsg}</div>
          )}

          {!currentStep && !stepsLoading && (
            <div className="empty-state">
              <Empty
                description={
                  steps.length === 0
                    ? "输入你想做的事情，AI 帮你规划学习路径"
                    : "点击左侧步骤查看详情"
                }
              />
            </div>
          )}

          {currentStep && (
            <StepActionPanel
              key={`${activePlanKey}:${currentStepId}`}
              bookId={activeBookId}
              currentStep={currentStep}
              stepDetail={stepDetail}
              detailLoading={detailLoading}
              aiCache={currentAiCache}
              onAiCacheUpdate={(key, value) => updateAiCache(currentStepId, key, value)}
              onRegenerate={handleRegenerateStep}
            />
          )}
        </div>

        {/* Right: Knowledge Tools */}
        <div
          className="resize-handle-right"
          onMouseDown={startDragRight}
        />
        <div className="right-panel" style={{ padding: 18, width: rightWidth, minWidth: rightWidth }}>
          {currentStep ? (
            <KnowledgePanel
              key={`${activePlanKey}:${currentStepId}`}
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
            <div style={{ textAlign: "center", paddingTop: 40 }}>
              <Typography.Text style={{ color: "var(--td-text-muted)" }}>
                选择步骤后查看学习雷达
              </Typography.Text>
            </div>
          )}
        </div>
      </div>

      {/* "I'm stuck" Modal */}
      <Modal
        title="AI 来帮你"
        open={stuckLoading || stuckAnswer !== null}
        onCancel={() => { setStuckAnswer(null); setStuckLoading(false); }}
        footer={null}
        width={620}
      >
        {stuckLoading ? (
          <div style={{ textAlign: "center", padding: 40 }}>
            <Typography.Text style={{ color: "var(--td-text-muted)" }}>正在分析你的问题...</Typography.Text>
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
