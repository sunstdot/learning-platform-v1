import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";

// 模型偶尔把目录树、终端输出这类「靠换行对齐」的文本直接写成普通段落，
// Markdown 会把连续换行折叠成一行，树形结构就塌了。
// 生成端已要求必须包在代码块里；这里做最后一道兜底：
// 命中树形符号或连续缩进行的段落，按原文逐行保留。
const TREE_CHARS = /[├└│┌┐┬┴┼─]/;

function looksLikePreformatted(node) {
  if (node.type !== "element" || node.tagName !== "p") return false;
  const text = flattenText(node);
  if (!text) return false;
  if (TREE_CHARS.test(text)) return true;
  // 多行且每行都以缩进或路径分隔开头（如 ls -l、tree 输出）
  const lines = text.split("\n").filter((line) => line.trim());
  if (lines.length < 2) return false;
  return lines.every((line) => /^(\s{2,}|[│├└]|\/)/.test(line));
}

function flattenText(node) {
  if (typeof node === "string") return node;
  if (!node.children) return "";
  return node.children.map(flattenText).join("");
}

function PreformattedParagraph({ children }) {
  return <pre className="md-preformatted"><code>{children}</code></pre>;
}

export default function MarkdownContent({ content }) {
  if (!content) return null;

  return (
    <div className="md-content">
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[rehypeKatex]}
        components={{
          p: ({ node, children }) =>
            looksLikePreformatted(node) ? <PreformattedParagraph>{children}</PreformattedParagraph> : <p>{children}</p>,
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
