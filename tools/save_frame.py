#!/usr/bin/env python3
"""save_frame.py —— 从 ROS 2 图像话题抓一帧存成 PNG

用法：
    python3 save_frame.py                          # 存 /vision/debug_image 到 snap.png
    python3 save_frame.py /camera/image_raw out.png
"""

import sys

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

topic = sys.argv[1] if len(sys.argv) > 1 else "/vision/debug_image"
out = sys.argv[2] if len(sys.argv) > 2 else "snap.png"

rclpy.init()
node = Node("save_frame")
got = {}

node.create_subscription(
    Image, topic,
    lambda m: got.setdefault("img", CvBridge().imgmsg_to_cv2(m, "bgr8")),
    qos_profile_sensor_data)

import time
t0 = time.time()
while "img" not in got and time.time() - t0 < 10.0 and rclpy.ok():
    rclpy.spin_once(node, timeout_sec=0.2)

if "img" in got:
    cv2.imwrite(out, got["img"])
    print(f"saved {out}  {got['img'].shape}")
else:
    print(f"{topic} 没有收到图像（仿真在跑吗？节点在跑吗？）")

rclpy.shutdown()
