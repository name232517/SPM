"""数据库连接与初始化。

使用 SQLite 单文件数据库，无需安装任何数据库服务。
首次运行自动建表并导入示例数据，之后数据持久保存在 data/workload.db。
"""

import os
import sqlite3

import config


def get_conn() -> sqlite3.Connection:
    """打开数据库连接，返回可按列名取值的 Row 对象。"""
    os.makedirs(config.DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _read_sql(filename: str) -> str:
    with open(os.path.join(config.BASE_DIR, filename), encoding="utf-8") as fp:
        return fp.read()


def init_db() -> bool:
    """建表并在空库时导入示例数据，返回是否为新库。"""
    is_new = not os.path.exists(config.DB_PATH)
    conn = get_conn()
    try:
        conn.executescript(_read_sql("schema.sql"))
        count = conn.execute("SELECT COUNT(*) FROM teacher").fetchone()[0]
        if count == 0:
            conn.executescript(_read_sql("seed.sql"))
    finally:
        conn.close()
    return is_new
