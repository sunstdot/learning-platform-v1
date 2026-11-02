import { useState } from "react";
import { BookOutlined } from "@ant-design/icons";
import { getCurriculumSource } from "../api/client";

// 与 generation prompt 的约束一致：引用最多 12 行。这里再截一次，防止旧数据超长。
const MAX_QUOTE_LINES = 12;

function rangeLabel(quote) {
  const range = quote?.line_range;
  if (!Array.isArray(range) || range.length < 2) return "";
  return `第 ${range[0]}–${range[1]} 行`;
}

// 原书定位：标题 + 行号 + ≤12 行引用 + 原书链接。
// 不再拉取整段原书正文——只有点击链接时才按 chunk_id 取一次 title/url 元数据。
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
        <BookOutlined /> 原书出处{title && `：${title}`}{range && ` · ${range}`}
      </h4>
      <button type="button" className="book-locator__link" onClick={openSource} disabled={loading}>
        {loading ? "正在定位…" : "在原书中查看"}
      </button>
    </div>
    {error && <p className="book-locator__error" role="alert">{error}</p>}
    {excerpt && <pre className="book-locator__code"><code>{excerpt}</code></pre>}
  </section>;
}
