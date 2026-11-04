"""step_2 剩余 17 节（order 4-20）按「术语先解释 + 具体例子」的标准重写。

标准（来自用户两次反馈）：
- 每个术语第一次出现，先用一句人话说明它是什么，再使用；
- 每节一个可对照的具体例子（真实数字/形状/输出）；
- 保留完整深度，不为了简短砍掉解释。
"""

import json
from pathlib import Path

CACHE = Path(__file__).resolve().parents[2] / "data/cache/steps/build-a-large-language-model-cn__从零构建一个大语言模型-d0f7b127/step_2.json"

BODIES = {
    4: """矩阵是 2 维张量。用「列表的列表」创建：外层列表的每个元素是一行，内层列表是该行的数字。

先明确三个词的关系，后面才不会绕：

- **行（row）**：横向的一排数字
- **列（column）**：纵向的一排数字
- **`shape`（形状）**：`(行数, 列数)`，顺序固定不能颠倒

`torch.Size([2, 3])` 读作「2 行 3 列」，不是「2 列 3 行」——顺序颠倒会直接导致后面矩阵乘法报错。

## 一个具体例子

```python
mat = torch.tensor([[1, 2, 3], [4, 5, 6]])
print(mat.shape)      # torch.Size([2, 3])  ← 2 行 3 列

# 对照：一维的写法少一层方括号
vec = torch.tensor([1, 2, 3])
print(vec.shape)      # torch.Size([3])     ← 只有一个数字 = 1 维
```

**这个对照很关键**：`[[1,2,3]]` 有两层方括号 → 2 维（1 行 3 列）；`[1,2,3]` 只有一层 → 1 维。少写一层方括号是初学者最常见的错误，形状会从 `(2,3)` 变成 `(6,)`。

常用特殊矩阵：

```python
I = torch.eye(3)          # 3x3 单位阵：对角线 1，其余 0
ones = torch.ones(2, 4)   # 2 行 4 列，全 1
zeros = torch.zeros(3, 3) # 3x3 全 0
```

`torch.eye(n)` 叫**单位阵**：主对角线是 1、其余是 0，它乘任何矩阵都等于原矩阵，作用相当于数字里的 1。""",

    5: """3 维张量在生活中就有对应的东西：一段视频是「帧 × 行 × 列」，一批图片是「张数 × 高 × 宽」。深度学习里最常见的是「批次 × 序列长度 × 特征维度」。

先解释这四个词，它们是后面所有模型代码的共同语言：

- **`shape`**：每个方向上的长度，例如 `(2, 3, 4)` 表示有三个方向，长度分别是 2、3、4
- **批次（batch）**：一次处理几个样本。显存有限，所以不会一次把一万条数据全塞进去，而是分批发
- **序列长度（sequence length）**：一条样本里有几个 token（或几个时间步）
- **特征维度（feature dim）**：每个 token 用一个多长的向量表示

所以 `(2, 3, 4)` 的含义是：**2 条样本，每条 3 个 token，每个 token 用 4 个数字表示**。

## 一个具体例子

```python
tensor3d = torch.randn(2, 3, 4)
print(tensor3d.shape)   # torch.Size([2, 3, 4])
print(tensor3d.numel()) # 24 = 2*3*4，一共 24 个数字
```

`numel()` 是「元素个数」，等于 `shape` 各维相乘。这个乘法关系是理解形状的最实用工具——任何一次变形（reshape）前后 `numel()` 必须相等，否则会报错。

**`view` / `reshape` 是重塑形状**，不改变数据、只改解读方式：

```python
flat = tensor3d.view(6, 4)
print(flat.shape)       # torch.Size([6, 4])
print(flat.numel())     # 24，和原来一样
```

`view(6, 4)` 把 `(2,3,4)` 重新理解成 `(6,4)`：24 个数字没变，只是分成了 6 组、每组 4 个。为什么 `view` 能成立？因为 `2×3=6`，前两维被合并了。

如果某个维度写成 `-1`，PyTorch 会自己算：`tensor3d.view(-1, 4)` 得到 `(6, 4)`，因为 `24÷4=6`。""",

    6: """元素级运算就是「对应位置的数字互相运算」。两个形状相同的张量相加，是第一个位置的数加第一个位置的数、第二个加第二个，依此类推。

先说清两个概念：

- **元素级（element-wise）**：逐位置对应运算，`[1,2,3] + [4,5,6] = [5,7,9]`
- **`dtype`**：元素的数据类型。运算时两侧类型不同，PyTorch 会自动提升到精度更高的那种

注意 `*` 和 `@` 的区别，这是最容易混的地方：**`*` 是逐元素相乘，`@` 是矩阵乘法**。`[1,2,3] * [4,5,6] = [4,10,18]`，而这两个向量的点积（`@` 或 `torch.dot`）结果是 `32`。

## 一个具体例子

```python
a = torch.tensor([1., 2., 3.])
b = torch.tensor([4., 5., 6.])

print(a + b)    # tensor([5., 7., 9.])    逐元素加
print(a - b)    # tensor([-3., -3., -3.]) 逐元素减
print(a * b)    # tensor([4., 10., 18.])  逐元素乘 ← 不是 32
print(a / b)    # tensor([0.2500, 0.4000, 0.5000])
print(a ** 2)   # tensor([1., 4., 9.])     每个元素平方
```

对比一下点积：

```python
print(a @ b)         # tensor(32.)   = 1*4 + 2*5 + 3*6
print(torch.dot(a, b))  # tensor(32.)  同上
```

`torch.dot` 只接受一维张量；`@` 更通用，还能做矩阵乘法。算注意力分数、算损失时，**搞错这两个会得到完全不报错但错误的结果**——所以每次写乘号前先问自己：我要的是逐元素还是求和。

归约运算（把一个张量压成一个数）也常用：

```python
print(a.sum())   # tensor(6.)   1+2+3
print(a.mean())  # tensor(2.)   6/3
print(a.max())   # tensor(3.)
```

`sum` 的结果是标量（0 维），这和上一节讲的维度概念能对上。""",

    7: """矩阵乘法是深度学习的核心运算：全连接层、注意力机制、嵌入查表，底层都是它。

先说规则，因为它决定了为什么能乘、不能乘：

**`A @ B` 要求 A 的列数等于 B 的行数。** 结果形状是 `(A 的行数, B 的列数)`。

以 `A` 为 2×3、`B` 为 3×4 为例：中间的 3 和 3 对上，可以乘；结果是 2×4。如果写成 2×3 乘 4×3，中间 3≠4，直接报错。

**点积（dot product）** 是矩阵乘法的特例：两个长度相同的向量，对应位置相乘再求和，得到一个数。

## 一个具体例子

```python
A = torch.tensor([[1., 2.],
                  [3., 4.]])     # 2x2
B = torch.tensor([[5., 6.],
                  [7., 8.]])     # 2x2

C = A @ B
print(C)
# tensor([[19., 22.],
#         [43., 50.]])
```

结果是怎么来的？看第一个元素 `19`：取 A 的第一行 `[1,2]` 与 B 的第一列 `[5,7]`，对应相乘再相加：`1*5 + 2*7 = 19`。第二个元素 `22` 是 A 第一行与 B 第二列：`1*6 + 2*8 = 22`。

**规律**：结果的第 i 行第 j 列，等于「A 的第 i 行」与「B 的第 j 列」的点积。

向量的点积更直观：

```python
v1 = torch.tensor([1., 2., 3.])
v2 = torch.tensor([4., 5., 6.])
print(torch.dot(v1, v2))   # tensor(32.)  = 1*4 + 2*5 + 3*6 = 4+10+18
```

这在注意力机制里就是「查询向量与键向量的相似度」——越相似，点积越大。""",

    8: """广播（broadcasting）解决一个具体问题：两个形状**不一样**的张量要做元素级运算时怎么办。

规则一句话：**从最后一维往前比，每一维要么相等、要么其中一个是 1（就会自动复制扩展到相同长度），否则报错。**

先解释为什么需要它：`(3,4)` 的矩阵加一个 `(4,)` 的向量，本意是「给每一行都加上这个向量」。如果要求形状完全一致，你得手动把这个向量复制 3 份变成 `(3,4)`——浪费内存。广播就是让 PyTorch 帮你做这件事，而且不真的复制数据。

## 一个具体例子

```python
A = torch.ones(3, 4)
b = torch.tensor([1., 2., 3., 4.])

C = A + b
print(C)
# tensor([[2., 3., 4., 5.],
#         [2., 3., 4., 5.],
#         [2., 3., 4., 5.]])
```

过程是这样的：

| 步骤 | A 的形状 | b 的形状 | 说明 |
|---|---|---|---|
| 原始 | `(3, 4)` | `(4,)` | b 少一维 |
| 补维 | `(3, 4)` | `(1, 4)` | 左边补 1，不算改动形状 |
| 扩展 | `(3, 4)` | `(3, 4)` | 沿第 0 维复制 3 份 |
| 结果 | `(3, 4)` | | `1+1=2`，每行都是 `b + 1` |

**什么情况会报错**：从最后一维往前比，`(3,4)` 和 `(3,)`：

- 最后一维：4 对 3 → 不相等、也都不为 1 → **报错**

这正是新手最容易踩的坑。想实现「每列加一个数」，要写成 `(4,1)` 的形状，而不是 `(3,)`。

```python
D = A + torch.ones(3)   # RuntimeError: The size of tensor a (4) must match the size of tensor b (3)
E = A + torch.ones(4, 1)  # 可以：(4,1) 扩展成 (4,3)? 不，会变成 (4,4)... 看下面的说明
```

最后一行为什么容易困惑：`(3,4) + (4,1)` 的最后一维 4 对 1 → 扩展成 4；再往前 3 对 4 → 不匹配报错。广播只补「1」，不猜你的意图，所以形状必须自己算对。""",

    9: """这一节引入这一章最关键的概念：PyTorch 怎么知道该对谁求导。

三个词先讲清：

- **`requires_grad`（需要梯度）**：张量的一个开关。设为 `True`，表示「这个张量参与的运算请记录下来，之后我要对它求导」。模型参数默认需要，输入数据通常不需要。
- **计算图（computation graph）**：PyTorch 在每次运算时顺手记录的一张「谁由谁算出来」的图。每个结果张量都知道自己是哪个运算、由哪些输入产生。
- **`grad_fn`（梯度函数）**：挂在张量上的属性，指向生成它的那个运算。它是「这张计算图上的节点」的直接证据。

关键理解：**计算图不是提前定义好的，而是运算时动态长出来的**。这就是「动态图」，好处是可以随便写 `if`、`for`，每次运行图都不一样。

## 一个具体例子

```python
x = torch.tensor(2.0, requires_grad=True)
y = x ** 2 + 3 * x + 1

print(y.requires_grad)   # True  ← 因为 x 需要梯度，结果也需要
print(y.grad_fn)         # <AddBackward0>  ← 最后一步是加法
print(y.item())          # 11.0  ← 2² + 3*2 + 1
```

`<AddBackward0>` 这个名字说明两件事：这是加法（`Add`），反向传播时要执行的是加法对应的求导规则（`Backward0`）。

继续往下算：

```python
z = y * 2
print(z.grad_fn)         # <MulBackward0>  ← 最后一步变成了乘法
```

**`y` 和 `z` 的 `grad_fn` 不同，说明图在一步步生长**：`x → y → z`，每个节点记录自己是怎么来的。`y.item()` 取值时之所以是 11.0，是因为单个值的张量 `.item()` 会取出 Python 数字；如果张量有多个元素，`.item()` 会报错。

对照一下不设 `requires_grad` 的情况：

```python
w = torch.tensor(2.0)
v = w ** 2
print(v.requires_grad)   # False
print(v.grad_fn)         # None  ← 没有图，因为没说要算梯度
```

**这是判断「某个张量会不会参与求导」的最快方式**：看 `requires_grad` 是不是 `True`。""",

    10: """这一节回答一个问题：设了 `requires_grad=True` 之后，怎么真正算出梯度。

三个词：

- **`backward()`（反向传播）**：调用它，PyTorch 沿着计算图从后往前，用链式法则算出每个叶子张量的梯度。
- **梯度（gradient）**：函数对某个变量的导数。它告诉你「这个变量往上调一点，结果会变化多少」。存在 `x.grad` 里。
- **叶子张量（leaf）**：你自己创建、不是由运算产生的张量，比如 `x`。只有叶子的 `.grad` 会被保留。

先算一下预期值：`y = x² + 3x + 1`，对 x 求导是 `2x + 3`。x = 2 时，梯度是 `2×2 + 3 = 7`。这个值可以用来核对结果。

## 一个具体例子

```python
x = torch.tensor(2.0, requires_grad=True)
y = x**2 + 3*x + 1
y.backward()
print(x.grad)      # tensor(7.)   ← 和手算一致
```

**梯度的累加特性**是这里最容易出错的地方：

```python
y = x**2 + 3*x + 1
y.backward()
print(x.grad)      # tensor(14.)  ← 7 + 7，累加了！
```

为什么是 14 而不是 7？因为 `.grad` **不会自动清零**，第二次 `backward()` 把新算的梯度加到了旧值上。这是设计使然：有时需要把多个损失（比如多个任务的 loss）的梯度累加起来再更新一次。

清零的方法：

```python
x.grad.zero_()     # 就地清零，注意下划线结尾表示「原地修改」
y = x**2 + 3*x + 1 # 重新前向，因为上一次 backward 后中间结果被释放了
y.backward()
print(x.grad)      # tensor(7.)   ← 恢复正常
```

**为什么重新前向**：为了省内存，`backward()` 默认会释放中间结果。想复用同一张图再反向一次，要传 `retain_graph=True`，但训练里几乎用不到——每批数据都是新的前向。

**这个累加特性就是训练循环里 `optimizer.zero_grad()` 存在的原因**，第 17 节会展开。""",

    11: """上一节算出了梯度，但怎么确认它是对的？这一节用两种方法交叉验证：解析法（手推公式）和上一节的自动微分对比。

- **解析法（analytic）**：用数学公式直接推出导数表达式，再代入数值。
- **自动微分（autograd）**：PyTorch 沿计算图自动算出的结果。

两者应当完全一致。不一致说明要么公式推错，要么代码写错——这是调试梯度问题最可靠的手段。

## 一个具体例子

设 `f = x₁² + 3x₁x₂ + x₂²`，在 `(1, 2)` 处：

手推偏导：

- 对 x₁：`2x₁ + 3x₂` = `2×1 + 3×2` = **8**
- 对 x₂：`3x₁ + 2x₂` = `3×1 + 2×2` = **7**

```python
x = torch.tensor([1.0, 2.0], requires_grad=True)
f = x[0]**2 + 3*x[0]*x[1] + x[1]**2
f.backward()

print(x.grad)          # tensor([8., 7.])  ← 自动微分结果
print(torch.tensor([8., 7.]))  # 手算结果
print(torch.allclose(x.grad, torch.tensor([2*x[0]+3*x[1], 3*x[0]+2*x[1]])))
# True
```

`torch.allclose` 是「近似相等」判断。浮点数运算有舍入误差，用 `==` 比较几乎总是 False，所以要用它。

**注意 `x` 是向量（2 个元素）而 `f` 是标量**：`backward()` 要求最终输出是标量，因为「一个数对多个变量求导」才有唯一答案。如果 `f` 是向量，得先指明对谁求导——第 14 节会讲。""",

    12: """解析法要求你能手推公式。当公式很复杂或推不出来时，还有一种不依赖公式的方法：数值梯度。

**数值梯度（numerical gradient）** 的思路非常朴素：导数的定义就是「自变量变一点点，函数值变化多少」。所以用 `(f(x+ε) - f(x-ε)) / (2ε)` 近似，这叫**中心差分**——左右各取一点，比单侧差分更准。

三个词：

- **`ε`（eps）**：一个很小的数，比如 `1e-5`
- **中心差分**：用 `x+ε` 和 `x-ε` 两点估计斜率
- **`float64`**：双精度浮点。数值梯度必须用它，原因看下面的例子

## 一个具体例子

```python
def numeric_grad(f, x, eps=1e-5):
    x = x.clone().detach().requires_grad_(False)  # 复制一份，不要影响原张量
    grad = torch.zeros_like(x)                     # 同形状的全 0 张量
    flat = x.view(-1)
    for i in range(flat.numel()):
        old = flat[i].item()
        flat[i] = old + eps
        f_plus = f(x).item()
        flat[i] = old - eps
        f_minus = f(x).item()
        flat[i] = old                              # 复原
        grad.view(-1)[i] = (f_plus - f_minus) / (2 * eps)
    return grad

x = torch.tensor([1.0, 2.0], dtype=torch.float64, requires_grad=True)
f = lambda t: t[0]**2 + 3*t[0]*t[1] + t[1]**2
print(numeric_grad(f, x))   # tensor([8., 7.], dtype=torch.float64) ← 与解析法一致
```

**为什么必须用 `float64`**：`float32` 只有约 7 位有效数字。`1e-5` 这种小量加到一个较大的数上，差值可能被舍入误差吃掉，算出来的梯度完全错乱。用 `float64`（约 15 位）才能保证 `f(x+ε) - f(x-ε)` 这个差值是可信的。

**为什么 ε 不是越小越好**：太小则差值趋近于 0，被浮点精度淹没；太大则中心差分本身近似误差变大。`1e-5` 到 `1e-6` 是经验上的合理区间。

数值梯度的代价是：每个维度要算两次前向，维度高时非常慢。所以它只用来**验证**，不用于训练。""",

    13: """这一节把前两节的两种验证方法合起来跑一遍：解析法、数值法、自动微分，三者互相对照。

三者各自的特点：

| 方法 | 怎么算 | 优点 | 缺点 |
|---|---|---|---|
| 解析法 | 手推公式 | 精确、快 | 复杂函数推不出来 |
| 数值法 | 中心差分 | 不需要公式 | 慢、精度受 eps 影响 |
| 自动微分 | 沿计算图 | 精确且快 | 需要框架支持 |

三个结果一致，基本可以确信梯度实现没问题。

## 一个具体例子

```python
import torch

def f(x):
    # 用更复杂一点的函数，避免"太简单所以碰巧对上"
    return torch.sin(x[0]) * x[1]**2 + torch.exp(x[0] * 0.5)

x = torch.tensor([0.3, 2.0], dtype=torch.float64, requires_grad=True)

# 1. 自动微分
y = f(x)
y.backward()
auto = x.grad.clone()

# 2. 数值梯度
eps = 1e-6
num = torch.zeros_like(x)
for i in range(2):
    xp, xm = x.detach().clone(), x.detach().clone()
    xp[i] += eps; xm[i] -= eps
    num[i] = (f(xp).item() - f(xm).item()) / (2 * eps)

# 3. 对比
print("autograd:", auto)
print("numeric :", num)
print("最大误差:", (auto - num).abs().max().item())   # 应该在 1e-8 量级
```

**误差怎么看**：`1e-8` 量级说明完全一致（浮点噪声）；`1e-4` 量级可能 eps 选得不好；`1e-1` 或更大说明某处实现有问题。

这里用了 `sin` 和 `exp` 这种「不容易手推」的函数，是为了说明一个实用场景：**当解析法推不出来时，数值梯度是唯一的独立参照**。""",

    14: """前面所有 `backward()` 调用都作用在标量上。如果结果是向量，直接调用会报错——因为「一个向量对另一个向量求导」是一个矩阵（雅可比矩阵），PyTorch 需要你指明怎么把它汇总成一个标量。

先讲概念：

- **标量输出**：形状是 `()` 的张量，一个数
- **雅可比矩阵（Jacobian）**：向量对向量求导的结果，每个输出对每个输入的偏导组成矩阵
- **`gradient` 参数**：`backward()` 的可选参数，用于把向量输出加权求和变成标量

**为什么需要它**：`y.backward()` 实际算的是「某个标量对 x 的梯度」。当 y 是向量时，PyTorch 不知道你要哪个标量的梯度，必须你给一个权重向量，等价于计算 `sum(weights * y)` 对 x 的梯度。

## 一个具体例子

```python
x = torch.tensor([1.0, 2.0], requires_grad=True)
y = x * 2                     # shape (2,)

# y.backward()   ← 会报错：grad can be implicitly created only for scalar outputs

y.backward(torch.tensor([1.0, 0.0]))   # 只要第一个输出的梯度
print(x.grad)                 # tensor([2., 0.])
```

**读这个结果**：权重 `[1,0]` 相当于「只看 y₀ = 2x₀」。它对 x₀ 的导数是 2，对 x₁ 的导数是 0（因为 y₀ 里根本没有 x₁）。所以梯度是 `[2, 0]`。

换成权重 `[1,1]`：

```python
x.grad.zero_()
y = x * 2
y.backward(torch.tensor([1.0, 1.0]))   # 等价于 sum(y) = 2x₀ + 2x₁
print(x.grad)                 # tensor([2., 2.])
```

这时目标是 `y₀ + y₁ = 2x₀ + 2x₁`，两个偏导都是 2。

**训练时的实际情况**：损失函数最后都会用 `mean()` 或 `sum()` 压成一个标量，所以通常不需要传 `gradient`。只在研究中间层梯度、或者做多目标优化时才用得上。""",

    15: """推理（inference）和训练是两种不同的用途，前者不需要梯度。`torch.no_grad()` 就是告诉 PyTorch「这段代码里别记计算图」。

先解释两个词：

- **推理（inference）**：用训练好的模型做预测，只前向、不反向
- **上下文管理器（context manager）**：`with` 语句配合的那种对象，进入时改状态、退出时自动恢复

**为什么需要它**：构建计算图的目的是为了反向传播。如果只做前向、不需要梯度，那张图就是纯粹的内存和时间浪费。在 GPU 上，这一步能省下的显存可能直接决定能不能跑起来。

## 一个具体例子

```python
x = torch.tensor([1.0, 2.0], requires_grad=True)

# 不关梯度
y = x * 2
print(y.requires_grad)      # True  ← 图被记下来了
print(y.grad_fn)            # <MulBackward0>

# 关掉梯度
with torch.no_grad():
    z = x * 2
    print(z.requires_grad)  # False ← 没有图
    print(z.grad_fn)        # None
```

**注意 `x.requires_grad` 仍然是 True**：`no_grad` 影响的只是「在这段代码里产生的张量」，不会改已有张量的属性。这也是为什么它适合包住推理代码，不会破坏模型参数的状态。

省了多少？在真实模型上差别可观：

| 场景 | 是否建图 | 显存占用 |
|---|---|---|
| 训练（每层存中间值） | 是 | 基准值 |
| 推理（`no_grad`） | 否 | 约为基准的 1/3 到 1/2 |

具体比例取决于模型深度——越深，中间结果越多，省得越多。""",

    16: """`detach()` 和 `no_grad()` 都能「去掉梯度」，但作用的对象和范围完全不同，混用会导致很难查的 bug。

- **`no_grad()`**：一个**代码块**。块内所有新产生的张量都不建图。出了块就恢复正常。
- **`detach()`**：作用于**一个张量**。返回一个共享同一块数据、但脱离计算图的新张量。

一句话区别：`no_grad` 管「一段时间」，`detach` 管「一个张量」。

## 一个具体例子

```python
x = torch.tensor([1.0, 2.0], requires_grad=True)
y = x * 2                     # y 在图里

# detach：只要这一份数据脱离图
y_detached = y.detach()
print(y_detached.requires_grad)   # False
print(y.grad_fn)                  # <MulBackward0>  ← y 本身还在图里

# no_grad：这段里的所有运算都不建图
with torch.no_grad():
    z = x * 3
print(z.requires_grad)            # False
print(y.requires_grad)            # True  ← 出了块，y 不受影响
```

**关键：`detach()` 是共享内存的**。改 `y_detached` 的数据，`y` 也会变：

```python
y_detached[0] = 100
print(y)    # tensor([100., 4.], grad_fn=<MulBackward0>)  ← y 也变了
```

这一点很重要：`detach` 不是拷贝，是「同一块数据的另一个引用，只是不再记录历史」。

**典型用途**：训练到一半想用当前模型生成样例，既要固定住当前权重不让它被更新，又不想拷贝整个模型——这时用 `detach()` 取权重，比 `no_grad` 更精确。""",

    17: """这一节把前面几节串起来，解释训练循环里那句 `optimizer.zero_grad()` 到底在解决什么。

首先，**梯度累加**是 PyTorch 的默认行为：每次 `backward()` 都把新算的梯度**加到** `.grad` 上，而不是覆盖。

- **梯度累积（gradient accumulation）**：多次反向的梯度相加
- **`zero_grad()`**：把优化器管理的所有参数的 `.grad` 清零
- **优化器（optimizer）**：根据梯度更新参数的对象，比如 SGD、AdamW

**为什么默认累加**：有些场景故意需要它。比如显存装不下大 batch，就把大 batch 拆成几小批分别前向反向、梯度自然累加，最后统一更新一次——等效于用了大 batch。

**为什么训练时必须清零**：不需要累加的时候，上一批的梯度留在 `.grad` 里，这一批的梯度加上去，等于用了两批梯度的和，有效学习率翻倍。表现是 loss 剧烈震荡甚至发散。

## 一个具体例子

```python
w = torch.tensor([1.0], requires_grad=True)
opt = torch.optim.SGD([w], lr=0.1)

# 第一批
loss1 = (w ** 2).sum()
loss1.backward()
print("第一批后:", w.grad)      # tensor([2.])   ← 2*w = 2*1

# 忘了清零，直接第二批
loss2 = (w ** 2).sum()
loss2.backward()
print("第二批后:", w.grad)      # tensor([4.])   ← 2 + 2，累加了

# 正确做法
w.grad.zero_()
loss3 = (w ** 2).sum()
loss3.backward()
print("清零后:", w.grad)        # tensor([2.])   ← 恢复正常
```

**注意 `zero_grad()` 要放在每批的最前面**，而不是 `backward()` 之后：

```python
for batch in loader:
    optimizer.zero_grad()    # ← 先清零
    loss = ...
    loss.backward()          # ← 算新梯度
    optimizer.step()         # ← 更新参数
```

顺序反了（先 backward 再 zero_grad）等于每次更新用的都是 0 梯度，模型完全不学习——而 loss 看起来还在正常打印，这种 bug 最难查。""",

    18: """这一节用一个接近真实模型的例子，把「形状 + 矩阵乘法 + 反向传播」串起来：模拟注意力分数。

先解释两个词：

- **注意力分数（attention score）**：衡量「当前位置应该多关注其他位置」的数值，通常是查询向量与键向量的点积
- **归一化（normalization）**：把一组数变成总和为 1 的概率分布，常用 `softmax`

## 一个具体例子

```python
import torch

torch.manual_seed(0)          # 固定随机种子，结果可复现

seq_len, dim = 3, 4
Q = torch.randn(seq_len, dim, requires_grad=True)   # 查询
K = torch.randn(seq_len, dim)                       # 键

scores = Q @ K.T              # (3,4) @ (4,3) → (3,3)
print(scores.shape)           # torch.Size([3, 3])  ← 每个位置对该序列所有位置的分数

weights = torch.softmax(scores, dim=-1)
print(weights.sum(dim=-1))    # tensor([1., 1., 1.]) ← 每行归一化

loss = weights.sum()          # 造一个标量才能 backward
loss.backward()
print(Q.grad.shape)           # torch.Size([3, 4])  ← 与 Q 同形状
```

**三个形状各代表什么**：

| 张量 | 形状 | 含义 |
|---|---|---|
| `Q` | `(3, 4)` | 3 个位置，每个用 4 维向量表示 |
| `K.T` | `(4, 3)` | 转置，把「3 个键」变成「4×3」好做乘法 |
| `scores` | `(3, 3)` | 3 个查询各自对 3 个键的分数 |

**`K.T` 为什么必须转置**：`(3,4) @ (4,3)` 中间的两个 4 对上，才能乘。这是矩阵乘法规则最直接的应用。

**梯度的形状一定与参数相同**：`Q` 是 `(3,4)`，`Q.grad` 也是 `(3,4)`——每个元素都有自己的偏导。这条规律可以用来快速检查错误：如果形状对不上，说明你求错了对象。""",

    19: """把前面各节验证过的代码整理成一个可重复运行的脚本。这一步本身不难，但有三个习惯会让后面少走弯路。

- **脚本（script）**：`.py` 文件，用 `python 文件名.py` 运行
- **Notebook**：`.ipynb` 文件，按单元格逐步运行，适合探索
- **`torch.manual_seed`**：固定随机数种子，让「随机」初始化每次一样

## 一个具体例子

```python
# check_tensor.py
import torch

torch.manual_seed(42)      # 固定种子，保证每次运行结果一致

def check(name, t):
    print(f"{name:10s} shape={str(t.shape):15s} ndim={t.ndim} "
          f"dtype={t.dtype} device={t.device}")

# 标量 / 向量 / 矩阵 / 三维
col = (1, 2, 3)   # 三种张量各建一个
```

这里 `ndim` 是维度数、`shape` 是各维长度、`dtype` 是数据类型、`device` 是所在设备——前面几节分别讲过，现在合在一行里打印，是为了把四个属性的关系固定下来。

**为什么固定种子**：`torch.randn` 每次运行给的数不同。调 bug 时如果每次数据都变，你会分不清「结果变了」是因为改了代码还是因为随机性。`manual_seed(42)` 里的 42 是任意选的，只要每次都一样即可。

**为什么用 `f"{name:10s}"` 这种格式**：冒号后面是格式说明，`10s` 表示占 10 个字符宽度、左对齐。多行输出时列对齐，才能一眼看出哪个属性异常。""",

    20: """这一节不引入新内容，用几个问题检验自己是否真的掌握了前面各节。

**自测的价值**：能读懂代码不等于能写出代码。看懂和写出来之间隔着一层「主动回忆」，下面几个问题就是逼自己回忆。

## 一个具体例子：检查你能否预测输出

不看答案，先在纸上写出结果，再运行核对：

```python
import torch

a = torch.tensor([1., 2., 3.])
b = torch.tensor([[10.], [20.]])

print(a.shape, b.shape)     # ?
print((b + a).shape)        # ?
print((b + a)[0, 1])        # ?
```

**答案与解释**：

- `a.shape` 是 `torch.Size([3])`，`b.shape` 是 `torch.Size([2, 1])`
- `(b + a)` 的形状是 `(2, 3)`：`b` 的 `(2,1)` 沿列扩展成 `(2,3)`，`a` 的 `(3,)` 沿行扩展成 `(2,3)`
- `(b + a)[0, 1]` 是 `10 + 2 = 12`

三个问题分别对应三件事：`shape` 怎么读、广播怎么算、元素怎么取。**能全部答对，说明第 1-8 节的基础是稳的**。

如果最后一题答错了，回去重看第 8 节的广播规则——它决定了后面所有模型代码里张量的形状能否对上。""",
}


def main() -> None:
    data = json.loads(CACHE.read_text(encoding="utf-8"))
    sections = data["stepDetail"]["step_v4"]["sections"]
    updated = 0
    for section in sections:
        body = BODIES.get(section["order"])
        if body:
            section["body"] = body.strip()
            updated += 1
    CACHE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    lens = [(s["order"], len(s["body"])) for s in sections]
    print("updated", updated)
    print(lens)
    print("total", sum(n for _, n in lens), "avg", sum(n for _, n in lens) // len(lens))


if __name__ == "__main__":
    main()
