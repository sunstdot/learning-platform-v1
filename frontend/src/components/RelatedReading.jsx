import React, { useState } from "react";
import { Typography, Tag, Button } from "antd";
import { BookOutlined, CaretRightOutlined, CaretDownOutlined, FileTextOutlined } from "@ant-design/icons";
import MarkdownContent from "./MarkdownContent";

const { Text } = Typography;

const sectionConfig = {
  must_read: { label: "动手前先翻原书（必读）", color: "red" },
  optional: { label: "辅助理解（选读）", color: "blue" },
  extend: { label: "延伸阅读", color: "default" },
};

function ReadingSection({ sectionKey, items }) {
  const config = sectionConfig[sectionKey];
  if (!items || items.length === 0) return null;

  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 6 }}>
        <Tag color={config.color} style={{ margin: 0, fontSize: 11 }}>{config.label}</Tag>
      </div>
      {items.map((item, i) => (
        <div key={i} className="reading-guide-item">
          <div>
            <Text strong style={{ marginRight: 8, fontSize: 12.5, color: "var(--td-primary-hover)" }}>
              {item.chapter}
            </Text>
            <Text style={{ fontSize: 12.5 }}>{item.title}</Text>
          </div>
          {item.why && (
            <div style={{ color: "var(--td-text-muted)", fontSize: 12, marginTop: 2, lineHeight: 1.5 }}>
              {item.why}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

export default function RelatedReading({ relatedReading, chapterRefs = [], bookExcerpts = [] }) {
  const [collapsed, setCollapsed] = useState(false);
  const [showExcerpts, setShowExcerpts] = useState(false);

  const hasReading =
    relatedReading &&
    ((relatedReading.must_read && relatedReading.must_read.length > 0) ||
      (relatedReading.optional && relatedReading.optional.length > 0) ||
      (relatedReading.extend && relatedReading.extend.length > 0));

  if (!hasReading && (!chapterRefs || chapterRefs.length === 0) && (!bookExcerpts || bookExcerpts.length === 0)) {
    return null;
  }

  return (
    <div className="micro-section micro-section--book">
      <div
        className="micro-section__header"
        style={{ cursor: "pointer" }}
        onClick={() => setCollapsed((v) => !v)}
      >
        <BookOutlined className="micro-section__icon" style={{ color: "var(--td-primary)" }} />
        <span>原书阅读坐标（结合教材学习）</span>
        <span style={{ marginLeft: "auto", fontSize: 11, color: "var(--td-text-muted)", display: "flex", alignItems: "center", gap: 4 }}>
          {collapsed ? "展开" : "收起"}
          {collapsed ? <CaretRightOutlined /> : <CaretDownOutlined />}
        </span>
      </div>

      {!collapsed && (
        <div>
          {chapterRefs && chapterRefs.length > 0 && (
            <div className="book-refs-strip">
              <Text strong style={{ fontSize: 12, color: "var(--td-text-muted)", marginRight: 6 }}>
                本步对应原书：
              </Text>
              {chapterRefs.map((ref, idx) => (
                <Tag key={idx} color="teal" style={{ fontSize: 11.5, margin: 0 }}>
                  {ref}
                </Tag>
              ))}
            </div>
          )}

          {hasReading && (
            <div style={{ marginTop: 8 }}>
              <ReadingSection sectionKey="must_read" items={relatedReading.must_read} />
              <ReadingSection sectionKey="optional" items={relatedReading.optional} />
              <ReadingSection sectionKey="extend" items={relatedReading.extend} />
            </div>
          )}

          {bookExcerpts && bookExcerpts.length > 0 && (
            <div style={{ marginTop: 8 }}>
              <Button
                size="small"
                type="dashed"
                icon={<FileTextOutlined />}
                onClick={() => setShowExcerpts((v) => !v)}
              >
                {showExcerpts ? "收起原书原文片段" : `查看原书召回片段 (${bookExcerpts.length} 段)`}
              </Button>
              {showExcerpts && (
                <div style={{ marginTop: 8, display: "flex", flexDirection: "column", gap: 8 }}>
                  {bookExcerpts.map((ex, i) => (
                    <div key={ex.id || i} className="book-excerpt-card">
                      <div style={{ fontSize: 12, fontWeight: 600, color: "var(--td-primary-hover)", marginBottom: 4 }}>
                        {ex.chapter_path?.length > 0 ? `${ex.chapter_path.join(" / ")} › ` : ""}
                        {ex.heading}
                      </div>
                      <div style={{ fontSize: 12.5, color: "var(--td-text-secondary)" }}>
                        <MarkdownContent content={ex.excerpt} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
