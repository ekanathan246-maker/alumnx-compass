import React, { useEffect, useState } from "react";
import {
  RefreshCw,
  Play,
  ExternalLink,
  Search,
  Timer,
  ShieldCheck,
  BriefcaseBusiness,
  ScanSearch,
  TriangleAlert,
  Download,
  ArrowUpRight,
  Check,
  Activity,
} from "lucide-react";
import "./evaluation.css";
const path = "/admin/evaluations";
const time = (ms) =>
  ms < 1000 ? Math.round(ms) + " ms" : (ms / 1000).toFixed(2) + " s";
const pct = (n, d) => (d ? Math.round((n * 100) / d) + "%" : "—");
const quant = (rows, q) =>
  rows.length
    ? [...rows].sort((a, b) => a.ms - b.ms)[Math.ceil(q * rows.length) - 1].ms
    : null;
const stamp = (t) =>
  new Date(t).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
const title = (t) => t.grade?.title || t.stages[0].name;
const relevant = (c, cut) => c.coverage != null && c.coverage >= cut && !c.gap;
const labels = { qa: "Knowledge", unknown: "Out of scope", jobs: "Careers" };
const colors = {
  Memory: "#f9c467",
  "Hybrid retrieval": "#71b9ff",
  Gemini: "#70e6bb",
  "Job recommendations": "#c6aaff",
};
function download(rows, cut) {
  const content = [
    "trace_id,start_utc,category,duration_ms,error,retrieval_hit,reference_supported,unsupported_answer,relevant_top5,threshold_pct",
    ...rows.map((t) =>
      [
        t.id,
        t.start,
        t.kind,
        t.ms,
        t.error,
        t.grade?.retrieval,
        t.grade?.grounded,
        t.grade?.hallucination,
        t.grade?.cards?.filter((c) => relevant(c, cut)).length,
        cut,
      ].join(","),
    ),
  ].join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], { type: "text/csv" }));
  a.download = "compass-evaluation.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 500);
}
function Detail({ t, cut, url }) {
  const g = t.grade;
  return (
    <section className="ev-box ev-detail">
      <div className="ev-flex">
        <b className="ev-label">Trace inspector</b>
        <a href={url + "/" + t.id} target="_blank" rel="noreferrer">
          Langfuse <ExternalLink size={13} />
        </a>
      </div>
      <h3>{title(t)}</h3>
      <div className="ev-sub">
        {stamp(t.start)} · {labels[t.kind]} · {time(t.ms)}
      </div>
      <div className="ev-stages">
        {t.stages.map((s) => (
          <div key={s.name}>
            <div className="ev-flex">
              <span>
                {s.name}
                {s.error ? " · failed" : ""}
              </span>
              <b>{time(s.ms)}</b>
            </div>
            <div className="ev-track">
              <i
                style={{
                  background: s.error ? "#ee8261" : colors[s.name] || "#168875",
                  left: Math.min(99, (100 * s.offset) / (t.ms || 1)) + "%",
                  width: Math.max(1, (100 * s.ms) / (t.ms || 1)) + "%",
                }}
              />
            </div>
          </div>
        ))}
      </div>
      {t.error && (
        <div className="ev-warn">Request error. No answer grade assigned.</div>
      )}
      {!g && <p>Timing only. This request has no benchmark label.</p>}
      {g?.expected && (
        <p>
          Expected page <b>{g.expected}</b> · Retrieved{" "}
          {g.pages?.join(", ") || "none"}
        </p>
      )}
      {g?.reference && (
        <p>
          <b>Reference</b> · {g.reference}
        </p>
      )}
      {g?.answer && (
        <p>
          <b>Response</b> · {g.answer}
        </p>
      )}
      {g?.quotes?.map((q, i) => (
        <blockquote key={i}>
          “{q}” <b>p. {g.cited[i]}</b>
        </blockquote>
      ))}
      {g?.cards && (
        <>
          <p>Test profile · {g.skills.join(", ")}</p>
          {g.candidates != null && (
            <p>{g.candidates} MCP listings reviewed · Top five shown</p>
          )}
          {g.cards.map((c, i) => (
            <div className="ev-job" key={i}>
              <div>
                <b>
                  {i + 1}. {c.title}
                </b>
                <small>
                  {c.company} {c.gap ? "· Experience gap" : ""}
                  {c.matched?.length > 0 && (
                    <small>{c.matched.join(" · ")}</small>
                  )}
                </small>
              </div>
              <strong
                style={{ color: relevant(c, cut) ? "#09745f" : "#96502d" }}
              >
                {c.coverage == null ? "—" : c.coverage + "%"}
              </strong>
            </div>
          ))}
        </>
      )}
      <code>{t.id}</code>
    </section>
  );
}
function Comparison({ jobs, cut, select }) {
  const paired = jobs.filter((t) => t.grade.comparison);
  if (!paired.length) return null;
  const avg = (cards) => cards.reduce((n, c) => n + (c.coverage || 0), 0) / 5;
  const count = (cards) => cards.filter((c) => relevant(c, cut)).length;
  return (
    <section className="ev-box pair">
      <div className="ev-flex">
        <h3>Same listings, two rankers</h3>
        <small>{paired.length} paired profiles</small>
      </div>
      <p>
        Compare the top five on identical MCP listings. The middle column grades
        the new order using the original matcher. The last column includes the
        new skill aliases and alternatives.
      </p>
      <div className="pair-grid pair-head">
        <span>Profile</span>
        <span>Original</span>
        <span>Order only</span>
        <span>New matcher</span>
        <span>Hits ≥ {cut}%</span>
      </div>
      {paired.map(({ grade: g, id }) => (
        <button key={id} className="pair-grid" onClick={() => select(id)}>
          <b>{g.title}</b>
          <span>{avg(g.previous)}%</span>
          <span>{g.frozenMean}%</span>
          <strong>{avg(g.cards)}%</strong>
          <span>
            {count(g.previous)} → {count(g.cards)}
          </span>
        </button>
      ))}
      <small>
        Percentages show mean documented coverage. Hits count qualifying jobs
        out of five. Select a profile to inspect its trace.
      </small>
    </section>
  );
}
export default function Evaluation({ api }) {
  const [data, set] = useState(),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [days, range] = useState(7),
    [latest, batch] = useState(false),
    [selected, pick] = useState(""),
    [metric, choose] = useState("time"),
    [cut, threshold] = useState(60),
    [query, search] = useState(""),
    [running, run] = useState(false),
    [scope, filter] = useState("all"),
    [confirm, ask] = useState(false);
  async function load(refresh = false) {
    wait(true);
    fail("");
    try {
      const d = await api(path + (refresh ? "?refresh=true" : ""));
      set(d);
      run(d.running);
      if (d.failed)
        fail("The benchmark stopped early. Check your service connections.");
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    load();
  }, []);
  useEffect(() => {
    if (!running) return;
    const id = setInterval(async () => {
      try {
        if (!(await api(path + "/status")).running) {
          clearInterval(id);
          await load(true);
        }
      } catch (e) {
        fail(e.message);
        run(false);
      }
    }, 5000);
    return () => clearInterval(id);
  }, [running]);
  async function start() {
    ask(false);
    try {
      await api(path + "/run", "POST");
      run(true);
    } catch (e) {
      fail(e.message);
      run(false);
    }
  }
  const rows = (data?.traces || []).filter((t) =>
    latest
      ? !!t.grade &&
        t.grade.batch === (latest === "pair" ? data.comparison : data.latest)
      : Date.now() - Date.parse(t.start) < days * 86400000,
  );
  const scored = (k) => rows.filter((t) => typeof t.grade?.[k] === "boolean");
  const qa = scored("retrieval"),
    ground = scored("grounded"),
    hall = scored("hallucination"),
    jobs = rows.filter((t) => t.grade?.cards),
    speed = rows.filter((t) => !t.error);
  const matches = jobs
    .flatMap((t) => t.grade.cards)
    .filter((c) => relevant(c, cut)).length;
  const score = (arr, k) => arr.filter((t) => t.grade[k]).length;
  const metrics = [
    [
      "retrieval",
      "Retrieval accuracy",
      ScanSearch,
      pct(score(qa, "retrieval"), qa.length),
      score(qa, "retrieval") + " / " + qa.length + " page hits",
      qa,
      "Hit@5 checks whether the expected page appears in the first five passages for each labeled factual question.",
    ],
    [
      "grounded",
      "Groundedness",
      ShieldCheck,
      pct(score(ground, "grounded"), ground.length),
      score(ground, "grounded") + " / " + ground.length + " supported",
      ground,
      "Short-answer proxy. The normalized reference must appear in both the answer and a verified source quote. Errors and abstentions are excluded.",
    ],
    [
      "hallucination",
      "Hallucination rate",
      TriangleAlert,
      pct(score(hall, "hallucination"), hall.length),
      score(hall, "hallucination") + " / " + hall.length + " unsupported",
      hall,
      "Out-of-scope test only. Counts answers to intentionally unanswerable questions instead of abstentions. Lower is better. Errors are excluded.",
    ],
    [
      "time",
      "Response latency",
      Timer,
      speed.length ? time(quant(speed, 0.5)) : "—",
      "P50 · " + speed.length + " successful",
      speed,
      "Median duration of successful answer and job pipelines in Langfuse. Excludes failed traces, browser time and network time outside the pipeline.",
    ],
    [
      "jobs",
      "Job quality",
      BriefcaseBusiness,
      pct(matches, jobs.length * 5),
      matches + " / " + jobs.length * 5 + " relevant",
      jobs,
      "Precision@5 proxy on synthetic profiles. A relevant job meets the coverage threshold with no known experience gap. Missing slots count as misses.",
    ],
  ];
  const active = metrics.find((m) => m[0] === metric);
  const chart = [...active[5]].reverse().slice(-24);
  const peak = Math.max(1, ...chart.map((r) => r.ms));
  const filtered = (
    scope === "all"
      ? rows
      : scope === "errors"
        ? rows.filter((t) => t.error)
        : active[5]
  ).filter((t) =>
    (title(t) + " " + t.id + " " + labels[t.kind])
      .toLowerCase()
      .includes(query.toLowerCase()),
  );
  const t = filtered.find((t) => t.id === selected) || filtered[0];
  function select(m) {
    choose(m);
    filter("metric");
    search("");
    pick("");
  }
  const tint = (k) =>
    k === "hallucination"
      ? "#cc643f"
      : k === "jobs"
        ? "#8062bd"
        : k === "time"
          ? "#306bc1"
          : "#0b8469";
  return (
    <div className="page ev">
      <div className="ev-wrap">
        <div className="ev-flex ev-top">
          <div>
            <div className="ev-label">
              <i className={data && !data.stale ? "ev-on" : "ev-off"} />{" "}
              {data?.stale
                ? "Cached Langfuse data"
                : data
                  ? "Langfuse Cloud"
                  : "Connecting to Langfuse"}
            </div>
            <h1>Agent quality</h1>
          </div>
          <div className="ev-actions">
            <select
              aria-label="Time range"
              value={latest === "pair" ? "pair" : latest ? 0 : days}
              onChange={(e) => {
                batch(
                  e.target.value === "pair" ? "pair" : e.target.value === "0",
                );
                if (e.target.value === "pair") choose("jobs");
                if (+e.target.value) range(+e.target.value);
                pick("");
                search("");
                filter("all");
              }}
            >
              <option value="0">Latest benchmark</option>
              {data?.comparison && (
                <option value="pair">Ranking comparison</option>
              )}
              {[1, 7, 30].map((d) => (
                <option key={d} value={d}>
                  {d === 1 ? "Last 24 hours" : "Last " + d + " days"}
                </option>
              ))}
            </select>
            <button
              title="Refresh from Langfuse"
              aria-label="Refresh from Langfuse"
              disabled={busy}
              onClick={() => load(true)}
            >
              <RefreshCw size={16} className={busy ? "ev-spin" : ""} />
            </button>
            <button
              className="ev-go"
              onClick={() => ask(!confirm)}
              disabled={!data || running || busy}
            >
              <Play size={15} />
              {running ? "Running…" : "Run benchmark"}
            </button>
          </div>
        </div>
        {confirm && (
          <div className="ev-note">
            Run 7 Gemini questions and 3 synthetic Alumnx job searches? This
            uses API quota and sends content-free traces to Langfuse.
            <div className="ev-actions">
              <button onClick={() => ask(false)}>Cancel</button>
              <button className="ev-go" onClick={start}>
                Start 10 cases
              </button>
            </div>
          </div>
        )}
        {error && (
          <div role="alert" className="ev-warn">
            {error}
          </div>
        )}
        {!data && busy && (
          <p role="status">
            Loading trace timings and matching benchmark evidence…
          </p>
        )}
        {data && (
          <>
            <div className="ev-sub">
              {rows.length} pipelines · {rows.filter((t) => t.grade).length}{" "}
              labeled · {rows.filter((t) => t.error).length}{" "}
              {rows.filter((t) => t.error).length === 1 ? "error" : "errors"} ·
              Synced {stamp(data.at)}
            </div>
            {(data.stale || data.missing > 0 || running) && (
              <div className="ev-warn">
                {running
                  ? "Benchmark in progress. Results will refresh when it finishes."
                  : data.stale
                    ? "Langfuse is unavailable. Showing the last successful sync."
                    : data.missing +
                      " recent benchmark records have no matching cloud trace in this window. Refresh to check ingestion."}
              </div>
            )}
            <div className="ev-grid">
              {metrics.map(([k, label, Icon, value, sub]) => (
                <button
                  key={k}
                  aria-pressed={k === metric}
                  style={{ "--accent": tint(k) }}
                  onClick={() => select(k)}
                >
                  <span>
                    <Icon size={17} /> {label}
                  </span>
                  <strong>{value}</strong>
                  <small>{sub}</small>
                </button>
              ))}
            </div>
            <div className="ev-method">
              <Activity size={17} />
              <span>{active[6]}</span>
              {metric === "jobs" && (
                <label>
                  Coverage ≥ {cut}%{" "}
                  <input
                    aria-label="Minimum skill coverage"
                    type="range"
                    min="20"
                    max="100"
                    step="5"
                    value={cut}
                    onChange={(e) => threshold(+e.target.value)}
                  />
                </label>
              )}
            </div>
            {metric === "jobs" && (
              <Comparison
                jobs={jobs}
                cut={cut}
                select={(id) => {
                  filter("metric");
                  search("");
                  pick(id);
                  document
                    .querySelector(".ev-detail")
                    ?.scrollIntoView({ block: "nearest" });
                }}
              />
            )}
            <div className="ev-layout">
              <div className="ev-left">
                <section className="ev-chart">
                  <div className="ev-flex">
                    <div>
                      <div className="ev-label">Pipeline duration</div>
                      <h3>
                        {active[1]} · {chart.length} traces
                      </h3>
                    </div>
                    <div className="ev-right">
                      <small>P95</small>
                      <strong>
                        {chart.length ? time(quant(chart, 0.95)) : "—"}
                      </strong>
                    </div>
                  </div>
                  {chart.length ? (
                    <>
                      <div className="ev-bars">
                        {chart.map((r, i) => (
                          <button
                            key={r.id}
                            className={r.id === t?.id ? "ev-focus" : ""}
                            aria-label={
                              "Inspect " + title(r) + " " + time(r.ms)
                            }
                            title={title(r) + " · " + time(r.ms)}
                            onClick={() => {
                              pick(r.id);
                              filter("metric");
                              search("");
                            }}
                          >
                            <span
                              style={{
                                height: Math.max(3, (100 * r.ms) / peak) + "%",
                                background: r.error
                                  ? "#ff916f"
                                  : r.kind === "jobs"
                                    ? "#c6aaff"
                                    : "#68e3b6",
                              }}
                            />
                            <small>{i + 1}</small>
                          </button>
                        ))}
                      </div>
                      <div className="ev-legend">
                        <span>● Answers</span>
                        <span>● Jobs</span>
                        <span>● Errors</span>
                        <small>Oldest → newest</small>
                      </div>
                    </>
                  ) : (
                    <p>No eligible traces in this period.</p>
                  )}
                </section>
                <section className="ev-box">
                  <div className="ev-flex">
                    <h3>Trace explorer</h3>
                    <button
                      title="Download filtered CSV"
                      disabled={!filtered.length}
                      onClick={() => download(filtered, cut)}
                    >
                      <Download size={15} /> CSV
                    </button>
                  </div>
                  <div className="ev-filters">
                    <label>
                      <Search size={16} />
                      <input
                        placeholder="Search cases or trace IDs"
                        value={query}
                        onChange={(e) => search(e.target.value)}
                      />
                    </label>
                    <select
                      aria-label="Trace selection"
                      value={scope}
                      onChange={(e) => filter(e.target.value)}
                    >
                      <option value="all">All traces</option>
                      <option value="metric">Selected metric</option>
                      <option value="errors">Errors</option>
                    </select>
                  </div>
                  <div className="ev-list">
                    {filtered.map((r) => (
                      <button
                        className={r.id === t?.id ? "ev-current" : ""}
                        key={r.id}
                        onClick={() => pick(r.id)}
                      >
                        <i className={r.error ? "ev-off" : "ev-on"} />
                        <span>
                          {title(r)}
                          <small>
                            {labels[r.kind]} ·{" "}
                            {r.grade?.status || "Timing only"} ·{" "}
                            {stamp(r.start)}
                          </small>
                        </span>
                        <b>{time(r.ms)}</b>
                        <ArrowUpRight size={15} />
                      </button>
                    ))}
                    {!filtered.length && <p>No traces match your filters.</p>}
                  </div>
                </section>
              </div>
              {t ? (
                <Detail t={t} cut={cut} url={data.url} />
              ) : (
                <section className="ev-box">
                  <h3>No trace selected</h3>
                  <p>Change the filters or run a benchmark.</p>
                </section>
              )}
            </div>
            <div className="ev-sub">
              {data.unlinked > 0 && (
                <span>
                  {data.unlinked} stored benchmark records outside the synced
                  set are excluded.{" "}
                </span>
              )}
              Based on up to 500 recent Langfuse observations. Quality scores
              use only linked benchmark cases. Stage timings include all
              matching Compass pipelines.
            </div>
          </>
        )}
      </div>
    </div>
  );
}
