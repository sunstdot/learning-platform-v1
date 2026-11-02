import { useId, useState } from "react";
import { Button, Checkbox, Input, Segmented } from "antd";
import "./LearningVisual.css";
import { attentionWeights, gradientExample, normalize, softmax, matmul, adamWExample } from "../utils/learningMath";

const WORDS = ["我", "正在", "学习", "模型"];
const format = (value) => Number(value).toFixed(3);

function Range({ label, value, min = 0, max = 10, step = 1, onChange }) {
  const id = useId();
  return <div className="lv-range"><label htmlFor={id}>{label}<output>{value}</output></label>
    <input id={id} type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} />
  </div>;
}

function Tokens({ values, active = -1 }) {
  return <div className="lv-tokens">{values.map((value, index) => <span key={index} className={index === active ? "is-active" : ""}>{value}</span>)}</div>;
}

function Bars({ labels, values }) {
  return <div className="lv-bars" aria-live="polite">{values.map((value, index) => <div className="lv-bar-row" key={index}>
    <span>{labels[index]}</span><div className="lv-bar-track"><div style={{ width: `${value * 100}%` }} /></div><output>{(value * 100).toFixed(1)}%</output>
  </div>)}</div>;
}

function Pipeline() {
  const [position, setPosition] = useState(2);
  const logits = [[2, 0.2, -1], [0.5, 2, -0.4], [1, 0.3, 2]][position - 1];
  return <><Range label="送入模型的 token 数" min={1} max={3} value={position} onChange={setPosition} />
    <div className="lv-flow"><div><b>输入前缀</b><Tokens values={WORDS.slice(0, position)} /></div><div><b>示例 token ID</b><Tokens values={[12, 35, 8].slice(0, position)} /></div></div>
    <p>使用为各前缀设定的示例 logits，经过 softmax 得到下一个 token 的分布。实际模型的 logits 来自前向计算。</p>
    <Bars labels={["学习", "语言", "模型"]} values={softmax(logits)} />
  </>;
}

function Environment() {
  const [tokens, setTokens] = useState(32);
  const [features, setFeatures] = useState(16);
  const [dtype, setDtype] = useState("float32");
  const count = tokens * features;
  const bytes = count * (dtype === "float32" ? 4 : 8);
  return <><p>先观察一个小数组需要多少存储；检查你的真实 Python / PyTorch 环境，请运行上面的工作台命令。</p>
    <Segmented value={dtype} onChange={setDtype} options={["float32", "float64"]} />
    <Range label="序列中的位置数" min={16} max={128} step={16} value={tokens} onChange={setTokens} />
    <Range label="每个位置的数值个数" min={16} max={64} step={16} value={features} onChange={setFeatures} />
    <div className="lv-equation"><span>形状 [1, {tokens}, {features}] · {count} 个数值</span><strong>数值占用 {bytes} bytes = {(bytes / 1024).toFixed(1)} KiB</strong></div>
    <p>这里只计算这块数组的存储，不含模型参数、梯度和运行时开销；没有在浏览器中检测或运行 PyTorch。</p></>;
}

function TensorShapes() {
  const [rows, setRows] = useState(2);
  const [inner, setInner] = useState(3);
  const left = Array.from({ length: rows }, (_, i) => Array.from({ length: inner }, (_, j) => i * inner + j + 1));
  const right = Array.from({ length: inner }, (_, i) => [1, 0, i + 1, 1]);
  const result = matmul(left, right);
  return <><Range label="输入行数" min={1} max={3} value={rows} onChange={setRows} /><Range label="共同的内维度" min={2} max={4} value={inner} onChange={setInner} />
    <div className="lv-equation"><strong>[{rows}, {inner}] @ [{inner}, 4] → [{rows}, 4]</strong><span>左矩阵的列数与右矩阵的行数必须一致。</span></div>
    <div className="lv-tensor-matrices">{[{ name: "X", values: left }, { name: "W", values: right }, { name: "X @ W", values: result }].map(({ name, values }) => <div key={name}><b>{name}</b><div className="lv-matrix" style={{ gridTemplateColumns: `repeat(${values[0].length}, 1fr)` }}>{values.flat().map((value, index) => <span key={index}>{value}</span>)}</div></div>)}</div>
    <p>每个输出元素都是一行与一列的乘积之和。上方矩阵由当前形状真实计算；三维输入 [B, T, D] 则保留批次与位置轴，只映射最后一维。</p></>;
}

function Tokenization({ title }) {
  const [text, setText] = useState("low lower lowest");
  const [merged, setMerged] = useState(false);
  const id = useId();
  const wordMode = /unk|未知/.test(title) && !merged;
  const pieces = text.match(wordMode ? /\w+|\s|./gu : merged ? /low|er|est|\s|./gu : /\s|./gu) || [];
  const vocabulary = ["<unk>", " ", ..."abcdefghijklmnopqrstuvwxyz", "low", "lower", "lowest", "er", "est"];
  const ids = pieces.map((token) => Math.max(0, vocabulary.indexOf(token)));
  return <><label className="lv-label" htmlFor={id}>输入短文本（可尝试 newer）</label><Input id={id} value={text} maxLength={60} onChange={(e) => setText(e.target.value)} />
    <Checkbox checked={merged} onChange={(e) => setMerged(e.target.checked)}>应用已学到的合并：low、er、est</Checkbox>
    <Tokens values={pieces.map((token) => token === " " ? "空格" : token)} />
    <p>固定示例词表中的 ID（0 是未知词）</p><Tokens values={ids} />
    <p>解码：<strong>{ids.map((value) => vocabulary[value]).join("")}</strong></p>
    <p><strong>{pieces.length} 个 token</strong> · 原文本有 {new TextEncoder().encode(text).length} 个 UTF-8 字节。示例词表固定，未知整词被替换后不能还原；启用固定子词合并可用字符覆盖英文生词。这不是 GPT-2 的完整字节级 BPE。</p></>;
}

function Window({ title }) {
  const [start, setStart] = useState(0);
  const [size, setSize] = useState(3);
  const [stride, setStride] = useState(1);
  const sequence = ["我", "正在", "学习", "如何", "构建", "一个", "语言", "模型", "。"]; 
  const split = /划分|边界/.test(title);
  const starts = Array.from({ length: Math.floor((sequence.length - size - 1) / stride) + 1 }, (_, i) => i * stride);
  return <><Range label="窗口起点" max={4} value={start} onChange={setStart} /><Range label="上下文长度" min={2} max={4} value={size} onChange={setSize} />
    <Range label="stride：连续样本的起点间隔" min={1} max={4} value={stride} onChange={setStride} />
    <p>输入 x</p><Tokens values={sequence.slice(start, start + size)} />
    <p>目标 y：同一序列向后移动一个位置</p><Tokens values={sequence.slice(start + 1, start + size + 1)} />
    <p>所有可用起点：{starts.join("、")}，共 {starts.length} 个样本。每个输入位置都有预测目标。</p>
    {split && <div className="lv-equation"><span>示例先在索引 5 处分割：训练 0–4，验证 5–8</span><strong>当前窗口连同目标覆盖 {start}–{start + size}：{start + size < 5 ? "在训练区间内" : start >= 5 ? "在验证区间内" : "跨越边界，不能作为训练或验证样本"}</strong><span>应先划分两段文本，再分别创建各自窗口。</span></div>}</>;
}

function Embedding() {
  const [token, setToken] = useState("猫");
  const [position, setPosition] = useState(0);
  const vectors = { "猫": [0.8, 0.2, -0.4], "狗": [0.7, 0.3, -0.2], "书": [-0.3, 0.6, 0.9] };
  const vector = vectors[token];
  const positional = [position * 0.1, -position * 0.05, position * 0.2];
  return <><Segmented value={token} onChange={setToken} options={Object.keys(vectors)} /><Range label="位置 ID" max={4} value={position} onChange={setPosition} />
    <div className="lv-equation"><span>词元嵌入 [{vector.map(format).join(", ")}]</span><span>+ 位置嵌入 [{positional.map(format).join(", ")}]</span><strong>= [{vector.map((v, i) => format(v + positional[i])).join(", ")}]</strong></div>
    <p>更换词元会查到另一行；相同词元出现在不同位置，输入表示也会不同。这里的数值为手工设置。</p></>;
}

function Attention({ title }) {
  const [query, setQuery] = useState(1);
  const hasMask = /掩码|因果|未来/.test(title);
  const [causal, setCausal] = useState(hasMask);
  const [score, setScore] = useState(2);
  const [lastValue, setLastValue] = useState(7);
  const [qScale, setQScale] = useState(1);
  const scores = [0.8 + query * 0.2, score, 2.4 - query * 0.2, 1.1].map((value) => value * qScale);
  const weights = attentionWeights(scores, query, causal);
  const values = [1, 3, 5, lastValue];
  const result = weights.reduce((sum, weight, index) => sum + weight * values[index], 0);
  const matrix = WORDS.map((_, row) => attentionWeights([0.8 + row * 0.2, score, 2.4 - row * 0.2, 1.1].map((v) => v * qScale), row, causal));
  return <><div className="lv-attention-grid" role="table" aria-label="每行一个query，每列一个key的注意力矩阵">
    <div role="row"><span>Q ↓ / K →</span>{WORDS.map((word) => <span key={word} role="columnheader">{word}</span>)}</div>
    {matrix.map((row, i) => <div key={i} role="row" className={query === i ? 'is-selected' : ''}><strong role="rowheader">{WORDS[i]}</strong>{row.map((value, j) => <span key={j} role="cell" style={{ background: causal && j > i ? '#edf0ef' : `rgba(15,118,110,${0.08 + value * 0.65})` }}>{causal && j > i ? '遮住 · 0' : format(value)}</span>)}</div>)}
  </div><Range label="当前 query 位置（从 0 开始）" max={3} value={query} onChange={setQuery} /><Range label="对「正在」的相关分数" min={-2} max={4} step={0.2} value={score} onChange={setScore} />
    <Range label="Q 的缩放（改变 QK 相关分数）" min={0.5} max={2} step={0.1} value={qScale} onChange={setQScale} /><Range label="最后位置的 V 数值" max={10} value={lastValue} onChange={setLastValue} />
    {hasMask && <Checkbox checked={causal} onChange={(e) => setCausal(e.target.checked)}>使用因果掩码，只看当前位置及之前</Checkbox>}
    <Bars labels={WORDS} values={weights} /><p>示例 value = [{values.join(", ")}]，加权输出 = <strong>{format(result)}</strong>。{hasMask ? "被遮住的位置权重严格为 0；修改其 V 不会影响当前输出。" : "相关分数决定分配多少权重，value 决定汇总进来的内容。"}</p></>;
}

function Normalization() {
  const [scale, setScale] = useState(1);
  const [offset, setOffset] = useState(0);
  const [gamma, setGamma] = useState(1);
  const [beta, setBeta] = useState(0);
  const values = [1, 2, 3, 4].map((v) => v * scale + offset);
  return <><Range label="输入缩放" min={0.5} max={3} step={0.5} value={scale} onChange={setScale} /><Range label="输入偏移" min={-4} max={4} value={offset} onChange={setOffset} />
    <Range label="仿射参数 γ（示例各特征相同）" min={0} max={2} step={0.25} value={gamma} onChange={setGamma} /><Range label="仿射参数 β" min={-2} max={2} step={0.25} value={beta} onChange={setBeta} />
    <div className="lv-equation"><span>归一化前 [{values.map(format).join(", ")}]</span><span>归一化后 [{normalize(values).map(format).join(", ")}]</span><strong>γ × 归一化值 + β = [{normalize(values).map((v) => format(v * gamma + beta)).join(", ")}]</strong></div>
    <p>同一 token 的特征减去均值，再除以标准差。共同的正缩放和偏移基本被消除；真实 LayerNorm 的 γ 与 β 可以逐特征学习。</p></>;
}

function Loss() {
  const [probability, setProbability] = useState(0.25);
  return <><Range label="分给正确目标的概率" min={0.01} max={0.99} step={0.01} value={probability} onChange={setProbability} />
    <Bars labels={["正确目标", "其余目标合计"]} values={[probability, 1 - probability]} />
    <div className="lv-equation"><strong>loss = −ln({probability}) = {format(-Math.log(probability))}</strong></div>
    <p>目标概率越高，交叉熵越低。这是单个目标的损失，训练通常对多个位置求平均。</p></>;
}

function LossAverage() {
  const [count, setCount] = useState(2);
  const total = 4 * 0.5 + count * 2;
  return <><Range label="第二批有效目标数（第一批固定为 4）" min={1} max={4} value={count} onChange={setCount} />
    <div className="lv-equation"><span>第一批每目标损失 0.5；第二批每目标损失 2（预设值）</span><strong>按 token 平均：({format(4 * 0.5)} + {format(count * 2)}) / {4 + count} = {format(total / (4 + count))}</strong><span>直接平均两个批均值：(0.5 + 2) / 2 = 1.250</span></div><p>有效目标数相同才可直接平均批均值。忽略标签、尾批和只评估部分批次时，都要累计实际参与的目标数。</p></>;
}

function Evaluation({ title }) {
  const [index, setIndex] = useState(1);
  if (/曲线|过拟合/.test(title)) {
    const train = [2.2, 1.7, 1.2, 0.8, 0.5];
    const valid = [2.3, 1.9, 1.7, 1.8, 2.0];
    return <><svg className="lv-plot" viewBox="0 0 520 205" role="img" aria-label="训练损失持续下降，验证损失先降后升的示意曲线">
      <path d="M45 15 V170 H490" fill="none" stroke="#64746e" /><text x="6" y="22">loss</text><text x="442" y="198">轮次</text>
      {[0,1,2,3,4].map((n) => <text key={n} x={60+n*100} y="190" textAnchor="middle">{n+1}</text>)}
      <line x1={60+index*100} x2={60+index*100} y1="22" y2="170" stroke="#a6b8b1" strokeDasharray="4 4" />
      {[{values:train,color:'#0f766e',label:'训练'},{values:valid,color:'#b45309',label:'验证'}].map((s) => <g key={s.label}><polyline points={s.values.map((v,i)=>`${60+i*100},${170-v*58}`).join(' ')} fill="none" stroke={s.color} strokeWidth="3"/><circle cx={60+index*100} cy={170-s.values[index]*58} r="5" fill={s.color}/><text x="470" y={170-s.values[4]*58} style={{fill:s.color}}>{s.label}</text></g>)}
    </svg><Range label="示例训练轮次" max={4} value={index} onChange={setIndex} /><div className="lv-equation"><strong>训练损失 {train[index]} · 验证损失 {valid[index]}</strong></div><p>这是预设的过拟合示意数据。后两轮训练损失继续下降，验证损失却上升；应检查泛化与数据划分，不能只挑最小训练损失。</p></>;
  }
  const paired = /Ollama|配对/.test(title);
  const before = [2, 3, 2];
  const after = [4, 2, 4];
  const adapted = [3, 3, 4];
  return <><Range label="同一评估题编号" min={0} max={2} value={index} onChange={setIndex} />
    <div className="lv-equation"><span>示例题 {index + 1} · 固定提示、解码参数和评分规则</span><strong>{paired ? "微调前" : "基座"} {before[index]} 分 → {paired ? "微调后" : "全量微调"} {after[index]} 分；差值 {after[index] - before[index]}</strong>{!paired && <span>LoRA：{adapted[index]} 分；与同题基座差值 {adapted[index] - before[index]}</span>}</div>
    <p>这些是手工示例分数，页面没有调用 Ollama 或评估真实模型。先逐题比较，再汇总同一套题；本例前后平均差为 {format(after.reduce((sum, value, i) => sum + value - before[i], 0) / 3)}，不能据此宣称实际模型提升。</p></>;
}

function TensorAddition() {
  const [offset, setOffset] = useState(1);
  const values = [1, 2, 3, 4, 5, 6];
  return <><Range label="第二个 [2,3] 张量的每个值" min={-2} max={3} value={offset} onChange={setOffset} /><div className="lv-equation"><span>[2,3] + [2,3] → [2,3]</span><strong>第一行 [{values.slice(0, 3).map((v) => v + offset).join(", ")}]；第二行 [{values.slice(3).map((v) => v + offset).join(", ")}]</strong></div><p>这是逐元素相加，不是矩阵乘法。真实环境中打印 tensor.shape 可核对维度；这里仅在浏览器计算数值。</p></>;
}

function FeedForward() {
  const [width, setWidth] = useState(4);
  const [positions, setPositions] = useState(3);
  return <><Range label="嵌入维度 D" min={2} max={8} value={width} onChange={setWidth} /><Range label="序列长度 T" min={1} max={5} value={positions} onChange={setPositions} /><div className="lv-equation"><span>输入 [1, {positions}, {width}]</span><span>第一层 Linear + GELU：[1, {positions}, {4 * width}]</span><strong>第二层 Linear：[1, {positions}, {width}]</strong></div><p>同一组 FFN 参数独立用于每个位置。中间维度扩大，输出返回 D，才可与残差相加。</p></>;
}

function ClassAxis() {
  const [tokens, setTokens] = useState(3);
  const [flatten, setFlatten] = useState(true);
  return <><Range label="位置数 T（B = 2，V = 5）" min={1} max={5} value={tokens} onChange={setTokens} /><Checkbox checked={flatten} onChange={(event) => setFlatten(event.target.checked)}>展平批次与位置轴</Checkbox><div className="lv-equation"><span>原 logits [2, {tokens}, 5]，目标 [2, {tokens}]</span><strong>{flatten ? `送入 cross_entropy：[${2 * tokens}, 5] 与 [${2 * tokens}]` : `另一种正确方式：先转置为 [2, 5, ${tokens}]，目标仍为 [2, ${tokens}]`}</strong><span>PyTorch cross_entropy 的类别维是第 1 轴（从 0 计数），不能直接把 [B,T,V] 当成 [B,V,T]。</span></div></>;
}

function MatrixTransfer() {
  const [transpose, setTranspose] = useState(false);
  const source = [[1, 2], [3, 4]];
  const weight = transpose ? source[0].map((_, j) => source.map((row) => row[j])) : source;
  const result = matmul([[1, 2]], weight[0].map((_, j) => weight.map((row) => row[j])))[0];
  return <><Checkbox checked={transpose} onChange={(event) => setTranspose(event.target.checked)}>装入 PyTorch Linear.weight 前转置源矩阵</Checkbox><div className="lv-equation"><span>源运算：[1, 2] @ [[1, 2], [3, 4]] = [7, 10]</span><strong>Linear 使用 x @ weight.T：输出 [{result.join(", ")}]</strong><span>两种 weight 的形状都是 [2,2]，只检查 shape 无法发现方向错误。</span></div><p>这里用非对称方阵让错误可见。真实 GPT-2 权重迁移应根据源算子与目标 Linear 的约定逐项核对。</p></>;
}

function WeightSharing() {
  const [shared, setShared] = useState(true);
  const [value, setValue] = useState(1);
  return <><Checkbox checked={shared} onChange={(event) => setShared(event.target.checked)}>让输出头引用同一个 Parameter</Checkbox><Range label="修改输入嵌入中的一个权重（初始为 1）" min={-2} max={3} value={value} onChange={setValue} /><div className="lv-equation"><span>输入嵌入值：{value}</span><strong>输出头对应值：{shared ? value : 1}</strong><span>{shared ? "共享同一份参数，改动同时可见" : "只是复制初始数值，之后独立变化"}</span></div><p>初始数值相等不证明参数绑定。真实工程可检查对象身份、底层存储及一次受控修改，避免意外解除共享。</p></>;
}

function ClassificationMetrics() {
  const [threshold, setThreshold] = useState(0.5);
  const labels = [0, 0, 1, 1];
  const probabilities = [0.2, 0.6, 0.4, 0.9];
  const predictions = probabilities.map((p) => Number(p >= threshold));
  const correct = predictions.filter((prediction, i) => prediction === labels[i]).length;
  return <><Range label="判为垃圾的概率阈值" min={0.1} max={0.9} step={0.1} value={threshold} onChange={setThreshold} /><div className="lv-equation"><span>真实标签 [{labels.join(", ")}]；垃圾概率 [{probabilities.join(", ")}]</span><strong>预测 [{predictions.join(", ")}] · 正确 {correct}/4 · 准确率 {correct / 4 * 100}%</strong><span>误报：{predictions.filter((p, i) => p === 1 && labels[i] === 0).length}；漏报：{predictions.filter((p, i) => p === 0 && labels[i] === 1).length}</span></div><p>四条手工示例不能代表真实测试集。移动阈值能看到不同错误类型的代价；实际调参使用验证集，最后独立报告测试结果。</p></>;
}

function Training() {
  const [weight, setWeight] = useState(1);
  const [rate, setRate] = useState(0.1);
  const [gradient, setGradient] = useState(null);
  const [updates, setUpdates] = useState(0);
  const result = gradientExample(weight, rate);
  const low = Math.min(0, weight) - 0.5, high = Math.max(4, weight) + 0.5;
  const maxLoss = Math.max((low - 3) ** 2, (high - 3) ** 2);
  const px = (w) => 45 + (w - low) / (high - low) * 420;
  const py = (loss) => 160 - loss / maxLoss * 135;
  return <><svg className="lv-plot" viewBox="0 0 520 195" role="img" aria-label="参数w沿损失曲线向最低点移动">
    <path d="M35 15 V160 H480" fill="none" stroke="#64746e"/><text x="4" y="20">loss</text><text x="485" y="175">w</text>
    <polyline points={Array.from({length:51},(_,i)=>{const w=low+(high-low)*i/50;return `${px(w)},${py((w-3)**2)}`}).join(' ')} fill="none" stroke="#0f766e" strokeWidth="3" />
    {[0,1,2,3,4].map((i)=>{const w=low+(high-low)*i/4;return <text key={i} x={px(w)} y="180" textAnchor="middle">{w.toFixed(1)}</text>})}
    <circle cx={px(weight)} cy={py(result.loss)} r="6" fill="#b45309"/><text x="306" y="32">最低点：w = 3</text>
  </svg><Range label="学习率" min={0} max={1.25} step={0.025} value={rate} onChange={setRate} />
    <Range label="初始参数 w（调节会清空梯度）" min={0} max={4} step={0.5} value={weight} onChange={(v) => { setWeight(v); setGradient(null); }} />
    <div className="lv-equation"><span>损失 loss = (w − 3)²</span><strong>w = {format(weight)} · loss = {format(result.loss)}</strong><span>梯度 = {gradient === null ? "None（尚未计算）" : format(gradient)} · 已更新 {updates} 次</span></div>
    <div className="lv-actions"><Button onClick={() => setGradient((g) => (g ?? 0) + result.gradient)}>1. 前向后 backward</Button><Button disabled={gradient === null} onClick={() => { setWeight(weight - rate * gradient); setUpdates((n) => n + 1); }}>2. 参数 step</Button><Button onClick={() => setGradient(null)}>zero_grad</Button><Button type="text" onClick={() => { setWeight(1); setGradient(null); setUpdates(0); }}>重置</Button></div>
    <p>每次“前向后 backward”累加新图的梯度，step 只更新参数、不清空梯度。把 w 设成 3 再反向可看到 0，区别于未计算的 None。实际训练常在下一批前调用 zero_grad；这是单参数算式。</p></>;
}

function OptimizerReference() {
  const [weight, setWeight] = useState(1);
  const [linked, setLinked] = useState(false);
  const [gradient, setGradient] = useState(null);
  const [state, setState] = useState({ step: 0, m: 0, v: 0 });
  const update = () => {
    const result = adamWExample(weight, gradient, state);
    setWeight(result.weight); setState(result.state);
  };
  return <><p>先预测：创建 AdamW 后，模型里的 w 会变吗？依次点击下面三个按钮。</p>
    <div className="lv-parameter-pair" aria-live="polite">
      <div><span>model 中的参数 w</span><output data-testid="model-weight">{weight.toFixed(4)}</output></div>
      <div><span>optimizer 引用的参数 w</span><output data-testid="optimizer-weight">{linked ? weight.toFixed(4) : '尚未关联'}</output></div>
      <div><span>w.grad</span><output data-testid="parameter-gradient">{gradient === null ? 'None' : gradient.toFixed(4)}</output></div>
    </div>
    <div className="lv-actions"><Button onClick={() => setLinked(true)} disabled={linked}>1. 创建 AdamW</Button><Button onClick={() => setGradient((g) => (g ?? 0) + 2 * (weight - 3))}>2. 计算梯度 backward</Button><Button disabled={!linked || gradient === null} onClick={update}>3. 执行 optimizer.step()</Button><Button type="text" onClick={() => { setWeight(1); setLinked(false); setGradient(null); setState({ step: 0, m: 0, v: 0 }); }}>重置示例</Button></div>
    <p>{!linked ? '优化器还未创建，w 已经存在于模型中。' : state.step === 0 ? '两个位置显示的是同一份参数。创建优化器、计算梯度都没有改变 w。' : `已更新 ${state.step} 次，两处数值同步变化；step 不会自动清空梯度。`}</p>
    <p className="action-refinement__muted">单参数 AdamW 数值示例：loss=(w−3)²，lr=0.1，weight_decay=0.01，β=(0.9,0.999)。浏览器计算此算式，不运行完整 GPT。</p>
  </>;
}

function Sampling({ title }) {
  const [temperature, setTemperature] = useState(1);
  const [topK, setTopK] = useState(4);
  const [draw, setDraw] = useState(0.4);
  const [length, setLength] = useState(2);
  const labels = ["模型", "语言", "算法", "香蕉"];
  const logits = [[2, 1.4, 0.8, -0.2], [0.6, 1.8, 0.2, -0.5], [1.6, 0.7, 1.1, -0.9]][length - 1];
  const probabilities = softmax(logits, temperature, topK);
  const chosen = probabilities.findIndex((_, index) => draw < probabilities.slice(0, index + 1).reduce((sum, value) => sum + value, 0));
  return <><Range label="温度 temperature" min={0.2} max={2} step={0.1} value={temperature} onChange={setTemperature} /><Range label="保留 top-k 个候选" min={1} max={4} value={topK} onChange={setTopK} />
    {/最后|自回归/.test(title) && <><Range label="当前前缀长度 T" min={1} max={3} value={length} onChange={setLength} /><p>示例模型输出 [1, {length}, 4]，只选择索引 {length - 1} 的 logits：[{logits.join(", ")}]。这些分数为手工设置。</p></>}
    <Bars labels={labels} values={probabilities} /><Range label="抽样位置 u（沿累计概率选择）" min={0.01} max={0.99} step={0.01} value={draw} onChange={setDraw} />
    <p>本次选中：<strong>{labels[chosen]}</strong>。把概率首尾接在 0 到 1 的区间上，u 落在哪个区间，就选中哪个词元。这里手动移动 u；实际抽样会使用随机数。</p></>;
}

function Classification() {
  const [signal, setSignal] = useState(0.6);
  const [bias, setBias] = useState(0);
  const logits = [-signal - bias, signal + bias];
  return <><Range label="示例文本表示 h" min={-2} max={2} step={0.1} value={signal} onChange={setSignal} /><Range label="分类头偏置" min={-1} max={1} step={0.1} value={bias} onChange={setBias} />
    <div className="lv-equation"><span>分类 logits = [−h − b, h + b]</span><strong>[{logits.map(format).join(", ")}]</strong></div><Bars labels={["非垃圾", "垃圾"]} values={softmax(logits)} /><p>分类头把表示映射成类别分数。本例用一个标量表示文本，不是可用的垃圾短信检测器。</p></>;
}

function Instruction({ title }) {
  const [responseOnly, setResponseOnly] = useState(true);
  const [internalShift, setInternalShift] = useState(true);
  const losses = [0.8, 0.6, 0.9, 1.4, 0.5, 0.7];
  const included = responseOnly ? losses.slice(2, 5) : losses.slice(0, 5);
  return <><Checkbox checked={responseOnly} onChange={(e) => setResponseOnly(e.target.checked)}>仅对回复 token 计算损失</Checkbox>
    {/接口|位移/.test(title) && <><Checkbox checked={internalShift} onChange={(e) => setInternalShift(e.target.checked)}>模型接口在内部移位 labels</Checkbox><p>{internalShift ? "传入与完整 input_ids 等长的 labels，由模型内部错位一次。" : "外部准备 x=tokens[:-1]、y=tokens[1:]，损失函数不再移位。"}两种方式最终都让 hello 位置预测“你”。</p></>}
    <div className="lv-instruction"><div><b>指令与输入</b><Tokens values={["请", "翻译", "hello"]} /><span>{responseOnly ? "标签设为 −100，忽略此处损失" : "参与损失计算"}</span></div><div><b>回复</b><Tokens values={["你", "好", "<eos>"]} /><span>参与损失计算</span></div></div>
    <p>有效对齐：输入 [请, 翻译, hello, 你, 好, eos] → 目标 [翻译, hello, 你, 好, eos, pad]</p>
    <Tokens values={responseOnly ? ["−100", "−100", "你", "好", "eos", "−100"] : ["翻译", "hello", "你", "好", "eos", "−100"]} />
    <p>参与计算：<strong>{included.length} 个 token</strong> · 平均示例损失：<strong>{format(included.reduce((sum, v) => sum + v, 0) / included.length)}</strong>。输入仍提供上下文，忽略标签不等于删除输入。</p></>;
}

function Lora({ title }) {
  const [rank, setRank] = useState(1);
  const [scale, setScale] = useState(1);
  const [zeroB, setZeroB] = useState(/初始化|零增量/.test(title));
  const a = [[1, 0.5, -0.5, 1], [0.2, -0.4, 0.6, 0.8]].slice(0, rank);
  const b = [[0.1, 0.3], [0.4, -0.2], [-0.3, 0.1], [0.2, 0.5]];
  const delta = b.map((row) => [0, 1, 2, 3].map((column) => zeroB ? 0 : row.slice(0, rank).reduce((sum, v, i) => sum + v * a[i][column], 0) * scale));
  return <><Range label="低秩 r" min={1} max={2} value={rank} onChange={setRank} /><Range label="增量缩放 α/r" min={0} max={2} step={0.25} value={scale} onChange={setScale} />
    <Checkbox checked={zeroB} onChange={(event) => setZeroB(event.target.checked)}>初始化 B 为零（A 保持非零）</Checkbox>
    <div className="lv-equation"><span>ΔW = (α/r) BA · B: 4×{rank}，A: {rank}×4</span><strong>可训练参数 {8 * rank}，原始 W 有 16 个参数且保持冻结</strong></div>
    <div className="lv-matrix" aria-label="权重增量矩阵">{delta.flat().map((v, i) => <span key={i}>{format(v)}</span>)}</div><p>调节低秩和缩放会改变 ΔW。本例尺寸很小；r = 2 时已经没有参数数量优势。</p></>;
}

function Heads() {
  const [heads, setHeads] = useState(2);
  const [positions, setPositions] = useState(3);
  const width = 8 / heads;
  return <><Segmented aria-label="注意力头数" value={heads} onChange={setHeads} options={[{ label: "1 个头", value: 1 }, { label: "2 个头", value: 2 }, { label: "4 个头", value: 4 }]} /><Range label="位置数 T" min={2} max={5} value={positions} onChange={setPositions} />
    <div className="lv-equation"><span>输入 [1, {positions}, 8]</span><strong>拆头 [1, {heads}, {positions}, {width}] → 合并 [1, {positions}, 8]</strong></div>
    {Array.from({ length: heads }, (_, h) => <div key={h}><b>头 {h + 1} 的通道</b><Tokens values={Array.from({ length: width }, (_, d) => h * width + d)} /><p>示例 query 行权重：[{softmax(Array.from({ length: positions }, (_, i) => (h + 1) * i / positions)).map(format).join(", ")}]</p></div>)}<p>每头有独立的 T×T 权重矩阵；这里各展示一行手工分数算出的概率。头数必须整除嵌入维度，合头后恢复原通道宽度。</p></>;
}

function Residual() {
  const [input, setInput] = useState(1);
  const [branch, setBranch] = useState(0.5);
  const first = input + branch;
  const ffn = Math.tanh(first) * 0.5;
  return <><Range label="原输入 x" min={-2} max={2} step={0.25} value={input} onChange={setInput} /><Range label="注意力分支输出 a" min={-1} max={1} step={0.25} value={branch} onChange={setBranch} />
    <div className="lv-equation"><span>第一次残差：h = x + a = {format(first)}</span><span>简化分支 f(h) = 0.5 × tanh(h) = {format(ffn)}</span><strong>第二次残差：h + f(h) = {format(first + ffn)}</strong></div><p>这里用标量和简化函数观察相加。真实 block 的分支包含归一化、注意力或 FFN，输入输出形状必须相同。</p></>;
}

function ModelShapes() {
  const [batch, setBatch] = useState(2);
  const [tokens, setTokens] = useState(3);
  const [width, setWidth] = useState(4);
  return <><Range label="批次 B" min={1} max={4} value={batch} onChange={setBatch} /><Range label="位置 T" min={2} max={6} value={tokens} onChange={setTokens} /><Segmented value={width} onChange={setWidth} options={[{ label: "D = 4", value: 4 }, { label: "D = 8", value: 8 }]} />
    <div className="lv-equation"><span>词元编号 [{batch}, {tokens}]：{batch * tokens} 个整数</span><span>嵌入 / block [{batch}, {tokens}, {width}]：{batch * tokens * width} 个特征</span><strong>输出 logits [{batch}, {tokens}, 12]：{batch * tokens * 12} 个分数</strong></div><p>示例词表 V = 12。每个输入位置都产生 12 个候选分数；用于继续生成的是最后一个位置的分数。</p></>;
}

function Checkpoint() {
  const [weight, setWeight] = useState(1);
  const [saved, setSaved] = useState(null);
  const probabilities = softmax([weight, -weight]);
  return <><Range label="示例参数 w" min={-2} max={2} step={0.25} value={weight} onChange={setWeight} /><Bars labels={["候选 A", "候选 B"]} values={probabilities} />
    <div className="lv-actions"><Button onClick={() => setSaved(weight)}>保存示例快照</Button><Button disabled={saved === null} onClick={() => setWeight(saved)}>恢复快照</Button></div>
    <p>内存快照中的 w：<strong>{saved === null ? "尚未保存" : saved}</strong>。先保存，再改动 w，最后恢复；由 [w, −w] 算出的概率也会恢复。</p><p>本页只演示状态恢复。工作台才会写入和读取真实的 checkpoint 文件；不会把此示例当成你的模型。</p></>;
}

function Debugging() {
  const [shifted, setShifted] = useState(true);
  const [masked, setMasked] = useState(true);
  const [updated, setUpdated] = useState(false);
  const weights = attentionWeights([1, 2, 3], 1, masked);
  return <><div className="lv-debug"><Checkbox checked={shifted} onChange={(e) => setShifted(e.target.checked)}>目标向后错位一格</Checkbox><Checkbox checked={masked} onChange={(e) => setMasked(e.target.checked)}>遮住未来</Checkbox><Checkbox checked={updated} onChange={(e) => setUpdated(e.target.checked)}>backward 后执行 step</Checkbox></div>
    <div className="lv-equation"><span>输入 [1, 2, 3] → 目标 [{shifted ? "2, 3, 4" : "1, 2, 3"}]</span><span>位置 1 分给未来的权重：{format(weights[2])}</span><strong>参数变化量：{updated ? format(gradientExample(1, 0.1).nextWeight - 1) : "0.000"}</strong></div><p>分别制造一个问题，再追踪最早出现差异的位置。上述结果来自本页的小算式；检查真实工程请运行本课命令。</p></>;
}

function Optimization({ title }) {
  const [step, setStep] = useState(2);
  const [norm, setNorm] = useState(4);
  const schedule = !/裁剪/.test(title);
  const rate = !schedule ? 0.1 : step < 3 ? 0.1 * (step + 1) / 3 : 0.01 + 0.09 * (1 + Math.cos(Math.PI * (step - 3) / 7)) / 2;
  const factor = Math.min(1, 1 / Math.max(norm, 1e-6));
  return <>{schedule && <Range label="示例调度步数（完成一次更新才推进）" max={10} value={step} onChange={setStep} />}<Range label="梯度范数" max={10} step={0.5} value={norm} onChange={setNorm} />
    <div className="lv-equation"><span>{schedule ? "3 步预热后余弦衰减" : "固定学习率"}：lr = {format(rate)}</span><span>阈值 1：梯度整体乘以 {format(factor)}</span><strong>裁剪后范数 = {format(norm * factor)} · lr × 范数 = {format(rate * norm * factor)}</strong></div><p>裁剪只缩小超出阈值的梯度；学习率调度独立改变更新步长。本例展示普通梯度下降的步长，AdamW 的更新还依赖内部状态。</p></>;
}

const VIEWS = { pipeline: Pipeline, tokens: Tokenization, window: Window, embedding: Embedding, attention: Attention, normalization: Normalization, loss: Loss, training: Training, sampling: Sampling, classification: Classification, instruction: Instruction, lora: Lora, environment: Environment, tensor: TensorShapes, heads: Heads, residual: Residual, model: ModelShapes, checkpoint: Checkpoint, debugging: Debugging, optimization: Optimization, addition: TensorAddition, ffn: FeedForward, transfer: MatrixTransfer, sharing: WeightSharing, evaluation: Evaluation, lossAverage: LossAverage, classificationMetrics: ClassificationMetrics, classAxis: ClassAxis };

// 声明式 visual 的 kind → 视图组件。新内容唯一的路由依据。
const KIND_TO_VIEW = {
  shape_transform: "tensor",
  data_flow: "pipeline",
  state_compare: "training",
  param_sweep: "optimization",
  sequence_step: "attention",
  curve: "evaluation",
  metrics: "classification",
  tokens: "tokens",
};

// 降级路径：只为没有 kind 的历史 v3 数据（visualization.type + 标题）保留，新内容不得走这条路。
function legacyViewKey(type, title) {
  if (type === "training" && /参数引用/.test(title)) return "optimizerReference";
  if (type === "pipeline") {
    if (/相加/.test(title)) return "addition";
    if (/FFN/.test(title)) return "ffn";
    if (/类别轴/.test(title)) return "classAxis";
    if (/迁移|矩阵方向/.test(title)) return "transfer";
    if (/评估|三组实验/.test(title)) return "evaluation";
    if (/自动微分|反向传播|backward|梯度/.test(title)) return "training";
    if (/残差|快捷连接/.test(title)) return "residual";
    if (/保存|恢复|检查点/.test(title)) return "checkpoint";
    if (/调试|排错/.test(title)) return "debugging";
    if (/GPT|模型.*形状|数据流/.test(title)) return "model";
    if (/张量|矩阵|形状|维度/.test(title)) return "tensor";
    if (/环境|CPU|存储/.test(title)) return "environment";
  }
  if (type === "attention" && /多头|拆头|分头|合头|每个头/.test(title)) return "heads";
  if (type === "embedding" && /复制|共享/.test(title)) return "sharing";
  if (type === "loss" && /曲线|过拟合/.test(title)) return "evaluation";
  if (type === "loss" && /分母|评估token/.test(title)) return "lossAverage";
  if (type === "classification" && /准确率|错误/.test(title)) return "classificationMetrics";
  if (type === "instruction" && /Ollama|评估/.test(title)) return "evaluation";
  if (type === "training" && /预热|余弦|调度|裁剪/.test(title)) return "optimization";
  return type;
}

export default function LearningVisual({ visualization }) {
  const hasKind = Boolean(visualization && visualization.kind);
  // kind 存在时只看 kind：未知 kind 交回 StepVisual 渲染 TODO 卡，不再按标题猜组件。
  const key = hasKind ? KIND_TO_VIEW[visualization.kind] : legacyViewKey(visualization?.type, visualization?.title || "");
  const View = key === "optimizerReference" ? OptimizerReference : VIEWS[key];
  if (!View) return null;
  return <section className="learning-visual" aria-label={visualization.title}>
    <h3>{visualization.title}</h3><p className="action-refinement__muted">可交互的教学示例 · 数值在本页计算</p><View title={visualization.title} params={visualization.params} />
  </section>;
}
