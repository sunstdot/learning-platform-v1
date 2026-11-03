import { useState } from "react";
import { BookOutlined } from "@ant-design/icons";
import { getCurriculumSource } from "../api/client";
import MarkdownContent from "./MarkdownContent";

// 与生成端一致：引用最多 40 行。这里再截一次，防止旧数据超长。
const MAX_QUOTE_LINES = 40;

function rangeLabel(quote) {
  const range = quote?.line_range;
  if (!Array.isArray(range) || range.length < 2) return "";
  return `第 ${range[0]}–${range[1]} 行`;
}

// 原书里的 Listing 通常整段是代码。若生成时把 ``` 围栏丢了，
// Markdown 会把代码当段落折叠、首行并进上一行。这里补一层兜底。
const CODE_LINE = /^\s*(def |class |for |if |while |import |from |return |with |@|#)|[\w\])\]]\s*=|^\s*\S+\(.*\)\s*$/;

function isBareCode(text) {
  if (text.includes("```")) return false;
  const lines = text.split("\n").filter((line) => line.trim());
  if (lines.length < 2) return false;
  const hits = lines.filter((line) => CODE_LINE.test(line)).length;
  return hits / lines.length >= 0.5;
}

function withFences(text) {
  return isBareCode(text) ? "```\n" + text.replace(/\s+$/, "") + "\n```" : text;
}

// 原书出处：一个独立区块，直接展示相关原文（可能包含代码块），
// 右侧提供跳转链接，想看更完整上下文的人再去书里。
// 只在点击链接时按 chunk_id 取一次元数据，不在挂载时拉取正文。
export default function BookLocator({ bookId, quote }) {
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  if (!quote?.chunk_id) return null;

  const title = quote.title || "";
  const range = rangeLabel(quote);
  const excerpt = String(quote.text || "").split("\n").slice(0, MAX_QUOTE_LINES).join("\n");

  const openSource = async () => {
    if (url) {
      window.open(url, "_blank", "noreferrer");
      return;
    }
    // 先同步开窗再在 await 之后跳转，避免被浏览器当作非用户手势而拦截弹窗。
    const tab = window.open("", "_blank");
    if (tab) tab.opener = null;
    setLoading(true);
    setError("");
    try {
      const source = await getCurriculumSource(bookId, quote.chunk_id);
      setUrl(source.url);
      if (tab) tab.location.replace(source.url);
      else window.open(source.url, "_blank", "noreferrer");
    } catch (loadError) {
      if (tab) tab.close();
      setError(loadError.message);
    } finally {
      setLoading(false);
    }
  };

  return <section className="book-locator" aria-label="原书出处">
    <div className="book-locator__head">
      <h4 className="book-locator__title">
        <BookOutlined /> 原书出处{title && `：${title}`}
      </h4>
      <button type="button" className="book-locator__link" onClick={openSource} disabled={loading}>
        {loading ? "正在定位…" : "去书里看完整内容 →"}
      </button>
    </div>
    {range && <p className="book-locator__range">{range}</p>}
    {error && <p className="book-locator__error" role="alert">{error}</p>}
    {excerpt && <div className="book-locator__body"><MarkdownContent content={withFences(excerpt)} /></div>}
    <p className="book-locator__hint">以上摘自原书对应章节；完整上下文请点右上角链接。</p>
  </section>;
}
