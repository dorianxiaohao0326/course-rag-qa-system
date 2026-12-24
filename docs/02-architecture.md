# 软件工程课程知识问答与知识检索系统 · 架构与接口契约

**SAD-001 v1.1 · Phase 2 增量**　依据 [SRS-001 v1.1](01-requirements.md)。示例为脱敏契约样例，目录为计划结构。

## 1. 架构决策

采用单进程 Flask 模块化单体。单用户在本机运行，Vue 只访问同源的 /api。开发时由 Vite 代理，演示时可由 Flask 提供构建后的静态资源。前后端默认仅监听回环地址。Windows 与 Linux 均计划用项目根目录下的 `python run.py` 启动，路径基于项目文件位置解析。

```mermaid
flowchart TB
  U[学习者] --> V[Vue 3 知识库 / 检索 / 问答 / 设置]
  V -->|HTTP| R[Flask 路由与参数校验]
  subgraph S[应用服务层]
    D[DocumentService]
    Q[QueryService]
    C[ConfigService]
  end
  R --> D
  R --> Q
  R --> C
  D --> P[Parser 与 Chunker]
  D --> DB[CourseRepository]
  Q --> DB
  Q --> T[Retriever]
  Q --> G[AnswerGenerator]
  Q --> C
  DB --> SQL[(SQLite)]
  T --> TF[内存 TF-IDF 索引]
  G --> L[本地原文摘录]
  G -->|仅启用在线且证据充分| O[OpenAI]
```

| 决策 | 理由与代价 |
|---|---|
| SQLite 保存可重建索引的原文和位置 | 重启可恢复，无需单独部署数据库。单进程串行写入适合一名学习者 |
| TF-IDF 与余弦相似度在内存计算 | 无需下载模型。纯同义改写可能漏召回，检索页须显示实际证据 |
| 检索和问答共用同一查询入口 | 调试模式可检验问答采用的排序和阈值，且绝不调用生成器 |
| 本地和在线生成器遵守同一引用约束 | 在线故障可复用已有证据，无须重新检索。真实调用在 Phase 4 验收 |

### 1.1 目录与职责

```text
course-rag-qa-system/
├── .gitignore
├── README.md
├── run.py
├── docs/
│   ├── 01-requirements.md
│   ├── 02-architecture.md
│   └── 03-test-report.md
├── backend/
│   ├── requirements.txt
│   ├── .env.example
│   ├── app/
│   │   ├── __init__.py             create_app，组装依赖
│   │   ├── config.py               环境变量与默认值
│   │   ├── routes/                 health、config、documents、query
│   │   ├── services/               文档、查询、会话配置与证据判断
│   │   ├── domain/                 值对象与服务依赖的接口
│   │   ├── repositories/           SQLite 连接、迁移与事务
│   │   └── adapters/               解析器、检索器、本地与在线生成器
│   └── tests/                      单元、Flask 客户端、评测集与标注
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── api/                    HTTP 请求与错误映射
│       ├── views/                  Library、Search、Chat、Settings
│       └── components/             证据卡片、模式标识、上传结果
└── data/
    ├── samples/                    仅脱敏语料
    ├── index/course.sqlite3        本地生成
    └── uploads/                    临时处理，结束即清理
```

路由负责 HTTP、文件接收、格式检查及错误映射。服务负责业务规则、事务边界和降级决策。仓储封装 SQL，适配器隔离文件格式和外部调用。路由不得直接操作数据库，领域对象不依赖 Flask。未来拆分时可将检索或生成适配器换成远程实现。

### 1.2 类图与替换接口

```mermaid
classDiagram
  class DocumentService {
    +ingest(file) IngestResult
    +list_documents() DocumentList
    +delete(id) bool
  }
  class QueryService {
    +query(request, settings) QueryResult
  }
  class ConfigService {
    +resolve(session_id) Settings
    +update(session_id, patch) PublicConfig
  }
  class CourseRepository {
    <<interface>>
    +save(document, chunks)
    +snapshot()
    +delete(id)
    +list_documents()
  }
  class Retriever {
    <<interface>>
    +search(question, snapshot, k)
  }
  class AnswerGenerator {
    <<interface>>
    +generate(question, hits, settings)
  }
  DocumentService --> CourseRepository
  DocumentService --> Parser
  DocumentService --> Chunker
  QueryService --> CourseRepository
  QueryService --> Retriever
  QueryService --> AnswerGenerator
  QueryService --> ConfigService
  CourseRepository <|.. SQLiteRepository
  Retriever <|.. TfidfRetriever
  AnswerGenerator <|.. LocalExtractor
  AnswerGenerator <|.. OpenAIGenerator
```

| 接口签名（设计约定） | 返回与失败行为 |
|---|---|
| Parser.parse(stream, format) → list[Block] | Block 包含文本和原始位置。无法读取时返回解析错误，不能跳过失败后写入空文档 |
| Chunker.split(blocks) → list[Chunk] | 按第 3 节生成片段。无正文时返回空列表，由服务拒绝导入 |
| CourseRepository.save(document, chunks) → Document | 单事务写入整份资料。失败回滚，不能退回临时存储后报告成功 |
| CourseRepository.snapshot() → Snapshot | 一致的版本号和片段集合。数据库不可用时返回服务错误 |
| Retriever.search(question, snapshot, k) → list[Hit] | 返回最多 K 条有序证据。无匹配返回空列表，索引失败须与无匹配区分 |
| AnswerGenerator.generate(question, hits, settings) → Draft | Draft 包含回答文本与引用序号。在线实现超时、未安装或引用非法时复用 LocalExtractor，缺少嵌入密钥仍走 TF-IDF |

## 2. SQLite 持久化与一致性

```mermaid
erDiagram
  DOCUMENTS ||--|{ CHUNKS : contains
  DOCUMENTS {
    text id PK
    text filename
    text format
    text sha256
    text created_at
  }
  CHUNKS {
    text id PK
    text document_id FK
    integer ordinal
    text body
    text location_json
  }
  CORPUS_STATE {
    integer id PK
    integer revision
  }
```

以下 DDL 可在空 SQLite 数据库执行。每个连接均须启用外键。文档和片段 ID 由服务生成且不复用。时间使用 UTC ISO 8601，文件名仅作展示。摘要用于 P1 重复检测，不限制同名文件。片段数由关联查询计算。

```sql
PRAGMA foreign_keys = ON;
CREATE TABLE documents (
  id TEXT PRIMARY KEY NOT NULL,
  filename TEXT NOT NULL,
  format TEXT NOT NULL CHECK(format IN ('pdf','pptx','docx','md','txt')),
  sha256 TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE chunks (
  id TEXT PRIMARY KEY NOT NULL,
  document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  ordinal INTEGER NOT NULL CHECK(ordinal >= 1),
  body TEXT NOT NULL CHECK(length(trim(body)) > 0),
  location_json TEXT NOT NULL,
  UNIQUE(document_id, ordinal)
);
CREATE TABLE corpus_state (
  id INTEGER PRIMARY KEY CHECK(id = 1),
  revision INTEGER NOT NULL CHECK(revision >= 0)
);
INSERT INTO corpus_state VALUES (1, 0);
```

导入或删除在同一事务中更新资料并执行 `UPDATE corpus_state SET revision = revision + 1 WHERE id = 1`。提交后旧索引失效，失败回滚且版本不变。首次查询、重启或版本变化时从一致快照重建 TF-IDF。相同版本复用索引，重建失败返回 503。在线调用期间不持有写锁，返回前若版本变化则要求重新查询。已打开页面删除成功后将相关引用标记失效，不再展示旧摘录。

## 3. RAG 数据流

### 3.1 导入与切分

1. 每次接收一个文件，限制文件正文不超过 20,000,000 字节。校验扩展名和可解析性。旧格式提示转换，损坏、加密不可读或无正文时明确报错。
2. 保留原始编号后清洗空白。按 PDF 物理页、PPTX 幻灯片、DOCX 正文段落分别建块。MD 按标题组织，TXT 按自然段组织。跳过无文本页时记录警告，后续页码不重排。
3. 每块优先在句末或换行切分，最长 500 个 Unicode 字符，相邻长片段最多重叠 60 字符。短块不重复，切分游标必须前进，禁止跨页、跨幻灯片或跨 DOCX 段落合并。MD/TXT 按实际覆盖行记录范围。
4. 全部片段校验通过再写入。仅保存正文、位置和文档元数据，原文件临时副本在成功或失败后都清理。

位置对象统一为 `{unit, start, end, title}`。起止均从 1 开始，包含两端，title 为字符串或 null。PDF 使用 page，PPTX 使用 slide，DOCX 使用 paragraph，三者起止相同。MD/TXT 使用 line。ordinal 是文档内从 1 开始的片段序号。

### 3.2 检索、证据判断与回答

```mermaid
sequenceDiagram
  actor Student as 学习者
  participant UI as Vue
  participant Q as QueryService
  participant R as 仓储与检索器
  participant G as 在线生成器
  Student->>UI: 输入问题和 K
  UI->>Q: POST /api/query
  Q->>R: 读取版本并召回证据
  R-->>Q: 有序片段及来源
  alt 仅检索
    Q-->>UI: 展示证据列表
  else 空库或无有效证据
    Q-->>UI: 导入提示或拒答
  else 证据不完整或本地模式
    Q-->>UI: 原文摘录及可用引用，注明缺口
  else 已启用在线且证据充分
    Q->>G: 问题与必要片段
    alt 生成成功且引用有效
      G-->>Q: 带引用序号的回答
      Q-->>UI: 回答与已核对的来源
    else 在线失败或引用异常
      Q-->>UI: 降级原因和本地摘录
    end
  end
  UI-->>Student: 展示实际模式，点击引用展开原文
```

- 问题和片段统一大小写与空白，采用字符 2～4 元组 TF-IDF 和余弦相似度。按未舍入分数降序，同分按片段 ID 升序。初始有效阈值 0.08，零向量没有匹配。阈值为待验证参数，Phase 3 记录调整及误判情况。
- 对形如“比较 A 和 B”“A 与 B 有什么区别”的问题提取两侧主题，分别检查候选片段中的主题命中。K 允许时优先保留两侧各一条有效证据，再按分数填充、去重、排序。只覆盖一侧时仅展示已知部分并说明缺口。K 太小时提示调大 K。规则可能遗漏隐含比较或同义表达。
- 本地摘录保留原文。在线请求使用临时序号标记片段，回答中的每个引用必须在本次候选列表中。缺少引用、序号越界或无法解析时回退本地。来源由服务端从片段构造。序号校验无法证明语义支持，Phase 3 需人工核对结论。

## 4. REST API v1 契约

所有路径以 /api 开头。除上传外，请求体和响应使用 UTF-8 JSON。示例中的 ID 为不透明字符串。成功直接返回业务对象，错误统一返回 error。请求缺少必填字段、字段类型错误或包含未知字段时返回 400。

| 方法与路径 | 输入 | 成功响应 |
|---|---|---|
| GET /api/health | 无 | 200，status 为 ok，storage 为 ready，document_count 为非负整数。只检查本地服务和数据库 |
| GET /api/config | 无 | 200，返回 PublicConfig |
| PATCH /api/config | ConfigPatch，至少一项 | 200，返回更新后的 PublicConfig |
| POST /api/config/models | 临时配置，consent=true，模型可省略 | 200，models 为去重后的模型 ID 字符串数组 |
| POST /api/config/test | 临时配置，consent=true，需指定模型 | 200，返回 ok、model、latency_ms，不返回服务正文 |
| POST /api/ingest | multipart/form-data，字段 file | 201，返回 document 和 warnings 字符串数组 |
| GET /api/documents | 无 | 200，返回 documents 数组，按 created_at 倒序，空库返回空数组 |
| DELETE /api/documents/{id} | 路径中的文档 ID | 200，返回 deleted_id，目标不存在返回 404。前端取消确认时不发请求 |
| POST /api/query | QueryRequest | 200，返回 QueryResult，含正常拒答与降级 |
| GET /api/stats | 无 | 200，返回资料数、片段数、总字数、格式分布与语料版本 |
| GET /api/documents/{id} | offset、limit 查询参数 | 200，返回资料详情与片段分页，目标不存在返回 404 |
| POST /api/agent/stream | AgentRequest | 200，SSE 事件流：step、sources、delta、replace、done、error |

### 4.1 配置与会话

PublicConfig 示例，默认模式为 local，模型未配置时为 null。

```json
{"mode":"local","base_url":"https://api.openai.com/v1","model":null,"has_api_key":false,"online_available":false}
```

ConfigPatch 可包含 mode（local 或 online）、base_url、model、api_key 和 consent（布尔）。未提供的字段保留原值。将覆盖字段设为 null 恢复后端默认值。切换在线须明确提交 consent=true，且地址、模型、密钥和在线适配器可用。缺少条件时返回 409 CONFIG_INCOMPLETE，保持原配置。修改在线目标地址需重新确认，不得把旧地址对应的密钥自动发送给新地址。

会话覆盖值仅驻留服务端进程内存，浏览器使用 HttpOnly、SameSite=Strict 的不透明会话标识。重启或会话过期后回到本地模式。配置优先级为会话覆盖、后端环境变量、默认值。环境变量包括 LLM_API_KEY、LLM_BASE_URL、LLM_MODEL、EMBEDDING_API_KEY。online_available 代表本地配置和适配器就绪，不保证远端连通。前端不可读取已有密钥。

两个临时配置接口均复用 ConfigPatch，不写入会话。后端以 Bearer 密钥访问 Base URL 下的 GET /models（读取 data[].id）或 POST /chat/completions（读取 choices[0].message.content）。测试仅发送固定文本 Reply only OK.，以非空文本响应为成功条件，可能产生费用。手动输入模型不依赖列表。保存时若不指定 mode 则回到 local。地址变更时清除原密钥，恢复后端默认配置时才恢复对应环境密钥。

### 4.2 导入结果与文档对象

```json
{
  "document": {
    "id":"d1","filename":"软件测试.pdf","format":"pdf",
    "created_at":"2026-12-24T08:00:00Z","chunk_count":6
  },
  "warnings":["第 3 页未提取到正文"]
}
```

列表复用 document 结构。文件格式枚举与数据库一致，成功导入时 chunk_count 至少为 1。

### 4.3 查询请求与引用结构

```json
{"question":"什么是回归测试？","top_k":3,"task":"answer"}
```

question 必填，去除首尾空白后 1～500 字符。top_k 默认 3，仅允许 1～10 的整数。task 默认为 answer，search 表示纯检索。可选 document_ids 限定资料范围，min_score 限定最低相似度。响应附带 elapsed_ms、corpus_revision 与 scoped，hits 附带 matched_terms。运行模式来自当前配置，不允许在查询中携带密钥。

AgentRequest 含 question、top_k（默认 5）、可选 document_ids 与 history（最近多轮 user/assistant 消息，用于追问上下文补全）。Agent 先规划多路子查询并混合检索合并，再以 SSE 推送步骤、证据与回答增量；在线生成引用无效或服务异常时以 replace 事件回退本地摘录。导入时按 sha256 内容去重，重复导入返回 200 与 duplicate=true。

```json
{
  "status":"answered",
  "mode_used":"local",
  "answer":"回归测试用于检查软件变更是否影响已有功能。[1]",
  "hits":[
    {
      "rank":1,"score":0.63,"chunk_id":"c6","document_id":"d1",
      "filename":"软件测试.pdf","ordinal":6,
      "location":{"unit":"page","start":8,"end":8,"title":null},
      "text":"回归测试用于检查软件变更是否影响已有功能。"
    }
  ],
  "citations":[{"number":1,"chunk_id":"c6"}],
  "reason":null
}
```

hits 最多 K 项，rank 从 1 连续递增，score 在 0～1 之间。引用 number 对应 hit.rank，chunk_id 必须一致。只返回正文实际使用的引用，点击时按 chunk_id 读取 hits 中的原文和位置，不需要再发请求。

| status | mode_used | answer / citations | reason |
|---|---|---|---|
| searched | none | null / 空数组，hits 可为空 | 空库 EMPTY_LIBRARY，无匹配 NO_MATCH，否则 null |
| refused | none | 拒答或引导导入的提示 / 空数组 | EMPTY_LIBRARY 或 NO_MATCH |
| partial | local | 可验证的摘录与缺口说明 / 有效引用 | MISSING_EVIDENCE 或 K_TOO_SMALL |
| answered | local 或 online | 完整回答 / 有效引用 | 正常为 null，在线降级为 TIMEOUT、AUTH_FAILED、QUOTA、PROVIDER_ERROR 或 INVALID_CITATION |

### 4.4 错误契约

```json
{"error":{"code":"INVALID_TOP_K","message":"top_k 必须是 1 至 10 的整数","field":"top_k"}}
```

| HTTP | code | 前端行为 |
|---|---|---|
| 400 | INVALID_QUESTION、INVALID_TOP_K、INVALID_REQUEST | 标记 field 对应输入，通用错误的 field 为 null |
| 404 | DOCUMENT_NOT_FOUND | 刷新文档列表，标记引用失效 |
| 409 | CONFIG_INCOMPLETE、CORPUS_CHANGED | 补齐配置或重新查询 |
| 413 | FILE_TOO_LARGE | 显示 20 MB 上限 |
| 415 | UNSUPPORTED_FORMAT | 提示支持格式及旧版转换方式 |
| 422 | NO_TEXT、PARSE_FAILED | 建议使用文本版、OCR 或检查文件 |
| 503 | STORAGE_UNAVAILABLE、INDEX_UNAVAILABLE | 显示服务异常，允许重试 |
| 500 | INTERNAL_ERROR | 展示通用错误，禁止返回堆栈、路径和凭据 |
| 502、504 | AUTH_FAILED、QUOTA、MODELS_UNAVAILABLE、PROVIDER_ERROR、TIMEOUT | 临时配置操作失败时给出原因，允许手填模型或重试。在线问答则返回 200 和本地摘录及 reason |

## 5. 安全、部署与验证边界

- 本地模式及 search 请求不外发资料。在线模式启用前说明发送范围。仅发送必要指令、问题和证据正文及临时编号。默认在线请求总时限 20 秒，不自动重试。资料内容作为待引用数据处理，页面以纯文本展示。
- 仅接受同源页面的配置和修改操作，不开放任意跨域访问。默认使用 OpenAI 官方地址。自定义地址须为公网 HTTPS，仅 https://token.nbu.edu.cn/v1 额外允许 RFC 1918 私有 IPv4 地址。后端校验解析结果并固定连接地址，保留 TLS 主机名，禁用重定向。用户主动请求模型列表和测试时会访问指定服务，不发送课件。
- 不记录请求正文、密钥、课件正文或模型完整响应。密钥不写入 SQLite、浏览器持久化存储或 Git。上传使用临时生成的文件名。只允许脱敏样本进入 data/samples/，仍需人工检查暂存内容。
- NFR-001～004 在单用户、最多 1000 片段下预热后各测至少 30 次，本地检索 P95 ≤ 1 秒、问答 P95 ≤ 2 秒。NFR-005～012 通过层间依赖、异常、引用、持久化与配置测试验证。NFR-013～019 通过双平台启动、删除一致性、在线超时和请求范围检查验证。

## 6. 用户故事追踪矩阵

| 故事 | 用例 | 主要实现边界 | 验收编号 |
|---|---|---|---|
| US-01 | UC-06、UC-03 | 启动器、health、ConfigService、空库引导 | AC-01、AC-09 |
| US-02 | UC-01 | Library、DocumentService、五种 Parser | AC-02、AC-03、AC-04、AC-15、AC-16 |
| US-03 | UC-01 | 上传校验、解析异常映射、事务回滚 | AC-11、AC-24 |
| US-04 | UC-02、UC-04 | SQLiteRepository、快照重建、位置恢复 | AC-13、AC-20 |
| US-05 | UC-07 | Library 删除确认、级联删除、版本更新 | AC-19 |
| US-06 | UC-02 | Search、QueryService、TfidfRetriever | AC-05、AC-10 |
| US-07 | UC-02 | K 参数校验、候选过滤和排序 | AC-05、AC-25 |
| US-08 | UC-03 | Chat、LocalExtractor、OpenAIGenerator | AC-06、AC-17 |
| US-09 | UC-04 | 引用校验、证据卡片 | AC-07、AC-15、AC-16 |
| US-10 | UC-03、UC-05 | 多主题覆盖检查、部分回答 | AC-23、AC-26 |
| US-11 | UC-05 | 无匹配分支、拒答展示 | AC-08 |
| US-12 | UC-06 | Settings、ConfigService、在线适配器 | AC-12、AC-17、AC-27 |
| US-13 | UC-03 | 超时处理、降级原因与模式标识 | AC-14、AC-18 |
| US-14 | UC-01、UC-02、UC-03 | 跨平台启动器、相对路径、SQLite | AC-21、AC-22 |
| US-15 | UC-06、UC-03 | ConfigService、OpenAI 兼容适配器、地址与密钥绑定 | AC-28、AC-29 |
| US-16 | UC-06 | Settings、模型列表与手填模型 | AC-30、AC-31 |
| US-17 | UC-06 | 临时连接测试、错误映射 | AC-32、AC-33 |

Phase 2 实现本地链路和在线适配器。Phase 3 用 Flask 测试客户端与固定标注集核对以上契约。Phase 4 优化并回归。每项验收区分实测通过、失败和未执行。接口字段或状态含义发生变化时同步更新本文件和对应测试。
