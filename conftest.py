import os
import pytest

os.environ["DOCSEARCH_TEST"] = "1"


def pytest_addoption(parser):
    parser.addoption("--db", action="store_true", help="运行已初始化测试库的用例")
    parser.addoption("--formal", action="store_true", help="对真实交付进行验收，自动包含数据库用例")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--formal"):
        return
    for item in items:
        if "formal" in item.keywords:
            item.add_marker(pytest.mark.skip(reason="真实验收请用 python -m scripts.verify --formal-only"))
        elif "db" in item.keywords and not config.getoption("--db"):
            item.add_marker(pytest.mark.skip(reason="初始化独立测试库后加 --db"))
