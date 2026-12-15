"""全部 ZIP 为临时构造，绝不写入真实模块。"""
import json
from zipfile import ZipFile
import pytest
from scripts import package as pkg, integrate as merge


def put(path, data=b"sample"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def make(root, role="B"):
    mod = root / pkg.module_dir(role)
    docs = root / "deliverables" / role
    for name in pkg.DOCS:
        put(docs / name)
    for name in ["__init__", *pkg.CODE[role].split()]:
        put(mod / (name+".py"), b"# simulated\n")
    tests = "system_tests" if role == "F" else "tests"
    put(mod / tests / "test_demo.py", b"def test_demo(): pass")
    if role in "BDE":
        put(docs / "screenshots/demo.png")
        put(root / pkg.VIEWS[role], b"# view")
    put(root / ".env", b"private")
    put(root / "module_A/other.py")
    put(mod / "__pycache__/cache.pyc")
    return pkg.pack(role, root=root)


@pytest.mark.parametrize("role", list("BCDEF"))
def test_roles(tmp_path, role):
    meta, files = pkg.read(make(tmp_path, role))
    assert meta["role"] == role and meta["version"] == 1
    assert not any(x in name for x in [".env", "module_A", ".pyc"] for name in files)
    if role in "BCDEF":
        with pytest.raises(ValueError, match="缺少"):
            pkg.pack(role, "final", tmp_path)
        put(tmp_path / "deliverables" / role / pkg.REPORT)
        for name in pkg.EXTRAS.get(role, []):
            put((tmp_path if name.startswith("module_") else tmp_path / "deliverables" / role) / name)
        assert pkg.read(pkg.pack(role, "final", tmp_path))[0]["stage"] == "final"


def test_missing_and_secret(tmp_path):
    with pytest.raises(ValueError, match="缺少"):
        pkg.pack("C", root=tmp_path)
    make(tmp_path)
    put(tmp_path / "backend/module_B/bad.py", b"password='simulated'")
    with pytest.raises(ValueError, match="敏感"):
        pkg.pack("B", root=tmp_path)


@pytest.mark.parametrize("change", ["../outside.py", "C:/file.py", "backend/module_D/service.py", "frontend/views/search.py", "frontend/app.py",
    "module_B/../config.py", "module_B/a\\b.py", "module_B/aux.py", "module_B/.env",
    "contracts.py", "module_B/a.bat", "backend/module_B/SERVICE.py", "missing", "checksum",
    "base_version", "contract_version"])
def test_invalid_zip(tmp_path, change):
    meta, files = pkg.read(make(tmp_path))
    if change in ("base_version", "contract_version"):
        meta[change] = "0.0"
    elif change == "missing":
        files.pop(pkg.DOCS[0])
    elif change == "checksum":
        files["frontend/views/documents.py"] = b"# tampered"
    else:
        files[change] = b"# unsafe"
    path = tmp_path / "bad.zip"
    with ZipFile(path, "w") as z:
        z.writestr("manifest.json", json.dumps(meta))
        for n, body in files.items():
            z.writestr(n, body)
    with pytest.raises(ValueError):
        pkg.read(path)


def test_preview_confirm_rollback(tmp_path, monkeypatch):
    source = tmp_path / "src"
    path = make(source)
    root = tmp_path / "target"
    put(root / "received/misnamed.zip", path.read_bytes())
    put(source / "frontend/views/documents.py", b"# version two")
    path2 = pkg.pack("B", root=source)
    put(root / "received/second.zip", path2.read_bytes())
    page = put(root / "frontend/views/documents.py", b"# original")
    monkeypatch.setattr("sys.argv", ["integrate.py"])
    merge.main(root)
    assert page.read_bytes() == b"# original"
    monkeypatch.setattr("sys.argv", ["integrate.py", "--select", "B:v02", "--apply"])
    monkeypatch.setattr("builtins.input", lambda prompt: "no")
    merge.main(root)
    assert page.read_bytes() == b"# original"
    monkeypatch.setattr("builtins.input", lambda prompt: "B:v02")
    merge.main(root)
    assert page.read_bytes() == b"# version two"
    key = next((root / "backups").iterdir()).name
    assert (root / "deliverables/B" / pkg.DOCS[0]).exists()
    merge.rollback(root, key)
    assert page.read_bytes() == b"# original" and not (root / "backend/module_B/service.py").exists()
    put(root / "received/copy.zip", path2.read_bytes())
    with pytest.raises(ValueError, match="冲突"):
        merge.main(root)


def test_failure_restores(tmp_path, monkeypatch):
    meta, files = pkg.read(make(tmp_path / "src"))
    root = tmp_path / "target"
    page = put(root / "frontend/views/documents.py", b"# original")
    normal = merge.replace
    def fail_once(path, data):
        if path == root / "backend/module_B/service.py":
            raise OSError("simulated")
        normal(path, data)
    monkeypatch.setattr(merge, "replace", fail_once)
    with pytest.raises(OSError):
        merge.apply(root, meta, files)
    assert page.read_bytes() == b"# original"
    assert not (root / "backend/module_B/__init__.py").exists()
