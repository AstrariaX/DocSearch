# DocSearch v2.0 · 基于 PostgreSQL 的智能文档管理与语义检索系统设计与实现

六人、七天的数据库课程项目。先读 AGENTS.md、本文、CONTRACT.md、contracts.py、tasks/X.md。正式协作请先照 GIT_GUIDE.md 克隆仓库并切换本人分支。GIT_AI.md 可交给 AI。ZIP 为辅助备份。命令在 DocSearch 根目录运行。

## 当前范围

Streamlit → HTTP → FastAPI → 业务服务与仓储 → PostgreSQL 18 + pgvector。架构和模块时序见 [图解](docs/architecture/README.md)，ER 和字典见 docs/database。前端只读 DOCSEARCH_API_URL，不加载后端配置。后端是一个分模块、分层的 Python 进程。

A 已实现健康检查和真实分类读取示范。三个页面明确标出开发状态。其余 API 已注册并校验输入，未完成的服务返回 501。正式上传、编码、检索、统计、实验和最终演示待 B–F 交付。看到空分类或开发中提示是正常现象。

## Windows 11 快速启动

1. 安装 64 位 Python 3.11、Docker Desktop（Linux 容器）和 Git。打开 Docker Desktop。每人独立配置，原 v1 本机主目录可继续用原 .venv、.env 和数据卷，无需重置。
2. 双击 scripts/setup.bat。新机器会创建 .venv、安装基础依赖、首次生成随机 .env 密码、启动数据库、初始化主库并为测试库载入样本。空目录由 scripts.folders 补齐。
3. 双击 scripts/test.bat，正式验收阶段前 3 个用例应跳过。双击 scripts/start.bat 启动数据库和两个应用。浏览器访问 [前端](http://127.0.0.1:8501)、[后端健康](http://127.0.0.1:8000/api/health) 和 [Swagger](http://127.0.0.1:8000/docs)。Ctrl+C 停止本次前后台进程。docker compose stop db 可单独停库。命令行 scripts\start.bat --check 为短暂启动检查，检查后自动停两个应用。
4. C 及正式联调另运行 scripts/model.bat。其他人先用模拟或样本独立开发。普通命令行先激活 .venv，PowerShell 可直接用 .\.venv\Scripts\python.exe 代替 python，无需调整系统策略。

## 手动安装与独立启动

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-core.txt
python -m scripts.folders
python -m backend.config
docker compose up -d --wait
python -m backend.db.init
python -m backend.db.init --test --seed
python -m pytest -q --db
```

在两个独立终端运行下列命令，均从项目根启动。前端即使后端没启动也会给出连接提示。统一启动脚本支持系统环境变量 API_PORT、UI_PORT；手动启动时同步调整 --port 和前端 DOCSEARCH_API_URL。端口冲突不要结束其他服务。

```sh
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
python -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501
```

Swagger 的 Try it out 会实际调用当前库。要看测试分类，在启动后端前于 PowerShell 当前窗口设 $env:DOCSEARCH_TEST="1"，结束后关闭该窗口。前端无数据库时运行另一个独立进程 python -m uvicorn mocks.http:app --port 8001，再用前端窗口设置 $env:DOCSEARCH_API_URL="http://127.0.0.1:8001" 后单独启 Streamlit。它显示模拟提示，写操作不保存。避免与正式服务混用。

仅基础测试运行 python -m pytest tests -q，不需数据库。启用 --db 前确保已建测试库并载入种子。根 conftest 强制 pytest 使用测试库。个人测试例如 python -m pytest backend/module_B --db -q，骨架不包含个人测试。F 使用单独的 docsearch_perf_test。不要把随机向量或固定基向量用于正式语义检索。

## 配置与排障

- backend/config.py 和 Compose 共用 .env。系统变量优先。首次生成前可参考 .env.example，手工配置时 DB_PASSWORD 不可留空。使用已有外部 PostgreSQL 时跳过 Docker，手动设 DB_HOST、DB_PORT、DB_NAME、TEST_DB_NAME、DB_USER、DB_PASSWORD；需预装 pgvector。默认容器账号仅用于本地课程环境。
- 端口冲突请改 .env 的 DB_PORT，例如 55439，再运行 setup；不要关闭其他服务。用 docker compose ps 和 docker compose port db 5432 检查，若库已 healthy 却没有端口，核对配置后运行 docker compose restart db，再运行 setup。网页改端口可加 --server.port 8502。不同副本默认共享 Compose 项目名；同一台电脑并行跑多套时，分别在 .env 中设唯一 COMPOSE_PROJECT_NAME 和 DB_PORT。数据库目录、密码及备份见 docs/database/运维.md。
- pip 超时可在 PowerShell 设 $env:PIP_INDEX_URL="https://pypi.tuna.tsinghua.edu.cn/simple" 再运行脚本。离线安装可在同系统、架构和 Python 版本的联网机器运行 python -m pip download -r requirements.txt -d wheels，移入本地后 python -m pip install --no-index --find-links wheels -r requirements.txt。镜像下载失败请检查 Docker Desktop 网络后 docker compose pull db 重试，亦可由可信同架构电脑 docker image save -o db.tar agnohq/pgvector:18 后在本机 docker image load -i db.tar，核对 compose.yaml 摘要是否匹配，不能确认则重新联网拉取。
- 完整推理环境运行 python -m pip install -r requirements.txt、python -m pip check、python -m scripts.model。CPU 即可，Linux 若想减少 GPU 依赖可提前从 PyTorch CPU 索引安装同版本 torch。模型仅使用固定版本的 safetensors。官方权重连接中断可用 python -m scripts.model --mirror，配置仍来自 Hugging Face，权重改由 ModelScope 下载并核对 SHA-256。若完全离线，从可信联网机器复制已通过检查的 .models/bge-small-zh-v1.5 整个目录（保留 1_Pooling，.cache 下载临时目录可省），设置 .env 中 MODEL_OFFLINE=1，运行 python -m scripts.model；权重校验失败时换新的 MODEL_DIR，保留旧文件。详见 [官方文件](https://huggingface.co/BAAI/bge-small-zh-v1.5/tree/7999e1d3359715c523056ef9478215996d62a620)。
- fixtures 放原创样本，backend/db/seed.sql 只由 --test --seed 加载；固定基向量不能用于正式效果评估。F 需单独库，见 tasks/F.md。表结构、ER 和查询见 docs/database/设计与字典.md。脚本不会自动重置已有数据。


## 正式提交与辅助材料

本人在 member-X 只提交授权代码和测试，向 main 发 PR。A 负责审核。不允许覆盖公共文件，代码限所属模块根目录 .py/.sql、tests/test_*.py（F 为 system_tests）和 B、D、E 本人指定页面。见 AGENTS.md。运行 python -m scripts.folders 补齐本地目录。

各自放入 deliverables/X/，每人只写一份详细个人报告。材料不进 Git。B–F 交 final ZIP，A 在本机归档自己的同类材料和最终系统。文件名须精确，文本用 UTF-8，截图需脱敏。

|文件|内容|
|---|---|
|模块说明.md|仅列文件、入口、运行、依赖与限制|
|Git记录.md|本人真实提交哈希、对应变更、分支、PR 链接和审核状态|
|测试结果.md|环境命令、样本、真实结果与失败/跳过、运行记录、模拟范围|
|PPT素材.md|1–2 页可编辑文字、图路径与讲解词|
|答辩知识点.md|至少三问三答，解释核心 SQL 与原理|
|额外依赖.txt|无则写无，新增须 A 先批准|
|个人技术工作总结报告.md|final 必交，复制 docs/personal_reports/ 本人模板，独立填入真实贡献、核心代码和 SQL|
|screenshots/|png、jpg、jpeg，B/D/E 在 final 必交，C/F 可用运行记录|

第 3 天 draft 允许待实现入口，第 4 天 code 不许保留占位，第 6 天 final 加验个人报告及 E/F 专项材料（见 tasks/E.md、tasks/F.md）。前六份材料各阶段均需要，初版可标注未完成项。双击 scripts/submit.bat 或 python scripts/package.py B --stage final。outputs 下自动递增版本，人工复核无密码及无关信息后发送全量 ZIP。新旧包契约不兼容。不得用 ZIP 替代真实 Git 记录。

## A 接收与撤回

只将成员 ZIP 放 received，双击 scripts/preview.bat 或 python scripts/integrate.py。按清单 role/version 展示，不依赖文件名。相同角色同版冲突先人工厘清，禁止盲选最高版。安全审核需先用可信查看器阅读源码、Office 内容、SQL 和额外依赖，不运行压缩包代码。校验和只证明内容与清单一致，不认证作者。

```text
python scripts/integrate.py --select B:v02
python scripts/integrate.py --select B:v02 --apply
python scripts/integrate.py --rollback B_备份时间编号
```

写入需再输入 B:v02；回滚使用日志给出的完整备份编号并输入 RESTORE。每次仅一个包，备份所有受影响文件到 backups，未列出的旧文件保留，需手动核对过期辅助文件。失败尝试自动恢复，新增文件移至备份的 withdrawn。回滚按整合逆序执行；若本地另有修改，先人工比对 journal.json 与 before，避免覆盖。代码落 backend/module_X、本人 frontend/views 页面或 module_F，报告/PPT 和截图统一归档至 deliverables/X；日志在 outputs/integration.log。不安装依赖、不执行来包。经人工审核后再手动测试。实际提交规则以 AGENTS.md 与各任务书为准。

## 联调后单独做真实验收

先跑完普通 --db，再在新终端将 TEST_DB_NAME 设为独立的新库 docsearch_accept_test，运行 python -m backend.db.init --test（不要加 --seed），再运行 python -m pytest tests/test_formal.py --formal -q。不要用这套空白库运行要求 seed 的 tests/test_database.py。关闭该终端后恢复默认测试库。模块未交付时请保留跳过状态。
