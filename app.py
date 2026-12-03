"""教学工作量管理系统 —— 程序入口与路由。

零第三方依赖：http.server 提供 Web 服务，sqlite3 负责数据持久化。
启动方式：python app.py [端口]，默认 http://127.0.0.1:8000
"""

from __future__ import annotations

import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

import config
import db
import repository as repo
import views


# ---------------------------------------------------------------- 控制流

class Redirect(Exception):
    """保存成功后跳转（Post-Redirect-Get），避免刷新导致重复提交。"""

    def __init__(self, location: str):
        super().__init__(location)
        self.location = location


class HttpError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


# ---------------------------------------------------------------- 参数处理

def _to_float(value, default=None):
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return default


def _to_int(value, default=None):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def _default_semester() -> str:
    return config.SEMESTERS[2] if len(config.SEMESTERS) > 2 else (config.SEMESTERS[0] if config.SEMESTERS else "")


# ---------------------------------------------------------------- 首页

def home(query, form):
    return views.home_page(repo.summary(), repo.list_workloads(limit=5)), 200


# ---------------------------------------------------------------- 教师

def _teacher_data(form: dict, teacher_id: int | None = None):
    data = {
        "code": (form.get("code") or "").strip(),
        "name": (form.get("name") or "").strip(),
        "title": (form.get("title") or "").strip(),
        "department": (form.get("department") or "").strip(),
    }
    errors = []
    if not data["code"]:
        errors.append("请填写工号")
    if not data["name"]:
        errors.append("请填写姓名")
    if not data["department"]:
        errors.append("请填写所属院系")
    if data["code"] and repo.teacher_code_exists(data["code"], teacher_id):
        errors.append(f'工号 {data["code"]} 已存在')
    return data, errors


def teacher_list(query, form):
    keyword = (query.get("q") or "").strip()
    return views.teacher_list_page(
        repo.list_teachers(keyword), keyword,
        message=query.get("msg", ""), error=query.get("error", ""),
    ), 200


def teacher_new(query, form):
    return views.teacher_form_page({"title": ""}, [], True), 200


def teacher_create(query, form):
    data, errors = _teacher_data(form)
    if errors:
        return views.teacher_form_page(data, errors, True), 400
    repo.create_teacher(**data)
    raise Redirect("/teachers?msg=" + quote("教师信息已保存"))


def teacher_edit(query, form, teacher_id):
    teacher = repo.get_teacher(int(teacher_id))
    if not teacher:
        raise HttpError(404, "教师不存在")
    return views.teacher_form_page(teacher, [], False), 200


def teacher_update(query, form, teacher_id):
    tid = int(teacher_id)
    if not repo.get_teacher(tid):
        raise HttpError(404, "教师不存在")
    data, errors = _teacher_data(form, tid)
    if errors:
        data["id"] = tid
        return views.teacher_form_page(data, errors, False), 400
    repo.update_teacher(tid, data["code"], data["name"], data["title"], data["department"])
    raise Redirect("/teachers?msg=" + quote("教师信息已更新"))


def teacher_delete(query, form, teacher_id):
    try:
        repo.delete_teacher(int(teacher_id))
    except ValueError as exc:
        raise Redirect("/teachers?error=" + quote(str(exc)))
    raise Redirect("/teachers?msg=" + quote("教师已删除"))


# ---------------------------------------------------------------- 课程

def _course_data(form: dict, course_id: int | None = None):
    data = {
        "code": (form.get("code") or "").strip(),
        "name": (form.get("name") or "").strip(),
        "credit": (form.get("credit") or "").strip(),
        "hours": (form.get("hours") or "").strip(),
    }
    errors = []
    if not data["code"]:
        errors.append("请填写课程代码")
    if not data["name"]:
        errors.append("请填写课程名称")
    if data["code"] and repo.course_code_exists(data["code"], course_id):
        errors.append(f'课程代码 {data["code"]} 已存在')
    if data["credit"] and (_to_float(data["credit"]) is None or _to_float(data["credit"]) < 0):
        errors.append("学分必须是不小于 0 的数字")
    if data["hours"] and (_to_int(data["hours"]) is None or _to_int(data["hours"]) < 0):
        errors.append("计划学时必须是不小于 0 的整数")
    return data, errors


def course_list(query, form):
    keyword = (query.get("q") or "").strip()
    return views.course_list_page(
        repo.list_courses(keyword), keyword,
        message=query.get("msg", ""), error=query.get("error", ""),
    ), 200


def course_new(query, form):
    return views.course_form_page({}, [], True), 200


def course_create(query, form):
    data, errors = _course_data(form)
    if errors:
        return views.course_form_page(data, errors, True), 400
    repo.create_course(data["code"], data["name"],
                       _to_float(data["credit"], 0) or 0, _to_int(data["hours"], 0) or 0)
    raise Redirect("/courses?msg=" + quote("课程信息已保存"))


def course_edit(query, form, course_id):
    course = repo.get_course(int(course_id))
    if not course:
        raise HttpError(404, "课程不存在")
    return views.course_form_page(course, [], False), 200


def course_update(query, form, course_id):
    cid = int(course_id)
    if not repo.get_course(cid):
        raise HttpError(404, "课程不存在")
    data, errors = _course_data(form, cid)
    if errors:
        data["id"] = cid
        return views.course_form_page(data, errors, False), 400
    repo.update_course(cid, data["code"], data["name"],
                       _to_float(data["credit"], 0) or 0, _to_int(data["hours"], 0) or 0)
    raise Redirect("/courses?msg=" + quote("课程信息已更新"))


def course_delete(query, form, course_id):
    try:
        repo.delete_course(int(course_id))
    except ValueError as exc:
        raise Redirect("/courses?error=" + quote(str(exc)))
    raise Redirect("/courses?msg=" + quote("课程已删除"))


# ---------------------------------------------------------------- 教学工作量

def _workload_data(form: dict):
    data = {
        "teacher_id": _to_int(form.get("teacher_id"), 0),
        "course_id": _to_int(form.get("course_id"), 0),
        "semester": (form.get("semester") or "").strip(),
        "class_name": (form.get("class_name") or "").strip(),
        "teach_hours": (form.get("teach_hours") or "").strip(),
        "coefficient": (form.get("coefficient") or "").strip(),
        "note": (form.get("note") or "").strip(),
    }
    errors = []
    if not data["teacher_id"] or not repo.get_teacher(data["teacher_id"]):
        errors.append("请选择有效的教师")
    if not data["course_id"] or not repo.get_course(data["course_id"]):
        errors.append("请选择有效的课程")
    if not data["semester"]:
        errors.append("请选择学期")
    hours = _to_float(data["teach_hours"])
    if hours is None or hours <= 0:
        errors.append("授课学时必须为大于 0 的数字")
    coefficient = _to_float(data["coefficient"])
    if coefficient is None or coefficient <= 0:
        errors.append("工作量系数必须为大于 0 的数字")
    return data, errors


def workload_list(query, form):
    teacher_id = _to_int(query.get("teacher_id"), 0) or 0
    course_id = _to_int(query.get("course_id"), 0) or 0
    semester = (query.get("semester") or "").strip()
    rows = repo.list_workloads(teacher_id or None, semester or None, course_id or None)
    filters = {"teacher_id": teacher_id, "course_id": course_id, "semester": semester}
    return views.workload_list_page(
        rows, filters, repo.list_teachers(), repo.list_courses(),
        message=query.get("msg", ""), error=query.get("error", ""),
    ), 200


def workload_new(query, form):
    teachers, courses = repo.list_teachers(), repo.list_courses()
    if not teachers or not courses:
        raise Redirect("/workloads?error=" + quote("请先在“教师信息”“课程信息”中维护基础数据"))
    data = {
        "teacher_id": teachers[0]["id"],
        "course_id": courses[0]["id"],
        "semester": _default_semester(),
        "class_name": "",
        "teach_hours": "",
        "coefficient": 1.0,
        "note": "",
    }
    return views.workload_form_page(data, [], teachers, courses, True), 200


def workload_create(query, form):
    teachers, courses = repo.list_teachers(), repo.list_courses()
    data, errors = _workload_data(form)
    if errors:
        return views.workload_form_page(data, errors, teachers, courses, True), 400
    repo.create_workload(data["teacher_id"], data["course_id"], data["semester"],
                         data["class_name"], _to_float(data["teach_hours"], 0),
                         _to_float(data["coefficient"], 1), data["note"])
    raise Redirect("/workloads?msg=" + quote("工作量记录已保存"))


def workload_edit(query, form, workload_id):
    record = repo.get_workload(int(workload_id))
    if not record:
        raise HttpError(404, "工作量记录不存在")
    return views.workload_form_page(record, [], repo.list_teachers(), repo.list_courses(), False), 200


def workload_update(query, form, workload_id):
    wid = int(workload_id)
    if not repo.get_workload(wid):
        raise HttpError(404, "工作量记录不存在")
    data, errors = _workload_data(form)
    teachers, courses = repo.list_teachers(), repo.list_courses()
    if errors:
        data["id"] = wid
        return views.workload_form_page(data, errors, teachers, courses, False), 400
    repo.update_workload(wid, data["teacher_id"], data["course_id"], data["semester"],
                         data["class_name"], _to_float(data["teach_hours"], 0),
                         _to_float(data["coefficient"], 1), data["note"])
    raise Redirect("/workloads?msg=" + quote("工作量记录已更新"))


def workload_delete(query, form, workload_id):
    repo.delete_workload(int(workload_id))
    raise Redirect("/workloads?msg=" + quote("工作量记录已删除"))


# ---------------------------------------------------------------- 统计

def stats(query, form):
    semester = (query.get("semester") or "").strip()
    condition = semester or None
    data = {
        "by_teacher": repo.stats_by_teacher(condition),
        "by_course": repo.stats_by_course(condition),
        "by_semester": repo.stats_by_semester(),
    }
    return views.stats_page(data, semester, repo.summary(condition)), 200


# ---------------------------------------------------------------- 路由表

ROUTES = [
    ("GET", r"^/$", home),

    ("GET", r"^/teachers$", teacher_list),
    ("GET", r"^/teachers/new$", teacher_new),
    ("POST", r"^/teachers/new$", teacher_create),
    ("GET", r"^/teachers/(\d+)/edit$", teacher_edit),
    ("POST", r"^/teachers/(\d+)/edit$", teacher_update),
    ("POST", r"^/teachers/(\d+)/delete$", teacher_delete),

    ("GET", r"^/courses$", course_list),
    ("GET", r"^/courses/new$", course_new),
    ("POST", r"^/courses/new$", course_create),
    ("GET", r"^/courses/(\d+)/edit$", course_edit),
    ("POST", r"^/courses/(\d+)/edit$", course_update),
    ("POST", r"^/courses/(\d+)/delete$", course_delete),

    ("GET", r"^/workloads$", workload_list),
    ("GET", r"^/workloads/new$", workload_new),
    ("POST", r"^/workloads/new$", workload_create),
    ("GET", r"^/workloads/(\d+)/edit$", workload_edit),
    ("POST", r"^/workloads/(\d+)/edit$", workload_update),
    ("POST", r"^/workloads/(\d+)/delete$", workload_delete),

    ("GET", r"^/stats$", stats),
]


# ---------------------------------------------------------------- HTTP 处理

class App(BaseHTTPRequestHandler):
    server_version = "WorkloadSystem/1.0"
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        self._dispatch("GET")

    # HEAD 复用 GET 的路由，仅在发送阶段省略响应体
    def do_HEAD(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def _dispatch(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}

        form: dict[str, str] = {}
        if method == "POST":
            length = _to_int(self.headers.get("Content-Length"), 0) or 0
            try:
                raw = self.rfile.read(length).decode("utf-8") if length else ""
            except UnicodeDecodeError:
                # 请求体不是合法 UTF-8：给出明确响应，避免直接断开连接
                return self._html(views.error_page(400, "请求内容不是合法的 UTF-8 编码，请通过页面表单提交"), 400)
            form = {k: v[0] for k, v in parse_qs(raw, keep_blank_values=True).items()}

        if path.startswith("/static/"):
            return self._serve_static(path)
        if path == "/favicon.ico":
            return self._send(b"", 204, "text/plain")

        for route_method, pattern, handler in ROUTES:
            if route_method != method:
                continue
            match = re.match(pattern, path)
            if not match:
                continue
            try:
                html, status = handler(query, form, *match.groups())
            except Redirect as jump:
                return self._redirect(jump.location)
            except HttpError as exc:
                return self._html(views.error_page(exc.code, exc.message), exc.code)
            except Exception as exc:  # 兜底：单个请求异常不影响服务运行
                self.log_error("处理 %s 时出错: %s", path, exc)
                return self._html(views.error_page(500, "服务器内部错误，请查看控制台日志"), 500)
            return self._html(html, status)

        self._html(views.error_page(404, f"页面不存在：{path}"), 404)

    def _serve_static(self, path: str) -> None:
        rel = path[len("/static/"):]
        if not rel or ".." in rel:
            return self._send(b"", 404, "text/plain")
        full = os.path.join(config.STATIC_DIR, rel.replace("/", os.sep))
        if not os.path.isfile(full):
            return self._send(b"", 404, "text/plain")
        ctype = "text/css; charset=utf-8" if full.endswith(".css") else "application/octet-stream"
        with open(full, "rb") as fp:
            self._send(fp.read(), 200, ctype)

    def _html(self, html: str, status: int = 200) -> None:
        self._send(html.encode("utf-8"), status, "text/html; charset=utf-8")

    def _redirect(self, location: str) -> None:
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send(self, data: bytes, status: int, ctype: str) -> None:
        self.send_response(status)
        if status != 204:
            self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data and self.command != "HEAD":
            self.wfile.write(data)

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("  [%s] %s\n" % (self.log_date_time_string(), fmt % args))


class Server(ThreadingHTTPServer):
    """线程化 HTTP 服务。

    daemon_threads：浏览器保持的长连接不会阻塞 Ctrl+C 退出；
    allow_reuse_address：Unix 下避免重启时端口 TIME_WAIT 占用；
    Windows 下 SO_REUSEADDR 反而允许重复绑定同一端口，必须关闭，
    否则端口被占用时不会报错，而是两个进程同时监听，行为不可预期。
    """

    daemon_threads = True
    allow_reuse_address = os.name != "nt"


def main() -> None:
    port = _to_int(sys.argv[1], config.PORT) if len(sys.argv) > 1 else config.PORT
    is_new = db.init_db()
    try:
        server = Server((config.HOST, port), App)
    except OSError:
        print(f"启动失败：{config.HOST}:{port} 无法监听，端口可能已被占用。")
        print(f"请换一个端口重试，例如：python app.py {port + 1}")
        sys.exit(1)
    print("=" * 56)
    print("  教学工作量管理系统")
    print(f"  数据库：{config.DB_PATH}" + ("（首次运行，已导入示例数据）" if is_new else ""))
    print(f"  访问地址：http://{config.HOST}:{port}")
    print("  按 Ctrl+C 停止服务")
    print("=" * 56)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
