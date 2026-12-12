# 文件说明书 · 参数手册

> 覆盖两个仓库：`~/robomini_sim`（仿真）与 `~/ros2_ws/src/vision_node_cpp`（视觉算法）
> 最后更新：2026-12-03

---

# 一、总览

```
~/robomini_sim/                      仿真平台（Gazebo + ROS 2）
├── worlds/robomini.sdf              场景装配
├── assets/models/                   场地/机关/发射架/球
├── gz_plugins/                      Gazebo 系统插件（C++）
├── ros2_ws/src/robomini_interfaces/ 消息与服务定义
├── ros2_ws/src/robomini_sim/        裁判节点、云台节点、launch
├── run_sim.sh                       启动器
└── tools/                           调试脚本

~/ros2_ws/src/vision_node_cpp/       视觉算法（C++17）
├── include/vision_node_cpp/         接口头文件
├── src/                             ROS 管线 + 算法实现
├── config/config.yaml               算法参数表
└── launch/vision.launch.py          启动配置
```

---

# 二、文件说明

## 2.1 视觉算法包

| 文件 | 作用 | 要不要改 |
|---|---|---|
| `src/vision_node.cpp` | ROS 管线：订阅图像、调算法、发布云台指令与调试图、闭环控制、开火门控、丢帧回搜索位 | 调控制策略时改 |
| `src/detector.cpp` | 适配层：一帧图 → 检测 → 位姿 → 瞄准角；含丢帧外推 | 调外推/时钟逻辑时改 |
| `src/snap.cpp` | 截图工具：抓一帧话题图像存 PNG | 不用改 |
| `src/legacy/rune.cpp` | 灯条提取、聚类、灯效判定 | 调识别时改 |
| `src/legacy/pose.cpp` | PnP 位姿、深度反推、云台角换算、提前量滤波 | 调位姿时改 |
| `src/legacy/config.cpp` | 参数表读写 | 加参数时改 |
| `src/legacy/selftest.cpp` | 离线自检（合成五靶图，7 组用例） | 不用改 |
| `include/vision_node_cpp/detector.hpp` | `Detection` 结构体与 `Detector` 接口 | 加字段时改 |
| `include/vision_node_cpp/legacy/params.hpp` | **所有算法参数的默认值** | 改默认值时改 |
| `config/config.yaml` | 参数表（运行时加载，改完不用重编） | 日常调参改这里 |

**`Detection` 结构体字段**

| 字段 | 含义 |
|---|---|
| `found` | 是否检测到待激活靶（含外推帧） |
| `u` / `v` | 目标像素坐标 |
| `score` | 灯效判定置信度 |
| `has_aim` | 是否解算出有效瞄准角 |
| `yaw` / `pitch` | 相对光轴的所需转角（rad） |
| `dist` | 到靶距离（m） |
| `safe` | 是否在射界内 |
| `predicted` | 本帧为丢帧外推（禁止开火） |

## 2.2 仿真包

| 文件 | 作用 | 要不要改 |
|---|---|---|
| `worlds/robomini.sdf` | 加载模型与系统插件，定义物理世界 | 改场景时 |
| `gz_plugins/src/RobominiSim.cc` | 核心插件：机关旋转、灯效、命中判定、云台伺服、发球 | 改物理行为时 |
| `ros2_ws/src/robomini_sim/robomini_sim/rune_referee.py` | 裁判：阶段状态机、灯效下发、计分 | 改规则时 |
| `ros2_ws/src/robomini_sim/robomini_sim/launcher_node.py` | 云台协议翻译、开火节流（3 发/s） | 改射速时 |
| `ros2_ws/src/robomini_sim/config/bridge.yaml` | ROS ↔ gz 话题映射 | 加话题时 |
| `ros2_ws/src/robomini_sim/launch/sim.launch.py` | 进程编排与 launch 参数 | 改启动项时 |
| `assets/models/*/model.sdf` | 模型几何、相机/IMU 传感器参数 | 改尺寸/视场时 |

## 2.3 工具

| 工具 | 命令 | 作用 |
|---|---|---|
| 启动器 | `run_sim.sh [gui\|headless\|stop]` | 起/停仿真 |
| 截图 | `ros2 run vision_node_cpp snap --ros-args -p out:=a.png` | 抓一帧存图 |
| 自检 | `vision_selftest` | 离线验证算法 7 组用例 |
| 探针 | `python3 tools/vision_probe.py` | 打印真值与实测角度对比 |

---

# 三、接口清单

| 话题 | 类型 | 方向 | 说明 |
|---|---|---|---|
| `/camera/image_raw` | `sensor_msgs/Image` | gz → 视觉 | 1280×720 相机 |
| `/camera/camera_info` | `sensor_msgs/CameraInfo` | gz → 视觉 | 内参 |
| `/vision_to_gimbal` | `VisionToGimbal` | 视觉 → 云台 | `mode` 0/1/2 + yaw/pitch |
| `/gimbal_to_vision` | `GimbalToVision` | 云台 → 视觉 | 实测角、弹速、弹数 |
| `/rune/state` | `RuneState` | 裁判 → 全部 | 模式、转速、靶角、灯态 |
| `/rune/hit` | `RuneHit` | 裁判 → 全部 | 命中事件 |
| `/score` | `ScoreBoard` | 裁判 → 全部 | 总分 |
| `/vision/debug_image` | `sensor_msgs/Image` | 视觉 → 调试 | 带标注的调试图 |

| 服务 | 类型 | 作用 |
|---|---|---|
| `/rune/set_mode` | `SetRuneMode` | 切换 fixed/random_fixed/small/big |
| `/rune/next_stage` | `Trigger` | 推进阶段 |
| `/rune/reset` | `Trigger` | 重置裁判状态（**会导致灯效脱节，慎用**） |
| `/sim/reset` | `Trigger` | 重置世界（**会脱节，不建议**） |

---

# 四、节点参数（命令行 `-p`）

不改代码、不用重编，启动时直接给：

```bash
ros2 run vision_node_cpp vision_node_cpp --ros-args -p use_sim_time:=true -p mode:=1
```

| 参数 | 默认 | 含义 | 怎么调 |
|---|---|---|---|
| `use_sim_time` | false | 用仿真时钟 | 接仿真**必须** true |
| `mode` | 0 | 0=仅识别，1=只瞄准，2=瞄准并开火 | 调试先 1，稳定后 2 |
| `fire_enable` | false | 开火总开关 | 要打必须显式 true |
| `fire_stable_frames` | 5 | 连续稳定多少帧才允许开火 | 误开火调大到 8，迟钝调小到 3 |
| `gain` | 0.5 | 闭环增益：`指令 = 当前角 + gain × 误差` | 云台振荡降到 0.3；跟不上升到 0.7 |
| `deadband` | 0.015 rad | 死区，误差小于它不动作 | 抖动大到 0.02，迟钝小到 0.008 |
| `hold_ms` | 200 | 长丢帧时保持上次角度的时长 | 丢帧多调到 300 |
| `yaw_sign` | -1.0 | 偏航符号（本机标定为 -1） | 换云台/相机才需重标 |
| `pitch_sign` | 1.0 | 俯仰符号 | 同上 |
| `home_enable` | true | 丢目标后回搜索位 | 关掉则原地等待 |
| `home_yaw` / `home_pitch` | 0.174 / 0.297 | 搜索位角度 | 换安装位置需重标 |
| `lost_before_home` | 10 | 连续丢几帧回搜索位 | 频繁回位可调大到 20 |
| `config_file` | 空 | 算法参数文件路径 | 指到 `config.yaml` 才加载，空则用 `params.hpp` 默认值 |
| `publish_debug_image` | true | 是否发布调试图 | 跑性能测试时设 false |

---

# 五、算法参数（`config.yaml`）

加载方式：

```bash
ros2 run vision_node_cpp vision_node_cpp --ros-args \
  -p config_file:=$HOME/ros2_ws/install/vision_node_cpp/share/vision_node_cpp/config/config.yaml
```

## 5.1 proc（处理）

| 参数 | 默认 | 含义 | 调法 |
|---|---|---|---|
| `proc.width` | 640 | 检测分辨率宽度（内参自动缩放） | 帧率不够降到 480；小目标识别差升到 960 |

## 5.2 cam（相机，仅真实相机有效）

| 参数 | 默认 | 含义 |
|---|---|---|
| `cam.index` | 0 | `/dev/videoN` 的 N |
| `cam.width` / `height` | 1280×720 | 采集分辨率 |
| `cam.fps` | 120 | 目标帧率 |
| `cam.exposure` | -6 | 手动曝光，越小越暗；-1 为自动 |
| `cam.gain` | 0 | 模拟增益 |

> 仿真里相机由 Gazebo 提供，这组参数不生效。

## 5.3 color（颜色阈值）

| 参数 | 默认 | 含义 | 调法 |
|---|---|---|---|
| `color.mode` | both | red / blue / both | 只打蓝方设 blue，减少误检 |
| `color.red_h_lo1/hi1` | 0/10 | 红色低段 H 区间 | 偏紫调大 lo，偏橙调大 hi |
| `color.red_h_lo2/hi2` | 170/180 | 红色高段 H 区间 | 同上 |
| `color.blue_h_lo/hi` | 100/140 | 蓝色 H 区间 | 识别不到先动这里 |
| `color.s_min` | 120 | 饱和度下限 | 背景有色时调高 |
| `color.v_min` | 100 | 亮度下限 | **最常调**：暗灯条漏检调低，噪点误检调高 |
| `color.blur` | 0 | 高斯核半径 | 噪点多设 1，糊了会粘连 |
| `color.open_k` | 1 | 开运算核 | 1=不做；灯条细，不建议加大 |
| `color.close_k` | 1 | 闭运算核 | 灯条断裂可设 3 |

## 5.4 bar（灯条筛选）

| 参数 | 默认 | 含义 | 调法 |
|---|---|---|---|
| `bar.min_area` | 8 | 灯条最小像素面积 | 远处漏检调小到 5 |
| `bar.max_area` | 3000 | 最大面积 | 近处粘连调大 |
| `bar.min_aspect` | 1.4 | 长宽比下限 | 灯条短粗调小到 1.2 |
| `bar.min_fill` | 0.35 | 填充度下限 | 轮廓不规则调小 |

## 5.5 target（靶面与机构）

| 参数 | 默认 | 含义 | 调法 |
|---|---|---|---|
| `target.cluster_link` | 2.5 | 聚类连接距离 = 系数 × 最近邻中位数 | **调大易误合并**，超过 3 会破坏自检 |
| `target.pending_bars` | 4 | 判待激活所需灯条数 | 灯条常掉一条可降 3，但增加误判 |
| `target.activated_bars` | 2 | 判已激活所需灯条数 | 一般不动 |
| `target.opposite_tol_deg` | 35 | 两侧亮共线容差 | 误判已激活调小到 25 |
| `target.disc_radius_mm` | 97.5 | 靶面圆盘半径 | 只用于绘制 |
| `target.wheel_radius_mm` | 350 | 五靶轨迹半径 | 规则值，不动 |
| `target.bar_span_mm` | 110 | **对侧灯条中心距** | **测距标定项**：测距偏大就调小（仿真建议 98） |
| `target.min_conf` | 0.5 | 灯效判定置信下限 | 误检多调高到 0.6 |

## 5.6 pose（位姿）

| 参数 | 默认 | 含义 | 调法 |
|---|---|---|---|
| `pose.dist_min` / `dist_max` | 0.8 / 6.0 | 合理距离区间，超出丢解 | 近距离目标丢解调小 min |
| `pose.reproj_max_px` | 10 | 重投影误差上限 | 位姿乱跳调小到 6 |
| `pose.refine` | 1 | 是否 LM 精修 | 性能紧张设 0 |

## 5.7 aim（瞄准）

| 参数 | 默认 | 含义 | 调法 |
|---|---|---|---|
| `aim.cam_pitch_deg` | 0 | 相机相对云台抬头角 | 换安装必须重标 |
| `aim.cam_yaw_deg` | 0 | 相机相对云台右偏角 | 同上 |
| `aim.cam_roll_deg` | 0 | 相机滚转 | 一般 0 |
| `aim.cam_x/y/z_m` | 0 | 相机相对云台平移 | 同上 |
| `aim.muzzle_x/y/z_m` | 0 | 枪口相对云台平移 | 枪口低于相机时 `muzzle_y_m` 取负 |
| `aim.bullet_speed` | 22 | 弹速（m/s） | **运行时被 `/gimbal_to_vision` 覆盖**，仿真为 12 |
| `aim.gravity` | 9.8 | 重力加速度 | 一般不动 |
| `aim.lead_enable` | 1 | 动靶提前量开关 | 打静止靶可关 |
| `aim.lead_frames` | 8 | 速度拟合窗口帧数 | 抖动小调小（5），滞后大调大（10） |
| `aim.lead_max_mps` | 2.5 | 提前量速度门限 | 串靶时调小 |
| `aim.yaw_min/max_deg` | -30 / 30 | 偏航射界 | 与云台限位一致 |
| `aim.pitch_min/max_deg` | -20 / 28 | 俯仰射界 | 同上 |

## 5.8 calib（内参）

| 参数 | 默认 | 说明 |
|---|---|---|
| `calib.fx` / `fy` | 700 | 焦距（像素） |
| `calib.cx` / `cy` | 640 / 360 | 主点 |
| `calib.k1` `k2` `p1` `p2` `k3` | 0 | 畸变系数 |

> 仿真中这组值会被 `/camera/camera_info` 自动覆盖为 `fx=1108.5, cx=640, cy=360`，不用手填。

## 5.9 bridge / display（旧版遗留，ROS 版不用）

| 参数 | 说明 |
|---|---|
| `bridge.mode` / `udp_host` / `udp_port` | 原独立程序的网络输出，ROS 版不走这里 |
| `display.show_mask` / `show_debug` / `win_w` | 原 OpenCV 窗口，ROS 版用 rqt |

---

# 六、调参指南（按症状查）

| 症状 | 先查这里 | 具体动作 |
|---|---|---|
| 完全识别不到 | 仿真状态 | 四查：话题数、相机帧率、有 pending、speed 自洽 |
| 识别率忽高忽低 | CPU | `uptime` 负载 > 4 说明有残留进程，`run_sim.sh stop` |
| 画面全暗但有 pending | 灯效脱节 | 重发 `set_mode fixed` |
| 偶发漏检（< 350 ms） | 外推 | 已自动处理，无需干预 |
| 持续漏检 | 阈值 | `color.v_min` 调低、`bar.min_area` 调小 |
| 误检（把别的东西当靶） | 阈值 | `color.v_min` 调高、`target.min_conf` 调高 |
| 测距偏大/偏小 | 标定 | 改 `target.bar_span_mm`，比例线性 |
| 云台来回摆 | 控制 | `gain:=0.3`、`deadband:=0.02` |
| 云台跟不上动靶 | 控制 | `gain:=0.7`，`lead_frames` 调大 |
| 打高了/打低了 | 弹道 | 查 `bullet_speed` 是否与实际一致；查 `muzzle_y_m` |
| 打偏左右 | 安装角 | 查 `cam_yaw_deg`，或重标 `yaw_sign` |
| 开火不连续 | 门控 | `fire_stable_frames` 调小 |
| 丢帧时乱开火 | 门控 | 外推帧已禁止开火，检查是否关掉了 |

---

# 七、三种调参方式

| 方式 | 操作 | 生效条件 | 适用 |
|---|---|---|---|
| 命令行 `-p` | 启动时传参 | 立即 | 临时试值 |
| 改 `config.yaml` | 编辑后重启节点 | 重启节点 | 算法参数 |
| 改 `params.hpp` | 改默认值 | **需要重编** | 固化新默认 |

改代码后重编：

```bash
cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash
source ~/robomini_sim/ros2_ws/install/setup.bash
colcon build --packages-select vision_node_cpp --cmake-args -DCMAKE_BUILD_TYPE=Release
```

改插件后重编 + 重启仿真：

```bash
cd ~/robomini_sim && scripts/build.sh
```

---

# 八、验证命令速查

| 目的 | 命令 |
|---|---|
| 算法自检 | `vision_selftest` |
| 识别率 | 节点日志 `found=` 字段 |
| 瞄准稳定性 | `ros2 topic echo /gimbal_to_vision --field yaw` |
| 转角输出 | 节点日志 `dYaw=` 或调试图底部 |
| 命中判定 | `ros2 topic echo /rune/hit` |
| 总分 | `ros2 topic echo /score --once` |
| 调试图 | `ros2 run rqt_image_view rqt_image_view /vision/debug_image` |
| 截图 | `snap --ros-args -p out:=a.png` |
