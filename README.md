# LiveTutor · 教师表达层（独立候选版）
**0.1.0-rc.1 / 仅离线可运行。** 目的不是让老师“闹情绪”，而是让同一堂课里，该追问时有好奇心，自己读错时敢认错，学生想算时真的闭嘴。取自 [Emotion Engine](NOTICE.md) 的是“跨轮连续、渐回基线”这一小块，不借用亲密/信任画像，也不运行完整上游。
## 先听一句人话
学生：“我想自己试。” → 不说“好的你真棒”，也不播任何垫话，静默。
学生下一轮明确求助，教师已有一条经审核的讲法：“先别算。你把括号外头那个数，指给我看看。” → 模块建议速度放缓、分句留白，而不是替 DeepSeek 决定该问哪道题。
确认是老师把负号读成正号 → 老师先认自己的错，语气平稳，不夸学生“心态真好”。**这些是人工示例，不是 API 实测或模块自己编的答案。**
## 一分钟试用（免安装 / 不用密钥）
需要 Python 3.8+；开发实测版本见 evidence/RESULTS.md。在本目录、标准命令行：
```sh
python3 -m teacher_expression demo 3 < examples/synthetic.jsonl
python3 -m teacher_expression demo 3 --fixed-tone < examples/synthetic.jsonl
python3 -m unittest discover -s tests -v
```
Windows 可在 cmd.exe 里用 `py -3` 替换 `python3`。PowerShell 可用 `Get-Content examples/synthetic.jsonl | py -3 -m teacher_expression demo 3`。CLI 每行一个 JSON，收到动作立即返回；不会向网络发请求，也不需要写文件。进程终止即丢弃状态。
## 工作方式
1. **课堂主持轮次。** 宿主先核对当前连接/题目/轮次，绑定本地 advisor；它不代管授权、打断实际播放器或黑板。学生自己做时必须由宿主立即停止或抑制旧话，不能等这个模块。
2. **DeepSeek 决定教什么。** 本模块只收“教案动作枚举 + 已核实信号 + 不透明证据引用”，不接照片、声音、题面、学生姓名、自由文本、答案、密钥。它不能决定某式对错，更不能替模型写数学讲义。
3. **本地挑表达。** 只对一条已批准的话给语气建议。错误/不确定的肯定与批评均不输出。合适时用好奇、留悬念、具体肯定、耐心、认真纠错、坦诚自纠、轻微幽默或沉默；其他时候普通语气。注意：`hold` 不应盖住学生声音；`ignore` 不应触发播放或自动重试。
4. **MOSS仍负责听、看、说。** prosody_hint 是本方案内部候选字段，**不是 MOSS API 参数或播放权**。现有模型不支持时不发送这些字段，保留经原链路授权的原话即可。
## 工程入口
- [验收冻结项](docs/ACCEPTANCE.md) / [输入输出契约与优先级](docs/CONTRACT.md)
- [教学态教学示例](docs/TEACHING.md) / [六关后接入草案](docs/INTEGRATION.md)
- [实跑结果](evidence/RESULTS.md) / [命令输出](evidence/unittest.txt)
- [上游与逐项归属](NOTICE.md) / [本项目 MIT](LICENSE)
不含 LiveTutor 源码、供应商 SDK 或账号。候选版不等于生产接入、真机试听或学生学习效果已经通过。
