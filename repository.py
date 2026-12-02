"""数据访问层。

所有 SQL 集中在本模块，页面层与路由层不直接拼 SQL，
便于后续变更（例如换成 MySQL）时只改这一处。

工作量计算规则：折算工作量 = 授课学时 x 工作量系数。
"""

import db


# ---------------------------------------------------------------- 基础工具

def _query(sql: str, params=()) -> list[dict]:
    conn = db.get_conn()
    try:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def _execute(sql: str, params=(), want_id: bool = False):
    conn = db.get_conn()
    try:
        with conn:
            cursor = conn.execute(sql, params)
            return cursor.lastrowid if want_id else cursor.rowcount
    finally:
        conn.close()


# ---------------------------------------------------------------- 教师信息

def list_teachers(keyword: str = "") -> list[dict]:
    sql = """
        SELECT t.*,
               (SELECT COUNT(*) FROM workload w WHERE w.teacher_id = t.id) AS record_count
        FROM teacher t
    """
    params: list = []
    if keyword:
        sql += " WHERE t.code LIKE ? OR t.name LIKE ? OR t.department LIKE ?"
        like = f"%{keyword}%"
        params = [like, like, like]
    sql += " ORDER BY t.code"
    return _query(sql, params)


def get_teacher(teacher_id: int) -> dict | None:
    rows = _query("SELECT * FROM teacher WHERE id = ?", (teacher_id,))
    return rows[0] if rows else None


def teacher_code_exists(code: str, exclude_id: int | None = None) -> bool:
    sql = "SELECT COUNT(*) AS n FROM teacher WHERE code = ?"
    params: list = [code]
    if exclude_id is not None:
        sql += " AND id <> ?"
        params.append(exclude_id)
    return _query(sql, params)[0]["n"] > 0


def create_teacher(code: str, name: str, title: str, department: str) -> int:
    return _execute(
        "INSERT INTO teacher (code, name, title, department) VALUES (?, ?, ?, ?)",
        (code, name, title, department),
        want_id=True,
    )


def update_teacher(teacher_id: int, code: str, name: str, title: str, department: str) -> int:
    return _execute(
        "UPDATE teacher SET code = ?, name = ?, title = ?, department = ? WHERE id = ?",
        (code, name, title, department, teacher_id),
    )


def delete_teacher(teacher_id: int) -> None:
    """删除教师；若已存在工作量记录则拒绝删除，保证数据一致性。"""
    used = _query("SELECT COUNT(*) AS n FROM workload WHERE teacher_id = ?", (teacher_id,))[0]["n"]
    if used:
        raise ValueError(f"该教师已被 {used} 条工作量记录引用，请先删除相关记录")
    _execute("DELETE FROM teacher WHERE id = ?", (teacher_id,))


# ---------------------------------------------------------------- 课程信息

def list_courses(keyword: str = "") -> list[dict]:
    sql = """
        SELECT c.*,
               (SELECT COUNT(*) FROM workload w WHERE w.course_id = c.id) AS record_count
        FROM course c
    """
    params: list = []
    if keyword:
        sql += " WHERE c.code LIKE ? OR c.name LIKE ?"
        like = f"%{keyword}%"
        params = [like, like]
    sql += " ORDER BY c.code"
    return _query(sql, params)


def get_course(course_id: int) -> dict | None:
    rows = _query("SELECT * FROM course WHERE id = ?", (course_id,))
    return rows[0] if rows else None


def course_code_exists(code: str, exclude_id: int | None = None) -> bool:
    sql = "SELECT COUNT(*) AS n FROM course WHERE code = ?"
    params: list = [code]
    if exclude_id is not None:
        sql += " AND id <> ?"
        params.append(exclude_id)
    return _query(sql, params)[0]["n"] > 0


def create_course(code: str, name: str, credit: float, hours: int) -> int:
    return _execute(
        "INSERT INTO course (code, name, credit, hours) VALUES (?, ?, ?, ?)",
        (code, name, credit, hours),
        want_id=True,
    )


def update_course(course_id: int, code: str, name: str, credit: float, hours: int) -> int:
    return _execute(
        "UPDATE course SET code = ?, name = ?, credit = ?, hours = ? WHERE id = ?",
        (code, name, credit, hours, course_id),
    )


def delete_course(course_id: int) -> None:
    used = _query("SELECT COUNT(*) AS n FROM workload WHERE course_id = ?", (course_id,))[0]["n"]
    if used:
        raise ValueError(f"该课程已被 {used} 条工作量记录引用，请先删除相关记录")
    _execute("DELETE FROM course WHERE id = ?", (course_id,))


# ---------------------------------------------------------------- 教学工作量

_WORKLOAD_SELECT = """
    SELECT w.id, w.semester, w.class_name, w.teach_hours, w.coefficient, w.note,
           w.created_at, w.updated_at,
           w.teach_hours * w.coefficient AS workload,
           t.id AS teacher_id, t.code AS teacher_code, t.name AS teacher_name,
           c.id AS course_id, c.code AS course_code, c.name AS course_name
    FROM workload w
    JOIN teacher t ON t.id = w.teacher_id
    JOIN course  c ON c.id = w.course_id
"""


def list_workloads(teacher_id=None, semester=None, course_id=None, limit=None) -> list[dict]:
    """按教师 / 学期 / 课程组合查询工作量记录。"""
    where, params = [], []
    if teacher_id:
        where.append("w.teacher_id = ?")
        params.append(teacher_id)
    if semester:
        where.append("w.semester = ?")
        params.append(semester)
    if course_id:
        where.append("w.course_id = ?")
        params.append(course_id)

    sql = _WORKLOAD_SELECT
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY w.semester DESC, t.code, c.code"
    if limit:
        sql += f" LIMIT {int(limit)}"
    return _query(sql, params)


def get_workload(workload_id: int) -> dict | None:
    rows = _query(_WORKLOAD_SELECT + " WHERE w.id = ?", (workload_id,))
    return rows[0] if rows else None


def create_workload(teacher_id: int, course_id: int, semester: str, class_name: str,
                    teach_hours: float, coefficient: float, note: str) -> int:
    return _execute(
        """INSERT INTO workload
               (teacher_id, course_id, semester, class_name, teach_hours, coefficient, note)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (teacher_id, course_id, semester, class_name, teach_hours, coefficient, note),
        want_id=True,
    )


def update_workload(workload_id: int, teacher_id: int, course_id: int, semester: str,
                    class_name: str, teach_hours: float, coefficient: float, note: str) -> int:
    return _execute(
        """UPDATE workload
              SET teacher_id = ?, course_id = ?, semester = ?, class_name = ?,
                  teach_hours = ?, coefficient = ?, note = ?,
                  updated_at = datetime('now', 'localtime')
            WHERE id = ?""",
        (teacher_id, course_id, semester, class_name, teach_hours, coefficient, note, workload_id),
    )


def delete_workload(workload_id: int) -> int:
    return _execute("DELETE FROM workload WHERE id = ?", (workload_id,))


# ---------------------------------------------------------------- 查询与统计

def _semester_filter(semester: str | None):
    if semester:
        return " WHERE w.semester = ?", [semester]
    return "", []


def summary(semester: str | None = None) -> dict:
    """整体汇总：记录数、总学时、总工作量。"""
    where, params = _semester_filter(semester)
    row = _query(
        f"""SELECT COUNT(*) AS record_count,
                   COALESCE(SUM(w.teach_hours), 0) AS hours,
                   COALESCE(SUM(w.teach_hours * w.coefficient), 0) AS workload
              FROM workload w{where}""",
        params,
    )[0]
    return {
        "teacher_count": _query("SELECT COUNT(*) AS n FROM teacher")[0]["n"],
        "course_count": _query("SELECT COUNT(*) AS n FROM course")[0]["n"],
        "record_count": row["record_count"],
        "hours": row["hours"],
        "workload": row["workload"],
    }


def stats_by_teacher(semester: str | None = None) -> list[dict]:
    where, params = _semester_filter(semester)
    return _query(
        f"""SELECT t.code, t.name, t.title, t.department,
                   COUNT(w.id) AS record_count,
                   SUM(w.teach_hours) AS hours,
                   SUM(w.teach_hours * w.coefficient) AS workload
              FROM workload w
              JOIN teacher t ON t.id = w.teacher_id{where}
             GROUP BY w.teacher_id
             ORDER BY workload DESC""",
        params,
    )


def stats_by_course(semester: str | None = None) -> list[dict]:
    where, params = _semester_filter(semester)
    return _query(
        f"""SELECT c.code, c.name, c.credit,
                   COUNT(w.id) AS record_count,
                   SUM(w.teach_hours) AS hours,
                   SUM(w.teach_hours * w.coefficient) AS workload
              FROM workload w
              JOIN course c ON c.id = w.course_id{where}
             GROUP BY w.course_id
             ORDER BY workload DESC""",
        params,
    )


def stats_by_semester() -> list[dict]:
    return _query(
        """SELECT w.semester,
                  COUNT(w.id) AS record_count,
                  COUNT(DISTINCT w.teacher_id) AS teacher_count,
                  SUM(w.teach_hours) AS hours,
                  SUM(w.teach_hours * w.coefficient) AS workload
             FROM workload w
            GROUP BY w.semester
            ORDER BY w.semester DESC"""
    )
