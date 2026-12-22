# A · 开发日志

## 2026-12-15 · v1.0 / 契约 1.0

- 初始目录为空。Windows 主机原有 Python 3.12.10、uv、Docker Desktop、Compose v5.6.0。另建 CPython 3.11.18 项目虚拟环境。PyPI 官方源解析 regex 超时，改用清华镜像完成依赖解析与安装。python -m pip check 无冲突。备用 3.11.9、3.12 环境只安装了基础依赖，不作为正式测试依据。
- 架构为 Streamlit 直接调用模块，psycopg 3 单一访问层，SQL vector(512)。文档原文 bytea 与关联同事务；上传先处理后写入；精确排名为基线，HNSW 可选。种子库与主库隔离。
- 最初 pgvector/pgvector:0.8.1-pg16 拉取长时间未完成，停止尝试。选择本机已有 agnohq/pgvector:18 镜像并锁定摘要。实测 PostgreSQL 18.1、pgvector 0.8.1。临时 55433 验证容器首次端口映射未生效，4 个数据库用例连接超时，核查 docker port 后重启该临时容器，4 个复测通过。重复 seed 维持 2 文档、3 块、2 历史，主库无样本。事务内试建 HNSW 并回滚，执行 EXPLAIN ANALYZE 检查语法，不作性能结论。临时容器已停止。
- 采用正式 Compose 配置重新运行 scripts/setup.bat（已有 3.11 虚拟环境和依赖、镜像），127.0.0.1:55432 健康，主库与测试库各 6 张表。重启本项目 db 后主库文档/块/历史为 0/0/0，测试库 2/3/2；scripts/test.bat 45 通过、3 跳过。Streamlit AppTest 切换三个页面，另启动本地 headless 服务，健康检查返回 ok 后停止。未在新 Windows 主机从零双击全程验收。
- 原始 BGE 模型配置由 Hugging Face 下载，权重大文件中断（IncompleteRead）。从 ModelScope 补齐，SHA-256 与上游固定版本匹配。MODEL_OFFLINE=1、HF_HUB_OFFLINE=1 运行 python -m scripts.model，真实 CPU 推理得到 512 维；此为环境验证，C 尚未交付。
- python -m pytest -q 不连接数据库时 41 通过、7 跳过。含库 45 通过的构成为 19 个基础与替身用例、4 个数据库用例、22 个临时 ZIP 用例。覆盖 B–F 归属、清单、版本、哈希、越权路径、缺件、预览、取消、确认、备份、手动及失败回滚。3 个 --formal 分别等待真实编码、跨模块主链、F 建数，均未执行。未做性能实验、正式报告、PPT、实际收包或整合。
- 已准备全员任务书、开发规范、七天节点、数据字典、ER、备份说明与材料模板。下次公共接口变更由 A 增补日期、影响模块、契约版本和实测记录。
- 额外复测时受限沙箱不能连接本机 55432，4 个数据库用例超时；获准访问本机后原命令复测 45 通过、3 跳过。连接异常改为脱敏提示，pytest 默认短堆栈；分享测试日志仍须人工检查。
- 已轮换本次新建的本地项目数据库密码并复核连接，基础包不含本地配置。

## 2026-12-15 · 教师要求调整 v2.0 / 契约 2.0

- 对照原始 v1 ZIP，77 个文件均一致，没有新成员业务代码。保留六表、卷、样本、模型、替身、公共测试和 ZIP 备份。更新路径、版本和工作流。旧约定仅作历史记录。
- frontend 独立运行，HTTPX 调 FastAPI。后端按 B/C/D/E 划分，controller → service → repository，Pydantic 与 dataclass 定义边界。C 不暴露路由。A 实现健康和只读分类示范。18 个操作中其余 16 个保留服务占位。F 独立实验。新增架构图、时序图、OpenAPI 快照、Git 指南、个人报告模板和 PPT 大纲。
- 项目内安装新依赖，pip check 正常。本机已有环境和镜像下复跑 setup.bat 成功，PostgreSQL 18.1 / pgvector 0.8.1 两库各六表。离线 BGE CPU 复测 512 维。start.bat --check 成功，前端客户端真实 HTTP 请求健康与分类，/docs 和 /openapi.json 均 200，Streamlit 8501 健康。AppTest 连接 8000 测试库读出两个预置分类，独立 8001 mock 读出一个分类；未交付文档接口 501。
- python -m pytest --db -q 实测 63 通过、3 跳过。跳过为真实编码服务、跨模块业务链和 F 数据生成器。第三方 Starlette TestClient 使用 AnyIO 旧别名的一条弃用提示不影响运行。测试没有替代完整成员验收。
- Git 正式协作，A 维护 main，member-B 至 member-F 从同一真实基线开始。个人贡献必须由本人后续实际提交证明。个人报告、实验、整组 PPT、成员测试和最终整合未完成。首次发布状态另见组长操作指南和检查表。

## 2026-12-21 · v2.0 分支整合与验收

- 从 918cfc7 创建本地整合分支。先备份 Git bundle、源码 ZIP 和 PostgreSQL dump，分别检查分支差异与 SQL，再依次合并 C、B、E、D、F。成员六次原始提交和五次合并见[整合验收记录](docs/整合验收.md)。未改数据库结构及契约版本。
- A 补充 PDF 上传、重复校验、页码与向量、双检索、修改和删除的 HTTP 回归。修正文档管理重复标题和刷新后丢失成功提示，更新页面宽度参数、架构图和测试说明。
- 固定样本与真实编码对验收环境要求不同。新增 python -m scripts.verify，分别使用 docsearch_merge_test 与 docsearch_accept_test，后者检查文档为空。沙箱直连本机数据库曾超时，获准访问本机后复跑成功。最终两组各通过 149、5 项，均有同一处第三方 AnyIO 弃用提示，无跳过。另以本机临时 API 与 Streamlit AppTest 验证三个页面、双检索重绘和 API 重启后读回 TXT。
- 在 docsearch_perf_test 和 docsearch_eval_test 复跑 F 的两组实验。10,000 篇文档、1% 选择率时，分类查询五轮中位数为 0.365 ms 与 0.065 ms。核对 48 条检索结果，详见验收记录。原始结果只保留在本机。
- 上述结论仅覆盖本机代码整合与实验。未验收所有组员的个人报告、小组 PPT、新机安装或现场演练。

## v2.1.0-beta.1 桌面测试包

- 将 WPF 客户端、构建脚本和测试指南纳入 desktop。首次运行在本机生成用户加密配置，使用独立 Compose 项目 docsearch_desktop_21 和端口 55437。保留原有源码启动流程。
- 本机 Windows x64 全新解压后运行 --check、--verify、--check，三次均通过。覆盖建库、中文 TXT 上传与编辑、双检索、历史、删除、PDF 第 2 页及重启。Docker 数据库健康。本机已有数据库镜像，仍需组员验证异机下载和首次运行。
- 核对历史检索实验的多相关文档标注，修正验收记录中的解释。原始测量值不变。
