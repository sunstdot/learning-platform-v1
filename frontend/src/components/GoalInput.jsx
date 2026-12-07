import React, { useState } from "react";
import { Select, Input, Button } from "antd";
import { ThunderboltOutlined, BookOutlined } from "@ant-design/icons";

export default function GoalInput({ books, onStepsGenerated, loading }) {
  const [selectedBookId, setSelectedBookId] = useState(undefined);
  const [goalText, setGoalText] = useState("");

  const handleGenerate = () => {
    if (!goalText.trim()) return;
    onStepsGenerated(goalText, selectedBookId);
  };

  return (
    <div className="goal-command-bar">
      <Select
        placeholder="选择教材"
        className="goal-command-bar__select"
        style={{ width: 196, flexShrink: 0 }}
        value={selectedBookId}
        onChange={setSelectedBookId}
        options={(books || []).map((b) => ({ value: b.book_id, label: b.title }))}
        suffixIcon={<BookOutlined style={{ color: "var(--td-text-muted)", fontSize: 12 }} />}
        allowClear
        variant="borderless"
      />
      <span className="goal-command-bar__divider" />
      <Input
        className="goal-command-bar__input"
        placeholder="输入你想实现的目标，例如：从零构建一个 mini 大语言模型"
        style={{ flex: 1 }}
        value={goalText}
        onChange={(e) => setGoalText(e.target.value)}
        onPressEnter={handleGenerate}
        variant="borderless"
      />
      <Button
        type="primary"
        icon={<ThunderboltOutlined />}
        loading={loading}
        onClick={handleGenerate}
        className="goal-command-bar__btn"
      >
        生成计划
      </Button>
    </div>
  );
}
