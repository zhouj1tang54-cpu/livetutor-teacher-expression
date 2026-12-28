# 宿主契约 v0.1.7-rc.1（保留旧输出；可选预批准段与反馈原始序）
[输入 JSON Schema](../schemas/input.schema.json) · [输出 JSON Schema](../schemas/output.schema.json)，JSONL 每行一个消息。schema 描述形状，不代替语义验收。运行时无任何第三方依赖。`docs/make_schemas.py` 可用同版本枚举再生成。
## 来源与身份
每个真实连接由宿主分配非个人 `session` + 递增 `epoch`，只对应一个 Engine 实例。宿主机按因果顺序串行分发，生命周期来自可信会话控制面，**不接受模型、浏览器任意客户端直接伪造控制事件**。传入不透明 ID，不填姓名或邮箱。不支持多线程共享一个实例、断点持久化、跨进程排他或凭据验证。重启时一定换 epoch 并废弃旧请求。ID 不能充当用户身份认证。
## 字段表
|字段|意义|
|---|---|
|session / epoch|非个人会话标记 / 非零连接代次|
|problem / problem_seq|当前题目不透明 ID / 宿主递增题目代次；回到同题也用新代次|
|turn|题内递增发言代次。新题可从1开始|
|seq|连接内唯一、严格递增的事件序号；同一事件重发必须保持原序号，不在迟到时重新编号|
|kind|problem_open / turn_open / decision / request_wait / resume / cancel / close|
|decision_ref|DeepSeek 已批准决定的外部引用；仅 decision 包含。宿主另行绑定发言内容、证据、板书版本与播放授权，不在本模块传输|
|act|neutral 普通，ask_method 询问思路，notice_relation 观察关系，affirm_step 肯定单步，rephrase 换个说法，correct_step 指出已核对的错误，revise_teacher 更正老师，analogy 类比，wait 等待，clarify_view 视觉澄清|
|signals|只允许枚举。asks_why / requests_hint / asks_rephrase：学生明确请求；independent_step：此次未提示且记录相符；target_visible / conditional_contrast：题面已核实、存在可教的对比；teacher_error_verified：老师之前说错且已核实；invites_playfulness：学生明确同意轻松表达；self_try：“我自己试”；student_confused：学生**明确说没理解**，不能由沉默、声纹或表情推断；view_unclear：当前视觉未决。无信号传 []|
|correctness / evidence_ref|经外部同题校验的单步状态 unknown/correct/incorrect；同轮、可追溯、不含原文的短引用，未知时 null。本地只查形状和存在，不能替宿主验证证据真实性|
可选的新 `review` 仅能出现在 decision，字段及语义见 [REVIEW.md](REVIEW.md)。宿主进程配置 `require_review=True`（CLI `--require-review`）后，教学动作缺 review 将 hold；已经获现有链路授权的普通 neutral 接话/读题、可信等待/取消事件不受该必要条件影响。兼容旧接口不代表具有新增审查保护。
数值 ID 采用正整数，最大 2^53−1，避免 Node 精度丢失；不接受 bool/浮点。未知键（含 student_emotion、题目原文、文本或密钥）拒收、不回显。
## 发言优先级
1. 格式和会话/题目/轮次、生命周期、重复/迟到先拦；取消是终态，同一有效轮**晚到的可信取消、或学生明确要求自做的 request_wait**仍可抑制已排队的旧输出。跨轮取消不能静音新轮。同序号突变无法升级为可信控制。新题重置表达强度、老题不复用。close 是当前作用域内的正常结束；整连接断开应立即由宿主退役实例，不等待消息。
2. request_wait 或 decision 中 self_try → 跨轮静默；换题也不默认同意继续。只有**新轮或新题代次**的可信 resume（须有新的明确求助/同意）解锁；先 resume 再 decision。普通教师 act=wait → 本轮静默，无跨轮心理标签。cancel → 退役当前轮，不能通过 resume 复活；存量播放须由宿主真实停止。
3. 一个已批准的有效轮最多一个 style_hint_only。显式 asks_rephrase 与继续 ask_method/notice_relation 冲突时 hold（请求澄清或重新讲法由 DeepSeek 决定）。若有新 review，先核对话权、计划、范围和风险字段，再挑选语气；无效绑定不产生输出。未知视觉明确请求澄清才给耐心语气；其余歧义不猜。老师核实自己出错时，只有自身修订的教案得到建议；另有矛盾信号则暂不表达。不能以“说得温柔”给错误事实放行。
4. 独立且经验证做对单步才给具体肯定；明确且经验证错误才给认真纠错。悬念须有可核实对比。轻微幽默必须是已许可类比、困惑或做错时不启用，只可调已有话语的语气，不写笑话。其余普通。信号并不自动产教案；同一反馈可以有多种合法教案。
5. 表达延续只维护**教师** warmth/energy，初始 (0.5,0.5)，每次明确换轮拉回中性 8%；有效目标按 65% 当前建议 / 35% 上一次表达平滑。换题、打断、明确自主尝试时复位。不是学生心理测量，不存数据库，不用钟表/随机数。直接跨多个 turn ID 仍只执行一次换轮平滑，这是按收到事件推进的机制。
## 返回
`ignore` 不处理 / `retire` 建议停止本代次（宿主自身的打断机制优先）/ `hold` 本顾问不提供口播；`style_hint_only` 对一个具名决定的表达建议。mode / reason 均有例；`binding` 用于最后一刻再次比对 scope，不匹配不得消费。只有 style_hint_only 带 prosody_hint：语速枚举、停顿位置、强调部位与低维表达强度；不包含文字、毫秒强制值、SSML、音频/板书或播放令牌。**“已给建议”不是“已经出声”。** 单轮需要真正的二次教学决定须由宿主打开新一轮，不能靠换 decision_ref 强行再放行。所有拒收/静默均无新声音。收到同当前代次的 request_wait/hold，宿主必须立即抑制或停止该代次已排队的口播/笔迹，而不是只不播放后续消息；跨题/跨轮旧信号不可停止新代次。decision 中的 self_try 是冗余安全栏，不可替代立即发出的可信 request_wait。

## 0.1.3新增的可选支持计划
见 [SUPPORT.md](SUPPORT.md)。旧review无需改字段；已邀挑战需要新move和support，已消费或撤回的同邀请引用不能在下一轮重放。Node标准库进程适配器见 [NODE-ADAPTER.md](NODE-ADAPTER.md)。

## 0.1.4新增但不强制旧调用
见 [PRESENTATION.md](PRESENTATION.md)：已批准内容身份、同字节表达建议、明确host_review/respect_wait分流，以及本连接四项可撤回表达偏好。没有正文、教学决定生成权或真实播放授权。Node 接入和失败/恢复见 [NODE-ADAPTER.md](NODE-ADAPTER.md)。

## 0.1.5是独立可选增量
见 [SEGMENTS.md](SEGMENTS.md)：预批准整段/各语义段身份、单次当前段建议、拒绝错序和旧段污染、原始反馈顺序。流式逐步获准内容继续使用原既有绑定接口，绝不要求攒完整回答。

## 0.1.7：可信停顿后的表达连续性与同证据克制
教师明确单轮 act=wait，或可信 review 确认学生持有话权/话权未确认，仍按原规则 hold、无输出，同时将表达旋钮复位中性；不因沉默推断情绪，不把单轮等待改成持续等待，不自动 resume。真正 request_wait 及取消时序照旧。
同题连接内记住最近32个合格、经批准的肯定证据引用（LRU，题目代次更换或连接结束清空）；该引用必须是宿主稳定、真实、已核实的同一步，不能靠改编号或模型自称正确。再次确认同一证据的表达建议走现有中性目标（按原65:35平滑，非突然清零），有 presentation 时 feedback=factual_restraint；reason=repeated_verified_recognition_restraint（明确plain/fixed override仍优先）。新证据仍可具体肯定。它不会改数学判断、发言原字节、审批、等待、板书，也不证明上一话真正播出过。若宿主每次伪造/重编号引用，不能检测语言模板。实际措辞、多样性和同一次已批准答复的表达由教学模型和宿主管理，重新说法必须重新确认。没有新必传字段、语音供应商参数、模型调用或情绪类别。
