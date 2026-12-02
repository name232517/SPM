"""页面渲染层。

不使用模板引擎，用普通字符串拼装 HTML，因此项目零第三方依赖；
所有用户输入统一经 esc() 转义，避免特殊字符破坏页面。
"""

import html

from config import SEMESTERS, TITLES

NAV = [
    ("/", "首页"),
    ("/teachers", "教师信息"),
    ("/courses", "课程信息"),
    ("/workloads", "工作量录入"),
    ("/stats", "统计汇总"),
]


# ---------------------------------------------------------------- 小工具

def esc(value) -> str:
    return html.escape("" if value is None else str(value))


def num(value) -> str:
    """12.0 显示为 12，12.5 保持 12.5。"""
    if value in (None, ""):
        return "0"
    value = float(value)
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text or "0"


def layout(title: str, body: str, active: str = "/", message: str = "", error: str = "") -> str:
    links = "".join(
        f'<a class="nav-link{" active" if href == active else ""}" href="{href}">{label}</a>'
        for href, label in NAV
    )
    banner = ""
    if message:
        banner += f'<div class="banner ok">{esc(message)}</div>'
    if error:
        banner += f'<div class="banner err">{esc(error)}</div>'
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · 教学工作量管理系统</title>
<link rel="stylesheet" href="/static/style.css">
</head>
<body>
<header class="topbar">
  <div class="wrap bar">
    <div class="brand"><span class="logo">W</span>教学工作量管理系统</div>
    <nav>{links}</nav>
  </div>
</header>
<main class="wrap">
{banner}
{body}
</main>
<footer class="foot">软件项目管理课程实验 · 教学工作量管理系统 v1.0</footer>
</body>
</html>"""


def errors_box(errors: list[str]) -> str:
    if not errors:
        return ""
    items = "".join(f"<li>{esc(e)}</li>" for e in errors)
    return f'<div class="banner err"><ul>{items}</ul></div>'


def table(headers: list[str], rows: list[list[str]], footer: list[str] | None = None,
          empty: str = "暂无数据") -> str:
    if not rows:
        return f'<div class="empty">{esc(empty)}</div>'
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    foot = ""
    if footer:
        foot = "<tfoot><tr>" + "".join(f"<td>{c}</td>" for c in footer) + "</tr></tfoot>"
    return (f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead>'
            f"<tbody>{body}</tbody>{foot}</table></div>")


def text_input(name: str, value="", type_: str = "text", required: bool = False,
               placeholder: str = "", step: str | None = None) -> str:
    extra = ""
    if step:
        extra += f' step="{step}"'
    if required:
        extra += " required"
    hint = f' placeholder="{esc(placeholder)}"' if placeholder else ""
    return f'<input type="{type_}" name="{name}" value="{esc(value)}"{hint}{extra}>'


def select(name: str, options: list[tuple], selected="") -> str:
    opts = "".join(
        f'<option value="{esc(v)}"{" selected" if str(v) == str(selected) else ""}>{esc(label)}</option>'
        for v, label in options
    )
    return f'<select name="{name}">{opts}</select>'


def field(label: str, control: str, hint: str = "") -> str:
    tip = f"<small>{esc(hint)}</small>" if hint else ""
    return f'<label class="field"><span>{esc(label)}</span>{control}{tip}</label>'


def page_head(title: str, desc: str, actions: str = "") -> str:
    return (f'<div class="page-head"><div><h1>{esc(title)}</h1>'
            f'<p class="muted">{esc(desc)}</p></div><div class="actions">{actions}</div></div>')


# ---------------------------------------------------------------- 首页

def home_page(summary: dict, recent: list[dict]) -> str:
    cards = [
        ("教师", summary["teacher_count"], "人", "/teachers"),
        ("课程", summary["course_count"], "门", "/courses"),
        ("工作量记录", summary["record_count"], "条", "/workloads"),
        ("折算总工作量", num(summary["workload"]), "学时", "/stats"),
    ]
    card_html = "".join(
        f'<a class="stat" href="{href}"><span class="stat-label">{label}</span>'
        f'<strong>{num(value)}</strong><span class="unit">{unit}</span></a>'
        for label, value, unit, href in cards
    )
    rows = [
        [esc(r["teacher_name"]), esc(r["course_name"]), esc(r["semester"]),
         esc(r["class_name"]), num(r["teach_hours"]), num(r["workload"])]
        for r in recent
    ]
    body = f"""
{page_head("数据概览", "教学工作量管理系统 · 教师与课程信息、工作量录入、查询统计",
           '<a class="btn primary" href="/workloads/new">录入工作量</a>')}
<div class="stats">{card_html}</div>
<div class="card">
  <div class="card-head"><h2>最近录入</h2><a class="link" href="/workloads">查看全部</a></div>
  {table(["教师", "课程", "学期", "班级", "授课学时", "折算工作量"], rows, empty="还没有工作量记录")}
</div>
<div class="card">
  <div class="card-head"><h2>功能入口</h2></div>
  <div class="quick">
    <a class="quick-item" href="/teachers"><b>教师信息维护</b><span>新增、修改、删除教师档案</span></a>
    <a class="quick-item" href="/courses"><b>课程信息维护</b><span>维护课程代码、学分与计划学时</span></a>
    <a class="quick-item" href="/workloads"><b>工作量查询</b><span>按教师、学期、课程组合筛选</span></a>
    <a class="quick-item" href="/stats"><b>统计汇总</b><span>按教师 / 学期 / 课程汇总工作量</span></a>
  </div>
</div>
"""
    return layout("首页", body)


# ---------------------------------------------------------------- 教师

def teacher_list_page(teachers: list[dict], keyword: str, message: str = "", error: str = "") -> str:
    rows = []
    for t in teachers:
        rows.append([
            esc(t["code"]), esc(t["name"]), esc(t["title"]), esc(t["department"]),
            f'<span class="badge">{t["record_count"]}</span>',
            f'<a class="btn sm" href="/teachers/{t["id"]}/edit">编辑</a>'
            f'<form method="post" action="/teachers/{t["id"]}/delete" class="inline" '
            f'onsubmit="return confirm(\'确认删除该教师？\')">'
            f'<button class="btn sm danger" type="submit">删除</button></form>',
        ])
    toolbar = f"""
<form class="toolbar" method="get" action="/teachers">
  <input type="text" name="q" value="{esc(keyword)}" placeholder="按工号 / 姓名 / 院系搜索">
  <button class="btn" type="submit">搜索</button>
  <a class="btn ghost" href="/teachers">重置</a>
  <span class="spacer"></span>
  <a class="btn primary" href="/teachers/new">新增教师</a>
</form>"""
    body = f"""
{page_head("教师信息", "维护教师档案，记录其教学工作量归属")}
{toolbar}
<div class="card">
{table(["工号", "姓名", "职称", "所属院系", "工作量记录", "操作"], rows, empty="没有匹配的教师")}
</div>
"""
    return layout("教师信息", body, active="/teachers", message=message, error=error)


def teacher_form_page(data: dict, errors: list[str], is_new: bool) -> str:
    title = "新增教师" if is_new else "编辑教师"
    action = "/teachers/new" if is_new else f'/teachers/{data["id"]}/edit'
    title_options = [(t, t) for t in TITLES]
    body = f"""
{page_head(title, "工号唯一，用于唯一标识一位教师")}
{errors_box(errors)}
<div class="card form-card">
<form method="post" action="{action}" class="form">
  {field("工号 *", text_input("code", data.get("code", ""), required=True, placeholder="如 T005"))}
  {field("姓名 *", text_input("name", data.get("name", ""), required=True, placeholder="如 陈晨"))}
  {field("职称", select("title", title_options, data.get("title", "")))}
  {field("所属院系 *", text_input("department", data.get("department", ""), required=True, placeholder="如 计算机学院"))}
  <div class="form-actions">
    <button class="btn primary" type="submit">保存</button>
    <a class="btn ghost" href="/teachers">取消</a>
  </div>
</form>
</div>
"""
    return layout(title, body, active="/teachers")


# ---------------------------------------------------------------- 课程

def course_list_page(courses: list[dict], keyword: str, message: str = "", error: str = "") -> str:
    rows = []
    for c in courses:
        rows.append([
            esc(c["code"]), esc(c["name"]), num(c["credit"]), esc(c["hours"]),
            f'<span class="badge">{c["record_count"]}</span>',
            f'<a class="btn sm" href="/courses/{c["id"]}/edit">编辑</a>'
            f'<form method="post" action="/courses/{c["id"]}/delete" class="inline" '
            f'onsubmit="return confirm(\'确认删除该课程？\')">'
            f'<button class="btn sm danger" type="submit">删除</button></form>',
        ])
    toolbar = f"""
<form class="toolbar" method="get" action="/courses">
  <input type="text" name="q" value="{esc(keyword)}" placeholder="按课程代码 / 名称搜索">
  <button class="btn" type="submit">搜索</button>
  <a class="btn ghost" href="/courses">重置</a>
  <span class="spacer"></span>
  <a class="btn primary" href="/courses/new">新增课程</a>
</form>"""
    body = f"""
{page_head("课程信息", "维护课程代码、学分与计划学时")}
{toolbar}
<div class="card">
{table(["课程代码", "课程名称", "学分", "计划学时", "工作量记录", "操作"], rows, empty="没有匹配的课程")}
</div>
"""
    return layout("课程信息", body, active="/courses", message=message, error=error)


def course_form_page(data: dict, errors: list[str], is_new: bool) -> str:
    title = "新增课程" if is_new else "编辑课程"
    action = "/courses/new" if is_new else f'/courses/{data["id"]}/edit'
    body = f"""
{page_head(title, "课程代码唯一；计划学时为课程大纲规定学时")}
{errors_box(errors)}
<div class="card form-card">
<form method="post" action="{action}" class="form">
  {field("课程代码 *", text_input("code", data.get("code", ""), required=True, placeholder="如 CS320"))}
  {field("课程名称 *", text_input("name", data.get("name", ""), required=True, placeholder="如 数据库原理"))}
  {field("学分", text_input("credit", data.get("credit", ""), type_="number", step="0.5"))}
  {field("计划学时", text_input("hours", data.get("hours", ""), type_="number", step="1"))}
  <div class="form-actions">
    <button class="btn primary" type="submit">保存</button>
    <a class="btn ghost" href="/courses">取消</a>
  </div>
</form>
</div>
"""
    return layout(title, body, active="/courses")


# ---------------------------------------------------------------- 工作量

def workload_list_page(rows: list[dict], filters: dict, teachers: list[dict],
                       courses: list[dict], message: str = "", error: str = "") -> str:
    teacher_options = [(0, "全部教师")] + [(t["id"], f'{t["code"]} {t["name"]}') for t in teachers]
    course_options = [(0, "全部课程")] + [(c["id"], f'{c["code"]} {c["name"]}') for c in courses]
    semester_options = [("", "全部学期")] + [(s, s) for s in SEMESTERS]

    table_rows = []
    total_hours = total_workload = 0.0
    for r in rows:
        total_hours += r["teach_hours"]
        total_workload += r["workload"]
        table_rows.append([
            f'{esc(r["teacher_code"])} {esc(r["teacher_name"])}',
            esc(r["course_name"]), esc(r["semester"]), esc(r["class_name"]),
            num(r["teach_hours"]), num(r["coefficient"]),
            f'<b>{num(r["workload"])}</b>', esc(r["note"]),
            f'<a class="btn sm" href="/workloads/{r["id"]}/edit">编辑</a>'
            f'<form method="post" action="/workloads/{r["id"]}/delete" class="inline" '
            f'onsubmit="return confirm(\'确认删除该条工作量记录？\')">'
            f'<button class="btn sm danger" type="submit">删除</button></form>',
        ])
    footer = ["合计", "", "", f"{len(rows)} 条", num(total_hours), "", num(total_workload), "", ""]

    toolbar = f"""
<form class="toolbar" method="get" action="/workloads">
  {select("teacher_id", teacher_options, filters.get("teacher_id", 0))}
  {select("course_id", course_options, filters.get("course_id", 0))}
  {select("semester", semester_options, filters.get("semester", ""))}
  <button class="btn" type="submit">查询</button>
  <a class="btn ghost" href="/workloads">重置</a>
  <span class="spacer"></span>
  <a class="btn primary" href="/workloads/new">录入工作量</a>
</form>"""
    body = f"""
{page_head("教学工作量", "按教师 / 学期 / 课程组合查询；折算工作量 = 授课学时 x 系数")}
{toolbar}
<div class="card">
{table(["教师", "课程", "学期", "授课班级", "授课学时", "系数", "折算工作量", "备注", "操作"],
       table_rows, footer, empty="没有符合条件的工作量记录")}
</div>
"""
    return layout("教学工作量", body, active="/workloads", message=message, error=error)


def workload_form_page(data: dict, errors: list[str], teachers: list[dict],
                       courses: list[dict], is_new: bool) -> str:
    title = "录入工作量" if is_new else "编辑工作量"
    action = "/workloads/new" if is_new else f'/workloads/{data["id"]}/edit'
    teacher_options = [(t["id"], f'{t["code"]} {t["name"]}') for t in teachers]
    course_options = [(c["id"], f'{c["code"]} {c["name"]}') for c in courses]
    semester_options = [(s, s) for s in SEMESTERS]
    body = f"""
{page_head(title, "一位教师在同一学期可对应多门课程，每门课程单独记录")}
{errors_box(errors)}
<div class="card form-card">
<form method="post" action="{action}" class="form">
  {field("教师 *", select("teacher_id", teacher_options, data.get("teacher_id", "")))}
  {field("课程 *", select("course_id", course_options, data.get("course_id", "")))}
  {field("学期 *", select("semester", semester_options, data.get("semester", SEMESTERS[2])))}
  {field("授课班级", text_input("class_name", data.get("class_name", ""), placeholder="如 计科 2601"))}
  {field("授课学时 *", text_input("teach_hours", data.get("teach_hours", ""), type_="number", step="0.5", required=True))}
  {field("工作量系数 *", text_input("coefficient", data.get("coefficient", 1.0), type_="number", step="0.05", required=True),
         "合班、实验课等可按学校规定设置系数")}
  {field("备注", text_input("note", data.get("note", ""), placeholder="选填"))}
  <div class="form-actions">
    <button class="btn primary" type="submit">保存</button>
    <a class="btn ghost" href="/workloads">取消</a>
  </div>
</form>
</div>
"""
    return layout(title, body, active="/workloads")


# ---------------------------------------------------------------- 统计

def stats_page(stats: dict, semester: str, summary: dict) -> str:
    semester_options = [("", "全部学期")] + [(s, s) for s in SEMESTERS]
    toolbar = f"""
<form class="toolbar" method="get" action="/stats">
  {select("semester", semester_options, semester)}
  <button class="btn" type="submit">统计</button>
  <a class="btn ghost" href="/stats">全部学期</a>
</form>"""

    cards = [
        ("记录数", summary["record_count"], "条"),
        ("总授课学时", num(summary["hours"]), "学时"),
        ("折算总工作量", num(summary["workload"]), "学时"),
    ]
    card_html = "".join(
        f'<div class="stat"><span class="stat-label">{label}</span>'
        f'<strong>{num(value)}</strong><span class="unit">{unit}</span></div>'
        for label, value, unit in cards
    )

    peak = max([float(r["workload"]) for r in stats["by_teacher"]], default=0) or 1
    teacher_rows = []
    for r in stats["by_teacher"]:
        pct = float(r["workload"]) / peak * 100
        teacher_rows.append([
            esc(r["name"]), esc(r["title"]), esc(r["department"]),
            f'<span class="badge">{r["record_count"]}</span>',
            num(r["hours"]), f'<b>{num(r["workload"])}</b>',
            f'<div class="bar"><span style="width:{pct:.1f}%"></span></div>',
        ])

    semester_rows = [
        [esc(r["semester"]), f'<span class="badge">{r["teacher_count"]}</span>',
         f'<span class="badge">{r["record_count"]}</span>', num(r["hours"]), f'<b>{num(r["workload"])}</b>']
        for r in stats["by_semester"]
    ]
    course_rows = [
        [esc(r["code"]), esc(r["name"]), num(r["credit"]),
         f'<span class="badge">{r["record_count"]}</span>', num(r["hours"]), f'<b>{num(r["workload"])}</b>']
        for r in stats["by_course"]
    ]

    body = f"""
{page_head("统计汇总", "按教师、学期、课程三个维度汇总折算工作量")}
{toolbar}
<div class="stats three">{card_html}</div>
<div class="card">
  <div class="card-head"><h2>按教师汇总</h2><span class="muted">条形长度表示相对工作量</span></div>
  {table(["教师", "职称", "所属院系", "记录数", "总授课学时", "折算工作量", "占比"], teacher_rows,
         empty="暂无数据")}
</div>
<div class="card">
  <div class="card-head"><h2>按学期汇总</h2></div>
  {table(["学期", "教师人数", "记录数", "总授课学时", "折算工作量"], semester_rows, empty="暂无数据")}
</div>
<div class="card">
  <div class="card-head"><h2>按课程汇总</h2></div>
  {table(["课程代码", "课程名称", "学分", "开课记录", "总授课学时", "折算工作量"], course_rows,
         empty="暂无数据")}
</div>
"""
    return layout("统计汇总", body, active="/stats")


# ---------------------------------------------------------------- 错误页

def error_page(code: int, message: str) -> str:
    body = f"""
<div class="card empty-card">
  <h1>{code}</h1>
  <p class="muted">{esc(message)}</p>
  <p><a class="btn primary" href="/">返回首页</a></p>
</div>
"""
    return layout("出错了", body)
