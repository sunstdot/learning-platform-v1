# mylm

这是你自己从零写的模型。`model.py` 只用来对答案，不 import。

`tokenizer.py` 里四处 `TODO` 标着要你填的地方：h01 一处、h02 一处、h03 两处
（`encode` 与 `decode` 各一）。`Tokenizer.__init__` 已经是完整的，不用动。
还没填的部分是空的，没关系——下面的命令会把「哪一段还没写完」如实写进产物。

## 开始一件

```bash
cd learning_workbench
python3 mylm/run_part.py h01 --choice 1 --note "先猜按首次出现"
```

命令跑这一件的检查，把结果写进 `artifacts/h01.json`。检查不通过是正常的
——它告诉你这一段还没写完。`--choice` 是你动手前的猜测，`--note` 是你当时的
理由；两者都会留在产物里，之后回看才知道自己当初怎么想的。

## 跳过一件

```bash
python3 mylm/run_part.py h02 --skip --note "词表结构我记得，跳过"
```

跳过必须有原因，否则命令拒绝执行。相册和接续卡会据此如实显示。

## 跑一次测试

```bash
python3 -m unittest mylm.test_tokenizer -v
```

现在跑会失败，这是预期的——失败的原因应该是一条断言不成立，而不是 import 报错。
把 `tokenizer.py` 的 `TODO` 填完，它就会转绿。

## 写卡片

在零件页按三行模板写卡片，再点「保存卡片」：

```
我以为……
实际……
所以……
```

卡片保存在 `cards/hNN.md`，重新打开零件会恢复。保存后可以让 AI 根据卡片出回忆题；贴上报错和当前代码时，诊断只给最小修改与验证方式。

## h22 完整样板

`train.py` 提供一个固定的 token 输入/目标批次和学习者自己的 `TinyNextTokenModel`。只需在 `train_batch` 补全 `zero_grad`、前向与交叉熵、`backward`、`step`，并返回 loss：

```bash
python3 mylm/run_part.py h22 --choice 0 --note "backward 只计算梯度"
```

未填写时会生成 `ok: false` 的真实产物。补全后运行 40 次更新，页面展示本次输入与目标、参数最大变化、梯度范数和真实 loss 曲线；固定演示要求最终 loss 低于初始 loss，但不会虚构其他数据上的收敛结果。

## 对答案

```bash
python3 original_course.py 5
```
