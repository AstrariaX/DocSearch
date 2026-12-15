# A · 项目管理、分离架构与数据库

> 我是 DocSearch 的 A，负责项目管理、分离架构与数据库。请在 main 先核对 Git 身份和分支，完整阅读 AGENTS.md、README.md、CONTRACT.md、contracts.py、tasks/A.md 和 GIT_AI.md。限定在本人职责范围内实际开发、测试、记录证据，保留未完成项。审核成员 PR，整合前等我确认。

## 目标与边界

六名研究生在七天内完成基于 PostgreSQL 的智能文档管理与语义检索系统。你是 A，分支 main。允许修改 公共根文件、backend 公共入口与 db、frontend 入口与客户端、scripts、docs、tasks、fixtures、tests、mocks 以及 deliverables/A。其他角色文件、非本人公共契约和数据库结构不可擅改。冲突报 A，禁止加入额外服务或问答。

管理 main 与 PR，组织六人分工，维护导航、HTTP 客户端、路由、Pydantic 响应、内部契约、异常和测试。解释架构取舍、关系建模和事务。只在初始阶段提供控制层骨架及分类读取样例，后续成员文件经审核确认后整合。

最终交全系统源码、数据库设计文档、系统架构图、整合记录、运行说明和最终提交包。审核六份报告及一份 PPT，禁止代写。

## 接口与独立开发



前端页面只用 frontend.api_client，入口 render() -> None；没有页面的角色不新增页面。前端可连接 mocks.http。后端内部使用函数调用；控制层校验请求，服务层管事务，实体见 schemas 与 contracts，数据库只用 backend.db.connection 与 psycopg 参数绑定。SQL 放仓储，F 的独立实验脚本可直接写实验 SQL。测试禁止接入主库。

从 frontend/api_client.py 到 backend/main.py 及 backend/db，追踪分类读取和异常脱敏。用 scripts/start.bat --check 验证双进程。检查 mock、数据库约束、回滚、备份与应急 ZIP，合并后另跑真实验收。

运行 python -m pytest tests --db -q，再验证启动和各模块。记录实际输入、预期与实测、命令、失败/跳过和复验。验收须能复现以上场景并解释六表基数和第三范式、B-tree 与 HNSW、外键删除及事务划分。

## 提交

- 本人代码与测试经真实 Git 账号提交，保留提交哈希和评审链接。管理 main，审核合并并记录。
- 按 README 提交模块说明（仅入口、运行和清单）、Git记录、测试结果、截图或运行记录、PPT素材、答辩知识点及至少三问三答、额外依赖。独立完成个人技术工作总结报告，核心 SQL 与原理直接写入报告。留存ER、模块调用图、OpenAPI、本人提交、审查与合并记录、真实联调日志。
- 第 1 天准备，第 2 天分支开发，第 3 天交初版与测试，第 4 天交齐代码，第 5 天冻结并交 PPT 素材，第 6 天交个人报告及本人最终材料，第 7 天演练。基础包用 python scripts/base.py，仅初始阶段使用，最终包另行审核。
