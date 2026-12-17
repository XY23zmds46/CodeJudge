# 实验设计

## 1. 程序验证

每道题用独立的朴素算法随机校验标程，随后用标程作为差分测试的参考。corpus.py 中的 25 条规则各替换一个唯一锚点。标签描述人工设计的错误类别，未做多人标注。若锚点改变或未找到反馈反例，构建失败。没有反例不代表程序等价。

benchmark.py 的 C++ 包装器批量调用求解函数。用分隔符跳过漏读的输入，保证下一例从正确位置开始。每个任务使用相同的输入池比较五种变异。第二个池从起始种子加 100000 开始，按输入全文去重。留出仅针对原始测试输入，缩减后的反例可能与同分布测试共享模式。留出输入不提供给评审模型。公开合成题不排除模型见过相似题目的可能。

## 2. 反例缩减

对第一个失败输入按块尝试删除物品、元素、边或操作，每次重写长度字段。保留背包容量、图的节点编号与端点、树状数组的长度。非空数组不能删空，前缀和必须保留查询。判定谓词是标程与错解的输出不同，缩减不保证保持原始输出、失败机理或全局最小性。最后分别单独重放原样例与缩减样例。

## 3. 模型评审

使用支持 chat completions 的 HTTPS 接口。只在本地环境设置 KIMI_API_KEY、KIMI_MODEL 和可选的 KIMI_BASE_URL（默认 https://api.moonshot.cn/v1）。支持关闭思考的模型可设置 DISABLE_THINKING=1。以下示例会计费，每条命令的请求预算独立，输出文件不可重复使用。

```sh
python review.py --cases 5 --modes direct raw small --limit 15 --out build/paired.jsonl
python review.py --cases 5 --modes agent --limit 15 --out build/agent.jsonl
python review.py --cases 5 --modes direct --controls --limit 10 --out build/raw.jsonl
```

direct 仅提供题目和候选函数，verdict 提供判题结论，raw 和 small 分别给出原始与缩减的失败输入、实际和期望输出。agent 可自行请求两种反馈，每种一次，最多三轮。controls 另加五份正确程序的盲审。默认按任务与变异序号轮转取样。每轮输出上限 1536 token，记录实际模型、结束原因、用量及动作。请求不自动重试。

模型可接受程序，或给出唯一子串的一处替换。exact 要求修复后与标程源码逐字符相同。接受正确程序另计。格式不合法、非唯一替换等记 invalid。等价改写可能被低估。严禁将 exact 解释为隐藏测试通过率。脚本不执行模型生成的任意代码。模型接口不向模型传递当前题标程、变异标签或目标补丁。

## 4. 补丁复核与正式运行

在已提交的 results/reviews.jsonl 上运行 python audit.py 即可重放，无需密钥或 API 消费。审核器比对完整源码，只编译本地白名单中的实现。白名单在阅读模型响应后手工扩充，包含树状数组的正数判断、返回值类型转换、二分中点及末尾边界检查等改法。未匹配的实现标记为 unreviewed，不能直接视为语义错误。直接评审中有两处源码不同但通过测试的补丁。

正式实验使用 kimi-k3.1-pro，环境变量 DISABLE_THINKING=1，两批命令如下。结果按下列顺序合并，不含独立的单次接口预跑。模型重采样可能产生不同回答。文件写入采用独占创建，重复运行请更改路径。

```sh
python review.py --cases 25 --controls --modes direct raw small verdict --workers 4 --limit 105 --out build/paired.jsonl
python review.py --cases 25 --modes agent --workers 5 --limit 75 --out build/tools.jsonl
```

## 5. 复现边界

本仓库的 C++ 执行器只用于可信的内置模板，不能当作公共 OJ。build 下保存编译缓存和本地模型调用记录。单元测试中的模型是确定性替身，不作为模型能力证据。数据规模小，人工规则与五道经典题不能代表真实代码仓库。
