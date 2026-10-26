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

在 `cards/h01.md` 写三行：

```
我以为……
实际……
所以……
```

## 对答案

```bash
python3 original_course.py 5
```
