# Alumnx Compass

**A career assistant for students exploring Alumnx programs and their next role.**

[**Open the live demo ↗**](https://alumnx-compass-six.vercel.app/) · [Product tour](#product-tour) · [Architecture](#architecture) · [Setup guide](docs/setup.md) · [API reference](docs/openapi.json)

![Compass workspace with shortcuts for program questions, résumé review and job search](docs/screenshots/workspace.png)

The live student portal requires a verified account. The screenshots show a desktop session with sample conversations and a synthetic résumé. Analytics and the evaluation lab are available to the desktop owner only.

## Product tour

### Ask a follow-up and check the source

Start with **“What will I build in the AI FDE Accelerator?”** Then ask **“Which of those projects could I show in a portfolio?”** Compass uses conversation history to interpret the follow-up and searches the program guide for evidence. It checks citation IDs and quoted text against the retrieved passages.

### Review a résumé before sharing it

Upload a PDF or DOCX, correct extracted skills and experience, and remove personal details before matching. Students can also search by keyword without sending a profile.

![Editable résumé preview with a synthetic Python developer profile](docs/screenshots/resume.png)

### Compare roles and see the gaps

The job board shows which requirements a candidate meets and which skills still need evidence. Filter by location or coverage, then select two roles to compare. **Coverage measures documented requirements, not the probability of getting hired.**

![Job board with skill coverage, experience checks and filters](docs/screenshots/jobs.png)

<details>
<summary><strong>View the side-by-side role comparison</strong></summary>

![Comparison of AI automation and AI engineering roles for the same sample profile](docs/screenshots/comparison.png)

</details>

## Architecture

```mermaid
flowchart TD
    UI["React student portal"] --> API["FastAPI · identity and ownership checks"]
    API <--> Auth["Supabase Auth"]
    API <--> DB[("PostgreSQL · conversations, profiles and passages")]
    API --> Search["Program questions · hybrid retrieval"]
    Search --> Lex["BM25 keyword search"]
    Search --> Vec["BGE vector search"]
    Lex --> Fuse["Rank fusion · up to five passages"]
    Vec --> Fuse
    Fuse --> Model["Gemini · answer with evidence"]
    Model --> Check["Verify citations and quotes"]
    API --> Jobs["Keyword or reviewed profile"]
    Jobs --> MCP["Alumnx Jobs MCP"]
    MCP --> Rank["Rank roles and explain skill gaps"]
    Check --> Result["Answer or job cards"]
    Rank --> Result
    API -.-> LF["Langfuse · trace metadata"]
    LF -.-> Lab["Desktop evaluation lab"]
    Labels["Local benchmark labels"] --> Lab
    classDef primary fill:#103d36,stroke:#103d36,color:#fff
    classDef accent fill:#d6fae8,stroke:#28765f,color:#103d36
    class UI,API,Lab primary
    class Fuse,Rank,Check accent
```

Conversation history helps resolve follow-ups. Only retrieved documents count as source evidence. The backend checks access to each conversation before reading or writing it.

[Service design and data model](docs/architecture.md) · [Database schema](db/supabase.sql) · [Ranking implementation](app/matching.py)

## How quality is measured

The desktop lab joins Langfuse trace timings with locally stored benchmark labels. The checks are deliberately narrow so reviewers can reproduce and interpret them.

| Metric | What the benchmark checks |
| --- | --- |
| Retrieval accuracy | Did an expected page appear in the top five passages? |
| Groundedness | Did the reference phrase occur in both the answer and a verified quote? |
| Hallucination rate | How often did the assistant answer an out-of-scope question instead of abstaining? |
| Response latency | What were the median and 95th percentile pipeline durations? |
| Job quality | How many top-five roles met the coverage threshold with no known experience gap? |

[Retrieval development results](docs/retrieval.md) · [Benchmark procedure and limitations](docs/setup.md#desktop-evaluation-lab)

## Run locally

Use Python 3.12 and Node.js 24. Start in a fresh clone with no production credentials or database connection configured. The following PowerShell commands build the interface and run the synthetic tests.

```powershell
git clone https://github.com/ekanathan246-maker/alumnx-compass.git
cd alumnx-compass
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ai.txt
npm --prefix frontend ci
npm --prefix frontend run build
$env:COMPASS_MODE = "local"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Follow the [setup guide](docs/setup.md#run-on-windows) to ingest an authorized copy of the Alumnx guide and start the API. For the authenticated portal, see [server setup](docs/setup.md#server-setup). Credentials, source PDFs and local evaluation records are excluded from this repository.

> Keep local test accounts and the desktop launcher on loopback. Use the authenticated student entry point for hosted deployments.
