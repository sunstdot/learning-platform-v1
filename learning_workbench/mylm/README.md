# mylm

这是你自己从零写的模型。`model.py` 只用来对答案，不 import。

`mylm/` 目前是 M1 的骨架：`tokenizer.py` 可以 import，但每个函数都还是空的。
骨架里有三处 `TODO`，分别对应 h01、h02、h03；把它们填上，测试才会通过。

## 跑一次测试

```bash
cd learning_workbench
python3 -m unittest mylm.test_tokenizer -v
```

现在跑会失败，这是预期的——失败的原因应该是一条断言不成立，而不是 import 报错。

## 写卡片

卡片写在 `cards/hNN.md`，三行：

```
我以为……
实际……
所以……
```
