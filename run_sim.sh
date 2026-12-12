#!/usr/bin/env bash
# run_sim.sh —— ROBOMINI 自瞄仿真启动器
#
#   ./run_sim.sh          无头 + GPU 渲染   （RTF≈1.0，相机 60 Hz，算法开发用）
#   ./run_sim.sh gui      带 GUI + CPU 渲染 （能看画面，RTF≈0.5，相机 ~14 Hz）
#   ./run_sim.sh stop     停止所有实例
#
# 为什么 GUI 必须用 CPU：本机 X 跑在 Intel 核显（modesetting），NVIDIA 只是 PRIME sink，
# 没有 NV-GLX 扩展，Gazebo GUI 走 GLX 会直接段错误。GUI 用 llvmpipe 才稳。
set -e

SIM_ROOT="${ROBOMINI_SIM_ROOT:-$HOME/robomini_sim}"
source /opt/ros/jazzy/setup.bash
# shellcheck disable=SC1091
source "$SIM_ROOT/ros2_ws/install/setup.bash"

MODE="${1:-headless}"

case "$MODE" in
  headless)
    exec ros2 launch robomini_sim sim.launch.py \
      gui:=false partition:=robomini render_backend:=auto
    ;;
  gui)
    exec ros2 launch robomini_sim sim.launch.py \
      gui:=true partition:=robomini render_backend:=cpu
    ;;
  stop)
    # 注意：gz 的进程名可能是 "gz sim server" / "gz sim gui"，用 "-r" 匹配会漏
    pkill -f "gz sim" 2>/dev/null || true
    pkill -f "ros2 launch robomini_sim" 2>/dev/null || true
    pkill -f "headless-rendering" 2>/dev/null || true
    pkill -f "parameter_bridge" 2>/dev/null || true
    pkill -f "robomini_sim/launcher_node" 2>/dev/null || true
    pkill -f "robomini_sim/rune_referee" 2>/dev/null || true
    echo "已停止"
    ;;
  *)
    echo "用法: $0 [headless|gui|stop]"
    exit 1
    ;;
esac
