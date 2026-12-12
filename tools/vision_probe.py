#!/usr/bin/env python3
"""vision_probe.py —— 视觉调试探针（只读，不控制云台）

作用：把「图像帧率 + 相机内参 + 机关真值角度 + 云台实测角度」打在同一行，
      让你在写检测代码前就知道该把像素误差换算成多少弧度。

用法：
    source /opt/ros/jazzy/setup.bash
    source ~/robomini_sim/ros2_ws/install/setup.bash
    python3 ~/robomini_sim/tools/vision_probe.py
"""

import math
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, Image
from robomini_interfaces.msg import GimbalToVision, RuneState


class VisionProbe(Node):
    def __init__(self):
        super().__init__("vision_probe")
        self.frames = 0
        self.fps = 0.0
        self.t_last = time.time()
        self.state = None
        self.gimbal = None
        self.fx = None
        self.width = None
        self.height = None
        self.hfov = None

        self.create_subscription(Image, "/camera/image_raw",
                                 self.on_image, qos_profile_sensor_data)
        self.create_subscription(CameraInfo, "/camera/camera_info",
                                 self.on_info, qos_profile_sensor_data)
        self.create_subscription(RuneState, "/rune/state", self.on_state, 10)
        self.create_subscription(GimbalToVision, "/gimbal_to_vision",
                                 self.on_gimbal, 10)
        self.create_timer(1.0, self.report)

    def on_image(self, msg: Image):
        self.frames += 1

    def on_info(self, msg: CameraInfo):
        self.fx = msg.k[0]
        self.width = msg.width
        self.height = msg.height
        if self.fx > 0:
            self.hfov = 2.0 * math.degrees(math.atan(self.width / 2.0 / self.fx))

    def on_state(self, msg: RuneState):
        self.state = msg

    def on_gimbal(self, msg: GimbalToVision):
        self.gimbal = msg

    def report(self):
        now = time.time()
        dt = now - self.t_last
        if dt > 0 and self.frames:
            self.fps = self.frames / dt
        self.frames = 0
        self.t_last = now

        parts = [f"fps={self.fps:5.1f}"]

        if self.fx:
            mrad = 1000.0 * math.atan(1.0 / self.fx)  # 每像素角度（mrad）
            parts.append(f"img={self.width}x{self.height} "
                         f"hfov={self.hfov:.1f}deg px={mrad:.2f}mrad")

        if self.state is not None:
            pend = [i for i, s in enumerate(self.state.target_states) if s == 1]
            idx = pend[0] if pend else -1
            ang = math.degrees(self.state.target_angles[idx]) if idx >= 0 else float("nan")
            parts.append(
                f"mode={self.state.mode:12s} pending={idx} "
                f"ang={ang:7.2f}deg hub={math.degrees(self.state.hub_angle):7.2f}deg "
                f"w={self.state.speed:5.2f}rad/s")

        if self.gimbal is not None:
            parts.append(
                f"gimbal yaw={math.degrees(self.gimbal.yaw):7.2f} "
                f"pitch={math.degrees(self.gimbal.pitch):7.2f} "
                f"v={self.gimbal.bullet_speed:.1f}m/s")

        self.get_logger().info(" | ".join(parts))


def main():
    rclpy.init()
    node = VisionProbe()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        try:
            rclpy.shutdown()
        except Exception:
            pass


if __name__ == "__main__":
    main()
