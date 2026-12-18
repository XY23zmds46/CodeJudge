# CodeJudge

给模型提供更短的失败输入，能否帮助它修复 C++ 算法错误？

CodeJudge 从 5 道算法题生成 25 份错解，另保留 5 份正确程序检查误改。每题使用 256 组输入寻找反例，按块删除冗余输入，再用另 256 组留出数据验证补丁。只运行经过人工审核的实现。

## 离线复现

需要 Python 3.10+ 与支持 C++17 的 g++。在仓库根目录运行以下命令，无需模型或 API 密钥。

~~~sh
python -m unittest
python audit.py
python publish_local.py
~~~

依次运行单元测试、重放已审核的 Kimi 补丁、从 CSV 重绘 Qwen 图表。参见[实验设计与复现步骤](METHODS.md)、[反例统计](results/offline.md)和[逐条反例](results/cases.jsonl)。

## Kimi K3.1 Pro

5 种反馈条件和正确对照共 130 条[评审记录](results/reviews.jsonl)。原始反例与缩减反例两组各有 25 份补丁通过留出测试，整组输入从 13,064 降到 11,026 token，减少 15.6%。[查看各组结果](results/model.md)

## Qwen2.5-Coder-Instruct

5 个模型规模各评测 130 次，共 650 条[逐条判定](results/qwen.csv)。下图展示每组 25 份错解中通过留出测试的数量。direct 为直接评审，verdict 提供判题结论，raw 和 small 分别提供原始和缩减反例，agent 可主动请求反馈。

![通过留出测试的补丁数](results/qwen.svg)

[按模型汇总](results/qwen.md) · [本地推理与断点续跑](GPU.md) · [跳过的补丁](results/patch_review.json)

每个条件只采样一次。未审核的补丁跳过执行，结果仅反映这批合成错解上的表现。两组模型的生成预算和分词器不同，分别报告。
