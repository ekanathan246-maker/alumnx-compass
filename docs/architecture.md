# Service design

The client selects an explicit action to prevent accidental sharing of a profile. The server derives identity from authentication, never a request owner field.

```mermaid
flowchart TD
 UI[Chat client] --> Auth[Supabase identity check]
 Auth --> API[FastAPI ownership and request ID check]
 API --> Ask[Ask]
 API --> Jobs[Keyword or approved profile]
 API --> Preview[PDF or DOCX preview]
 Preview --> Review[Student edits and approves]
 Review --> Profile[(Profile)]
 Profile --> Jobs
 Ask --> KB[Retrieve four passages and bounded memory]
 KB --> Model[Gemini answer and sentiment]
 Model --> Check[Validate citation IDs]
 Jobs --> MCP[Alumnx search tools]
 MCP --> Rank[Deduplicate and score]
 Rank --> Store[(Turn and stage events)]
 Check --> Store
 Store --> Report[Admin aggregates]
 UI --> Ratings[Explicit feedback]
 Ratings --> Report
```

## Data model

```mermaid
erDiagram
 CONVERSATIONS ||--o| THREAD_MEMORY : remembers
 AUTH_USER ||--o{ CONVERSATIONS : owns
 AUTH_USER ||--o| PROFILES : approves
 CONVERSATIONS ||--o{ TURNS : contains
 TURNS ||--o| FEEDBACK : receives
 TURNS ||--o{ USAGE_EVENTS : incurs
 PASSAGES }o..o{ TURNS : cited
```

AUTH_USER is external. The last relationship is logical. Each turn stores a JSON snapshot of passage text and page numbers or job cards to preserve evidence when new content replaces the index. Profiles use editable JSON arrays. Files are processed per request without a permanent file store. Timestamps use UTC ISO text for both databases.

| Module | Responsibility |
| --- | --- |
| app/main.py | HTTP contract, turn coordination, profile lifecycle, analytics |
| app/auth.py | Supabase verification, local identities and admin allowlist |
| app/db.py | Connection scope and transaction handling |
| app/ingest.py | Page-aware overlapping PDF passages |
| app/memory.py | Pinned goals, reset boundary and context selection |
| app/search.py | BM25, phrase boosts and fusion |
| app/vectors.py | Local embeddings and cosine search |
| app/agent.py | Retrieval, Gemini requests, usage accounting and aggregation |
| app/careers.py | Section-aware resume preview |
| app/matching.py | Skill aliases, evidence, coverage and insights |
| app/portal.py | Search-only MCP client and response parsing |
| db/ | Portable schema, PostgreSQL isolation and optional vector extension |
| tests/ | Temporary SQLite API tests with synthetic data |

## Decisions and limits

* One turn stores a user message and response together. A conversation row lock serializes PostgreSQL turns. SQLite serializes writes globally. Holding the transaction during inference favors simple consistency at small scale. At higher volume move to a durable queue with leased requests and per-attempt usage records. External requests can still repeat after a process crash.
* A user rating takes priority over the estimated tone. Missing estimates are unknown. Inference reflects the current user message and recent context, not proof of satisfaction. Costs exclude calls lost to transaction rollback. Deleting a conversation also removes it from metrics.
* Citation checks enforce valid passage IDs. They cannot establish that every generated claim is supported. Evaluate with manually labeled questions. Without Gemini, search excerpts appear as previews. Memory uses pinned preferences, recent turns and relevant older questions.
* Resume extraction uses rules and a limited skills list. It does not perform OCR or read legacy .doc files. Preview requires human review. Run parsing in a resource-limited worker before accepting public uploads.
* Job coverage weights are skills 40, experience 30, projects 20 and education 10. Only provided requirement groups contribute. Within a group, count supported terms including normalized aliases divided by stated requirements. Missing evidence is unverified. Description mentions are labeled separately. Experience alone is insufficient to score a job. Known experience shortfalls lower the ordering. Validate ranking quality using labeled pairs before treating it as reliable.
* Chat text and recent context go to Gemini when configured. The original file is never sent to Gemini. Never place private contact details in approved profile fields. Provider secrets remain on the server.
