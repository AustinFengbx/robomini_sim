# ROBOMINI 自瞄仿真 · 调试流程 + 检查清单

> 环境：Ubuntu 24.04 / ROS 2 Jazzy / Gazebo Harmonic 8.15
> 仿真：`~/robomini_sim`　　算法：`~/ros2_ws/src/vision_node_cpp`
> 最近一次全流程验证：**found 100% / aim 100% / 9 发 8 中 / 400 分**

---

## 0 · 三条铁律

1. **先清场**。残留的 `gz sim server` 单个吃满一核，5 个就能把帧率从 60 打到 20，`found` 从 100% 崩到 30%。
2. **只跑一份**。两个仿真抢同一个 `GZ_PARTITION` 会让裁判状态和渲染脱节（`mode=fixed` 却在转）。
3. **GUI 只是看**。跑数据用无头，RTF 才有 1.0。

---

# 第一部分：调试流程（按顺序执行）

## Step 0 · 清场（每次必做，30 秒）

```bash
~/robomini_sim/run_sim.sh stop
pgrep -af "gz sim"            # 必须无输出
pgrep -af "vision_node_cp[p]" # 必须无输出
uptime                        # load average 应 < 4
```

**通过判据**：两条 `pgrep` 空，负载 < 4。

> 进程名是 `gz sim server` / `gz sim gui`，用 `gz sim -r` 匹配会漏——必须用 `run_sim.sh stop`。

## Step 1 · 起仿真

```bash
~/robomini_sim/run_sim.sh gui     # 看画面，RTF≈0.8
~/robomini_sim/run_sim.sh         # 无头，RTF≈1.0
```

**通过判据**：20–30 秒后窗口出现，终端最后几行是 `Missing material`（无害）。

## Step 2 · 五查（缺一不可）

```bash
source /opt/ros/jazzy/setup.bash
source ~/robomini_sim/ros2_ws/install/setup.bash

ros2 topic list | wc -l                              # ① 18~19
ros2 topic hz /camera/image_raw                      # ② 25~30 (GUI) / 55~60 (无头)
ros2 topic echo /rune/state --once --field targets   # ③ 有一个 'pending'
ros2 topic echo /rune/state --once | grep -E "mode|speed"  # ④ fixed→speed=0
ros2 topic echo /gimbal_to_vision --once             # ⑤ 有 yaw/pitch
```

**通过判据**：⑤ 项全对。第 ④ 项最关键——`mode: fixed` 但 `speed: 1.047` 说明状态不同步。

## Step 3 · 离线自检（不依赖仿真）

```bash
~/ros2_ws/install/vision_node_cpp/lib/vision_node_cpp/vision_selftest
```

**通过判据**：7 组全绿，`d≈2.0m`。

```
[start    ] PENDING bars=4 act=0 d=2.02m
[progress ] PENDING bars=4 act=2
[done     ] 无待激活靶 (activated=5)
[rotated  ] PENDING
[right    ] PENDING yaw>0
[lead ×6  ] yaw 递减
[blurred  ] PENDING
```

> 改过 `rune.cpp` / `params.hpp` 必须重跑这一步。簇合并、`cluster_link>3` 都会让它红。

## Step 4 · 在线识别（只看不动）

```bash
ros2 run vision_node_cpp vision_node_cpp --ros-args -p use_sim_time:=true -p mode:=0
```

**通过判据**

```
Detector 初始化完成: 1280x720
相机内参: fx=1108.51 cx=640.00
fps= 30.0  found=100.0%  aim=100.0%
```

`found` 不是 100% → 回 Step 0 查负载，再看 `/vision/debug_image`。

## Step 5 · 只瞄不打（关键验收）

```bash
ros2 run vision_node_cpp vision_node_cpp --ros-args -p use_sim_time:=true -p mode:=1
# 另一个终端
ros2 topic echo /gimbal_to_vision --field yaw
```

**通过判据（三条全满足）**

1. `found=100%` 不掉
2. yaw 在 2–3 秒内**稳定在一个值**，不再单调或来回摆
3. Gazebo 里云台停在靶上

实测：`yaw≈0.08~0.17`（随机关初始角变化），连续 3 次采样差值 < 0.001 rad。

## Step 6 · 开火

```bash
ros2 run vision_node_cpp vision_node_cpp --ros-args \
  -p use_sim_time:=true -p mode:=2 -p fire_enable:=true

# 另一终端
ros2 topic echo /rune/hit
```

**通过判据**

```
target: 4
valid: true
score: 30        ← 自主模式固定靶
```

累计：`ros2 topic echo /score --once` → `total: 400`、`mode_hits: [5,5]`

## Step 7 · 动靶

```bash
ros2 service call /rune/set_mode robomini_interfaces/srv/SetRuneMode "{mode: small}"
ros2 topic echo /rune/state --once --field speed     # 期望 1.047
```

**通过判据**：`speed` 从 0 变 1.047，云台开始跟转，`/rune/hit` 仍有 `valid: true`。

调参：`config.yaml` 的 `aim.lead_frames`（默认 8）、`aim.lead_max_mps`（默认 2.5）。

## Step 8 · 收尾

```bash
~/robomini_sim/run_sim.sh stop
pkill -f "vision_node_cp[p]"
```

---

# 第二部分：Debug 清单（对照勾选）

## A. 环境清单

- [ ] `pgrep -af "gz sim"` 无输出
- [ ] `pgrep -af "vision_node_cp[p]"` 无输出
- [ ] `uptime` 负载 < 4
- [ ] `ros2 pkg list | grep vision_node_cpp` 有输出

## B. 仿真清单

- [ ] 话题数 18–19
- [ ] 相机 25–30 Hz（GUI）/ 55–60 Hz（无头）
- [ ] `mode` 与 `speed` 自洽（fixed→0 / small→1.047）
- [ ] `targets` 里恰好一个 `pending`
- [ ] 画面里待激活靶有 **4 条灯条**（不是 2 条）

## C. 算法清单

- [ ] `vision_selftest` 7/7
- [ ] `found=100%`
- [ ] `aim=100%`
- [ ] `fx=1108.51`（内参被 camera_info 覆盖成功）

## D. 控制清单

- [ ] `mode=1` 时 yaw 稳定（3 次采样差 < 0.001）
- [ ] 云台朝向靶，不振
- [ ] `mode=2` 时 `/rune/hit` 出现 `valid: true`
- [ ] `score` 按 30/发累加

## E. 参数速查

| 参数 | 默认 | 位置 | 何时改 |
|---|---|---|---|
| `gain` | 0.5 | 节点参数 | 云台振荡 → 调到 0.3 |
| `deadband` | 0.015 | 节点参数 | 零点抖动 → 调大 |
| `hold_ms` | 200 | 节点参数 | 丢帧多 → 调到 300 |
| `fire_enable` | false | 节点参数 | 要开火必须显式打开 |
| `fire_stable_frames` | 5 | 节点参数 | 误开火 → 调到 8 |
| `yaw_sign` | -1.0 | 节点参数 | 换云台才需要重标 |
| `target.bar_span_mm` | 110 | config.yaml | 测距偏大 → 改 98 |
| `aim.lead_frames` | 8 | config.yaml | 动靶抖动 → 调小 |

---

# 第三部分：故障速查

| 现象 | 第一嫌疑 | 处理 |
|---|---|---|
| `found` 30–70% 且忽高忽低 | **残留 gz 进程抢 CPU** | `run_sim.sh stop`，查 `uptime` |
| `found=0%` 且 `targets` 全是 `active` | **正常换轮**：五靶打完了，暂无待激活靶 | 等 1–2 秒自动开下一轮 |
| `found=0%` 画面全暗 | 灯效与裁判脱节 | `set_mode fixed` 重发 |
| `found=0%` 画面有 4 条灯 | 阈值不对 | 调 `color.v_min` / `bar.min_area` |
| `mode: fixed` 但 `speed≠0` | 状态脱节 | 再发一次 `set_mode fixed` |
| yaw 一路跑到 ±1.5 | 符号反了 | `yaw_sign` 取反 |
| yaw 小幅来回摆 | 环路增益过高 | `gain:=0.3` |
| 连发乱射 | 多节点 / 无门控 | 清场 + `fire_enable` 默认关 |
| 话题没发布 | 仿真或节点没起 | 回 Step 0 |
| rqt 灰屏 | 启动顺序错 | `rqt_image_view /vision/debug_image` 带参启动 |
| 帧率 15–20 | 有进程抢 CPU | 清场，或换无头 |

---

# 第三部分补充：灯效常驻重发（已修）

裁判节点原来只在“灯效发生变化后的 5 秒内”周期重发，一旦这 5 秒内丢了消息就永久脱节（表现为某个靶应该亮却不亮，`found` 长期为 0）。

已把 `rune_referee.py` 的 `refresh_window` 默认值从 `5.0` 改为 `3600.0`，即**每秒重发一次灯效**，持续整个会话。

另外修复了 `rune_state_machine.py` 的换靶逻辑：小/大机关只剩最后一个未激活靶时，3 秒换靶定时器会把该靶置 off 再排除它自己，导致选不出待激活靶、`pending=None` 永久卡死（表现：`found` 掉到 0，`mode_hits` 停在 4）。现在只剩一个候选靶时保持它继续待激活。

验证：修复后连续 120 秒实跑，四阶段连续完成，有效命中 **61 发 / 3150 分**，有靶时识别率 96.3%（其余为换轮瞬间的无目标帧）。

---

# 第四部分：一键脚本（可选）

把下面存成 `~/check.sh`，每次开测跑一次：

```bash
#!/usr/bin/env bash
set +u
echo "== 1. 清场 =="
~/robomini_sim/run_sim.sh stop
sleep 2
pgrep -af "gz sim" && echo "!! 还有 gz 残留" || echo "   ok"
pgrep -af "vision_node_cp[p]" && echo "!! 还有节点残留" || echo "   ok"
uptime

echo "== 2. 起仿真（新终端手动执行） =="
echo "  ~/robomini_sim/run_sim.sh gui"

echo "== 3. 起完后再跑这个检查 =="
read -r -p "仿真窗口出现后按回车..." _
source /opt/ros/jazzy/setup.bash
source ~/robomini_sim/ros2_ws/install/setup.bash
ros2 topic list | wc -l
ros2 topic echo /rune/state --once | grep -E "mode|speed"
ros2 topic hz /camera/image_raw 2>&1 | grep "average rate" | tail -1
```

## 命中率排查与调优记录

目标：每个有效命中消耗尽量少的球（每发球消耗 10 能量）。

视觉侧关键设置（`vision_node_cpp`）：

- `single_shot=true`、`shot_interval_ms=900`：每次只打一发，等冷却和重新稳定后再打，避免命中换靶后继续打旧靶。
- `aim_tolerance_deg=1.5`、`fire_stable_frames=5`：瞄准残差连续小于 1.5° 才开火。
- `aim.muzzle_y_m=0.075`、`aim.muzzle_z_m=0.059`：相机与枪口位置差补偿（相机系：向下为正、向前为正）。
- 动靶提前量：节点用低通后的云台关节角速度乘以（飞行时间 + 伺服滞后 1/(12·gain)）计算，不再使用算法内部图像位移提前量（`aim.lead_enable=0`）。
- 速度前馈改为 0（实测前馈与伺服内环耦合会振荡）。

实测（120 秒连续开火，四阶段都完成）：`mode_hits = [5, 5, 20, 15]`，45/50 发有效，命中率 90%；另一轮 61/68 ≈ 89.7%。

关键前提：**清场必须彻底**。残留的 `parameter_bridge` 也会吃满 CPU，帧率一掉，跟踪滞后变大、命中率掉到 50% 以下。`run_sim.sh stop` 已包含杀 `parameter_bridge`。测试脚本如果自己杀进程，也要把 `parameter_bridge` 算进去。

调试日志（Gazebo 控制台）：

- `MISS mode=... pending=... pdist=...`：球越过靶面但没命中，记录相对当前待激活靶的偏差；`pdist` 大于 `hitRadius = 0.0975 + 0.02 ≈ 0.1175 m` 即脱靶。
- `HIT ...`：正常命中事件；一个球可能产生 1 条有效 + 重复的无效事件，统计命中率应以每发球是否有效为准，不要数无效日志条数。
