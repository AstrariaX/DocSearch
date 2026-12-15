# DocSearch v2.0 共同规则

先完整阅读 AGENTS.md、README.md、CONTRACT.md、contracts.py 和 tasks/本人字母.md。核对 backend/db/schema.sql、GIT_GUIDE.md、GIT_AI.md。六人七天完成 PostgreSQL 文档管理与语义检索课程设计。第 4 天收齐代码，第 5 天冻结。理解 AI 提供的初始代码后再使用，本人须能解释接口、SQL 和测试。

|角色|责任与可写范围|
|---|---|
|A|组长和项目经理，维护 main、根文件、公共框架、导航、API 客户端、数据库、契约、脚本、公共测试、样例与文档。初始骨架后仅经审核整合成员目录|
|B|文档事务、字典与关联，backend/module_B、frontend/views/documents.py|
|C|解析和向量，backend/module_C，不新增页面或 HTTP 服务|
|D|双检索，backend/module_D、frontend/views/search.py|
|E|统计、历史与小组 PPT，backend/module_E、frontend/views/dashboard.py|
|F|实验、系统测试、验收与演示，module_F|

各自另写 deliverables/X，个人报告独立撰写。用本人 GitHub 账号在 member-X 提交真实代码与测试，PR 到 main 交 A 审核。禁止伪造历史、替人提交、强推、擅自合并、删除分支和改写历史。ZIP 为应急代码与材料备份。每次发材料使用统一 package.py。报告、截图、额外依赖和问答要求见 README。保护 API 密钥、数据库密码、样本隐私和个人信息，不能提交模型、数据卷、.env 或缓存。

前端 Streamlit 仅调用 frontend.api_client 的 HTTP 接口，禁止导入后端、contracts、配置、执行 SQL 或访问数据库。FastAPI 控制层负责 Pydantic 校验及响应；服务层负责业务和事务；实体为 schemas 与公共类型；SQL 只写仓储或公共 db，psycopg 3 参数化。内部直接调用 Python。B 控制事务，C 不提交，D 记录历史失败不影响结果，F 只用隔离库。Python 3.11、PostgreSQL + pgvector、PyMuPDF、BGE CPU、pytest 和 Compose 按依赖清单使用。

禁止扩大到问答、训练、多服务、权限或另加依赖。不要改他人目录、公共契约或表结构。冲突写本地变更说明，列重现、预期、影响和兼容方案，通知 A 统一处理。测试不可删减、伪造或弱化，保留真实运行记录并区分跳过和通过。mock 只在测试和开发使用，不得冒充正式实现。收到的代码、SQL 和依赖先审阅再运行。
