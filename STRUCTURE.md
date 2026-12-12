# 代码结构图（当前在用）

> 生成于 2026-11-15。只列**实际参与运行**的文件，构建产物（build/install）不展开。

---

## 一、总体数据流

```
                    ┌──────────────────────────── Gazebo (gz-sim 8) ───────────────────────────┐
                    │  worlds/robomini.sdf        场景装配（场地/机关/发射架）                  │
                    │  gz_plugins/RobominiSim.cc  机关旋转·灯效·命中判定·云台伺服·发射          │
                    └───────────────┬──────────────────────────────┬───────────────────────────┘
                                    │ gz 话题                       │ gz 话题
                          ┌─────────▼─────────┐          ┌─────────▼─────────┐
                          │  rune_referee.py  │          │  launcher_node.py │
                          │  比赛状态机/计分   │          │  云台协议翻译/射速 │
                          └─────────┬─────────┘          └─────────┬─────────┘
                                    │ ROS                            │ ROS
        /rune/state /rune/hit /score│                /gimbal_to_vision│ /vision_to_gimbal
                                    │                                │
                          ┌─────────▼────────────────────────────────▼─────────┐
                          │        vision_node_cpp  (你的算法所在)              │
                          │  vision_node.cpp → detector.cpp → legacy/*.cpp     │
                          └─────────┬──────────────────────────────────────────┘
                                    │ /camera/image_raw（来自 gz 相机传感器）
                                    ▼
                              rqt_image_view / 调试图
```

---

## 二、算法包 `~/ros2_ws/src/vision_node_cpp/`

```
vision_node_cpp/
├── CMakeLists.txt                 构建脚本：登记源文件、依赖 OpenCV/cv_bridge/robomini_interfaces
├── package.xml                    包声明
├── config/
│   └── config.yaml                参数表（运行时加载，改完不用重编）
├── launch/
│   └── vision.launch.py           启动配置（use_sim_time / mode / config_file）
├── include/vision_node_cpp/
│   ├── detector.hpp               ★ 适配接口：Detection 结构体 + Detector 类
│   └── legacy/                    ★ 你的原始头文件（未改）
│       ├── params.hpp             参数结构体与默认值
│       ├── config.hpp             参数表声明（paramSpecs/loadParams/saveParams）
│       ├── rune.hpp               Bar/Target/RuneResult/TargetState + RuneDetector
│       ├── pose.hpp               Aim/PoseSolution/LeadFilter + 位姿解算函数
│       └── compat.hpp             OpenCV 4/5 兼容头
└── src/
    ├── vision_node.cpp            ROS 管线：订阅图像 → 调算法 → 发布云台指令 + 调试图
    ├── detector.cpp               ★ 适配层：把 main.cpp 的主循环搬进来（缩放入口→检测→位姿→提前量→射界）
    └── legacy/                    ★ 你的原始实现（未改）
        ├── rune.cpp               灯条提取 → 聚类 → 灯效判定
        ├── pose.cpp               PnP / 反推深度 / 云台角换算 / 提前量滤波
        ├── config.cpp             参数表读写
        └── selftest.cpp           离线自检（编成独立可执行 vision_selftest）
```

### 各文件职责与控制对象

| 文件 | 主要作用 | 控制/影响的对象 |
|---|---|---|
| `vision_node.cpp` | ROS 生命周期、订阅图像与内参、发布云台指令与调试图、开火门控、丢帧回搜索位 | `/vision_to_gimbal`、`/vision/debug_image` |
| `detector.cpp` | 把一帧 BGR 图变成 `Detection{像素坐标, yaw, pitch, dist, safe}` | 调用次序：`RuneDetector::detect` → `solvePose` → `aimFrom` → 提前量 → 射界 |
| `rune.cpp` | 颜色阈值 → 灯条候选 → 聚类成靶面 → 判 4 条/2 条灯效 → 选待激活靶 | 识别结果（`RuneResult`），不控制任何执行器 |
| `pose.cpp` | 4 灯条 PnP、灯条半径反推深度、相机系→云台系、弹道补偿、像素速度拟合 | 输出 `Aim{yaw,pitch,dist}` |
| `config.cpp` | 读写 47 个参数（扁平 `key: value`） | `Params` 结构体 |
| `params.hpp` | 参数默认值（改默认值改这里） | 全部可调项 |
| `detector.hpp` | 算法与 ROS 的边界契约 | — |

---

## 三、仿真仓库 `~/robomini_sim/`

```
robomini_sim/
├── worlds/
│   └── robomini.sdf               正式世界：装配场地/机关/发射架，挂载系统插件
├── assets/models/                 模型资源（运行时由 GZ_SIM_RESOURCE_PATH 找到）
│   ├── robomini_field/            场地（含碰撞体 + 视觉网格）
│   ├── energy_rune/               五靶机关（红蓝两套 + 可动关节）
│   ├── launcher/                  发射架（yaw/pitch 两轴 + 相机 + IMU）
│   └── pingpong_ball/             乒乓球模型
├── gz_plugins/
│   ├── CMakeLists.txt             插件构建（装到本地 gz_plugins/install，不污染系统）
│   └── src/
│       ├── RobominiSim.cc         ★ 核心系统插件（约 1600 行）
│       ├── RobominiSim.hh
│       └── json_lite.hh           极简 JSON 解析
├── ros2_ws/src/
│   ├── robomini_interfaces/       5 个 msg + 1 个 srv（ROS 侧唯一数据契约）
│   └── robomini_sim/
│       ├── config/bridge.yaml     ★ 话题映射表（ROS ↔ gz）
│       ├── launch/sim.launch.py   启动编排（gz + bridge + 两个节点）
│       └── robomini_sim/
│           ├── rune_referee.py    ★ 比赛状态机：阶段推进/灯效下发/计分
│           ├── rune_state_machine.py  四阶段规则实现
│           ├── launcher_node.py   ★ 云台协议翻译 + 开火节流（3 发/s）
│           ├── geometry.py        坐标换算（靶位极角）
│           └── json_codec.py      JSON 编解码
├── scripts/build.sh               一键构建（插件 + colcon）
├── run_sim.sh                     ★ 启动器（gui / headless / stop）
├── tools/vision_probe.py          调试探针（真值 vs 实测）
└── DEBUG_GUIDE.md                 分阶段调试手册
```

### 各文件职责与控制对象

| 文件 | 主要作用 | 控制/影响的对象 |
|---|---|---|
| `worlds/robomini.sdf` | 场景装配，加载 `librobomini_sim_system.so` | 物理世界、模型、相机/IMU 传感器 |
| `RobominiSim.cc` | 机关旋转、灯条亮灭、命中检测、云台伺服（速度/加速度限幅）、发球 | 关节、灯材质、球体、计分事件 |
| `rune_referee.py` | 阶段状态机、维护 `target_states`、下发灯效、累计 `/score` | `/rune/state`、`/rune/hit`、`/score`、`/rune/<team>/lights` |
| `launcher_node.py` | 把 `VisionToGimbal` 翻译成 gz JSON；按 `fire_rate` 节流发球；回传 IMU/弹速 | `/vision_to_gimbal` → `/launcher/<team>/gimbal|fire` |
| `bridge.yaml` | 定义 18 个话题的 ROS↔gz 映射与类型 | 桥接关系 |
| `sim.launch.py` | 起 gz、起 bridge、起两个 Python 节点，设 `GZ_PARTITION` | 进程编排 |
| `robomini_interfaces` | 消息定义（视觉↔云台↔裁判的唯一契约） | 所有跨进程数据 |

---

## 四、关键接口（控制契约）

| 话题 | 类型 | 方向 | 谁发 → 谁收 |
|---|---|---|---|
| `/camera/image_raw` | `sensor_msgs/Image` | gz → 视觉 | 相机传感器 → `vision_node_cpp` |
| `/camera/camera_info` | `sensor_msgs/CameraInfo` | gz → 视觉 | 相机传感器 → `vision_node_cpp` |
| `/vision_to_gimbal` | `VisionToGimbal` | 视觉 → 云台 | `vision_node_cpp` → `launcher_node` |
| `/gimbal_to_vision` | `GimbalToVision` | 云台 → 视觉 | `launcher_node` → `vision_node_cpp` |
| `/rune/state` | `RuneState` | 裁判 → 全部 | `rune_referee` → 调试/算法 |
| `/rune/hit` | `RuneHit` | 裁判 → 全部 | `rune_referee` → 记分 |
| `/score` | `ScoreBoard` | 裁判 → 全部 | `rune_referee` → 记分 |
| `/rune/set_mode` | `SetRuneMode` | 人工 → 裁判 | 调试命令 |

---

## 五、"我要改 X，该动哪个文件"

| 想改的东西 | 改这里 | 需要重编？ |
|---|---|---|
| 识别算法（阈值、灯条筛选） | `src/legacy/rune.cpp` 或 `config.yaml` | 代码要，配置不要 |
| 位姿/瞄准/弹道补偿 | `src/legacy/pose.cpp` 或 `aim.*` 参数 | 同上 |
| 开火门控、回搜索位、调试画图 | `src/vision_node.cpp` | 要 |
| 参数默认值 | `include/vision_node_cpp/legacy/params.hpp` | 要 |
| 比赛规则（阶段/计分） | `robomini_sim/robomini_sim/rune_state_machine.py` | 不用（Python） |
| 云台伺服限幅、发球逻辑 | `gz_plugins/src/RobominiSim.cc` | 要（`scripts/build.sh`） |
| 场地/靶位尺寸 | `assets/models/*/model.sdf` | 不用 |
| 话题映射 | `robomini_sim/config/bridge.yaml` | 不用 |

---

## 六、一次运行的进程清单

| 进程 | 来源 | 作用 |
|---|---|---|
| `gz sim` | `worlds/robomini.sdf` | 物理 + 渲染 + 插件 |
| `parameter_bridge` | `bridge.yaml` | ROS ↔ gz 话题翻译 |
| `rune_referee` | Python | 裁判状态机 |
| `launcher_node` | Python | 云台协议翻译 |
| `vision_node_cpp` | 你的算法 | 识别 + 瞄准指令 |

> `~/ros2_ws/src/vision_node/`（Python 版）是最早的骨架，已被 C++ 版取代，可以删掉。
