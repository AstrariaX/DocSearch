# 第一次使用 Git · DocSearch

正式代码通过 [AstrariaX/DocSearch](https://github.com/AstrariaX/DocSearch) 共享。main 是 A 维护的整合版，member-B 至 member-F 为五名成员各自的开发线。提交记录是实践证据。ZIP 只供备份、材料和应急，不要解压覆盖克隆目录。已用旧包开工的人先保留旧目录，再从新分支手动迁移自己真实编写的部分。

## 1　准备本人的账号

在 [Git 官网](https://git-scm.com/downloads) 安装 Git，Windows 可用默认选项；偏好图形界面可再安装 [GitHub Desktop](https://desktop.github.com/)。在浏览器用自己的账号登录 GitHub，打开 A 发来的邮件或 GitHub 通知，点击 Accept invitation。在浏览器打开项目确认有权限。Desktop 在 File → Options → Accounts 登录；命令行首次访问时可通过 Git Credential Manager 弹出的浏览器确认。密码、验证码和令牌只在官方认证页输入，不发给 AI。

## 2　A 首次建库或核对

已有仓库时直接查看项目 Settings，确认可见性，建议 Private。新建时在 GitHub 选择 New repository，输入 DocSearch，选 Private，已有本地代码时不要额外初始化 README、许可或 .gitignore。参阅 [创建仓库](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository)。

A 在项目根执行 git remote -v、git branch -avv、git status。已有 origin 不重复添加。无 origin 才执行 git remote add origin https://github.com/AstrariaX/DocSearch.git。已有基线提交和远程分支时跳过首次发布。全新项目仅在 main 完成身份配置、逐项暂存及检查后提交基础工程，再用 git branch member-B main 为每个尚不存在的成员分支建立相同起点。确认远端无冲突且获授权后先 git push -u origin main，再 git push -u origin member-B member-C member-D member-E member-F。分支起点不计作成员贡献。

A 进入 Settings → Collaborators → Add people，逐一核实五个人的 GitHub 用户名后邀请。成员要自行接受。见 [GitHub 协作者说明](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-personal-account-on-github/managing-access-to-your-personal-repositories/inviting-collaborators-to-a-personal-repository)。不要共享 A 的账号。能设置保护规则时可限制 main 合并，否则由 A 审核并靠团队约定执行。

## 3　成员取代码与切换分支

以下以 B 为例。其他人替换字母和允许目录。在空的父目录打开 PowerShell，按行执行。不要把示例姓名或邮箱原样提交。

```powershell
git clone https://github.com/AstrariaX/DocSearch.git
cd DocSearch
git config --local user.name "本人公开姓名或账号"
git config --local user.email "本人 GitHub 已验证邮箱或 noreply 地址"
git fetch origin
git branch -a
git switch --track origin/member-B
git status -sb
```

本地已有分支时用 git switch member-B。找不到远端分支先联系 A。Desktop 可用 File → Clone repository，Current branch 选择 member-B。确认当前分支正确才运行 setup.bat。将整个克隆目录交给 AI，复制 tasks/B.md 首段及 GIT_AI.md。所有成员各自在自己的电脑上工作。

## 4　提交与推送

只在本人分支更新，先 git status 确保工作区干净再 git pull --ff-only。开发后查看实际改动和新增文件，运行本人测试与公共测试。以下路径只适用于 B。

```powershell
git branch --show-current
git status --short
git diff
git add -- backend/module_B frontend/views/documents.py
git diff --cached --stat
git diff --cached
git commit -m "B 实现文档上传事务并验证失败回滚"
git push -u origin member-B
git log -1 --oneline
```

提交文字须与实际内容一致。C 仅 backend/module_C；D 用 backend/module_D 与 frontend/views/search.py；E 用 backend/module_E 与 frontend/views/dashboard.py；F 仅 module_F，实验结果走材料包。Desktop 在 Changes 只勾自己的文件，写 Summary，Commit to member-B，再 Push origin。检查浏览器里提交作者与本人关联。不要使用 git add .，更不要提交凭据、.env、权重、虚拟环境或数据库卷。

## 5　向 A 请求合并与返工

在 GitHub 进入 Pull requests → New pull request，base 选 main，compare 选本人 member-B。检查 Files changed 只含授权文件，填写变更、依赖、测试命令、真实结果、尚未解决的问题及模拟范围，再 Create pull request。将链接交 A。参阅 [创建 PR](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request)。评审后仍在同一分支修改，重新测试、commit、push，未关闭 PR 会更新；旧 PR 已合并则新建。保留长期成员分支。A 审文件、SQL、测试、数据隔离与凭据，确认后选择 Create a merge commit 保留原提交，合并后在 main 执行 git pull --ff-only 再回归。

如发生冲突、拒绝推送、误改他人目录或分支不符，停止写入。保留现场，发送分支名、git status、冲突文件、操作与脱敏错误给 A，协商保留的内容，解决后双方复测。禁止强推、重写历史、删除分支、丢弃改动或替别人补提交。未经确认不要自行合并。
