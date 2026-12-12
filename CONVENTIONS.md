# 开发约定

## 语言

- **所有新写的代码一律用 C++17**，构建用 `ament_cmake` + `rclcpp`。
- 不再新增 Python 节点、Python 调试脚本、Python 工具。
- 已有的 Python 工具（`tools/vision_probe.py`、`tools/save_frame.py`）按需改写为 C++ 后可删除。
- Shell 脚本（`run_sim.sh`、`scripts/build.sh`）保持 bash，不属于业务代码。

## 例外

以下属于**上游仿真自带**，不在此约定范围内，除非明确要求重写：

- `ros2_ws/src/robomini_sim/robomini_sim/rune_referee.py`
- `ros2_ws/src/robomini_sim/robomini_sim/launcher_node.py`
- `ros2_ws/src/robomini_sim/robomini_sim/rune_state_machine.py`

## C++ 代码规范（沿用现有风格）

- 命名空间 `vision::`（适配层）/ `mv::`（算法层）
- 头文件放 `include/vision_node_cpp/`，实现在 `src/`
- 算法与 ROS 解耦：`detector.cpp` 只做适配，ROS 相关全在 `vision_node.cpp`
- 参数走 `config.yaml`，不硬编码
- 注释用中文，说明"为什么"而不是"做什么"

## 话题接口（不变）

| 话题 | 类型 | 方向 |
|---|---|---|
| `/camera/image_raw` | `sensor_msgs/Image` | gz → 视觉 |
| `/vision_to_gimbal` | `VisionToGimbal` | 视觉 → 云台 |
| `/gimbal_to_vision` | `GimbalToVision` | 云台 → 视觉 |
| `/vision/debug_image` | `sensor_msgs/Image` | 视觉 → 调试 |
