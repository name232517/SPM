# 教学工作量管理系统（workload-system）

> 软件项目管理课程 · 实验三「配置管理」依托项目 · 4 人小组协作版

## 1. 项目简介

本系统用于管理高校教师的**教学工作量**：维护教师与课程基础信息，按学期录入每门课程的授课学时与工作量系数，支持按教师 / 学期 / 课程组合查询，并按三个维度汇总折算工作量，数据保存在本地 SQLite 数据库中。

系统本身是配置管理的**受控项目**：源码、数据库脚本与说明文档全部纳入 Git 版本控制，通过分支与提交规范支撑小组并发开发。

## 2. 功能清单

| 功能 | 说明 |
| --- | --- |
| 教师信息维护 | 工号、姓名、职称、所属院系的增删改查，工号唯一 |
| 课程信息维护 | 课程代码、名称、学分、计划学时的增删改查，课程代码唯一 |
| 工作量录入与编辑 | 教师 + 课程 + 学期 + 班级 + 授课学时 + 系数 + 备注，可修改、可删除 |
| 组合查询 | 按教师、学期、课程任意组合筛选，实时显示合计学时与合计工作量 |
| 统计汇总 | 按教师、按学期、按课程三个维度汇总，含总量、占比与相对工作量条形图 |
| 数据保存 | SQLite 单文件持久化，首次运行自动建库并导入示例数据，删除数据库即可重置 |

折算规则：**折算工作量 = 授课学时 × 工作量系数**。

## 3. 技术栈

- 后端：Python 3.10+（开发与实测环境 3.13），仅使用标准库 `http.server`、`sqlite3`、`urllib`、`html`
- 前端：服务端渲染的原生 HTML + 一份手写 CSS
- 数据库：SQLite（单文件，零安装）
- **无任何第三方依赖、无 CDN、无网络请求，离线可直接运行**，便于全组在不同机器上一键复现

## 4. 目录结构

```
workload-system/
├── app.py            # 程序入口：HTTP 服务、路由表、表单参数校验
├── config.py         # 全局配置：端口、路径、学期与职称字典
├── db.py             # 数据库连接、建表、示例数据初始化
├── repository.py     # 数据访问层：全部 SQL 与统计查询
├── views.py          # 页面渲染层：HTML 拼装与公共组件
├── schema.sql        # 建表脚本（含索引）
├── seed.sql          # 示例数据
├── static/
│   └── style.css     # 全站样式
├── data/             # 运行后生成 workload.db（不纳入版本控制）
├── README.md
├── LICENSE
├── .gitignore
└── .gitattributes
```

## 5. 快速开始

```bash
cd workload-system
python app.py            # 默认监听 127.0.0.1:8000
python app.py 8080       # 端口被占用时可指定其他端口
```

启动后浏览器访问 <http://127.0.0.1:8000>。首次运行会自动创建 `data/workload.db`，并导入 4 位教师、5 门课程、8 条工作量记录作为演示数据。

**重置数据**：停止服务 → 删除 `data/workload.db` → 重新启动，即可恢复到初始示例数据。

## 6. 数据表说明

| 表名 | 关键字段 | 说明 |
| --- | --- | --- |
| `teacher` | `code`（工号，唯一）、`name`、`title`、`department` | 教师档案 |
| `course` | `code`（课程代码，唯一）、`name`、`credit`、`hours` | 课程档案 |
| `workload` | `teacher_id`、`course_id`、`semester`、`class_name`、`teach_hours`、`coefficient` | 一条记录 = 一位教师在某学期讲授某门课程的工作量 |

外键均开启 `PRAGMA foreign_keys = ON`；教师或课程已被工作量记录引用时禁止删除，避免脏数据。

## 7. 页面与路由

| 路径 | 方法 | 说明 |
| --- | --- | --- |
| `/` | GET | 首页：数据概览与最近录入 |
| `/teachers` | GET | 教师列表与搜索 |
| `/teachers/new` | GET / POST | 新增教师 |
| `/teachers/<id>/edit` | GET / POST | 编辑教师 |
| `/teachers/<id>/delete` | POST | 删除教师 |
| `/courses`、`/courses/new`、`/courses/<id>/edit`、`/courses/<id>/delete` | 同上 | 课程维护 |
| `/workloads` | GET | 工作量列表，支持 `teacher_id`、`semester`、`course_id` 组合筛选 |
| `/workloads/new` | GET / POST | 录入工作量 |
| `/workloads/<id>/edit` | GET / POST | 编辑工作量 |
| `/workloads/<id>/delete` | POST | 删除工作量 |
| `/stats` | GET | 统计汇总，可用 `semester` 过滤 |

增删改均采用 Post-Redirect-Get：提交后跳转回列表页并提示结果，刷新页面不会重复提交。

## 8. 代码分层约定

- 要改**页面展示**（文案、列、样式）→ `views.py`、`static/style.css`
- 要改**业务规则**（字段校验、默认值）→ `app.py` 的 `_*_data()` 函数
- 要改**数据读写或统计口径**→ `repository.py`
- 要改**表结构**→ `schema.sql`（改完需删库重建），同步更新本文档第 6 节

## 9. Git 与 GitHub 协作规范

**分支模型**

| 分支 | 用途 | 保护规则 |
| --- | --- | --- |
| `main` | 始终可运行、可交付 | 禁止直接推送，只接受合并 |
| `develop` | 日常集成 | 组员合并目标 |
| `feature/<功能>` | 单人功能开发 | 完成后合并回 `develop` |

**提交信息**：`type(scope): 描述`，type 取 `feat` / `fix` / `docs` / `style` / `refactor` / `test` / `chore`。
例如：`feat(workload): 支持按学期筛选工作量记录`、`docs: 补充数据库字段说明`。

**日常提交流程**

```bash
git switch develop
git pull origin develop
git switch -c feature/stats
# 修改代码……
git add .
git commit -m "feat(stats): 增加按课程汇总"
git push -u origin feature/stats
# 在 GitHub 上发起 Pull Request，指定一名组员评审后合并到 develop
```

**首次推送到 GitHub**

```bash
git remote add origin https://github.com/<账号>/workload-system.git
git branch -M main
git push -u origin main
git push origin develop
```

**版本库内容约定**

- `.gitignore` 已排除 `data/`（SQLite 数据库文件）与 `__pycache__/`：数据库属于运行时产物，示例数据由 `seed.sql` 保证可复现，任何人克隆后都能得到一致结果
- `.gitattributes` 统一换行符为 LF，避免 Windows 与 macOS 组员之间产生无意义的差异
- 提交前自查：`python app.py` 能正常启动、五个页面均可访问、无调试打印残留

## 10. 项目成员

| 成员 | 分工 |
| --- | --- |
| 成员1 | 配置管理计划、配置项识别与版本规范、文档统稿 |
| 成员2 | 配置库搭建、目录结构、配置项入库与备份 |
| 成员3 | 版本控制操作、分支管理与并发冲突处理 |
| 成员4 | 变更控制、基线发布、配置审计与状态报告 |

## 11. 许可证

MIT License，详见 `LICENSE`。
