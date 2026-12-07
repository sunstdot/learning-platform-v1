import React from "react";
import { Spin, Progress } from "antd";
import { CheckOutlined, CompassOutlined } from "@ant-design/icons";

const typeLabelMap = {
  setup: "环境搭建",
  concept: "核心概念",
  coding: "编码实现",
  debugging: "调试验证",
  optimization: "进阶优化",
};

const difficultyMap = {
  easy: { label: "基础", pillClass: "td-pill--success" },
  medium: { label: "中等", pillClass: "td-pill--amber" },
  hard: { label: "进阶", pillClass: "td-pill--purple" },
};

export default function StepNavigation({ steps, currentStepId, completedSteps = {}, onStepSelect, loading }) {
  if (loading) {
    return (
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10, padding: "48px 16px" }}>
        <Spin />
        <span style={{ fontSize: 12, color: "var(--td-text-muted)" }}>正在拆解学习路径...</span>
      </div>
    );
  }

  if (!steps || steps.length === 0) {
    return (
      <div style={{ padding: "32px 20px", textAlign: "center" }}>
        <div
          style={{
            width: 36,
            height: 36,
            borderRadius: 10,
            background: "var(--td-surface-alt)",
            border: "1px solid var(--td-border)",
            color: "var(--td-text-muted)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            margin: "0 auto 10px",
          }}
        >
          <CompassOutlined />
        </div>
        <div style={{ fontSize: 12.5, fontWeight: 600, color: "var(--td-text-secondary)", marginBottom: 4 }}>
          尚无行动步骤
        </div>
        <div style={{ fontSize: 11.5, color: "var(--td-text-muted)", lineHeight: 1.5 }}>
          在顶部选择教材并输入目标，AI 将为你拆解可执行步骤
        </div>
      </div>
    );
  }

  const completedCount = steps.filter((s) => Boolean(completedSteps[s.step_id])).length;
  const percent = Math.round((completedCount / steps.length) * 100);

  return (
    <div>
      <div className="step-nav-progress">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", fontSize: 11.5, marginBottom: 5 }}>
          <span style={{ color: "var(--td-text-muted)", fontWeight: 500 }}>学习进度</span>
          <span style={{ fontFamily: "var(--font-mono)", color: "var(--td-primary)", fontWeight: 600, fontSize: 11 }}>
            {completedCount}/{steps.length} · {percent}%
          </span>
        </div>
        <Progress
          percent={percent}
          showInfo={false}
          size={["100%", 5]}
          strokeColor="#0f766e"
          railColor="var(--td-surface-muted)"
        />
      </div>

      <div className="step-nav-list">
        {steps.map((step, idx) => {
          const isActive = step.step_id === currentStepId;
          const isDone = Boolean(completedSteps[step.step_id]);
          const diff = step.difficulty && difficultyMap[step.difficulty];
          const typeLabel = typeLabelMap[step.type] || step.type;

          return (
            <div
              key={step.step_id || idx}
              onClick={() => onStepSelect(step)}
              className={`step-card ${isActive ? "step-card--active" : ""} ${isDone && !isActive ? "step-card--done" : ""}`}
            >
              <div className="step-card__number">
                {isDone && !isActive ? <CheckOutlined style={{ fontSize: 11 }} /> : String(idx + 1).padStart(2, "0")}
              </div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div className="step-card__title">{step.title}</div>
                <div className="step-card__meta">
                  {typeLabel && <span>{typeLabel}</span>}
                  {diff && (
                    <>
                      <span className="step-card__dot-sep" />
                      <span className={`td-pill ${diff.pillClass}`} style={{ padding: "0 6px", fontSize: 10 }}>
                        {diff.label}
                      </span>
                    </>
                  )}
                  {step.estimated_minutes && (
                    <>
                      <span className="step-card__dot-sep" />
                      <span style={{ fontFamily: "var(--font-mono)", fontSize: 10.5 }}>
                        {step.estimated_minutes}m
                      </span>
                    </>
                  )}
                </div>
                {step.objective && (
                  <div className="step-card__objective">{step.objective}</div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
