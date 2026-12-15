"""仅 A 发布初始骨架时运行。明列文件，防止误发本机环境。"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "": """.env.example .gitignore .gitattributes AGENTS.md GIT_GUIDE.md GIT_AI.md compose.yaml conftest.py CONTRACT.md
           contracts.py PROJECT_PLAN.md pytest.ini README.md requirements-core.txt
           requirements.txt DEVELOPMENT_LOG.md""",
    "frontend": "__init__.py api_client.py app.py",
    "frontend/views": "__init__.py documents.py search.py dashboard.py",
    "backend": "__init__.py common.py config.py health.py main.py",
    "backend/db": "__init__.py connection.py status.py init.py optional_hnsw.sql schema.sql seed.sql",
    "docs/architecture": "README.md system.mmd calls.mmd",
    "docs/personal_reports": " ".join(f"{r}_个人技术工作总结报告_模板.md" for r in "ABCDEF"),
    "docs": "openapi.json 第三方组件.md defense_outline.md ppt_outline.md report_template.md",
    "docs/database": "设计与字典.md 运维.md er.mmd",
    "fixtures": "database.txt index.pdf make_pdf.py",
    "mocks": "__init__.py c.py e.py http.py",
    "backend/module_B": "__init__.py repository.py schemas.py controller.py service.py tests/__init__.py",
    "backend/module_C": "__init__.py repository.py schemas.py embeddings.py parser.py service.py tests/__init__.py",
    "backend/module_D": "__init__.py repository.py schemas.py controller.py service.py tests/__init__.py",
    "backend/module_E": "__init__.py repository.py schemas.py controller.py service.py history.py statistics.py tests/__init__.py",
    "module_F": "__init__.py benchmark.py evaluate_search.py generate_data.py system_tests/__init__.py",
    "scripts": """__init__.py base.py folders.py launch.py integrate.py model.bat model.py package.py preview.bat
                  setup.bat start.bat submit.bat test.bat""",
    "tasks": "A.md B.md C.md D.md E.md F.md",
    "tests": "test_base.py test_database.py test_formal.py test_handoff.py test_http.py",
}
DIRECTORIES = ["backups", "outputs", "received", "module_F/results", "deliverables/A",
               *(f"deliverables/{role}/screenshots" for role in "BCDEF")]


def build(target: Path) -> None:
    files = {}
    for folder, names in SOURCES.items():
        for name in names.split():
            src = ROOT / folder / name
            if src.is_symlink() or src.resolve() != src:
                raise ValueError(f"拒绝链接 {src}")
            data = src.read_bytes()
            if (folder, name) in {("backend/module_B", "service.py"), ("backend/module_C", "repository.py"),
                                  ("backend/module_D", "service.py"), ("backend/module_E", "statistics.py"),
                                  ("module_F", "generate_data.py")}:
                if b"raise PendingModule" not in data:
                    raise ValueError(f"已进入业务开发阶段 {src}")
            files["DocSearch/" + src.relative_to(ROOT).as_posix()] = data
    with ZipFile(target, "x", compression=ZIP_DEFLATED) as z:
        for directory in DIRECTORIES:
            z.writestr(f"DocSearch/{directory}/", b"")
        for name, data in files.items():
            z.writestr(name, data)
    with ZipFile(target) as z:
        if z.testzip() or any(z.read(k) != v for k,v in files.items()):
            raise RuntimeError("压缩包回读失败")
    print(target, len(files), "个文件，已回读")


if __name__ == "__main__":
    build(ROOT.parent / "DocSearch_基础开发包_v2.0.zip")
