# E · 历史、统计与全组答辩 PPT

> 我是 DocSearch 的 E，负责历史、统计与全组答辩 PPT。请在 member-E 先核对 Git 身份和分支，完整阅读 AGENTS.md、README.md、CONTRACT.md、contracts.py、tasks/E.md 和 GIT_AI.md。限定在本人职责范围内实际开发、测试、记录证据，保留未完成项。按授权提交实际改动并准备 PR，整理个人材料和辅助 ZIP。

## 目标与边界

六名研究生在七天内完成基于 PostgreSQL 的智能文档管理与语义检索系统。你是 E，分支 member-E。允许修改 backend/module_E、frontend/views/dashboard.py 以及 deliverables/E。其他角色文件、非本人公共契约和数据库结构不可擅改。冲突报 A，禁止加入额外服务或问答。

补齐 controller、service、repository、schemas、history、statistics 与首页。D 调 record_search，独立连接失败返回 False。实现历史分页、按分类/标签/检索方式聚合和空库展示。向全员收集截图与讲稿。

按 docs/ppt_outline.md 核对 A 的架构、真实 PR 和 F 的数据，交 deliverables/E/答辩.pptx，可编辑。仅汇总 PPT。

## 接口与独立开发

### backend.module_E.service

```python
list_history() -> list[HistoryItem]
```

HistoryItem 在 backend.module_E.schemas 定义。

### backend.module_E.history

```python
record_search(query: str, mode: Mode, result_count: int, category_id: int | None = None) -> bool
```

### backend.module_E.statistics

```python
get_dashboard_statistics() -> Dashboard
```

前端页面只用 frontend.api_client，入口 render() -> None；没有页面的角色不新增页面。前端可连接 mocks.http。后端内部使用函数调用；控制层校验请求，服务层管事务，实体见 schemas 与 contracts，数据库只用 backend.db.connection 与 psycopg 参数绑定。SQL 放仓储，F 的独立实验脚本可直接写实验 SQL。测试禁止接入主库。

seed 新库对照 2 文档、2 历史，模式各 1。验证空类、零文档、多标签去重、未分类和历史写入失败。前端可先用模拟 HTTP。

运行 python -m pytest tests --db -q 以及 python -m pytest backend/module_E --db -q（个人用例放 tests/test_*.py）。记录实际输入、预期与实测、命令、失败/跳过和复验。验收须能复现以上场景并解释search_history、documents、分类标签关系，LEFT JOIN、GROUP BY 与 COUNT DISTINCT。

## 提交

- 本人代码与测试经真实 Git 账号提交，保留提交哈希和评审链接。在 member-E 提交并发起面向 main 的 PR。
- 按 README 提交模块说明（仅入口、运行和清单）、Git记录、测试结果、截图或运行记录、PPT素材、答辩知识点及至少三问三答、额外依赖。独立完成个人技术工作总结报告，核心 SQL 与原理直接写入报告。留存统计 SQL 对账、图表截图、素材来源表、本人 PPT 编辑范围。
- 第 1 天准备，第 2 天分支开发，第 3 天交初版与测试，第 4 天交齐代码，第 5 天冻结并交 PPT 素材，第 6 天交个人报告及本人最终材料，第 7 天演练。第六天运行 python scripts/package.py E --stage final，核对 outputs 最新 ZIP 后发 A。初版和代码阶段可用 draft、code 备份。
