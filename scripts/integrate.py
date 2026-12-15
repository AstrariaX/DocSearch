"""仅预览，指定版本并键入确认词后才写入。"""
import argparse
import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path

if __package__:
    from .package import ROOT, CODE, safe, read, ensure, allowed, hashes, is_code
else:
    from package import ROOT, CODE, safe, read, ensure, allowed, hashes, is_code


def log(root, message):
    print(message)
    path = safe(root / "outputs/integration.log", root)
    path.parent.mkdir(exist_ok=True)
    with path.open("a", encoding="utf8") as f:
        print(datetime.now().isoformat(), message, file=f)


def scan(root):
    inbox = safe(root / "received", root)
    inbox.mkdir(exist_ok=True)
    found = {}
    for path in sorted(inbox.glob("*.zip")):
        try:
            meta, files = read(safe(path, root))
            key = f"{meta['role']}:v{meta['version']:02}"
            found.setdefault(key, []).append((path, meta))
            log(root, f"{path.name} → {key} {meta['stage']} 通过静态检查，共 {len(files)} 个文件")
        except Exception as exc:
            log(root, f"拒绝 {path.name!r} {exc!r}")
    for key, items in found.items():
        if len(items) > 1:
            log(root, f"冲突 {key} 重复版本，须人工核实")
    return found


def targets(root, role, names):
    ensure(role in CODE, "非法角色")
    result = {}
    for n in names:
        allowed(n, role)
        dst = root / n if is_code(n, role) else root / "deliverables" / role / n
        result[n] = safe(dst, root)
        ensure(not dst.exists() or dst.is_file(), f"目标冲突 {dst}")
    ensure(len(set(result.values())) == len(result), "目标重复")
    return result


def replace(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, path)


def rollback(root, key, automatic=False):
    ensure(re.fullmatch(r"[B-F]_\d{20}", key), "备份编号无效")
    folder = safe(root / "backups" / key, root)
    record = json.loads(safe(folder / "journal.json", root).read_text(encoding="utf8"))
    paths = targets(root, key[0], record["after"])
    before = {n: safe(folder / "before" / n, root).read_bytes() for n in record["before"] if n in paths}
    ensure(hashes(before) == record["before"], "备份不完整")
    current = {n: p.read_bytes() for n,p in paths.items() if p.exists()}
    if not automatic:
        for n in paths:
            digest = hashes({n: current[n]}).get(n) if n in current else None
            ensure(digest in (record["after"][n], record["before"].get(n)), f"整合后又被修改，请人工恢复 {n}")
    for n, dst in paths.items():
        if n in before:
            replace(dst, before[n])
        elif dst.exists():
            saved = safe(folder / "withdrawn" / n, root)
            saved.parent.mkdir(parents=True, exist_ok=True)
            ensure(not saved.exists(), "回滚暂存冲突")
            dst.rename(saved)
    log(root, f"已恢复 {key}，新增文件移入 withdrawn")


def apply(root, meta, files):
    role = meta["role"]
    paths = targets(root, role, files)
    key = role + "_" + datetime.now().strftime("%Y%m%d%H%M%S%f")
    folder = safe(root / "backups" / key, root)
    folder.mkdir(parents=True)
    before = {n: p.read_bytes() for n,p in paths.items() if p.exists()}
    for n, data in before.items():
        replace(folder / "before" / n, data)
    record = dict(before=hashes(before), after=hashes(files), manifest=meta)
    replace(folder / "journal.json", json.dumps(record, ensure_ascii=False, indent=2).encode())
    log(root, f"备份 {key}。恢复命令 python scripts/integrate.py --rollback {key}")
    try:
        for n, dst in paths.items():
            replace(dst, files[n])
        ensure(hashes({n: p.read_bytes() for n,p in paths.items()}) == record["after"], "写入校验失败")
    except BaseException:
        rollback(root, key, automatic=True)
        raise
    log(root, f"已写入 {role} v{meta['version']:02}，请审核代码和额外依赖后手动运行 scripts/test.bat")
    return key


def main(root=ROOT):
    parser = argparse.ArgumentParser()
    parser.add_argument("--select", help="例如 B:v02")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--rollback")
    args = parser.parse_args()
    if args.rollback:
        ensure(not args.apply and not args.select, "请单独执行回滚")
        if input(f"恢复 {args.rollback}？输入 RESTORE 确认：") == "RESTORE":
            rollback(root, args.rollback)
        return
    found = scan(root)
    if not found:
        log(root, "没有合格的成果 ZIP")
        ensure(not args.apply and not args.select, "指定的成果不可用")
        return
    if args.apply:
        ensure(args.select, "写入必须通过 --select 指定角色和版本")
    if args.select:
        ensure(args.select in found and len(found[args.select]) == 1, "版本不存在或存在冲突")
    for key, items in found.items():
        if len(items) != 1 or (args.select and key != args.select):
            continue
        path, meta = items[0]
        same, files = read(path)
        ensure(meta == same, "扫描后文件已变化")
        log(root, f"预览 {key}，来源 {path.name}")
        for dst in targets(root, meta["role"], files).values():
            log(root, ("覆盖 " if dst.exists() else "新建 ") + str(dst.relative_to(root)))
        if args.apply and input(f"确认已审阅，输入 {key} 整合：") == key:
            apply(root, meta, files)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(ROOT, f"整合中止 {exc!r}")
        raise SystemExit(1)
