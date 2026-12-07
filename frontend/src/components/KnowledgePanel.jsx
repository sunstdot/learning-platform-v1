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
import MarkdownContent from "./MarkdownContent";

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

const TYPE_PILLS = {
  paper: "td-pill td-pill--purple",
  blog: "td-pill td-pill--teal",
  video: "td-pill td-pill--danger",
  course: "td-pill td-pill--amber",
  book: "td-pill",
};

// --- Expert Card ---
function ExpertCard({ expert }) {
  const [expanded, setExpanded] = useState(false);
  const links = expert.links || {};
  const hasLinks = Object.keys(links).length > 0;
  const initial = (expert.name || "").trim().slice(0, 1).toUpperCase();

  return (
    <div className="radar-card radar-card--expert">
      <div
        className="radar-card__header"
        onClick={() => setExpanded(!expanded)}
        style={{ cursor: "pointer" }}
      >
        <div className="expert-avatar">
          {initial || <UserOutlined />}
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <Text strong style={{ fontSize: 13 }}>{expert.name}</Text>
            {expanded ? <CaretDownOutlined style={{ fontSize: 10, color: "var(--td-text-faint)" }} /> : <CaretRightOutlined style={{ fontSize: 10, color: "var(--td-text-faint)" }} />}
          </div>
          <div style={{ fontSize: 11.5, color: "var(--td-text-muted)", marginTop: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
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
  const typePill = TYPE_PILLS[item.type] || "td-pill";

  return (
    <div className="radar-card radar-card--reading">
      <div style={{ display: "flex", alignItems: "flex-start", gap: 8 }}>
        <span style={{ color: typeColor, fontSize: 13.5, marginTop: 2, flexShrink: 0 }}>
          {typeIcon}
        </span>
        <div style={{ flex: 1, minWidth: 0 }}>
          {item.url ? (
            <a
              href={item.url}
              target="_blank"
              rel="noopener noreferrer"
              className="reading-title-link"
              style={{ display: "block" }}
            >
              {item.title}
            </a>
          ) : (
            <Text strong style={{ fontSize: 12.5, display: "block", lineHeight: 1.4 }}>{item.title}</Text>
          )}
          <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", marginTop: 4 }}>
            <span className={typePill} style={{ fontSize: 10, padding: "0 6px" }}>
              {typeLabel}
            </span>
            {(item.author || item.year) && (
              <span style={{ fontSize: 11, color: "var(--td-text-muted)" }}>
                {item.author}{item.year ? ` (${item.year})` : ""}
              </span>
            )}
          </div>
          {item.why && (
            <div className="md-inline" style={{ fontSize: 12, color: "var(--td-text-secondary)", marginTop: 4, lineHeight: 1.5 }}>
              <MarkdownContent content={item.why} />
            </div>
          )}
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
        <div className="md-inline" style={{ fontSize: 12.5, color: "var(--td-text-secondary)", marginTop: 6, paddingLeft: 16, lineHeight: 1.7 }}>
          <MarkdownContent content={concept.explanation} />
          {concept.why_needed && (
            <div style={{ fontSize: 11.5, color: "var(--td-text-muted)", marginTop: 4 }}>
              <MarkdownContent content={concept.why_needed} />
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
          placeholder="搜索最新论文、博客或资料..."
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

      {/* Stuck mentor card */}
      <button type="button" className="stuck-mentor-card" onClick={onStuck}>
        <div className="stuck-mentor-card__icon">
          <WarningOutlined />
        </div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 13, fontWeight: 600, color: "var(--td-text)" }}>
            这一步卡住了？
          </div>
          <div style={{ fontSize: 11.5, color: "var(--td-text-muted)", marginTop: 1 }}>
            让 AI 导师用大白话带你一步步疏通
          </div>
        </div>
      </button>
    </div>
  );
}
