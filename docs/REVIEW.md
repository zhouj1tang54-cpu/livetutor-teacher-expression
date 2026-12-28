# 教师表达计划核对（v0.1.2旧字段在v0.1.3仍兼容）
**不是第二个教学大脑，不是情绪识别，不是语音或数学内容审核模型。** 本模块只接收宿主已经完成的可信核对结果，遇冲突不给建议。它不能从老师说的话自动识别“一连三问”、错答、负号、施压、泄题，不能验证 ref 对应原文，更不能控制实际 MOSS 音频。宿主须在正式接入时实现/核验这些证据并独立授权每次输出。
## 新 review 字段（全字段严格、未知键拒绝、不传私人文字）
|键|允许值与含义|
|---|---|
|review_ref, for_decision|非个人可追溯标记，后者必须等于本事件 decision_ref。宿主把审查对象绑定到同一已审核原文、板书、会话/题目/轮次；仅相同字符串不证明真实核对。|
|floor|teacher_turn：明确把话交回老师；student_active：学生正在讲或自主尝试；unknown：未确认话权。后两者hold。没有心理标签。|
|need|ordinary：普通；reason_missing：待解释理由；reason_given：当前这一理由已讲清；blocked：明确说没入口；direct_help：明确求直接一步帮助。后三类拒绝重复追问/悬念，不替老师自动选新教案。|
|scope|clear / unresolved；当数学/纸面/公式作用域不明确，仅已批准 clarify_view+clarify_only 可给澄清建议，不靠停顿猜负号、根号、分母。|
|move|plain_statement 普通话；one_question 单一追问；cue_then_yield 给一个线索并交回；local_feedback 可核实的局部反馈；whole_answer_feedback（明确标识整题反馈，不能作为 affirm_step 的局部反馈）；one_step_explanation 换表征/解说一步；specific_difference 一处具体差异；own_correction 教师自纠；object_analogy 数学对象类比；clarify_only 澄清；wait 不产生教学音。|
|content_check|ok 表示宿主已验；unverified/pressure/person_label/spoiler/math_conflict/person_humor 表示未验证、施压、人身标签、泄答、数学冲突、拿学生开玩笑等已识别问题；全部hold。|
|tone_request|normal；plain 表示学生明确希望普通、平稳表达。该轮合法内容归中性(50,50)，无前轮热情残留；不绕过数学/内容/等待/取消门。不是根据表情推测压力。|
JSON Schema 增加 reviewed decision 分支；旧 decision 与所有生命周期仍是原字段，运行时还检查新 review 的 for_decision 与 top-level decision_ref 一致。配置 `Engine(..., require_review=True)` / CLI `--require-review` 要求教学动作具备复核，常规 neutral 仅限现有可信宿主允许的正常接话、读题；普通回复仍由原授权机制处理。本模块不能判别是否有人故意给教学内容错贴 neutral。兼容模式仅保障原逻辑。不能让模型在任意输入中自行指定 review。 
## 教学计划约束（今后宿主需要真实接线的行为）
|情况|先由宿主核实、批准的下一句话（原创人工示例，非模块输出）|本地处理|
|---|---|---|
|学生列式合理，正在说自己的理由|（不开口）|floor=student_active：hold，不以肯定打断；宿主的实时停止先行。|
|学生掌握部分思路，理由缺一处|“你这一步是把两边都除以同一个数，对吧？为什么可以这么做？”拆为宿主批准的单一问句，例如“为什么两边都能除以这个数？”|ask_method+one_question，已有可问对象，提示好奇；不能自动判断文本只问了一句。|
|学生理由已说清|“接着用刚才那条关系。”（或者交还话权）|拒绝 reason_given 下的追问；后续动作由教学大脑决定。|
|学生说“这句话我没听懂”|“好，先不说两个字母。咱们就看 3 跟负3合起来是多少。”|asks_rephrase 与继续追问冲突 hold。重新批准 rephrase/one_step_explanation 后才给耐心。|
|局部步骤确实对，但最终所求答错|“你这一步把负号保留住了。最后的问题是求哪一个量？先别急着下结论。”内容要分属合适教案步骤，不能一次混给整题表扬。|局部反馈需独立尝试+已确认 correctness=correct+证据；只有 local_feedback 允许，whole_answer_feedback 不允许。|
|图已核明，学生可比较关系|“把这两块先看成一样大的。剩下哪部分相同？”|cue_then_yield+两个可见条件+证据，留发现空间；不代替学生揭结论。|
|分数到底包含哪两项还没确认|“分母是单独那个数，还是下面这一整行？”|scope=unresolved 只能澄清；不能让重音承担数学消歧。|
|老师亲口把减号说成加号，证据已确认|“刚才是我把减号说错了。回到你刚画的这一步。”|own_correction+teacher_error_verified+证据，语气真诚而不遮掩；是否实改同轮黑板由宿主验。|
|学生要求别兴奋、普通一点|“可以，咱们就说这一小步。”|已批准语气归 neutral 50/50；先有合法内容才可归中性。|
|学生同意轻松数学比方|“两个括号里头都有一份，我们先看哪份能合起来。”|数学对象类比且受邀，已核实无不妥才可能用 gentle_humor；堵住或请求直接帮助时退普通，不揶揄人。|
|学生说“先让我算一下”|（闭嘴）|可信 request_wait 控制立即hold且后续显式 resume 才能续；不播“我等你”，没有额外计时。|
每行例子为人工撰写说明，非模型生成、真实名师引语或音频。不能直接作为教学判分答案。 
## 来源与测试边界
扩展研究目录 V01–V10 支持具体行为方向，V11–V12（真人盲听和撤助迁移）还未执行。参照原因：V01/E05反对已解释再强求自解释；A06/E12/E13反对接受错误所求后的热夸与人格评价；E04/E08允许在确无入口时给一个指导；HK2/A20教师自纠；E10/P04/P16等待和话权；P12–14数学作用域不靠韵律；E14/P01施压语气；I4/NL4人身玩笑反例。没有从任何课堂音轨测得最佳百分比，也未实际试听普通话输出。表达参数精确继承0.1.1。

新版可选择提供 support；见 [SUPPORT.md](SUPPORT.md)。旧除该增量外的策略、目标值和控制协议保持。
