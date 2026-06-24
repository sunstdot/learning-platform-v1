import React, { useState } from "react";
import { Input, Button, Typography, Spin } from "antd";
import { SendOutlined, RobotOutlined, UserOutlined } from "@ant-design/icons";
import { chatWithModel } from "../api/client";

const { Text } = Typography;

export default function ChatBox({ stepTitle, stepObjective }) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    const q = question.trim();
    if (!q || loading) return;

    setMessages((prev) => [...prev, { role: "user", content: q }]);
    setQuestion("");
    setLoading(true);

    try {
      const res = await chatWithModel(q, stepTitle, stepObjective);
      setMessages((prev) => [...prev, { role: "assistant", content: res.answer }]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "回答失败: " + err.message },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ borderTop: "1px solid #f0f0f0", paddingTop: 16 }}>
      <Text strong style={{ fontSize: 14, marginBottom: 12, display: "block" }}>
        <RobotOutlined style={{ marginRight: 6 }} />
        有疑问？问 AI
      </Text>

      {messages.length > 0 && (
        <div style={{ marginBottom: 12 }}>
          {messages.map((msg, i) => (
            <div
              key={i}
              style={{
                marginBottom: 10,
                padding: "8px 12px",
                borderRadius: 8,
                background: msg.role === "user" ? "#e6f7ff" : "#fafafa",
                borderLeft: msg.role === "user" ? "3px solid #1890ff" : "3px solid #52c41a",
              }}
            >
              <div style={{ fontSize: 12, color: "#999", marginBottom: 4 }}>
                {msg.role === "user" ? (
                  <><UserOutlined /> 我的问题</>
                ) : (
                  <><RobotOutlined /> AI 回答</>
                )}
              </div>
              <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.6 }}>{msg.content}</div>
            </div>
          ))}
          {loading && (
            <div style={{ textAlign: "center", padding: 8 }}>
              <Spin size="small" /> <Text type="secondary">思考中...</Text>
            </div>
          )}
        </div>
      )}

      <div style={{ display: "flex", gap: 8 }}>
        <Input
          placeholder="输入你的问题，例如：什么是 autograd？"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onPressEnter={handleSend}
          disabled={loading}
        />
        <Button
          type="primary"
          icon={<SendOutlined />}
          onClick={handleSend}
          loading={loading}
        >
          发送
        </Button>
      </div>
    </div>
  );
}
