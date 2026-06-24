import React from "react";
import { Card, Typography } from "antd";

const { Text } = Typography;

const sectionConfig = {
  must_read: { label: "必读", dotColor: "#ff4d4f" },
  optional: { label: "选读", dotColor: "#1890ff" },
  extend: { label: "延伸", dotColor: "#999" },
};

function ReadingSection({ sectionKey, items }) {
  const config = sectionConfig[sectionKey];
  if (!items || items.length === 0) return null;

  return (
    <div style={{ marginBottom: 16 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 8 }}>
        <span
          style={{
            width: 8,
            height: 8,
            borderRadius: "50%",
            background: config.dotColor,
            display: "inline-block",
          }}
        />
        <Text strong>{config.label}</Text>
      </div>
      {items.map((item, i) => (
        <div key={i} style={{ marginBottom: 8, paddingLeft: 16 }}>
          <div>
            <Text strong style={{ marginRight: 8 }}>{item.chapter}</Text>
            <Text>{item.title}</Text>
          </div>
          {item.why && (
            <div style={{ color: "#999", fontSize: 12 }}>{item.why}</div>
          )}
        </div>
      ))}
    </div>
  );
}

export default function RelatedReading({ relatedReading }) {
  if (!relatedReading) return null;

  return (
    <Card title="本步骤关联阅读" size="small">
      <ReadingSection sectionKey="must_read" items={relatedReading.must_read} />
      <ReadingSection sectionKey="optional" items={relatedReading.optional} />
      <ReadingSection sectionKey="extend" items={relatedReading.extend} />
    </Card>
  );
}
