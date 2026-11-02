const FORM_LABELS = {
  interactive: "交互操作",
  video: "视频",
  diagram: "图解",
  animation: "动画",
};

export default function TodoCard({ form, reason, suggestion }) {
  return (
    <section className="todo-card" aria-label="待补充的可视化">
      <h4 className="todo-card__title">TODO：这里需要加一个可视化内容</h4>
      <p className="todo-card__form">形态：{FORM_LABELS[form] || form || "待定"}</p>
      <p>{reason || "暂未确定合适的演示方式。"}</p>
      {suggestion && <p className="todo-card__suggestion">建议：{suggestion}</p>}
    </section>
  );
}
