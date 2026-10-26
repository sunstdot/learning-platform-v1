import { useId } from "react";

const LETTERS = "ABCDEFGHIJ";

function letter(index) {
  return LETTERS[index] || String(index + 1);
}

export default function PredictCheck({ part, value, onChange }) {
  const id = useId();
  const predict = part?.predict;
  const choice = value?.choice;
  const answered = choice !== undefined && choice !== null;
  const reason = (value?.reason || "").trim();
  // 选了选项并写下理由才揭晓；改选后仍然可见，学习者可以改了再看。
  const revealed = answered && reason.length > 0;
  const answer = predict?.answer;
  const hasAnswer = Number.isInteger(answer) && (predict?.options || [])[answer] !== undefined;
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
              checked={choice === index}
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
        {revealed && <div className="ladder-part__reveal" role="status">
          {hasAnswer
            ? <>
              <p>你选的是 {letter(choice)}，正确答案是 {letter(answer)}。</p>
              <p>正确答案：{predict.options[answer]}</p>
            </>
            : predict.note && <p>{predict.note}</p>}
          {hasAnswer && predict.note && <p className="ladder-part__muted">{predict.note}</p>}
        </div>}
        {answered && !revealed && <p className="ladder-part__muted">
          写下理由后揭晓——理由比答案重要。
        </p>}
      </>}
  </section>;
}
