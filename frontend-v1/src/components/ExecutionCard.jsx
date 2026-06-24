import React from "react";
import { Typography, Tag, Skeleton } from "antd";
import { CheckCircleOutlined } from "@ant-design/icons";

const { Title, Text } = Typography;

export default function ExecutionCard({ executionCard, loading }) {
  if (loading) {
    return <Skeleton active paragraph={{ rows: 6 }} />;
  }

  if (!executionCard) return null;

  const { objective, prerequisites, action_steps, acceptance_criteria } = executionCard;

  return (
    <div style={{ textAlign: "left" }}>
      <Title level={5}>{objective}</Title>

      {prerequisites && prerequisites.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <Text strong style={{ display: "block", marginBottom: 8 }}>先确认</Text>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {prerequisites.map((item, i) => (
              <Tag color="blue" key={i}>{item}</Tag>
            ))}
          </div>
        </div>
      )}

      {action_steps && action_steps.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <Text strong style={{ display: "block", marginBottom: 8 }}>操作步骤</Text>
          <ol style={{ paddingLeft: 20, margin: 0 }}>
            {action_steps.map((step, i) => (
              <li key={i} style={{ marginBottom: 8 }}>
                <Text strong>{step.action}</Text>
                {step.detail && (
                  <div style={{ color: "#666", fontSize: 13 }}>{step.detail}</div>
                )}
              </li>
            ))}
          </ol>
        </div>
      )}

      {acceptance_criteria && acceptance_criteria.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <Text strong style={{ display: "block", marginBottom: 8 }}>验收标准</Text>
          <ul style={{ listStyle: "none", paddingLeft: 0, margin: 0 }}>
            {acceptance_criteria.map((item, i) => (
              <li key={i} style={{ marginBottom: 4, display: "flex", alignItems: "flex-start", gap: 6 }}>
                <CheckCircleOutlined style={{ color: "#52c41a", marginTop: 4 }} />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
