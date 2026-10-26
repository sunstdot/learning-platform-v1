# 原课程的内容优化

整体界面保留原来的三栏、学习模式、26个课时与322个学习小节。右侧“领域人物”“延伸阅读”及对应资料继续显示。优化发生在原小节内部，课程目标与学习顺序不重新编排。

## 使用

在工程根目录运行 `bash start.sh`，打开 http://localhost:5173 。当前课号及原先的 AutoPilot 小节位置会从原课程缓存恢复。首次安装本轮优化前会备份全部缓存，上一轮重排版本的记录也留在备份中，不会错配到名称不同的原课号。

每个原小节直接显示精讲、该小节的机制图、对应原书入口和明确的观察结果。首次概念可用短类比；已经引入的概念只提醒其用法。所有322个小节都有对应图解；适合操作的内容还默认显示交互演示，用改变参数/输入核对自己的预测。选择题会立即显示参考答案与原因；笔记和小节位置自动保存。

旧的长篇AI讲解已从当前正文及AutoPilot缓存中替换，更新前的版本保留在备份中。浏览器的旧缓存不能把它重新覆盖回来。原操作、完整代码与关联原书内容在小节内从上到下直接展开，无需折叠操作或打开弹窗；代码只展示一次。发现代码或事实错误的小节采用校订正文。顶部不再重复铺陈背景和生活类比。原“动手实践”卡片可展开已补充的参考过程，“自测检验”及其原答案保留。

## 同一个实验工程

各课实验入口为 `python original_course.py N`（`python run.py N` 等价），课号与左侧原目录一致；`learning_workbench/course.ipynb` 也按这些课号组织。按工作台 README 安装依赖后，可以直接运行同一模型实现，观察参数、损失、掩码和存档等实际变化。

微型CPU实验用于理解和验证局部机制。第19课加载完整GPT-2权重、第21课垃圾短信分类、第23课Ollama评估的目标与原有步骤继续保留，不能用工作台的玩具模型实验冒充已经完成这些任务。

## 资料、AI与保存

关联原书正文进入小节后自动加载并依次平铺，保留原书插图、代码和完整章节链接；加载失败可原地重试。AI问答使用当前原小节、精讲、术语提醒、学习记录与原书上下文，避免每次从基础概念重新讲起。AI需后端原有配置与联网；正文、交互、参考答案与本地实验不依赖AI服务。

学习记录先写浏览器再同步后端。保存失败会显示提示；已读和一次答对不代表掌握。后台会拒绝过期页面覆盖新版正文或更新的学习记录。

## 维护

- `backend/data/curriculum/llm-course-original.json`：原课程结构、原小节与右侧资料基准。
- `backend/data/curriculum/llm-course-refinements.json`：逐小节精讲、机制图、引用、交互、反馈与定点纠错。
- `backend/data/backups/`：改动前缓存备份。

在backend目录执行 `python scripts/rebuild_curriculum.py --validate-only` 检查原结构约束，执行 `python scripts/rebuild_curriculum.py --refresh` 更新内容并保留学习记录。校验会阻止擅自增删小节或改变名称/顺序。

在frontend目录执行 `npm run build:offline` 生成离线资源。原书插图、外部资料和AI问答仍需要网络；离线笔记保存在当前浏览器。

## 学习台

`/ladder` 是每天一小时的入口：6 个里程碑、30 个零件。零件完成与否由 `learning_workbench/mylm/artifacts/hNN.json` 决定，卡片由学习者手写进 `learning_workbench/mylm/cards/`，页面不保存卡片。旧页面与 322 个原小节保留为参考资料，不再作为学习主线。

在 `learning_workbench` 目录运行 `python3 mylm/run_part.py h01` 即可跑一件的检查，h01–h03 的检查都可直接运行。h04/h05 通过 `python3 -m unittest mylm.test_tokenizer -v` 验收。M2–M6 的零件还没有 `run` 命令，要跳过时在终端执行 `python3 mylm/run_part.py h06 --skip --note "原因"`，之后 `/ladder` 上显示为已跳过。零件顺序已锁定在 `backend/data/ladder/parts.json`，细目由后续里程碑计划补充。
