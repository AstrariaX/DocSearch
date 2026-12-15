"""仅用标准库。发送、接收两端共用白名单。"""
import argparse
import ast
import hashlib
import json
import os
import re
import stat
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
DOCS = "模块说明.md 测试结果.md Git记录.md PPT素材.md 答辩知识点.md 额外依赖.txt".split()
REPORT = "个人技术工作总结报告.md"
EXTRAS = {"E": ["答辩.pptx"], "F": ["系统测试报告.md", "演示流程.md", "验收清单.md",
           "module_F/results/原始数据.csv", "module_F/results/性能.png", "module_F/results/分析.md"]}
CODE = {"B": "controller service repository schemas", "C": "service parser embeddings repository schemas",
        "D": "controller service repository schemas", "E": "controller history statistics service repository schemas",
        "F": "generate_data benchmark evaluate_search"}
VIEWS = {"B": "frontend/views/documents.py", "D": "frontend/views/search.py",
         "E": "frontend/views/dashboard.py"}


def module_dir(role):
    return "module_F" if role == "F" else "backend/module_" + role


def is_code(name, role):
    return name.startswith(module_dir(role) + "/") or name == VIEWS.get(role)


MAX = 100 * 1024 * 1024
SECRET = re.compile(r"""(?i)postgres(?:ql)?://[^/\s:]+:[^@\s]+@|-----BEGIN [A-Z ]*PRIVATE KEY|(?:password|api[_-]?key|access[_-]?token)\s*[:=]\s*['"]?[A-Za-z0-9_\-+/]{6,}|\b(?:sk-|hf_)[a-zA-Z0-9_-]{20,}""")


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def versions():
    tree = ast.parse((ROOT / "contracts.py").read_text(encoding="utf8"))
    return {n.targets[0].id.lower(): ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and n.targets[0].id in {"BASE_VERSION", "CONTRACT_VERSION"}}


def safe(path, root):
    ensure(path.is_relative_to(root), f"越界 {path}")
    for part in [path, *path.parents]:
        if part == root:
            break
        if part.exists() or part.is_symlink():
            ensure(not part.is_symlink() and not (getattr(part.lstat(), "st_file_attributes", 0) & 1024),
                   f"禁止链接或重解析点 {part}")
    ensure(path.resolve().is_relative_to(root.resolve()), f"越界 {path}")
    return path


def allowed(name, role):
    ensure(len(name) <= 160 and re.fullmatch(r"[\w./-]+", name), f"非法路径 {name!r}")
    for p in name.split("/"):
        ensure(p and not p.startswith(".") and not p.endswith(".") and
               not re.match(r"(?i)^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", p), f"非法路径 {name}")
    test = "system_tests" if role == "F" else "tests"
    valid = (name in DOCS or name == REPORT or name == VIEWS.get(role) or name in EXTRAS.get(role, []) or
             re.fullmatch(fr"{module_dir(role)}/({test}/)?[a-zA-Z_]\w*\.(py|sql)", name) or
             (role == "F" and re.fullmatch(r"module_F/results/[\w.-]+\.(csv|png|md)", name)) or
             re.fullmatch(r"screenshots/[\w.-]+\.(png|jpg|jpeg)", name))
    ensure(valid, f"越权或不支持的文件 {name}")


def check_files(files, role, stage):
    ensure(role in CODE and stage in ("draft", "code", "final"), "角色或阶段无效")
    ensure(len(files) < 500 and sum(map(len, files.values())) <= MAX, "超出 499 文件或 100 MiB")
    ensure(len({n.casefold() for n in files}) == len(files), "文件名大小写冲突")
    for name, data in files.items():
        allowed(name, role)
        if name.endswith((".py", ".md", ".txt", ".sql", ".csv")):
            body = data.decode("utf-8-sig")
            ensure(not SECRET.search(body), f"疑似敏感信息 {name}")
            if name.endswith(".py"):
                ast.parse(body, filename=name)
                if stage != "draft" and "/tests/" not in name and "/system_tests/" not in name:
                    ensure("raise PendingModule" not in body and "开发中 ·" not in body, f"仍含占位 {name}")
            else:
                ensure(body.strip(), f"空材料 {name}")
        else:
            ensure(data, f"空文件 {name}")
    module = module_dir(role) + "/"
    needed = [module + x + ".py" for x in ["__init__", *CODE[role].split()]] + DOCS
    if role in VIEWS:
        needed.append(VIEWS[role])
    tests = module + ("system_tests/" if role == "F" else "tests/")
    missing = [n for n in needed if n not in files]
    if not any(n.startswith(tests + "test_") and n.endswith(".py") and b"def test_" in d for n,d in files.items()):
        missing.append(tests + "test_*.py")
    if role in "BDE" and stage == "final" and not any(n.startswith("screenshots/") for n in files):
        missing.append("screenshots/ 功能截图")
    if stage == "final":
        if REPORT not in files:
            missing.append(REPORT)
        missing.extend(n for n in EXTRAS.get(role, []) if n not in files)
    ensure(not missing, "缺少 " + "、".join(missing))


def hashes(files):
    return {k: hashlib.sha256(v).hexdigest() for k,v in sorted(files.items())}


def pack(role, stage="code", root=ROOT):
    ensure(role in CODE, "仅接受 B/C/D/E/F")
    files = {}
    if role in VIEWS:
        view = safe(root / VIEWS[role], root)
        if view.is_file():
            files[VIEWS[role]] = view.read_bytes()
    for base, prefix in [(root / module_dir(role), module_dir(role) + "/"), (root / "deliverables" / role, "")]:
        safe(base, root)
        for path in sorted(base.rglob("*")):
            safe(path, root)
            if not path.is_file() or any(p.startswith(".") or p == "__pycache__" for p in path.relative_to(base).parts):
                continue
            name = prefix + path.relative_to(base).as_posix()
            allowed(name, role)
            ensure(prefix or not is_code(name, role), "交付材料目录禁止放代码")
            ensure(path.stat().st_size <= MAX, "文件过大")
            files[name] = path.read_bytes()
    check_files(files, role, stage)
    # 不把本机真实密码随日志或源码发出，即使它出现在非配置字段。
    local = root / ".env"
    secrets = [os.getenv("DB_PASSWORD", "")]
    if local.is_file():
        for line in local.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip().upper() == "DB_PASSWORD":
                secrets.append(value.strip().strip(chr(34) + chr(39)))
    for name, data in files.items():
        ensure(not any(s and s.encode() in data for s in secrets), f"检测到本机密码 {name}")
    out = safe(root / "outputs", root)
    out.mkdir(exist_ok=True)
    numbers = [int(m[1]) for p in out.iterdir() if (m := re.fullmatch(role+r"_交付成果_v(\d+)\.zip", p.name))]
    version = max(numbers, default=0) + 1
    path = out / f"{role}_交付成果_v{version:02}.zip"
    meta = dict(role=role, version=version, stage=stage, files=hashes(files), **versions())
    with ZipFile(path, "x", compression=ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(meta, ensure_ascii=False, indent=2))
        z.writestr("screenshots/", b"")
        for name, data in files.items():
            z.writestr(name, data)
    print("已生成，请人工复核截图、文档及密钥后发送", path)
    return path


def unique(pairs):
    ensure(len(pairs) == len(dict(pairs)), "manifest 重复键")
    return dict(pairs)


def read(path):
    with ZipFile(path) as z:
        entries = z.infolist()
        ensure(len(entries) <= 501 and sum(i.file_size for i in entries) <= MAX + 200000, "压缩包超限")
        ensure(len({i.filename.casefold() for i in entries}) == len(entries), "重复条目")
        for i in entries:
            ensure(i.orig_filename == i.filename and not stat.S_ISLNK(i.external_attr >> 16), "路径异常或符号链接")
        ensure("manifest.json" in z.namelist() and z.getinfo("manifest.json").file_size <= 200000, "清单缺失或过大")
        meta = json.loads(z.read("manifest.json"), object_pairs_hook=unique)
        role, version = meta["role"], meta["version"]
        ensure(role in CODE and type(version) is int and version > 0, "角色或版本错误")
        ensure(all(meta.get(k) == v for k,v in versions().items()), "基础包或契约版本冲突")
        files = {}
        for i in entries:
            if i.filename not in ("manifest.json", "screenshots/"):
                allowed(i.filename, role)
                files[i.filename] = z.read(i)
        check_files(files, role, meta["stage"])
        ensure(meta["files"] == hashes(files), "清单或 SHA-256 不一致")
        return meta, files


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("role", nargs="?")
    parser.add_argument("--stage", choices=["draft", "code", "final"])
    args = parser.parse_args()
    try:
        pack((args.role or input("提交角色 B/C/D/E/F：")).strip().upper(),
             args.stage or ("code" if args.role else input("阶段 draft/code/final [code]：").strip() or "code"))
    except Exception as exc:
        raise SystemExit(f"打包失败：{exc}")
