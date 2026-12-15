# C · 文档解析、分块、向量存储

> 我是 DocSearch 的 C，负责文档解析、分块、向量存储。请在 member-C 先核对 Git 身份和分支，完整阅读 AGENTS.md、README.md、CONTRACT.md、contracts.py、tasks/C.md 和 GIT_AI.md。限定在本人职责范围内实际开发、测试、记录证据，保留未完成项。按授权提交实际改动并准备 PR，整理个人材料和辅助 ZIP。

## 目标与边界

六名研究生在七天内完成基于 PostgreSQL 的智能文档管理与语义检索系统。你是 C，分支 member-C。允许修改 backend/module_C 以及 deliverables/C。其他角色文件、非本人公共契约和数据库结构不可擅改。冲突报 A，禁止加入额外服务或问答。

实现 parser、embeddings、service、schemas 和 repository。提取带页码的 PDF 与 UTF-8 TXT，清洗 NUL，按模型容量切块。CPU 缓存和批量编码，B 调 prepare_chunks 和 insert_chunks，D 调 embed_query。仅使用传入连接，禁止提交或回滚。

不新增页面、HTTP 端点、OCR 和模型训练，不交权重。

## 接口与独立开发

### backend.module_C.service

```python
prepare_chunks(file_bytes: bytes, filename: str) -> list[Chunk]
insert_chunks(conn: Connection, document_id: int, chunks: list[Chunk]) -> int
```

### backend.module_C.embeddings

```python
embed_query(text: str) -> list[float]
```

前端页面只用 frontend.api_client，入口 render() -> None；没有页面的角色不新增页面。前端可连接 mocks.http。后端内部使用函数调用；控制层校验请求，服务层管事务，实体见 schemas 与 contracts，数据库只用 backend.db.connection 与 psycopg 参数绑定。SQL 放仓储，F 的独立实验脚本可直接写实验 SQL。测试禁止接入主库。

运行 model.bat 和离线检查。测 fixtures 两种样例、空白、损坏与超长内容，记录真实维数、页码、范数。在测试事务内构造临时文档并回滚，确认块不存在。

运行 python -m pytest tests --db -q 以及 python -m pytest backend/module_C --db -q（个人用例放 tests/test_*.py）。记录实际输入、预期与实测、命令、失败/跳过和复验。验收须能复现以上场景并解释document_chunks 与 documents 外键、向量参数绑定、批量写入与唯一块序号。

## 提交

- 本人代码与测试经真实 Git 账号提交，保留提交哈希和评审链接。在 member-C 提交并发起面向 main 的 PR。
- 按 README 提交模块说明（仅入口、运行和清单）、Git记录、测试结果、截图或运行记录、PPT素材、答辩知识点及至少三问三答、额外依赖。独立完成个人技术工作总结报告，核心 SQL 与原理直接写入报告。留存分块对照表、token 上限、真实推理输出、模型版本与缓存、批量写入日志。
- 第 1 天准备，第 2 天分支开发，第 3 天交初版与测试，第 4 天交齐代码，第 5 天冻结并交 PPT 素材，第 6 天交个人报告及本人最终材料，第 7 天演练。第六天运行 python scripts/package.py C --stage final，核对 outputs 最新 ZIP 后发 A。初版和代码阶段可用 draft、code 备份。
