import { useId } from "react";

export default function PredictCheck({ part, value, onChange }) {
  const id = useId();
  const predict = part?.predict;
  return <section className="ladder-part__predict">
    <h3>先预测</h3>
    {!predict
      ? <p className="ladder-part__muted">这个零件没有预测题，直接看「跑什么」</p>
      : <>
        <strong id={`${id}-question`}>{predict.question}</strong>
        <div role="radiogroup" aria-labelledby={`${id}-question`}>
          {(predict.options || []).map((option, index) => <label key={`${index}-${option}`}>
            <input
              type="radio"
              name={`predict-${part?.id}`}
              checked={value?.choice === index}
              onChange={() => onChange({ ...value, choice: index })}
            />
            {option}
          </label>)}
        </div>
        <label htmlFor={`${id}-reason`}>你的理由</label>
        <textarea
          id={`${id}-reason`}
          value={value?.reason || ""}
          placeholder="写下你的理由，跑完再回来对照"
          onChange={(event) => onChange({ ...value, reason: event.target.value })}
        />
      </>}
  </section>;
}
