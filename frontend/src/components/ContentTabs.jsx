import React from "react";
import { Tabs, Tag, Skeleton, Typography } from "antd";

const { Text } = Typography;

function TabItemList({ items }) {
  if (!items || items.length === 0) return <Text type="secondary">暂无内容</Text>;

  return (
    <div>
      {items.map((item, i) => (
        <div key={i} style={{ marginBottom: 16, paddingBottom: 12, borderBottom: "1px solid #f0f0f0" }}>
          <div style={{ fontWeight: 600, marginBottom: 4 }}>{item.title}</div>
          <div style={{ whiteSpace: "pre-wrap", marginBottom: 6, color: "#333" }}>
            {item.content}
          </div>
          {item.why && (
            <Tag color="geekblue">为什么推荐: {item.why}</Tag>
          )}
        </div>
      ))}
    </div>
  );
}

export default function ContentTabs({ tabs, loading }) {
  if (loading) return <Skeleton active />;
  if (!tabs) return null;

  const items = [
    {
      key: "essential_reading",
      label: "必读知识",
      children: <TabItemList items={tabs.essential_reading} />,
    },
    {
      key: "commands",
      label: "操作命令",
      children: <TabItemList items={tabs.commands} />,
    },
    {
      key: "common_issues",
      label: "常见问题",
      children: <TabItemList items={tabs.common_issues} />,
    },
  ];

  return <Tabs items={items} style={{ textAlign: "left" }} />;
}
