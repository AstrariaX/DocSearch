# F · 数据库性能实验、全链测试与演示

> 我是 DocSearch 的 F，负责数据库性能实验、全链测试与演示。请在 member-F 先核对 Git 身份和分支，完整阅读 AGENTS.md、README.md、CONTRACT.md、contracts.py、tasks/F.md 和 GIT_AI.md。限定在本人职责范围内实际开发、测试、记录证据，保留未完成项。按授权提交实际改动并准备 PR，整理个人材料和辅助 ZIP。

## 目标与边界

六名研究生在七天内完成基于 PostgreSQL 的智能文档管理与语义检索系统。你是 F，分支 member-F。允许修改 module_F 以及 deliverables/F。其他角色文件、非本人公共契约和数据库结构不可擅改。冲突报 A，禁止加入额外服务或问答。

实现 generate_data、benchmark、evaluate_search、system_tests。验证主外键、回滚、HTTP 接口、前后端链路、删除、重启。准备人工相关文档集，比较相同 Top-K 的真实效果。维护验收清单、现场流程与备用演示。

交 module_F/results/原始数据.csv、性能.png、分析.md 及 deliverables/F/系统测试报告.md、演示流程.md、验收清单.md。不汇总全组报告，不在主库实验。

## 接口与独立开发

### module_F.generate_data

```python
generate_data(conn: Connection, count: int, seed: int = 42) -> int
```

### module_F.benchmark

```python
benchmark(conn: Connection) -> list[Trial]
```

### module_F.evaluate_search

```python
evaluate_search(queries: list[str]) -> list[Comparison]
```

前端页面只用 frontend.api_client，入口 render() -> None；没有页面的角色不新增页面。前端可连接 mocks.http。后端内部使用函数调用；控制层校验请求，服务层管事务，实体见 schemas 与 contracts，数据库只用 backend.db.connection 与 psycopg 参数绑定。SQL 放仓储，F 的独立实验脚本可直接写实验 SQL。测试禁止接入主库。

单独设置 TEST_DB_NAME=docsearch_perf_test、DOCSEARCH_TEST=1，python -m backend.db.init --test 不加 seed。connect(test=True) 后 require_test。隔离副本表先无目标索引后加 B-tree，每组 ANALYZE、预热并重复至少 5 次，固定种子、规模、谓词和选择率，保存每轮计划及中位数。真实检索另用纯真实向量库。

运行 python -m pytest tests --db -q 以及 python -m pytest module_F --db -q（个人用例放 system_tests/test_*.py）。记录实际输入、预期与实测、命令、失败/跳过和复验。验收须能复现以上场景并解释EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)、计划估计与实际行数、缓存、选择率、顺序扫描和召回率。

## 提交

- 本人代码与测试经真实 Git 账号提交，保留提交哈希和评审链接。在 member-F 提交并发起面向 main 的 PR。
- 按 README 提交模块说明（仅入口、运行和清单）、Git记录、测试结果、截图或运行记录、PPT素材、答辩知识点及至少三问三答、额外依赖。独立完成个人技术工作总结报告，核心 SQL 与原理直接写入报告。留存硬件与版本、实验脚本、原始 CSV、计划、单位、图表、请求日志、测试和复测。
- 第 1 天准备，第 2 天分支开发，第 3 天交初版与测试，第 4 天交齐代码，第 5 天冻结并交 PPT 素材，第 6 天交个人报告及本人最终材料，第 7 天演练。第六天运行 python scripts/package.py F --stage final，核对 outputs 最新 ZIP 后发 A。初版和代码阶段可用 draft、code 备份。
