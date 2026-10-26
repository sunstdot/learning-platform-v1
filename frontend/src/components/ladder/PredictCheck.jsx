export default function PredictCheck({ part, value, onChange }) {
  const predict = part?.predict;
  return <section className="ladder-part__predict">
    <h3>先预测</h3>
    {predict?.question && <p>{predict.question}</p>}
    {(predict?.options || []).map((option, index) => <label key={`${index}-${option}`}>
      <input
        type="radio"
        name={`predict-${part?.id}`}
        checked={value?.choice === index}
        onChange={() => onChange({ ...value, choice: index })}
      />
      {option}
    </label>)}
    <textarea
      value={value?.reason || ""}
      placeholder="写下你的理由，跑完再回来对照"
      onChange={(event) => onChange({ ...value, reason: event.target.value })}
    />
  </section>;
}
