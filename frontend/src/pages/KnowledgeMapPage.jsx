import { useEffect, useState, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import { App, Button, Steps, Typography, Alert, Spin } from "antd";
import {
  ExportOutlined,
  ThunderboltOutlined,
  BarChartOutlined,
  ArrowLeftOutlined,
  CopyOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
} from "@ant-design/icons";
import {
  getKnowledgeMapStatus,
  exportBookWiki,
  getExportProgress,
  getKnowledgeGraph,
} from "../api/client";
import KnowledgeGraph from "../components/KnowledgeGraph";

const { Title, Text, Paragraph } = Typography;

const STATUS = {
  LOADING: "loading",
  NEED_EXPORT: "need_export",
  EXPORTING: "exporting",
  NEED_UNDERSTAND: "need_understand",
  READY: "ready",
};

export default function KnowledgeMapPage() {
  const { bookId } = useParams();
  const { message } = App.useApp();
  const [status, setStatus] = useState(STATUS.LOADING);
  const [cliCommand, setCliCommand] = useState("");
  const [graph, setGraph] = useState(null);

  const checkStatus = useCallback(async () => {
    try {
      const s = await getKnowledgeMapStatus(bookId);
      setCliCommand(s.cli_command);
      if (s.graph_ready) {
        const g = await getKnowledgeGraph(bookId);
        setGraph(g);
        setStatus(STATUS.READY);
      } else if (s.wiki_exported) {
        setStatus(STATUS.NEED_UNDERSTAND);
      } else {
        setStatus(STATUS.NEED_EXPORT);
      }
    } catch {
      setStatus(STATUS.NEED_EXPORT);
    }
  }, [bookId]);

  useEffect(() => {
    checkStatus();
  }, [checkStatus]);

  useEffect(() => {
    if (status !== STATUS.EXPORTING) return;
    const id = setInterval(async () => {
      try {
        const { running, done } = await getExportProgress(bookId);
        if (done && !running) {
          clearInterval(id);
          await checkStatus();
        }
      } catch {
        clearInterval(id);
      }
    }, 3000);
    return () => clearInterval(id);
  }, [status, bookId, checkStatus]);

  const handleExport = async () => {
    setStatus(STATUS.EXPORTING);
    try {
      await exportBookWiki(bookId);
    } catch (e) {
      message.error("导出失败: " + e.message);
      setStatus(STATUS.NEED_EXPORT);
    }
  };

  const copyCommand = () => {
    navigator.clipboard.writeText(cliCommand);
    message.success("命令已复制");
  };

  const currentStep =
    status === STATUS.NEED_EXPORT || status === STATUS.EXPORTING
      ? 0
      : status === STATUS.NEED_UNDERSTAND
      ? 1
      : 2;

  if (status === STATUS.LOADING) {
    return (
      <div className="km-page" style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 12 }}>
        <Spin size="large" />
        <div style={{ color: "var(--td-text-muted)", fontSize: 13 }}>正在检查知识图谱状态...</div>
      </div>
    );
  }

  if (status === STATUS.READY) {
    return (
      <div className="km-page" style={{ height: "100vh", display: "flex", flexDirection: "column" }}>
        <header className="km-page__header">
          <Link to="/">
            <Button icon={<ArrowLeftOutlined />} size="small">
              返回学习
            </Button>
          </Link>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span className="td-kicker">
              <span className="td-kicker__dot" />
              KNOWLEDGE GRAPH
            </span>
            <Title level={5} style={{ margin: 0, fontFamily: "var(--font-heading)", fontSize: 15 }}>
              概念知识图谱
            </Title>
          </div>
          <Button
            size="small"
            icon={<CheckCircleOutlined style={{ color: "var(--td-success)" }} />}
            onClick={checkStatus}
            style={{ marginLeft: "auto" }}
          >
            刷新图谱
          </Button>
        </header>
        <div style={{ flex: 1, overflow: "hidden" }}>
          <KnowledgeGraph graph={graph} />
        </div>
      </div>
    );
  }

  return (
    <div className="km-page" style={{ padding: "48px 24px" }}>
      <div className="km-page__setup">
        <Link to="/">
          <Button icon={<ArrowLeftOutlined />} size="small" style={{ marginBottom: 24 }}>
            返回学习
          </Button>
        </Link>

        <div className="td-kicker" style={{ marginBottom: 8 }}>
          <span className="td-kicker__dot" />
          KNOWLEDGE ARCHITECTURE
        </div>
        <Title level={3} style={{ fontFamily: "var(--font-heading)", marginTop: 0, marginBottom: 8 }}>
          生成概念知识图谱
        </Title>
        <Paragraph style={{ color: "var(--td-text-muted)", marginBottom: 32, fontSize: 13.5 }}>
          通过 Understand-Anything 分析书本内容，生成交互式知识图谱，帮助你俯瞰整本书的概念依赖体系。
        </Paragraph>

        <Steps
          current={currentStep}
          style={{ marginBottom: 32 }}
          items={[
            {
              title: "导出 Wiki",
              icon:
                status === STATUS.EXPORTING ? (
                  <LoadingOutlined />
                ) : (
                  <ExportOutlined />
                ),
              description: "将书本内容转为知识库格式",
            },
            {
              title: "运行分析",
              icon: <ThunderboltOutlined />,
              description: "在终端执行一条命令",
            },
            {
              title: "查看图谱",
              icon: <BarChartOutlined />,
              description: "交互式概念网络",
            },
          ]}
        />

        {(status === STATUS.NEED_EXPORT || status === STATUS.EXPORTING) && (
          <div>
            <Alert
              type="info"
              showIcon
              description="第一步：导出书本内容为知识库格式 — 系统会把书的每个章节转成带概念链接的 Markdown 文件，这是 Understand-Anything 分析的输入。"
              style={{ marginBottom: 20, borderRadius: "var(--td-radius)" }}
            />
            <Button
              type="primary"
              size="large"
              icon={
                status === STATUS.EXPORTING ? (
                  <LoadingOutlined />
                ) : (
                  <ExportOutlined />
                )
              }
              loading={status === STATUS.EXPORTING}
              onClick={handleExport}
              disabled={status === STATUS.EXPORTING}
            >
              {status === STATUS.EXPORTING ? "正在导出（需 1-2 分钟）..." : "开始导出 Wiki"}
            </Button>
          </div>
        )}

        {status === STATUS.NEED_UNDERSTAND && (
          <div>
            <Alert
              type="success"
              showIcon
              description="Wiki 导出完成！现在在你的终端运行以下命令，让 Understand-Anything 分析书本的知识结构。"
              style={{ marginBottom: 20, borderRadius: "var(--td-radius)" }}
            />
            <div className="km-cli-box">
              <Text
                style={{
                  flex: 1,
                  fontFamily: "var(--font-mono)",
                  fontSize: 12.5,
                  color: "#e5e9f0",
                  wordBreak: "break-all",
                }}
              >
                {cliCommand}
              </Text>
              <Button
                icon={<CopyOutlined />}
                onClick={copyCommand}
                style={{ flexShrink: 0, color: "#94a3b8" }}
                type="text"
              >
                复制
              </Button>
            </div>
            <Alert
              type="warning"
              description="需要 Claude Code CLI（claude 命令），分析过程约 3-5 分钟。完成后点击下方按钮。"
              style={{ marginBottom: 20, borderRadius: "var(--td-radius)" }}
            />
            <Button type="primary" onClick={checkStatus}>
              我已运行完毕，刷新状态
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
