import React from "react";
import { Spin, Empty, Tag } from "antd";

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

export default function StepNavigation({ steps, currentStepId, onStepSelect, loading }) {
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

  return (
    <div style={{ overflowY: "auto", maxHeight: "calc(100vh - 200px)" }}>
      {steps.map((step, idx) => {
        const isActive = step.step_id === currentStepId;
        return (
          <button
            type="button"
            aria-current={isActive ? "step" : undefined}
            key={step.step_id || idx}
            onClick={() => onStepSelect(step)}
            className={`step-card ${isActive ? "step-card--active" : ""}`}
            style={{ width: "calc(100% - 24px)", font: "inherit", textAlign: "left" }}
          >
            <div className={`step-card__number ${isActive ? "" : ""}`}
              style={isActive ? {
                background: "var(--td-primary)",
                color: "#fff",
                boxShadow: "0 2px 6px rgba(13, 148, 136, 0.3)",
              } : {}}
            >
              {idx + 1}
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
          </button>
        );
      })}
    </div>
  );
}
