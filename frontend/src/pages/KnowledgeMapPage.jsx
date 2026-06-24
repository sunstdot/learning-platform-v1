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
      <div style={{ display: "flex", justifyContent: "center", padding: 80 }}>
        <Spin size="large" />
        <div style={{ color: "#999", marginTop: 12 }}>检查图谱状态...</div>
      </div>
    );
  }

  if (status === STATUS.READY) {
    return (
      <div style={{ height: "100vh", display: "flex", flexDirection: "column" }}>
        <div
          style={{
            padding: "12px 20px",
            borderBottom: "1px solid #f0f0f0",
            display: "flex",
            alignItems: "center",
            gap: 16,
            background: "#fff",
          }}
        >
          <Link to="/">
            <Button icon={<ArrowLeftOutlined />} size="small">
              返回学习
            </Button>
          </Link>
          <Title level={5} style={{ margin: 0 }}>
            概念知识图谱
          </Title>
          <Button
            size="small"
            icon={<CheckCircleOutlined style={{ color: "#52c41a" }} />}
            onClick={checkStatus}
          >
            刷新图谱
          </Button>
        </div>
        <div style={{ flex: 1, overflow: "hidden" }}>
          <KnowledgeGraph graph={graph} />
        </div>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 700, margin: "60px auto", padding: "0 24px" }}>
      <Link to="/">
        <Button icon={<ArrowLeftOutlined />} style={{ marginBottom: 32 }}>
          返回学习
        </Button>
      </Link>

      <Title level={3}>生成概念知识图谱</Title>
      <Paragraph type="secondary" style={{ marginBottom: 40 }}>
        通过 Understand-Anything 分析书本内容，生成交互式知识图谱，帮助你理解整本书的概念体系。
      </Paragraph>

      <Steps
        current={currentStep}
        style={{ marginBottom: 40 }}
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
            style={{ marginBottom: 24 }}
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
            style={{ marginBottom: 24 }}
          />
          <div
            style={{
              background: "#1e1e1e",
              borderRadius: 8,
              padding: "16px 20px",
              marginBottom: 16,
              display: "flex",
              alignItems: "center",
              gap: 12,
            }}
          >
            <Text
              style={{
                flex: 1,
                fontFamily: "monospace",
                fontSize: 13,
                color: "#d4d4d4",
                wordBreak: "break-all",
              }}
            >
              {cliCommand}
            </Text>
            <Button
              icon={<CopyOutlined />}
              onClick={copyCommand}
              style={{ flexShrink: 0, color: "#888" }}
              type="text"
            >
              复制
            </Button>
          </div>
          <Alert
            type="warning"
            description="需要 Claude Code CLI（claude 命令），分析过程约 3-5 分钟。完成后点击下方按钮。"
            style={{ marginBottom: 24 }}
          />
          <Button type="primary" onClick={checkStatus}>
            我已运行完毕，刷新状态
          </Button>
        </div>
      )}
    </div>
  );
}
