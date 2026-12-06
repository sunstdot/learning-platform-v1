import React, { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import { CheckOutlined, CopyOutlined } from "@ant-design/icons";
import "katex/dist/katex.min.css";

/**
 * Fix LLM double-escaped newlines (literal `\n` instead of real line breaks)
 * that sometimes appear in cached JSON fields like `action_steps[].detail`.
 */
function normalizeMarkdownContent(raw) {
  if (typeof raw !== "string") return raw;
  let text = raw;

  // Case 1: string has literal `\n` separators and zero real newlines
  if (text.includes("\\n") && !text.includes("\n")) {
    text = text.replace(/\\r\\n/g, "\n").replace(/\\n/g, "\n").replace(/\\t/g, "  ");
  } else if (/\\n```|```\\n|\\n\\n/.test(text)) {
    // Case 2: mixed real newlines and double-escaped markdown boundaries
    text = text.replace(/\\n(?=```)|(?<=```)\\n|\\n\\n/g, (m) =>
      m === "\\n\\n" ? "\n\n" : "\n"
    );
  }

  return text;
}

function CodeBlockPre({ children, ...props }) {
  const [copied, setCopied] = useState(false);

  // ReactMarkdown renders <pre><code className="language-xxx">...</code></pre>
  const codeChild = React.Children.toArray(children).find(
    (child) => React.isValidElement(child)
  );
  const className = codeChild?.props?.className || "";
  const langMatch = /language-([a-zA-Z0-9_+-]+)/.exec(className);
  const lang = langMatch ? langMatch[1] : "python";
  const rawCode =
    typeof codeChild?.props?.children === "string"
      ? codeChild.props.children
      : Array.isArray(codeChild?.props?.children)
      ? codeChild.props.children.join("")
      : "";
  const trimmedCode = rawCode.replace(/\n$/, "");

  const handleCopy = async () => {
    if (!trimmedCode) return;
    try {
      await navigator.clipboard.writeText(trimmedCode);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      // ignore clipboard errors in restricted environments
    }
  };

  return (
    <div className="md-code-block">
      <div className="md-code-block__header">
        <span className="md-code-block__lang">{lang}</span>
        {trimmedCode && (
          <button type="button" className="md-code-block__copy" onClick={handleCopy}>
            {copied ? <CheckOutlined /> : <CopyOutlined />}
            <span>{copied ? "已复制" : "复制代码"}</span>
          </button>
        )}
      </div>
      <pre {...props}>{children}</pre>
    </div>
  );
}

export default function MarkdownContent({ content }) {
  if (!content) return null;
  const normalized = normalizeMarkdownContent(content);

  return (
    <div className="md-content">
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[rehypeKatex]}
        components={{
          pre: CodeBlockPre,
        }}
      >
        {normalized}
      </ReactMarkdown>
    </div>
  );
}
