import React, { useState } from "react";
import { Modal, Input, Upload, Button, message, Tabs, Checkbox, Spin, Tag, Typography } from "antd";
import {
  UploadOutlined,
  GithubOutlined,
  FileMarkdownOutlined,
  FolderOpenOutlined,
  SearchOutlined,
} from "@ant-design/icons";
import { parseBook, scanGitHub, parseGitHubFiles } from "../api/client";

const { Text } = Typography;

// --- Manual upload tab ---
function ManualTab({ onParsed, onClose }) {
  const [bookName, setBookName] = useState("");
  const [mdContent, setMdContent] = useState("");
  const [loading, setLoading] = useState(false);

  const handleFileBeforeUpload = (file) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      setMdContent(e.target.result);
      if (!bookName) {
        setBookName(file.name.replace(/\.md$/i, ""));
      }
    };
    reader.readAsText(file);
    return false;
  };

  const handleSubmit = async () => {
    if (!bookName.trim() || !mdContent.trim()) {
      message.error("请填写书籍名称和 Markdown 内容");
      return;
    }
    setLoading(true);
    try {
      const result = await parseBook(bookName, mdContent);
      onParsed(result);
      onClose();
    } catch (err) {
      message.error("解析失败: " + err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <Input
        placeholder="书籍名称"
        value={bookName}
        onChange={(e) => setBookName(e.target.value)}
        style={{ marginBottom: 12 }}
      />
      <Input.TextArea
        placeholder="粘贴 Markdown 内容..."
        rows={10}
        value={mdContent}
        onChange={(e) => setMdContent(e.target.value)}
        style={{ marginBottom: 12 }}
      />
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <Upload accept=".md" beforeUpload={handleFileBeforeUpload} showUploadList={false}>
          <Button icon={<UploadOutlined />}>选择 .md 文件</Button>
        </Upload>
        <Button type="primary" onClick={handleSubmit} loading={loading}>
          解析
        </Button>
      </div>
    </div>
  );
}

// --- GitHub import tab ---
function GitHubTab({ onParsed, onClose }) {
  const [url, setUrl] = useState("");
  const [scanning, setScanning] = useState(false);
  const [repoName, setRepoName] = useState("");
  const [files, setFiles] = useState([]); // full file objects from scan
  const [selectedPaths, setSelectedPaths] = useState(new Set());
  const [parsing, setParsing] = useState(false);

  const handleScan = async () => {
    if (!url.trim()) {
      message.error("请输入 GitHub 地址");
      return;
    }
    setScanning(true);
    setFiles([]);
    setSelectedPaths(new Set());
    try {
      const result = await scanGitHub(url);
      setRepoName(result.repo_name || "");
      setFiles(result.files || []);
      // Default: select all
      setSelectedPaths(new Set((result.files || []).map((f) => f.path)));
    } catch (err) {
      message.error("扫描失败: " + err.message);
    } finally {
      setScanning(false);
    }
  };

  const toggleFile = (path) => {
    setSelectedPaths((prev) => {
      const next = new Set(prev);
      if (next.has(path)) {
        next.delete(path);
      } else {
        next.add(path);
      }
      return next;
    });
  };

  const toggleAll = (checked) => {
    if (checked) {
      setSelectedPaths(new Set(files.map((f) => f.path)));
    } else {
      setSelectedPaths(new Set());
    }
  };

  const handleParse = async () => {
    if (selectedPaths.size === 0) {
      message.error("请至少选择一个文件");
      return;
    }
    setParsing(true);
    try {
      const selected = files.filter((f) => selectedPaths.has(f.path));
      const result = await parseGitHubFiles(
        repoName,
        selected.map((f) => ({ path: f.path, content: f.content }))
      );
      onParsed(result);
      onClose();
    } catch (err) {
      message.error("解析失败: " + err.message);
    } finally {
      setParsing(false);
    }
  };

  const formatSize = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    return `${(bytes / 1024).toFixed(1)} KB`;
  };

  return (
    <div>
      {/* URL input */}
      <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        <Input
          prefix={<GithubOutlined style={{ color: "var(--td-text-muted)" }} />}
          placeholder="输入 GitHub 仓库地址，例如 https://github.com/user/repo"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          onPressEnter={handleScan}
          disabled={scanning}
          style={{ flex: 1 }}
        />
        <Button
          type="primary"
          icon={<SearchOutlined />}
          onClick={handleScan}
          loading={scanning}
        >
          扫描
        </Button>
      </div>

      {/* Scanning spinner */}
      {scanning && (
        <div style={{ textAlign: "center", padding: 40 }}>
          <Spin />
          <div style={{ marginTop: 12, color: "var(--td-text-muted)" }}>
            正在克隆仓库并扫描文件...
          </div>
        </div>
      )}

      {/* File list */}
      {!scanning && files.length > 0 && (
        <div>
          <div style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: 10,
            padding: "8px 0",
            borderBottom: "1px solid var(--td-border-light)",
          }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Checkbox
                checked={selectedPaths.size === files.length}
                indeterminate={selectedPaths.size > 0 && selectedPaths.size < files.length}
                onChange={(e) => toggleAll(e.target.checked)}
              />
              <Text strong style={{ fontSize: 13 }}>
                <FolderOpenOutlined style={{ marginRight: 4 }} />
                {repoName}
              </Text>
              <Tag color="processing">{files.length} 个文件</Tag>
              <Tag color="success">{selectedPaths.size} 已选</Tag>
            </div>
          </div>

          <div style={{
            maxHeight: 320,
            overflowY: "auto",
            border: "1px solid var(--td-border-light)",
            borderRadius: "var(--td-radius-sm)",
          }}>
            {files.map((file) => (
              <div
                key={file.path}
                onClick={() => toggleFile(file.path)}
                style={{
                  display: "flex",
                  alignItems: "flex-start",
                  gap: 10,
                  padding: "10px 12px",
                  cursor: "pointer",
                  borderBottom: "1px solid var(--td-border-light)",
                  background: selectedPaths.has(file.path) ? "var(--td-primary-bg)" : "transparent",
                  transition: "background 0.15s",
                }}
              >
                <Checkbox
                  checked={selectedPaths.has(file.path)}
                  onClick={(e) => e.stopPropagation()}
                  onChange={() => toggleFile(file.path)}
                  style={{ marginTop: 2 }}
                />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 2 }}>
                    <FileMarkdownOutlined style={{ color: "var(--td-primary)", fontSize: 13 }} />
                    <Text strong style={{ fontSize: 13 }}>{file.path}</Text>
                    <Text style={{ fontSize: 11, color: "var(--td-text-muted)", flexShrink: 0 }}>
                      {formatSize(file.size)}
                    </Text>
                  </div>
                  {file.preview && (
                    <div style={{
                      fontSize: 12,
                      color: "var(--td-text-muted)",
                      lineHeight: 1.5,
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      whiteSpace: "nowrap",
                      maxWidth: "100%",
                    }}>
                      {file.preview.replace(/[#\-*`>\n]/g, " ").trim().slice(0, 100)}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>

          <div style={{ marginTop: 14, display: "flex", justifyContent: "flex-end" }}>
            <Button
              type="primary"
              onClick={handleParse}
              loading={parsing}
              disabled={selectedPaths.size === 0}
            >
              解析选中的 {selectedPaths.size} 个文件
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

// --- Main Modal ---
export default function BookUpload({ open, onClose, onBookParsed }) {
  return (
    <Modal
      title="上传书籍"
      open={open}
      onCancel={onClose}
      footer={null}
      width={640}
      destroyOnHidden
    >
      <Tabs
        items={[
          {
            key: "github",
            label: (
              <span>
                <GithubOutlined style={{ marginRight: 4 }} />
                GitHub 导入
              </span>
            ),
            children: <GitHubTab onParsed={onBookParsed} onClose={onClose} />,
          },
          {
            key: "manual",
            label: (
              <span>
                <FileMarkdownOutlined style={{ marginRight: 4 }} />
                手动输入
              </span>
            ),
            children: <ManualTab onParsed={onBookParsed} onClose={onClose} />,
          },
        ]}
        defaultActiveKey="github"
      />
    </Modal>
  );
}
