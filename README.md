# Alumnx Compass

[Open the live app](https://alumnx-compass-six.vercel.app) · [Architecture](docs/architecture.md) · [API specification](docs/openapi.json)

Compass answers program questions with citations, matches resumes to Alumnx jobs and measures AI quality using Langfuse traces. The student portal uses Supabase authentication. Analytics run locally on the desktop.

## Build the interface

Use Node.js 24 and Python 3.12. Follow the environment setup below and build the React interface before starting FastAPI.

```powershell
cd frontend
npm ci
npm run build
cd ..
```

## Open the app

On the configured Windows machine, double-click **Start Compass.cmd**. Leave its terminal open until you finish. Close it to stop the server. It starts a personal admin session on a random loopback port, opens your browser and uses the existing encrypted settings. The personal launcher requires no sign-in. Do not share the launch URL, expose the desktop process, or use the desktop entry point on a hosting service.

On another machine, follow the environment setup below. Use a fresh .env with the project URL and publishable key, and set your secrets separately. The archive excludes all credentials and installed dependencies. To use the Windows encrypted forms, run Connect Compass.cmd and Connect Jobs.cmd. The forms are configured for this Alumnx project. Leave encrypted variables empty in .env to use their saved values.

For student sign-in, run **Student Login.cmd** and keep the terminal open. For local development configure Supabase authentication redirects for http://localhost:3000. Use a verified account. The default mail service limits delivery to team members. Keep ADMIN_IDS empty for desktop-only analytics. The app runs locally and still needs internet access for Supabase, Gemini and live jobs.

Restart FastAPI after building. The application and API use the same origin.

Select **Explore programs** to ask a cited question, the paperclip to preview a resume, and **Save & find jobs** to send reviewed fields. The briefcase button switches to keyword search. Check **Job matches** for saved results. Ratings and usage appear in **Analytics** after refresh.

FastAPI service for the Alumnx AI FDE challenge. Python 3.12. Start with synthetic data. Local mode persists to SQLite and shows source excerpts without credentials.

## Run on Windows

From this directory in PowerShell, use a clean virtual environment.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-ai.txt
$env:COMPASS_MODE='local'
$env:COMPASS_HYBRID='1'
.venv\Scripts\python -m app.ingest "$HOME\Downloads\Alumnx-AI-Labs-Overview.pdf"
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs and choose Authorize. Enter student for chat or admin for reports. The second test student uses second. These public test credentials must never be exposed outside loopback. The knowledge PDF and credentials are intentionally excluded.

## API tour

All paths except health use a bearer token. See [OpenAPI](docs/openapi.json) for request fields. Run the browser frontend through a same-origin proxy.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health | Passage count and configuration flags |
| POST, GET | /v1/conversations | Create with a title or list own threads |
| DELETE | /v1/conversations/{cid} | Remove thread, turns, ratings and usage |
| POST, GET | /v1/conversations/{cid}/messages | Send a turn or read the timeline |
| GET | /v1/conversations/{cid}/usage | Token and known cost totals |
| PUT | /v1/messages/{tid}/feedback | Set rating to happy, neutral or not_happy |
| POST | /v1/resumes/preview | Multipart file, readable PDF or DOCX up to 5 MB |
| GET, PUT, DELETE | /v1/profile | Read, approve or erase professional fields |
| GET | /v1/admin/analytics | Aggregate totals and sentiment, optional cid filter |

Create a conversation with `{"title":"Course questions"}`. Copy its id into cid. Send the following message.

```json
{"request_id":"28a06ccc-3f93-4767-a8da-95f622a32ce6","action":"ask","text":"What is the AI Accelerator?"}
```

Use a fresh UUID per new message. Reuse it for retries. Changed inputs with the same UUID return 409. Each turn contains an answer, evidence, usage and stage events. A 404 also covers another user's thread.

For job search, choose action keyword with a short role as text. For resume search, preview a file, review the four arrays, remove personal details, PUT the corrected JSON to /v1/profile and send action resume with text "Find jobs". Only explicitly approved profile data goes to resume search. Profile deletion leaves prior job cards in history. Delete the conversation to erase those too.

## Server setup

1. Start a fresh PostgreSQL database. Apply db/supabase.sql in one transaction using the dedicated backend owner. Keep tables in a non-exposed schema with that schema on the connection search path. RLS denies direct client access. The owner bypasses RLS and the API enforces ownership. Never expose its connection string.
2. If .env is absent, copy .env.example to .env. Remove the local shell override with `Remove-Item Env:COMPASS_MODE -ErrorAction SilentlyContinue`. Set server mode, a TLS database URL, Supabase project URL, anon key and comma-separated administrator user IDs. The frontend supplies the Supabase access token. Startup requires the schema to be installed separately.
3. Set GEMINI_API_KEY and GEMINI_MODEL. Enter current input and output USD prices per million tokens. Gemini 3.1 Flash-Lite defaults to a standard text estimate of $0.25 input and $1.50 output per million tokens when both rates are blank. Other models require explicit rates. Actual billing depends on credits and tier. This simplified estimate uses prompt tokens and total minus prompt tokens. It does not model pricing tiers or caching discounts.
4. Set ALUMNX_MCP_URL privately. Disable outbound URL logging in the host and SDK. Verify both searches against the personal portal before demo. The adapter expects one string argument and structured jobs, JSON or numbered Alumnx listings. Unknown formats return 502. Only search tools are selected.
5. Set COMPASS_HYBRID=1 and install requirements-ai.txt. First use downloads BAAI/bge-small-en-v1.5. The provisioned Compass project is already indexed. Do not rerun its migration. Only ingest on a new database or when replacing the entire knowledge base.
6. Run python -m app.check_live for one potentially billable Gemini request. Its temporary database writes roll back. This checks retrieval and generation, not Supabase sign-in. Run the API and use a real Supabase user token to verify ownership before deployment.

## Intelligence layer

GET, PUT and DELETE /v1/conversations/{cid}/memory read, replace and clear the pinned goal and preference. Example body:

```json
{"goal":"Prepare for an entry-level AI role","preference":"Give short answers in English"}
```

Reset excludes prior turns from future prompts. The transcript remains until conversation deletion. The current prompt uses up to four recent questions and answers, two older relevant exchanges from the latest 100 and a topic anchor for follow-ups. These are context, never source evidence.

The index combines BM25 with phrase boosts and BGE cosine similarity using weighted reciprocal rank fusion. The first three results favor different pages. Five passages go to Gemini. A returned answer must have known source IDs and matching verbatim snippets. These checks cannot prove every claim. Without Gemini, the service labels retrieval previews. Do not use real private data in local mode.

Run python -m tests.retrieval after ingestion. See [retrieval results](docs/retrieval.md). This is a development set used during tuning. It checks page retrieval only. Twenty-one automated tests use synthetic data with simulated model calls. See [design](docs/architecture.md).

## Career recommendations

In Alumnx Jobs, sign in with Google, choose Connect through MCP and copy the personal URL. Run Connect Jobs.cmd on Windows to save it under the current Windows user. For deployment, configure ALUMNX_MCP_URL as a server secret. Never include it in chat, commits or logs.

Review skills, education, projects and experience before saving the profile. The optional years_experience field accepts a number including zero. Verify extracted text and remove identifiers. Common emails, phone numbers and links are filtered, but filtering is incomplete. The resume search sends approved professional text to Alumnx. Keyword search sends only the keyword. Stored job evidence can include short profile excerpts, so remove the conversation to erase those copies.

Use GET /v1/messages/{tid}/job-insights with the returned turn ID. The endpoint counts recurring unverified skills and experience gaps across saved cards without rerunning a search. Each card retains the original URL, evidence, group weights, mode and location when available. Keywords alone can return listings with no skills. Show those as unscored. A documented coverage percentage is not a probability of getting hired.

Run python -m app.check_jobs for live synthetic read-only searches. Run python -m app.check_job_chat for a synthetic DOCX through the API, live database and two Gemini sentiment calls. The latter substitutes a temporary identity and deletes its profile and conversation on completion. It does not verify interactive sign-in. Live listings and model charges can change.

## Agent performance

Open Analytics in Start Compass and select All conversations. Stage timings are process-local, so student and desktop processes have separate metrics. Empty Gemini responses count as failures. A restart clears the rolling sample.

## Langfuse Cloud

Create a dedicated Hobby project. Open Settings > API Keys and create a project key pair with read and write access for verification. Run Connect Langfuse.cmd, match the region to the dashboard hostname and paste both keys. Windows encrypts them for this Windows account in .compass.dpapi.langfuse. Never share the file or place keys in frontend code. Restart Compass. Run Test Langfuse.cmd for a synthetic Gemini request and trace read-back. Open Tracing in your project and look for Compass / Answer pipeline.

The backend sends only fixed labels, random trace and span IDs, times and status via OTLP. Export runs in a bounded background queue. Missing credentials disable export. Use Disconnect in the setup form and revoke keys in Langfuse to remove access. Your application stays on loopback. Langfuse Cloud receives telemetry, while the existing AI and database providers continue to handle requests.

## Optional Codex demo

The Codex tracing plugin is separate from Compass application metrics. After installing tracing@codex-observability-plugin, restart Codex and review the Stop hook under /hooks. Only approve it if comfortable with the scope. Use Codex Trace Demo.cmd to start a fresh CLI session with the project keys from the encrypted vault. The launcher scopes tracing to that process and uses a temporary working folder. The plugin can upload prompts, instructions, tool activity, images and responses. Use only made-up examples and avoid sensitive work. Closing the demo ends that session.

## Desktop evaluation lab

Open Evaluation Lab.cmd or choose Evaluation lab in the desktop sidebar. The desktop session alone grants access. Select Latest benchmark for one batch, or a time window for historical results. Click a metric to narrow the chart, then select a bar or a case. CSV exports use the current list filter. The Job quality slider changes the local relevance criterion without rerunning a search.

Run benchmark launches seven Gemini questions and three synthetic Alumnx Jobs profiles. It uses API quota. The test database transactions roll back. Only timings, fixed labels, status and random trace IDs are exported to Langfuse. The local .evaluation.json holds up to 300 benchmark records, including synthetic case evidence. The local .evaluation-cloud.json caches trace metadata for 90 seconds. Both files are excluded from the ZIP and source control. After a fresh install, run the benchmark to generate local labels. Allow for cloud ingestion time and refresh if necessary.

The server reads up to 500 recent observations. Metrics use matching Compass root trace IDs. Only cases with both a cloud trace and a local label can receive quality scores. Repeat runs count separately. Failed generations can still have measurable retrieval, but never count as a supported answer or a successful abstention.

- Retrieval accuracy measures whether the expected source page appears among the five retrieved passages.
- Groundedness checks whether a normalized short reference occurs in both the answer and a verified source quote. Extra unsupported claims are outside the scope of this check.
- Hallucination rate measures responses instead of abstentions on two deliberately out-of-scope prompts.
- Response latency uses nearest-rank P50 on successful pipeline durations in Langfuse. The chart shows P95 of the displayed subset. Job duration includes MCP retrieval and ranking. It excludes subsequent sentiment analysis.
- Job quality uses five slots per synthetic profile. The default criterion is 60% documented requirement coverage and no known experience gap. This measures fit against a rule. It cannot predict hiring success.

## Ranking comparison

In Evaluation Lab, select Ranking comparison to see the recorded paired job test. This selection is available on the configured machine with the local comparison labels. Regular time filters include all attempts, including partial runs. Each row compares the same current MCP listings and the same one-year synthetic profile. The order-only column uses the original coverage function on the revised top five. The threshold slider affects hit counts, not ordering. Results may change as jobs expire.

For a fresh job-only measurement run python -m app.benchmark --jobs from the backend environment. This records a new measurement for the time filters. The paired comparison remains a historical snapshot. The desktop-only inspector reads cloud IDs and timings and joins local evidence. Neither the résumé nor the listings are sent to Langfuse.
