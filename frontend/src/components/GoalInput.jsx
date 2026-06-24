import React, { useState } from "react";
import { Select, Input, Button } from "antd";
import { ThunderboltOutlined } from "@ant-design/icons";

export default function GoalInput({ books, onStepsGenerated, loading }) {
  const [selectedBookId, setSelectedBookId] = useState(undefined);
  const [goalText, setGoalText] = useState("");

  const handleGenerate = () => {
    if (!goalText.trim()) return;
    onStepsGenerated(goalText, selectedBookId);
  };

  return (
    <div style={{ display: "flex", flexDirection: "row", gap: 10, alignItems: "center" }}>
      <Select
        placeholder="选择书籍"
        style={{ width: 200 }}
        value={selectedBookId}
        onChange={setSelectedBookId}
        options={(books || []).map((b) => ({ value: b.book_id, label: b.title }))}
        allowClear
      />
      <Input
        placeholder="输入你想做的事情，例如：从零构建一个 mini 大语言模型"
        style={{ flex: 1 }}
        value={goalText}
        onChange={(e) => setGoalText(e.target.value)}
        onPressEnter={handleGenerate}
      />
      <Button
        type="primary"
        icon={<ThunderboltOutlined />}
        loading={loading}
        onClick={handleGenerate}
        style={{ fontFamily: "var(--font-heading)", fontWeight: 600 }}
      >
        生成计划
      </Button>
    </div>
  );
}
