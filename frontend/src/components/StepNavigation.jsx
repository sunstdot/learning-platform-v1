import React from "react";
import { Spin, Empty, Tag, Progress } from "antd";
import { CheckCircleFilled } from "@ant-design/icons";

const typeColorMap = {
  setup: "cyan",
  concept: "green",
  coding: "purple",
  debugging: "red",
  optimization: "orange",
};

const difficultyMap = {
  easy: { label: "基础", color: "#22c55e" },
  medium: { label: "中等", color: "#f59e0b" },
  hard: { label: "进阶", color: "#ef4444" },
};

export default function StepNavigation({ steps, currentStepId, completedSteps = {}, onStepSelect, loading }) {
  if (loading) {
    return (
      <div style={{ display: "flex", justifyContent: "center", padding: 40 }}>
        <Spin />
      </div>
    );
  }

  if (!steps || steps.length === 0) {
    return <Empty description="输入目标后生成学习步骤" />;
  }

  const completedCount = steps.filter((s) => Boolean(completedSteps[s.step_id])).length;
  const percent = Math.round((completedCount / steps.length) * 100);

  return (
    <div>
      <div className="step-nav-progress">
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5, marginBottom: 4 }}>
          <span style={{ color: "var(--td-text-muted)", fontWeight: 600 }}>总体进度</span>
          <span style={{ color: "var(--td-primary)", fontWeight: 700 }}>
            {completedCount} / {steps.length} 步 ({percent}%)
          </span>
        </div>
        <Progress percent={percent} showInfo={false} size="small" strokeColor="#0d9488" />
      </div>

      <div style={{ overflowY: "auto", maxHeight: "calc(100vh - 260px)" }}>
        {steps.map((step, idx) => {
          const isActive = step.step_id === currentStepId;
          const isDone = Boolean(completedSteps[step.step_id]);
          return (
            <div
              key={step.step_id || idx}
              onClick={() => onStepSelect(step)}
              className={`step-card ${isActive ? "step-card--active" : ""}`}
            >
              <div
                className="step-card__number"
                style={
                  isActive
                    ? {
                        background: "var(--td-primary)",
                        color: "#fff",
                        boxShadow: "0 2px 6px rgba(13, 148, 136, 0.3)",
                      }
                    : isDone
                    ? {
                        background: "var(--td-success-light)",
                        color: "var(--td-success)",
                        border: "1px solid var(--td-success-border)",
                      }
                    : {}
                }
              >
                {isDone && !isActive ? <CheckCircleFilled style={{ fontSize: 12 }} /> : idx + 1}
              </div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div className="step-card__title">{step.title}</div>
                <div className="step-card__tag">
                  <Tag color={typeColorMap[step.type] || "default"} style={{ fontSize: 11 }}>
                    {step.type}
                  </Tag>
                  {step.difficulty && difficultyMap[step.difficulty] && (
                    <Tag color={difficultyMap[step.difficulty].color} style={{ fontSize: 11 }}>
                      {difficultyMap[step.difficulty].label}
                    </Tag>
                  )}
                  {step.estimated_minutes && (
                    <span style={{ fontSize: 10.5, color: "var(--td-text-muted)" }}>
                      ~{step.estimated_minutes}min
                    </span>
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
