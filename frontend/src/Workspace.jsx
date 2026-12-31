import React, { useState } from "react";
import {
  ArrowUpRight,
  Search,
  SlidersHorizontal,
  X,
  Copy,
  ChevronRight,
  BriefcaseBusiness,
  Upload,
  Shuffle,
  Compass,
  FileCheck2,
} from "lucide-react";
import Trail from "./Trail";
import "./workspace.css";

const prompts = [
  [
    "What will I build in the AI FDE Accelerator?",
    "What projects can I add to my portfolio?",
    "How does the Talent Hunt work?",
  ],
  [
    "What skills should I learn before RAG?",
    "How can I prepare for AI interviews?",
    "What does a forward deployed engineer do?",
  ],
  [
    "How long is the accelerator?",
    "Which Alumnx workshops can I attend?",
    "Who teaches the programs?",
  ],
];
export function Welcome({ actions, draft, mode, has, change }) {
  const [page, setPage] = useState(0);
  const jobs = mode === "keyword";
  return (
    <div className="start-panel">
      <div className="vista">
        <Trail />
        <div className="vista-copy">
          <div className="eyebrow">
            <Compass size={15} />
            {jobs ? "Alumnx Jobs" : "Career workspace"}
          </div>
          <h1>
            {jobs ? "Find your next" : "Where will you"}
            <br />
            <em>{jobs ? "opportunity." : "go next?"}</em>
          </h1>
          <p>
            {jobs
              ? "Search by title or skill to find current openings."
              : "Explore AI programs, refine your resume and find roles that fit your skills."}
          </p>
        </div>
      </div>
      <div className="launches">
        {actions.map(([Icon, title, fn, caption]) => (
          <button key={title} onClick={fn} aria-label={title}>
            <i>
              <Icon size={22} />
            </i>
            <span>
              <b>{title}</b>
              <small>{caption}</small>
            </span>
            <ArrowUpRight size={17} />
          </button>
        ))}
      </div>
      <div className="ideas">
        <div className="row between">
          <strong>{jobs ? "Try a job search" : "Try asking"}</strong>
          <button
            onClick={() =>
              jobs ? change("ask") : setPage((page + 1) % prompts.length)
            }
          >
            {jobs ? <X size={15} /> : <Shuffle size={14} />}{" "}
            {jobs ? "Exit search" : "More ideas"}
          </button>
        </div>
        <div className="prompt-list">
          {(jobs
            ? ["AI Engineer", "Python", "Data Analyst", "Frontend Developer"]
            : prompts[page]
          ).map((q) => (
            <button key={q} onClick={() => draft(q)}>
              {q}
              <ArrowUpRight size={14} />
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
export function CopyAnswer({ text }) {
  const [msg, set] = useState("");
  return (
    <button
      aria-label="Copy answer"
      title="Copy answer"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          set("Copied");
        } catch {
          set("Select text to copy");
        }
        setTimeout(() => set(""), 2200);
      }}
    >
      {msg ? <span role="status">{msg}</span> : <Copy size={15} />}
    </button>
  );
}
export function JobBoard({
  jobs,
  idx,
  index,
  has,
  keyword,
  match,
  loading,
  Job,
  popup,
  date,
}) {
  const [query, setQuery] = useState(""),
    [filter, choose] = useState("all"),
    [order, sort] = useState("rank"),
    [compare, mark] = useState([]);
  const saved = jobs[idx],
    all = saved?.evidence || [];
  const results = all.filter(
    (j) =>
      [j.title, j.company, j.location, j.mode, ...(j.matched || [])]
        .join(" ")
        .toLowerCase()
        .includes(query.trim().toLowerCase()) &&
      (filter === "all" ||
        (filter === "remote"
          ? /remote/i.test(j.mode || "")
          : filter === "gap"
            ? j.experience_gap == null && j.coverage != null
            : j.coverage >= 60 && !j.experience_gap)),
  );
  if (order === "coverage")
    results.sort((a, b) => (b.coverage ?? -1) - (a.coverage ?? -1));
  if (order === "company")
    results.sort((a, b) => a.company.localeCompare(b.company));
  const reset = () => {
    setQuery("");
    choose("all");
    sort("rank");
  };
  function toggle(j) {
    mark((old) =>
      old.includes(j)
        ? old.filter((x) => x !== j)
        : old.length < 2
          ? [...old, j]
          : old,
    );
  }
  return (
    <div className="page board">
      <div className="board-wrap">
        <div className="board-title">
          <div>
            <div className="eyebrow">
              <BriefcaseBusiness size={15} /> Alumnx Jobs
            </div>
            <h1>Explore opportunities</h1>
          </div>
          <div className="row">
            <button className="outline" onClick={keyword}>
              <Search size={17} /> Search jobs
            </button>
            <button className="primary" onClick={match}>
              {has ? <FileCheck2 size={17} /> : <Upload size={17} />}
              {has ? "Match my resume" : "Upload resume"}
            </button>
          </div>
        </div>
        {saved ? (
          <>
            <div className="job-filters">
              <div className="row">
                <label className="board-query">
                  <Search size={17} />
                  <input
                    aria-label="Filter jobs"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Filter by title, skill or location"
                  />
                  {query && (
                    <button
                      aria-label="Clear filter"
                      onClick={() => setQuery("")}
                    >
                      <X size={15} />
                    </button>
                  )}
                </label>
                <select
                  aria-label="Saved job search"
                  value={idx}
                  onChange={(e) => {
                    index(+e.target.value);
                    reset();
                    mark([]);
                  }}
                >
                  {jobs.map((j, i) => (
                    <option value={i} key={j.id}>
                      {date(j.created)} · {j.question}
                    </option>
                  ))}
                </select>
              </div>
              <div className="filter-row">
                {[
                  ["all", "All jobs"],
                  ["strong", "60%+ fit"],
                  ["remote", "Remote"],
                  ["gap", "No known experience gap"],
                ].map(([id, label]) => (
                  <button
                    key={id}
                    aria-pressed={filter === id}
                    onClick={() => choose(id)}
                  >
                    {label}
                  </button>
                ))}
                <select
                  aria-label="Sort results"
                  value={order}
                  onChange={(e) => sort(e.target.value)}
                >
                  <option value="rank">Recommended</option>
                  <option value="coverage">Highest coverage</option>
                  <option value="company">Company A–Z</option>
                </select>
              </div>
            </div>
            <div className="board-count">
              <strong>
                {results.length} of {all.length} jobs
              </strong>
              <span>Saved results · {date(saved.created)}</span>
            </div>
            {results.length ? (
              <div className="cards">
                {results.map((j) => (
                  <Job
                    key={j.url}
                    job={j}
                    compare={compare.includes(j)}
                    toggle={() => toggle(j)}
                    limit={compare.length === 2}
                  />
                ))}
              </div>
            ) : (
              <div className="board-empty">
                <SlidersHorizontal />
                <h3>
                  {all.length
                    ? "No jobs match these filters"
                    : "No openings in this search"}
                </h3>
                <button
                  className="outline"
                  onClick={all.length ? reset : keyword}
                >
                  {all.length ? "Reset filters" : "Search again"}
                </button>
              </div>
            )}
            {compare.length > 0 && (
              <div className="compare-tray">
                <button aria-label="Clear selection" onClick={() => mark([])}>
                  <X size={18} />
                </button>
                <span>{compare.length} of 2 selected</span>
                <button
                  className="primary"
                  disabled={compare.length < 2}
                  onClick={() =>
                    popup({ name: "Compare roles", pair: compare })
                  }
                >
                  Compare roles <ChevronRight size={16} />
                </button>
              </div>
            )}
          </>
        ) : (
          <div className="board-empty">
            <BriefcaseBusiness size={36} />
            <h2>
              {loading ? "Loading matches…" : "Your searches will appear here"}
            </h2>
            <p>Search a job title or match your resume to current openings.</p>
            {!loading && (
              <button className="primary" onClick={keyword}>
                Start a search <ArrowUpRight size={16} />
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
export function Compare({ pair }) {
  return (
    <div className="pair-jobs">
      {pair.map((j) => (
        <section key={j.url}>
          <small>{j.company}</small>
          <h3>{j.title}</h3>
          <strong>
            {j.coverage == null ? "Unscored" : j.coverage + "% coverage"}
          </strong>
          <p>
            {[j.location, j.mode, j.experience].filter(Boolean).join(" · ") ||
              "See listing"}
          </p>
          <b>Matched</b>
          <p>{j.matched.join(", ") || "None verified"}</p>
          <b>To check</b>
          <p>{j.unverified.join(", ") || "See listing"}</p>
          <a href={j.url} target="_blank" rel="noopener noreferrer">
            View job <ArrowUpRight size={14} />
          </a>
        </section>
      ))}
    </div>
  );
}
