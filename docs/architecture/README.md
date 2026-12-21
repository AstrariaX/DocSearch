# 架构与调用关系

以 GET /api/categories 为实证。frontend/views/documents.py 经 api_client 调用 backend/main.py 注册的 B 路由，controller 做 HTTP 适配，service 拥有连接上下文，repository 显示参数化查询边界，contracts.Label 由响应模型序列化。backend/config.py 与 backend/db 只对后端和维护脚本开放。实体层横跨控制层与服务层。C 仅作为内部服务，F 独立运行。文档写入、解析、检索、统计均通过同一后端进程协作。

```mermaid
flowchart LR
    U[浏览器] --> S[Streamlit 8501]
    S --> V[B 文档 / D 检索 / E 统计]
    V --> H[frontend.api_client]
    H -->|HTTP JSON 或 multipart| API[FastAPI 8000]
    subgraph server[后端模块化单体]
        API --> CT[Controller 控制层]
        CT --> SV[Service 服务层与事务]
        CT -.验证.-> SC[Schema / contracts 实体层]
        SV -.共享实体.-> SC
        SV --> RP[Repository 数据访问层]
        RP --> DB[psycopg 3 参数绑定]
    end
    DB --> PG[(PostgreSQL 18 + pgvector)]
    F[F 实验与测试] -->|独立测试库| T[(独立 PostgreSQL 测试库)]
    F -->|HTTP 集成测试| API
```

## 模块调用

```mermaid
sequenceDiagram
    participant UI as Streamlit
    participant API as FastAPI
    participant B as B 文档服务
    participant C as C 处理服务
    participant D as D 检索服务
    participant E as E 历史统计
    participant DB as 各模块仓储与 PostgreSQL
    UI->>API: GET /api/categories
    API->>B: list_categories
    B->>DB: SELECT id,name ORDER BY id
    DB-->>B: 分类行
    B-->>API: Label 数组
    API-->>UI: JSON
    Note over UI,DB: 以下为真实上传与检索流程
    UI->>API: POST /api/documents multipart
    API->>B: upload_document
    B->>C: prepare_chunks 事务外处理
    B->>DB: 同一事务写入文档及标签
    B->>C: insert_chunks 同一连接
    C->>DB: 批量写入
    B->>DB: 成功提交或异常回滚
    UI->>API: POST /api/search/semantic
    API->>D: semantic_search
    D->>C: embed_query
    D->>DB: 余弦 Top-K
    D->>E: record_search 独立事务
    E->>DB: 写历史，失败不阻塞检索
    D-->>API: Hit 列表
    API-->>UI: JSON
    UI->>API: GET /api/statistics
    API->>E: get_dashboard_statistics
    E->>DB: 聚合查询
```
