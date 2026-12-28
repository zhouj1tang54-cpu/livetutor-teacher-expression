# 验证记录
- 候选 v0.1.0-rc.1，Python 3.12.16，全部为同机本地合成数据。无网络、没有真实模型调用、没连 LiveTutor、无真实人声证据。
- CLI 真正跑过的轨迹：28 个输入事件、2 道虚构题、单会话多轮；8 次表达、4 次静默、2 次退役、14 次忽略或绑定。自适应与普通固定语气基线两次完整运行在动作、轮次上相同；固定基线全部8次表达为 neutral，自适应覆盖7种有声特化和1次普通，另外4次静默。固定基线不是上游官方版本或现有课堂的录制。
- 32 项 unittest 全通过（含真实 CLI、乱序、重复、显式等待/恢复、取消、换题和连续性）。原始结果见 unittest.txt。另扫 480 个有限枚举组合，固定/自适应安全动作无差异；不把一组枚举算成人类或多次独立实测。真实课堂效果未知。
- 限制：无法验证上游数学证据是否真的正确、MOSS 能否表达建议、学生是否会独立迁移。测试只证明所列契约与样例，不是安全/有效性的绝对保证。
- 复跑：`python3 -m unittest discover -s tests -v`、`python3 -m teacher_expression demo 3 < examples/synthetic.jsonl`，基线加 `--fixed-tone`。生成结果与仓库 evidence/adaptive.jsonl、fixed-tone.jsonl 逐行对照。
- 枚举表复跑：`python3 examples/check_grid.py`（不用 -O），结果同 grid.json。每种输入对照两种引擎；480不是960个不同场景。
