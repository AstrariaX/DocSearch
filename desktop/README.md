# DocSearch v2.1.0-beta.1 桌面测试指南

## 首次运行（Windows 10/11 x64）

1. 安装并打开 Docker Desktop，切换到 Linux 容器，等待引擎可用。建议预留至少 5 GB 磁盘空间。首次获取数据库镜像需要网络。
2. 在 [GitHub Release](https://github.com/AstrariaX/DocSearch/releases/tag/v2.1.0-beta.1) 的 Assets 中下载 **DocSearch-v2.1.0-beta.1-win-x64.zip**。GitHub 自动生成的 Source code 仅含源码。
3. 完整解压到短路径（例如 D:\Apps），推荐用 7-Zip。打开 DocSearch 文件夹，双击 **DocSearch.exe**。不要在压缩包里运行，也不要单独移动 exe。可右键为它创建桌面快捷方式。
4. 等左下角显示“本地库已连接”。首次会创建独立数据库，文档列表为空。Python 和 BGE 中文模型已打包，无需另装 Python、下载模型或手工配置密码。首次导入或语义检索会加载 CPU 模型。

## 建议测试顺序

| 操作 | 预期结果 |
|---|---|
| 在“分类和标签”中新建分类“课程”和标签“复习” | 新建后可编辑名称 |
| 添加 fixtures/index.pdf，勾选标签并指定分类 | 在“我的文档”中显示，再传同一内容时拒绝重复导入 |
| 导入 fixtures/database.txt，在“智能检索”用双检索查 Cosine | 两栏结果均应包含 PDF 第 2 页 |
| 在全部分类查“事务”，查看“统计与历史” | 关键词命中 TXT，每次成功的双检索通常有两条历史 |
| 编辑标题后退出并重新打开 | 修改仍然存在，文档和历史保留 |
| 仅删除自己上传的测试文档 | 文档和对应片段消失，之前的检索记录仍保留 |

单个文件不超过 20 MiB。请选择可提取文字的 PDF 或 UTF-8 文本，暂不支持扫描件 OCR。请使用非敏感样例。各电脑数据相互独立，无需互传文档库。

## 常见问题

- 连接失败时先检查 Docker Desktop 是否正常，端口 55437 是否被占用。在 PowerShell 中运行 `docker ps -a --filter name=docsearch_desktop_21` 查看状态。镜像下载失败可在网络恢复后点“重新连接”。
- Windows 测试程序未签名。请从项目发布页获取文件，用 `Get-FileHash .\DocSearch-v2.1.0-beta.1-win-x64.zip -Algorithm SHA256` 对照发布页摘要。遇到组织安全策略拦截时请联系管理员。
- 关闭窗口会退出本次 API。需要释放数据库资源时运行 `docker stop docsearch_desktop_21-db-1`，再次打开程序会尝试启动数据库。请保留 Docker 数据卷及 `%LOCALAPPDATA%\DocSearch\Desktop21\local.dat`。本机 Windows 账户加密的配置不可跨账号复制。此版与开发环境的 55432 数据库分开。
- 请将问题反馈给组长，附版本、Windows 与 Docker 版本、复现步骤、预期和实际结果、脱敏截图。不要附带 .env、local.dat、私人文档或数据库备份。

## 从源码构建（仅开发者）

在仓库根目录使用 Windows x64、标准 CPython 3.11 虚拟环境及 .NET Framework 4.8。按仓库说明准备 .venv、requirements.txt 和 scripts.model 校验过的本地模型，确认 outputs/DocSearch 尚不存在。用 PowerShell 运行 `.\desktop\build.ps1`，产物位于 outputs/DocSearch。仅重编译界面可加 -CompileOnly。修改后端或启动脚本时需要重新打包。

进入解压目录后可用 PowerShell 运行 `Start-Process .\DocSearch.exe -ArgumentList --verify -Wait`，从 verify.log 读取结果。此模式需要可写目录，会生成截图、使用独立测试库并写入测试历史。请不要直接分享运行过的整个目录。

本包包含 Python、PyMuPDF、PyTorch、Transformers、BAAI/bge-small-zh-v1.5 等第三方组件，各自的许可证及说明见 runtime、相应包的 dist-info 目录和 app/model/README.md。数据库镜像由 Docker 单独获取。
