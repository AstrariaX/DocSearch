# D · 关键词、向量查询与排序

> 我是 DocSearch 的 D，负责关键词、向量查询与排序。请在 member-D 先核对 Git 身份和分支，完整阅读 AGENTS.md、README.md、CONTRACT.md、contracts.py、tasks/D.md 和 GIT_AI.md。限定在本人职责范围内实际开发、测试、记录证据，保留未完成项。按授权提交实际改动并准备 PR，整理个人材料和辅助 ZIP。

## 目标与边界

六名研究生在七天内完成基于 PostgreSQL 的智能文档管理与语义检索系统。你是 D，分支 member-D。允许修改 backend/module_D、frontend/views/search.py 以及 deliverables/D。其他角色文件、非本人公共契约和数据库结构不可擅改。冲突报 A，禁止加入额外服务或问答。

实现 controller、service、repository、schemas 与页面，筛选分类、对照两种 Top-K、显示文件名、页码、原文、分数。调用 C.embeddings.embed_query 和 E.history.record_search。分类用 GET /api/categories。

不另建历史表或加载模型。比较真实检索结果时不得使用固定向量。

## 接口与独立开发

### backend.module_D.service

```python
keyword_search(query: str, category_id: int | None = None, limit: int = 5) -> list[Hit]
semantic_search(query: str, category_id: int | None = None, limit: int = 5) -> list[Hit]
```

前端页面只用 frontend.api_client，入口 render() -> None；没有页面的角色不新增页面。前端可连接 mocks.http。后端内部使用函数调用；控制层校验请求，服务层管事务，实体见 schemas 与 contracts，数据库只用 backend.db.connection 与 psycopg 参数绑定。SQL 放仓储，F 的独立实验脚本可直接写实验 SQL。测试禁止接入主库。

用 mocks.c.embed_query 和 mocks.e.record_search，验证「索引」「向量」、字面 % 与 _、并列、无命中、分类和重复刷新。让历史接口抛错确认结果仍返回。交付后用真实向量库复测。

运行 python -m pytest tests --db -q 以及 python -m pytest backend/module_D --db -q（个人用例放 tests/test_*.py）。记录实际输入、预期与实测、命令、失败/跳过和复验。验收须能复现以上场景并解释documents JOIN document_chunks、过滤、strpos、余弦距离与稳定排序。

## 提交

- 本人代码与测试经真实 Git 账号提交，保留提交哈希和评审链接。在 member-D 提交并发起面向 main 的 PR。
- 按 README 提交模块说明（仅入口、运行和清单）、Git记录、测试结果、截图或运行记录、PPT素材、答辩知识点及至少三问三答、额外依赖。独立完成个人技术工作总结报告，核心 SQL 与原理直接写入报告。留存两种参数化 SQL、同查询结果截图、手工相关性标注、失败样例与定位证据。
- 第 1 天准备，第 2 天分支开发，第 3 天交初版与测试，第 4 天交齐代码，第 5 天冻结并交 PPT 素材，第 6 天交个人报告及本人最终材料，第 7 天演练。第六天运行 python scripts/package.py D --stage final，核对 outputs 最新 ZIP 后发 A。初版和代码阶段可用 draft、code 备份。
