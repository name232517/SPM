-- 教学工作量管理系统 数据库结构
-- 首次运行由 db.py 自动执行，重复执行安全（IF NOT EXISTS）

CREATE TABLE IF NOT EXISTS teacher (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT    NOT NULL UNIQUE,          -- 工号
    name        TEXT    NOT NULL,                 -- 姓名
    title       TEXT    NOT NULL DEFAULT '',      -- 职称
    department  TEXT    NOT NULL DEFAULT '',      -- 所属院系
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS course (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT    NOT NULL UNIQUE,          -- 课程代码
    name        TEXT    NOT NULL,                 -- 课程名称
    credit      REAL    NOT NULL DEFAULT 0,       -- 学分
    hours       INTEGER NOT NULL DEFAULT 0,       -- 计划总学时
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS workload (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_id  INTEGER NOT NULL REFERENCES teacher (id),
    course_id   INTEGER NOT NULL REFERENCES course (id),
    semester    TEXT    NOT NULL,                 -- 学期，如 2026-2027-1
    class_name  TEXT    NOT NULL DEFAULT '',      -- 授课班级
    teach_hours REAL    NOT NULL,                 -- 实际授课学时
    coefficient REAL    NOT NULL DEFAULT 1.0,     -- 工作量系数
    note        TEXT    NOT NULL DEFAULT '',      -- 备注
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_workload_teacher  ON workload (teacher_id);
CREATE INDEX IF NOT EXISTS idx_workload_course   ON workload (course_id);
CREATE INDEX IF NOT EXISTS idx_workload_semester ON workload (semester);
