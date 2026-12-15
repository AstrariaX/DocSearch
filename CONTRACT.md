# DocSearch 2.0 公共契约 2.0

本文件与 contracts.py、backend/db/schema.sql 一起冻结。遇到差异先停下冲突部分，向 A 提交可复现示例。以下模块路径就是导入路径。所有签名含参数名、顺序、默认值、返回注解都须保留。单下划线开头的内部函数由各成员自行决定。

## HTTP 契约 v2.0

前端进程只导入 frontend 内的代码和通用库，经 frontend.api_client.request(method, path, **kwargs) 调用 HTTP。path 不含 /api，客户端返回 data，失败抛 ApiError，status=0 表示连接或解析错误。服务默认 http://127.0.0.1:8000 ，Swagger 在 /docs，机器契约在 /openapi.json，包内快照 docs/openapi.json。A 统一维护模型与路由，修改契约需同步签名、快照、测试与版本。后端内部使用下文 Python 函数。

除上传外，请求体为 UTF-8 JSON；响应统一 JSON。URL 前缀 /api。ID 是正整数，路径参数 {id} 按 openapi.json 具体命名。成功 200，创建 201。下表为成功时 data，除 health 和 categories 的 GET 已接真实库，其余是控制层骨架，服务未完成时返回 501。

|方法与相对路径|参数或请求体|data|
|---|---|---|
|GET /health|无|status="ok"，database="connected"，pgvector、version 为字符串，mock 为布尔值|
|GET /categories、GET /tags|无|Label 数组，按 id 升序，不分页|
|POST /categories、POST /tags|{"name":"课程"}|{"id":1}|
|PUT /categories/{category_id}、PUT /tags/{tag_id}|{"name":"课程资料"}|null|
|DELETE /categories/{category_id}、DELETE /tags/{tag_id}|无|null|
|GET /documents|page、page_size|Page&lt;Document&gt;|
|POST /documents|multipart/form-data，见下|{"id":1}|
|GET /documents/{document_id}|无|Document 元数据，不含原文二进制|
|PUT /documents/{document_id}|{"title":"标题","category_id":null,"tag_ids":[1]}|null，标题必填，缺省分类与标签等同清空|
|DELETE /documents/{document_id}|无|null|
|POST /search/keyword、POST /search/semantic|{"query":"事务","category_id":null,"limit":5}|Hit 数组，无命中 []，不另分页|
|GET /history|page、page_size|Page&lt;HistoryItem&gt;，searched_at 和 id 降序|
|GET /statistics|无|Dashboard|

Page 包含 items 数组、page 正整数（默认 1）、page_size 正整数（默认 20，最大 100）、total 非负整数。超过末页 items=[]。小规模骨架先用列表切片，禁止把文件 bytes 和向量带入列表。HistoryItem 含 id、query、mode、category_id 可空、result_count、searched_at。其余字段按下方同名 dataclass，tuple 在 JSON 编码为数组。时间 UTC ISO 8601，接受 Z 或 +00:00。未标可空字段禁止 null。Search 必填 query，category_id 默认 null，limit 默认 5。标签/分类写入与搜索、文档更新的 JSON 拒绝未知键。

上传使用 file（二进制，带原始 filename）和 title 两个必填表单项，category_id 可省略，多个标签重复传 tag_ids 整数项，不传表示无标签。由 frontend.api_client.upload 处理 boundary；B 还要在服务内复核文件及元数据。示例在测试库服务上执行。

```powershell
curl.exe -F "file=@fixtures/database.txt" -F "title=事务" -F "tag_ids=1" -F "tag_ids=2" http://127.0.0.1:8000/api/documents
```

正常示例（契约示意）为 201 `{"data":{"id":8},"error":null}`。删除成功为 200 `{"data":null,"error":null}`。参数越界返回 422 `{"data":null,"error":{"code":"VALIDATION","message":"请求参数或上传内容不符合契约"}}`。错误不回显上传内容、SQL 或凭据。400 INVALID 业务 ValueError，404 NOT_FOUND 目标缺失，405 METHOD，409 CONFLICT 数据库完整性冲突，413 TOO_LARGE 文件超过 20 MiB，422 VALIDATION，500 INTERNAL，501 PENDING，503 UNAVAILABLE 数据库或模型不可用。前端不得将错误渲染为空结果。模拟服务只提供固定正常样本，错误场景请用真实控制层和测试替身。

### 前端独立调试

另开终端运行 python -m uvicorn mocks.http:app --port 8001。在前端 PowerShell 设置 $env:DOCSEARCH_API_URL="http://127.0.0.1:8001" 再运行 python -m streamlit run frontend/app.py。顶部必须显示模拟警告。固定数据不会随写入变化；正式进程不注册模拟路由。退出该终端后另开终端运行正式启动脚本。

## Python 内部接口

### backend.module_B.service

```python
upload_document(file_bytes: bytes, filename: str, title: str, category_id: int | None = None, tag_ids: tuple[int, ...] = ()) -> int
get_document(document_id: int) -> Document
list_documents() -> list[Document]
update_document(document_id: int, title: str, category_id: int | None, tag_ids: tuple[int, ...]) -> None
delete_document(document_id: int) -> None
list_categories() -> list[Label]
create_category(name: str) -> int
rename_category(category_id: int, name: str) -> None
delete_category(category_id: int) -> None
list_tags() -> list[Label]
create_tag(name: str) -> int
rename_tag(tag_id: int, name: str) -> None
delete_tag(tag_id: int) -> None
```

### backend.module_C.service

```python
prepare_chunks(file_bytes: bytes, filename: str) -> list[Chunk]
insert_chunks(conn: Connection, document_id: int, chunks: list[Chunk]) -> int
```

### backend.module_C.embeddings

```python
embed_query(text: str) -> list[float]
```

### backend.module_D.service

```python
keyword_search(query: str, category_id: int | None = None, limit: int = 5) -> list[Hit]
semantic_search(query: str, category_id: int | None = None, limit: int = 5) -> list[Hit]
```

### backend.module_E.service

```python
list_history() -> list[HistoryItem]
```

HistoryItem 在 backend.module_E.schemas 定义。

### backend.module_E.history

```python
record_search(query: str, mode: Mode, result_count: int, category_id: int | None = None) -> bool
```

### backend.module_E.statistics

```python
get_dashboard_statistics() -> Dashboard
```

### module_F.generate_data

```python
generate_data(conn: Connection, count: int, seed: int = 42) -> int
```

### module_F.benchmark

```python
benchmark(conn: Connection) -> list[Trial]
```

### module_F.evaluate_search

```python
evaluate_search(queries: list[str]) -> list[Comparison]
```

### frontend.views.documents

```python
render() -> None
```

### frontend.views.search

```python
render() -> None
```

### frontend.views.dashboard

```python
render() -> None
```

## 数据和错误

```python
"""公开类型和可检查的签名。业务代码从各 module_X 导入。"""
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from psycopg import Connection

BASE_VERSION = "2.0"
CONTRACT_VERSION = "2.0"
DIM = 512
Mode = Literal["keyword", "semantic"]


class PendingModule(NotImplementedError):
    """基础包保留的未实现入口。"""


class ModelError(RuntimeError):
    """模型不可用或推理失败。"""


@dataclass(frozen=True)
class Label:
    id: int
    name: str


@dataclass(frozen=True)
class Document:
    id: int
    filename: str
    title: str
    category_id: int | None
    tag_ids: tuple[int, ...]
    created_at: datetime


@dataclass(frozen=True)
class Chunk:
    chunk_index: int
    page_no: int | None
    content: str
    embedding: list[float]


@dataclass(frozen=True)
class Hit:
    document_id: int
    filename: str
    title: str
    chunk_index: int
    page_no: int | None
    content: str
    similarity: float | None


@dataclass(frozen=True)
class Dashboard:
    documents: int
    searches: int
    by_category: dict[str, int]
    by_tag: dict[str, int]
    by_mode: dict[Mode, int]


@dataclass(frozen=True)
class Trial:
    indexed: bool
    rows: int
    execution_ms: float
    plan: str


@dataclass(frozen=True)
class Comparison:
    query: str
    keyword_ids: list[int]
    semantic_ids: list[int]
```

- 字段必填，只有标注 None 的值允许空。ID 为正整数。时间从 timestamptz 读为带时区 UTC datetime，交换格式如 2026-12-15T08:00:00+00:00，页面可转 Asia/Shanghai。空列表返回 []。命令函数返回 None。不要返回裸 SQL 行或 DataFrame 代替 dataclass。
- B 传原始 bytes（1 字节至 20 MiB，含上限 20971520 字节）。文件名先把反斜线转 / 后取最后一段、strip、拒绝控制字符与空主名，保留原大小写，最长 255，扩展名大小写不敏感，只有 .pdf、.txt。禁止按用户路径写盘。UTF-8 可带 BOM，PDF 必须有文本层。按原文 SHA-256 去重。标题去空白后 1–200 字，分类 1–80、标签 1–40，按名称精确唯一，分类保留名「未分类」禁止创建。tag_ids 升序去重。更新替换完整标题、分类和标签集合，None 清分类，() 清标签；列表按文档 id 降序、字典 id 升序。
- C 对每页独立清洗分块，PDF 物理页从 1 开始，跳过空白页不重排页码，TXT 页码 None。全篇 chunk_index 从 0 连续。content 为可定位的原文片段。不得静默截断超长文本，按 tokenizer 容量分块。prepare_chunks 不能返回空。insert_chunks 返回实际插入数。
- 正式向量统一 BAAI/bge-small-zh-v1.5、CPU、L2 归一化、512 个有限 Python float，禁止全零或随机替代。文档不加指令，查询去空白后前缀「为这个句子生成表示以用于检索相关文章：」。模型路径见 config.MODEL_DIR，先跑 scripts.model，C 只加载本地并缓存。同一数据库不混用模型。
- D 搜索文本 strip 后 1–500 字，limit 为 1–50，category_id=None 不限分类。以块为单位返回，含全文块、原文件名和标题。关键词按字面不区分大小写子串匹配（可用 strpos(lower(content),lower(%s))），按首次出现位置升序，similarity=None。语义按 embedding <=> %s::vector 距离升序，similarity=1−距离，约在 [-1,1]，不当概率。并列均按块 id 升序。无命中也记录，筛选不存在的正 ID 返回 []，记录时 category_id 传 None 以满足外键。D 页面只从 GET /api/categories 取筛选项。D 仓储通过 SQL 过滤。
- E 返回当前总量。by_category 含零文档分类和「未分类」，by_tag 含零引用标签，按文档去重，by_mode 必含 keyword、semantic 两键，无数据为 0。历史记录实际返回的块数。不记录无效请求。D 成功搜索后调用一次 E，包括 0 命中，页面重绘不重复写。
- F 的 count 是新增文档数，返回实际数量，固定 seed 可重现实验输入。Trial.rows 是计划实际返回行数，execution_ms 是计划执行时间，plan 保存原文。Comparison 两个列表按 Top-5 块命中顺序保留文档 ID，可重复。evaluate_search 仅在 DOCSEARCH_TEST=1 下调用 D，禁止对正式库做任何实验。
- 非法输入/空文档/重复内容等业务错误抛 ValueError，更新删除目标不存在抛 LookupError，模型失败抛 contracts.ModelError；底层未转换的数据库错误用 psycopg.Error，保留异常链。PendingModule 仅用于未交付占位。页面给中文提示，日志不得打印密码、原文或连接串。E.record_search 自己处理写入错误并返回 False，D 仅在记录历史的小范围捕获 Exception 并记录脱敏警告，检索结果照常返回，不能吞掉搜索本身的错误。

## 连接与调用

backend/config.py 读取根目录 .env，系统变量优先。所有 SQL 经 backend.db.connection.connect(*, test: bool = False) -> psycopg.Connection，默认元组行、非自动提交，with 成功提交、异常回滚并关闭。测试进程由根 conftest 强制走测试库。外部参数全部用 %s 绑定，向量用 vector_param(values: list[float]) -> str 后 %s::vector。动态标识符只能用白名单和 psycopg.sql.Identifier。

B 在事务外调用 backend.module_C.service.prepare_chunks，随后在一次 with connect() 内写 documents RETURNING id、document_tags，再将同一 conn 交给 insert_chunks，核对数量后统一提交。C 不新建连接、不提交、不回滚、不关闭。异常必须传出 with。B 删除同样单事务，依赖外键级联。D 调 backend.module_C.embeddings.embed_query，读事务结束后调 backend.module_E.history.record_search，后者单独连接。F 传入连接由调用方管理，先 require_test(conn)，索引对比用测试专用表或事务内临时更改并回滚。三个 render() 无参数，由 frontend/app.py 调用；C、F 无页面。

## 独立开发示例

在 pytest 中按模块导入依赖，替换使用位置。不要在正式代码写 mock 开关。

```python
from backend.module_C import service, embeddings
from backend.module_E import history
from mocks import c, e

def test_with_doubles(monkeypatch):
    monkeypatch.setattr(service, "prepare_chunks", c.prepare_chunks)
    monkeypatch.setattr(service, "insert_chunks", c.insert_chunks)
    monkeypatch.setattr(embeddings, "embed_query", c.embed_query)
    e.calls.clear()
    monkeypatch.setattr(history, "record_search", e.record_search)
    # 在这里调用自己的 B 或 D 接口，再断言持久化结果或 e.calls
```

若使用 from ... import 函数，改替换调用方绑定。预置库来自 python -m backend.db.init --test --seed。新库有 2 文档、3 块、2 分类、2 标签、3 关联、2 历史。mock 查询「向量」配合 D 的 SQL 预期第一项为 index.pdf 第 2 页，chunk_index=1、similarity=1.0；「索引」对应第 1 页；其他非空词对应 TXT。测试基向量只用于验证 SQL。正式效果评估须用没有这些样本的独立库和真实向量。

正常示例：B 上传非重复 a.txt 返回新 id，C 产生 Chunk(0, None, "事务", 向量)，D 关键词返回 Hit(id, "a.txt", "示例", 0, None, "事务", None)。边界：空库关键词返回 []，历史 count=0，limit=1 最多一条。空白查询、limit=0、损坏 PDF、空 TXT 抛 ValueError。模型缺失抛 ModelError，不写文档；中途分块失败，文档、标签关联和分块均不可见。
