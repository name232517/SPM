"""全局配置：路径、服务参数与业务字典。

所有可调参数集中在此，避免散落在业务代码中。
"""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "workload.db")
STATIC_DIR = os.path.join(BASE_DIR, "static")

# 服务监听地址：默认只监听本机，避免在实验室内网暴露
HOST = "127.0.0.1"
PORT = 8000

# 学期候选值（录入时可从下拉框选择，也可在数据库中直接扩展）
SEMESTERS = [
    "2025-2026-1",
    "2025-2026-2",
    "2026-2027-1",
    "2026-2027-2",
]

# 职称候选值
TITLES = ["教授", "副教授", "讲师", "助教", "其他"]
