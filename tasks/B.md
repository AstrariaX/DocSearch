# B · 文档管理、多表 CRUD 和事务

> 我是 DocSearch 的 B，负责文档管理、多表 CRUD 和事务。请在 member-B 先核对 Git 身份和分支，完整阅读 AGENTS.md、README.md、CONTRACT.md、contracts.py、tasks/B.md 和 GIT_AI.md。限定在本人职责范围内实际开发、测试、记录证据，保留未完成项。按授权提交实际改动并准备 PR，整理个人材料和辅助 ZIP。

## 目标与边界

六名研究生在七天内完成基于 PostgreSQL 的智能文档管理与语义检索系统。你是 B，分支 member-B。允许修改 backend/module_B、frontend/views/documents.py 以及 deliverables/B。其他角色文件、非本人公共契约和数据库结构不可擅改。冲突报 A，禁止加入额外服务或问答。

补齐 controller、service、repository、schemas 和页面。实现分类与标签管理、文档列表详情、标题与关联更新、PDF/TXT 上传、删除。B 在事务外调用 C.prepare_chunks，在同一事务保存元数据、标签和 C.insert_chunks，核对行数。保留 A 的 GET categories 只读示范，注明本人后续修改。

不实现解析或模型。交前端页面和本模块四层代码，列文档与字典接口。

## 接口与独立开发

### backend.module_B.service

```python
upload_document(file_bytes: bytes, filename: str, title: str, category_id: int | None = None, tag_ids: tuple[int, ...] = ()) -> int
get_document(document_id: int) -> Document
list_documents() -> list[Document]
update_document(document_id: int, title: str, category_id: int | None, tag_ids: tuple[int, ...]) -> None
delete_document(document_id: int) -> None
list_categories() -> list[Label]
create_category(name: str) -> int
rename_category(category_id: int, name: str) -> None
delete_category(category_id: int) -> None
list_tags() -> list[Label]
create_tag(name: str) -> int
rename_tag(tag_id: int, name: str) -> None
delete_tag(tag_id: int) -> None
```

前端页面只用 frontend.api_client，入口 render() -> None；没有页面的角色不新增页面。前端可连接 mocks.http。后端内部使用函数调用；控制层校验请求，服务层管事务，实体见 schemas 与 contracts，数据库只用 backend.db.connection 与 psycopg 参数绑定。SQL 放仓储，F 的独立实验脚本可直接写实验 SQL。测试禁止接入主库。

用 mocks.c 替换 backend.module_C.service 两入口。生成唯一文档，模拟插入一块后失败，验证无残留。测试重复内容、SET NULL、级联、multipart 多标签、空文件与越界。

运行 python -m pytest tests --db -q 以及 python -m pytest backend/module_B --db -q（个人用例放 tests/test_*.py）。记录实际输入、预期与实测、命令、失败/跳过和复验。验收须能复现以上场景并解释documents、categories、tags、document_tags、document_chunks，RETURNING、唯一冲突、原子性和级联。

## 提交

- 本人代码与测试经真实 Git 账号提交，保留提交哈希和评审链接。在 member-B 提交并发起面向 main 的 PR。
- 按 README 提交模块说明（仅入口、运行和清单）、Git记录、测试结果、截图或运行记录、PPT素材、答辩知识点及至少三问三答、额外依赖。独立完成个人技术工作总结报告，核心 SQL 与原理直接写入报告。留存上传时序、页面截图、CRUD SQL、关联更新与故障回滚前后查询。
- 第 1 天准备，第 2 天分支开发，第 3 天交初版与测试，第 4 天交齐代码，第 5 天冻结并交 PPT 素材，第 6 天交个人报告及本人最终材料，第 7 天演练。第六天运行 python scripts/package.py B --stage final，核对 outputs 最新 ZIP 后发 A。初版和代码阶段可用 draft、code 备份。
