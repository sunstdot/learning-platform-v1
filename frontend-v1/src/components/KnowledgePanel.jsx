import React, { useState } from "react";
import { Skeleton, Typography, Button, Input, Spin, Tag } from "antd";
import {
  UserOutlined,
  ReadOutlined,
  ThunderboltOutlined,
  SearchOutlined,
  LinkOutlined,
  PlaySquareOutlined,
  FileTextOutlined,
  BookOutlined,
  GithubOutlined,
  GlobalOutlined,
  WarningOutlined,
  CaretRightOutlined,
  CaretDownOutlined,
  ReloadOutlined,
} from "@ant-design/icons";
import { webSearch } from "../api/client";

const { Title, Text } = Typography;

// --- Type icon mapping ---
const TYPE_ICONS = {
  paper: <FileTextOutlined />,
  blog: <ReadOutlined />,
  video: <PlaySquareOutlined />,
  course: <BookOutlined />,
  book: <BookOutlined />,
};

const TYPE_COLORS = {
  paper: "#7c3aed",
  blog: "#0d9488",
  video: "#ef4444",
  course: "#f59e0b",
  book: "#3b82f6",
};

const TYPE_LABELS = {
  paper: "论文",
  blog: "博客",
  video: "视频",
  course: "课程",
  book: "书籍",
};

// --- Expert Card ---
function ExpertCard({ expert }) {
  const [expanded, setExpanded] = useState(false);
  const links = expert.links || {};
  const hasLinks = Object.keys(links).length > 0;

  return (
    <div className="radar-card radar-card--expert">
      <div
        className="radar-card__header"
        onClick={() => setExpanded(!expanded)}
        style={{ cursor: "pointer" }}
      >
        <div className="expert-avatar">
          <UserOutlined />
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <Text strong style={{ fontSize: 13.5 }}>{expert.name}</Text>
            {expanded ? <CaretDownOutlined style={{ fontSize: 10, color: "var(--td-text-muted)" }} /> : <CaretRightOutlined style={{ fontSize: 10, color: "var(--td-text-muted)" }} />}
          </div>
          <div style={{ fontSize: 11.5, color: "var(--td-text-muted)", marginTop: 1 }}>
            {expert.title}
          </div>
        </div>
      </div>

      {expanded && (
        <div className="radar-card__body">
          <div style={{ fontSize: 12.5, color: "var(--td-text-secondary)", marginBottom: 6 }}>
            {expert.relevance}
          </div>
          {expert.quote && (
            <div className="expert-quote">
              "{expert.quote}"
            </div>
          )}
          {hasLinks && (
            <div className="expert-links">
              {links.blog && (
                <a href={links.blog} target="_blank" rel="noopener noreferrer">
                  <ReadOutlined /> 博客
                </a>
              )}
              {links.youtube && (
                <a href={links.youtube} target="_blank" rel="noopener noreferrer">
                  <PlaySquareOutlined /> YouTube
                </a>
              )}
              {links.twitter && (
                <a href={links.twitter} target="_blank" rel="noopener noreferrer">
                  <GlobalOutlined /> Twitter/X
                </a>
              )}
              {links.github && (
                <a href={links.github} target="_blank" rel="noopener noreferrer">
                  <GithubOutlined /> GitHub
                </a>
              )}
              {links.homepage && (
                <a href={links.homepage} target="_blank" rel="noopener noreferrer">
                  <LinkOutlined /> 主页
                </a>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// --- Reading Card ---
function ReadingCard({ item }) {
  const typeIcon = TYPE_ICONS[item.type] || <LinkOutlined />;
  const typeColor = TYPE_COLORS[item.type] || "var(--td-text-muted)";
  const typeLabel = TYPE_LABELS[item.type] || item.type;

  return (
    <div className="radar-card radar-card--reading">
      <div style={{ display: "flex", alignItems: "flex-start", gap: 8 }}>
        <span style={{ color: typeColor, fontSize: 14, marginTop: 2, flexShrink: 0 }}>
          {typeIcon}
        </span>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
            {item.url ? (
              <a
                href={item.url}
                target="_blank"
                rel="noopener noreferrer"
                className="reading-title-link"
              >
                {item.title}
              </a>
            ) : (
              <Text strong style={{ fontSize: 12.5 }}>{item.title}</Text>
            )}
            <Tag color={typeColor} style={{ fontSize: 10, lineHeight: "16px", padding: "0 4px", margin: 0 }}>
              {typeLabel}
            </Tag>
          </div>
          <div style={{ fontSize: 11, color: "var(--td-text-muted)", marginTop: 2 }}>
            {item.author}{item.year ? ` (${item.year})` : ""}
          </div>
          <div style={{ fontSize: 12, color: "var(--td-text-secondary)", marginTop: 3 }}>
            {item.why}
          </div>
        </div>
      </div>
    </div>
  );
}

// --- Concept Card ---
function ConceptCard({ concept }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="radar-card radar-card--concept" onClick={() => setExpanded(!expanded)} style={{ cursor: "pointer" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
        {expanded ? <CaretDownOutlined style={{ fontSize: 10, color: "var(--td-primary)" }} /> : <CaretRightOutlined style={{ fontSize: 10, color: "var(--td-primary)" }} />}
        <Text strong style={{ fontSize: 12.5 }}>{concept.term}</Text>
      </div>
      {expanded && (
        <div style={{ fontSize: 12.5, color: "var(--td-text-secondary)", marginTop: 6, paddingLeft: 16, lineHeight: 1.7 }}>
          {concept.explanation}
          {concept.why_needed && (
            <div style={{ fontSize: 11.5, color: "var(--td-text-muted)", marginTop: 4 }}>
              {concept.why_needed}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// --- Search Results ---
function SearchResults({ results, loading }) {
  if (loading) {
    return (
      <div style={{ padding: "12px 0", textAlign: "center" }}>
        <Spin size="small" /> <Text style={{ color: "var(--td-text-muted)", fontSize: 12 }}>搜索中...</Text>
      </div>
    );
  }
  if (!results || results.length === 0) return null;

  return (
    <div style={{ marginTop: 8 }}>
      {results.map((r, i) => (
        <div key={i} className="radar-card radar-card--search">
          <a href={r.url} target="_blank" rel="noopener noreferrer" className="reading-title-link">
            {r.title}
          </a>
          <div style={{ fontSize: 11.5, color: "var(--td-text-secondary)", marginTop: 2, lineHeight: 1.5 }}>
            {r.snippet}
          </div>
          <div style={{ fontSize: 10.5, color: "var(--td-text-muted)", marginTop: 2, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
            {r.url}
          </div>
        </div>
      ))}
    </div>
  );
}

// --- Main Component ---
export default function KnowledgePanel({
  learningRadar,
  loading,
  stepTitle,
  onStuck,
  onRegenerate,
  radarCache,
  onRadarCacheUpdate,
}) {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchResults, setSearchResults] = useState(radarCache?.searchResults || null);
  const [regenLoading, setRegenLoading] = useState(false);

  // All hooks must be declared before any early returns
  if (loading) return <Skeleton active />;
  if (!learningRadar) return null;

  const { experts = [], readings = [], concepts = [] } = learningRadar;

  const handleSearch = async () => {
    const q = searchQuery.trim();
    if (!q || searchLoading) return;
    setSearchLoading(true);
    try {
      const res = await webSearch(q);
      setSearchResults(res.results);
      onRadarCacheUpdate("searchResults", res.results);
    } catch {
      setSearchResults([]);
    } finally {
      setSearchLoading(false);
    }
  };

  const handleRegenerate = async () => {
    if (!onRegenerate || regenLoading) return;
    setRegenLoading(true);
    try {
      await onRegenerate();
    } finally {
      setRegenLoading(false);
    }
  };

  return (
    <div className="fade-in radar-panel">
      <div className="radar-panel__title-row">
        <Title level={5} className="radar-panel__title" style={{ margin: 0 }}>
          学习雷达
        </Title>
        {onRegenerate && (
          <Button
            size="small"
            icon={<ReloadOutlined spin={regenLoading} />}
            onClick={handleRegenerate}
            loading={regenLoading}
            className="radar-regen-btn"
          >
            重新生成
          </Button>
        )}
      </div>

      {/* Search bar */}
      <div className="radar-search">
        <Input
          placeholder={`搜索最新资料：${stepTitle || ""}...`}
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          onPressEnter={handleSearch}
          prefix={<SearchOutlined style={{ color: "var(--td-text-muted)" }} />}
          size="small"
        />
        <Button
          size="small"
          type="primary"
          icon={<SearchOutlined />}
          onClick={handleSearch}
          loading={searchLoading}
        >
          搜索
        </Button>
      </div>
      <SearchResults results={searchResults} loading={searchLoading} />

      {/* Experts */}
      {experts.length > 0 && (
        <div className="radar-section">
          <div className="radar-section__header">
            <UserOutlined className="radar-section__icon" style={{ color: "var(--td-purple)" }} />
            <span>领域人物</span>
          </div>
          {experts.map((expert, i) => (
            <ExpertCard key={i} expert={expert} />
          ))}
        </div>
      )}

      {/* Readings */}
      {readings.length > 0 && (
        <div className="radar-section">
          <div className="radar-section__header">
            <ReadOutlined className="radar-section__icon" style={{ color: "var(--td-primary)" }} />
            <span>延伸阅读</span>
          </div>
          {readings.map((item, i) => (
            <ReadingCard key={i} item={item} />
          ))}
        </div>
      )}

      {/* Concepts */}
      {concepts.length > 0 && (
        <div className="radar-section">
          <div className="radar-section__header">
            <ThunderboltOutlined className="radar-section__icon" style={{ color: "#f59e0b" }} />
            <span>核心概念速查</span>
          </div>
          {concepts.map((concept, i) => (
            <ConceptCard key={i} concept={concept} />
          ))}
        </div>
      )}

      {/* Stuck button */}
      <div style={{ marginTop: 20 }}>
        <Button
          type="default"
          danger
          icon={<WarningOutlined />}
          onClick={onStuck}
          block
          size="large"
          className="stuck-button"
        >
          我卡住了
        </Button>
      </div>
    </div>
  );
}
