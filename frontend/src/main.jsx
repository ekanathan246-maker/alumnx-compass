import React, { useState as state, useEffect as effect, useRef } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/dm-sans/index.css";
import "@fontsource-variable/manrope/index.css";
import "./style.css";
import Evaluation from "./Evaluation";
import { ScanLine } from "lucide-react";
import { Welcome, JobBoard, Compare, CopyAnswer } from "./Workspace";
import { PanelLeft, CheckSquare, Square } from "lucide-react";
import {
  Plus,
  MessageCircle,
  MessagesSquare,
  ChartNoAxesColumn,
  BriefcaseBusiness,
  FileUser,
  Menu,
  X,
  Search,
  Settings2,
  ArrowUpRight,
  Trash2,
  Paperclip,
  SendHorizontal,
  ChevronRight,
  GraduationCap,
  Smile,
  Meh,
  Frown,
  CheckCheck,
  BookOpen,
  Coins,
  LogOut,
  ArrowLeft,
  MapPin,
  Upload,
  Check,
  RefreshCw,
  SlidersHorizontal,
  Target,
  Activity,
  ChevronDown,
} from "lucide-react";

let token = sessionStorage.getItem("desktop"),
  auth,
  person;
const openEvaluation =
  new URLSearchParams(location.hash.slice(1)).get("view") === "evaluate";
const code = new URLSearchParams(location.hash.slice(1)).get("desktop");
if (code) {
  token = code;
  sessionStorage.setItem("desktop", token);
  history.replaceState(null, "", "/");
}
const root = createRoot(document.querySelector("#root"));
function Mark() {
  return (
    <svg className="mark" viewBox="0 0 48 48" fill="none">
      <circle cx="24" cy="24" r="21" stroke="currentColor" strokeWidth="2.5" />
      <path fill="currentColor" d="M36 10 28 28 12 38 20 20Z" />
      <path fill="#ffd380" d="M36 10 28 28 20 20Z" />
      <circle r="3" cx="24" cy="24" fill="#104841" />
    </svg>
  );
}
function Brand() {
  return (
    <div className="brand">
      <Mark />
      <span>
        Alumnx <b>Compass</b>
      </span>
    </div>
  );
}
async function api(path, method = "GET", data) {
  let form = data instanceof FormData;
  let r = await fetch("/v1" + path, {
    method,
    headers: {
      ...(token ? { Authorization: "Bearer " + token } : {}),
      ...(!form && data ? { "Content-Type": "application/json" } : {}),
    },
    body: form ? data : JSON.stringify(data),
  });
  if (r.status === 204) return;
  let obj = await r.json().catch(() => null);
  if (!r.ok)
    throw Error(
      r.status === 401
        ? "Session expired. Reopen Compass or sign in again."
        : typeof obj?.detail === "string"
          ? obj.detail
          : obj?.detail?.[0]?.msg || "Service unavailable. Try again.",
    );
  return obj;
}
import Access from "./Access";
async function init() {
  const config = await api("/config");
  if (location.hostname !== "127.0.0.1") token = null;
  if (!token && config.local) token = "admin";
  if (!token) {
    if (!config.url || !config.key) throw Error("Account service unavailable.");
    const recovery = location.hash.includes("type=recovery");
    const invalid = location.hash.includes("error=");
    const { createClient } = await import("@supabase/supabase-js");
    auth = createClient(config.url, config.key);
    const { data } = await auth.auth.getSession();
    if (recovery && data.session) sessionStorage.setItem("recover", "yes");
    if (!data.session || sessionStorage.getItem("recover"))
      return root.render(
        <Access
          Brand={Brand}
          auth={auth}
          recover={!!data.session}
          notice={invalid ? "The link expired. Please request another." : ""}
          onDone={() => location.replace("/")}
        />,
      );
    person = data.session.user.email;
    token = data.session.access_token;
    auth.auth.onAuthStateChange((event, s) => {
      if (event === "SIGNED_OUT" || (s && s.user.id !== data.session.user.id)) {
        sessionStorage.removeItem("recover");
        location.replace("/");
        return;
      }
      token = s?.access_token;
    });
  }
  root.render(<App />);
}
init().catch((e) =>
  root.render(
    <div className="login">
      <p>{e.message}</p>
    </div>,
  ),
);
const time = (t) =>
  new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
const date = (t) =>
  new Date(t).toLocaleDateString([], {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
const label = (t) =>
  new Date(t).toDateString() === new Date().toDateString() ? "Today" : date(t);
const money = (v) => "$" + Number(v || 0).toFixed(6);
const ratings = [
  ["happy", Smile, "Happy"],
  ["neutral", Meh, "Neutral"],
  ["not_happy", Frown, "Not happy"],
];
const names = {
  chat: "Compass AI",
  jobs: "Job matches",
  analytics: "Analytics",
  evaluate: "Evaluation lab",
};
function Dialog({ name, close, children }) {
  let ref = useRef();
  effect(() => {
    let d = ref.current;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div className="dialogbody">
        <div className="row between">
          <h2>{name}</h2>
          <button type="button" aria-label="Close" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function Job({ job: j, compare, toggle, limit }) {
  return (
    <article className="card job">
      <div className="row between">
        <span className="company">{j.company || "Alumnx Jobs"}</span>
        {j.coverage != null && (
          <span className="pill">{j.coverage}% coverage</span>
        )}
      </div>
      <h3>{j.title}</h3>
      {j.coverage != null && (
        <div className="coverage">
          <i style={{ width: j.coverage + "%" }} />
        </div>
      )}
      <div className="meta row">
        <MapPin size={15} />
        {[j.location, j.mode, j.experience].filter(Boolean).join(" · ") ||
          "See listing"}
      </div>
      <div className="tags">
        {j.matched.map((s, i) => (
          <span key={i}>
            <Check size={12} />
            {s}
          </span>
        ))}
      </div>
      {j.ranking_notes?.length > 0 && (
        <div className="match-reasons">
          {j.ranking_notes.map((note) => (
            <small key={note}>{note}</small>
          ))}
        </div>
      )}
      {j.unverified.length > 0 && (
        <p>Not confirmed · {j.unverified.join(", ")}</p>
      )}
      {j.coverage == null ? (
        <p>Insufficient detail for a score</p>
      ) : (
        <details>
          <summary>Why this match?</summary>
          {j.evidence.map((a, i) => (
            <p key={i}>
              <b>{a.requirement}</b> · {a.evidence}
            </p>
          ))}
          {Object.entries(j.breakdown).map(([k, v]) => (
            <small key={k}>
              {k} {v.matched}/{v.listed} · weight {v.weight}
              <br />
            </small>
          ))}
          <p>
            Coverage reflects documented requirements, not hiring probability.
          </p>
        </details>
      )}
      {toggle && (
        <button
          className="job-compare"
          disabled={limit && !compare}
          aria-pressed={compare}
          onClick={toggle}
        >
          {compare ? <CheckSquare size={16} /> : <Square size={16} />}{" "}
          {compare ? "Selected" : "Compare"}
        </button>
      )}
      <a href={j.url} target="_blank" rel="noopener noreferrer">
        View job <ArrowUpRight size={16} />
      </a>
    </article>
  );
}
function Cards({ items, inline = false }) {
  let [all, show] = state(false);
  return (
    <>
      <div className={inline ? "inlineCards" : "cards"}>
        {items.slice(0, inline && !all ? 2 : items.length).map((j, i) => (
          <Job key={i} job={j} />
        ))}
      </div>
      {inline && items.length > 2 && (
        <button className="link" onClick={() => show(!all)}>
          {all ? "Show fewer" : "Show all " + items.length + " jobs"}
          <ChevronDown size={16} />
        </button>
      )}
    </>
  );
}
function Analytics({ threads }) {
  const [ids, setIds] = state([]),
    [cid, choose] = state(""),
    [stats, fill] = state(),
    [reload, refresh] = state(0);
  effect(() => {
    let active = true;
    fill(null);
    api("/admin/analytics" + (cid ? "?cid=" + cid : ""))
      .then((v) => {
        if (active) {
          fill(v);
          if (!cid) setIds(v.conversations);
        }
      })
      .catch((e) => active && fill({ error: e.message }));
    return () => (active = false);
  }, [cid, reload]);
  const u = stats?.usage;
  function chart(title, obj, colors) {
    const count = Object.values(obj).reduce((a, b) => a + b, 0);
    return (
      <section className="card">
        <h3>{title}</h3>
        {!count ? (
          <p>No data yet</p>
        ) : (
          Object.entries(obj).map(([k, v], i) => (
            <div key={k} className="metric">
              <div className="row between">
                <span>{k.replace("_", " ")}</span>
                <b>{v}</b>
              </div>
              <div className="track">
                <div
                  style={{
                    width: (v / count) * 100 + "%",
                    background: colors?.[k],
                  }}
                />
              </div>
            </div>
          ))
        )}
      </section>
    );
  }
  const colors = { happy: "#179076", neutral: "#dfa54f", not_happy: "#e17567" };
  return (
    <div className="page">
      <div className="row between controls">
        <select
          aria-label="Conversation filter"
          value={cid}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">All conversations</option>
          {ids.map((key) => (
            <option value={key} key={key}>
              {threads.find((t) => t.id === key)?.title ||
                "Conversation " + key.slice(0, 8)}
            </option>
          ))}
        </select>
        <button onClick={() => refresh(reload + 1)}>
          <RefreshCw size={17} /> Refresh
        </button>
      </div>
      {!u ? (
        <p>{stats?.error || "Loading analytics…"}</p>
      ) : (
        <>
          <div className="tiles">
            {[
              [MessagesSquare, "Questions", stats.turns],
              [Target, "Knowledge gaps", stats.gaps],
              [
                Activity,
                "Total tokens",
                (u.input_tokens + u.output_tokens).toLocaleString(),
              ],
              [Coins, "Estimated cost", money(u.known_cost_usd)],
            ].map(([Icon, k, v]) => (
              <div className="card" key={k}>
                <Icon />
                <p>{k}</p>
                <strong>{v}</strong>
              </div>
            ))}
          </div>
          {stats.performance && (
            <section className="card perf">
              <div className="row between">
                <h3>Agent performance</h3>
                <span>Langfuse · {stats.performance.langfuse}</span>
              </div>
              <p>
                Last 100 calls per stage on this server since startup. P95 shows
                the time within which 95% of calls finished.
              </p>
              {stats.performance.stages.length ? (
                <table>
                  <thead>
                    <tr>
                      <th>Stage</th>
                      <th>Calls</th>
                      <th>P95</th>
                      <th>Failed</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.performance.stages.map((s) => (
                      <tr key={s.name}>
                        <td>{s.name}</td>
                        <td>{s.count}</td>
                        <td>{s.p95} ms</td>
                        <td>{s.failures}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p>Ask Compass a question to see stage timings.</p>
              )}
            </section>
          )}
          <div className="graphs">
            {chart("Question topics", stats.topics)}
            {chart("Token usage", {
              input: u.input_tokens,
              output: u.output_tokens,
            })}
            {chart("Student feedback", stats.human, colors)}
            {chart("AI sentiment · unrated only", stats.ai_only, colors)}
          </div>
          <p>
            {stats.unknown} without a sentiment or rating · {u.unpriced_calls}{" "}
            unpriced calls. Costs use estimated standard rates.
          </p>
        </>
      )}
    </div>
  );
}
function App() {
  const [view, viewAs] = state("chat"),
    [threads, list] = state([]),
    [id, select] = state(""),
    [rows, setRows] = state([]),
    [menu, open] = state(false),
    [folded, fold] = state(false),
    [dragging, drag] = state(false),
    [dialog, popup] = state(null),
    [input, type] = state(""),
    [pending, wait] = state(null),
    [err, error] = state(""),
    [filter, find] = state(null),
    [profile, save] = state({}),
    [mode, change] = state("ask"),
    [jobs, store] = state([]),
    [idx, index] = state(0),
    [power, admin] = state(false),
    [loading, load] = state(true),
    [status, health] = state({}),
    [failed, retry] = state(null);
  let file = useRef(),
    feed = useRef(),
    textbox = useRef(),
    serial = useRef(0);
  const close = () => popup(null);
  effect(() => {
    function keys(e) {
      if (dialog) return;
      if (e.key === "Escape") {
        open(false);
        find(null);
        drag(false);
        change("ask");
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        fold(false);
        open(true);
        find("");
        setTimeout(() => document.getElementById("history-query")?.focus(), 40);
      }
    }
    window.addEventListener("keydown", keys);
    return () => window.removeEventListener("keydown", keys);
  }, [dialog]);
  effect(() => {
    if (textbox.current) {
      textbox.current.style.height = "auto";
      textbox.current.style.height =
        Math.min(125, Math.max(42, textbox.current.scrollHeight)) + "px";
    }
  }, [input, view]);

  const report = (e) => error(e.message);
  effect(() => {
    api("/me")
      .then((d) => {
        admin(d.admin);
        if (d.admin && openEvaluation && code) viewAs("evaluate");
      })
      .catch(report);
    api("/profile").then(save).catch(report);
    api("/conversations")
      .then(list)
      .catch(report)
      .finally(() => load(false));
    fetch("/health")
      .then((r) => r.json())
      .then(health)
      .catch(report);
  }, []);
  effect(() => {
    const container = feed.current;
    if (!container || (!rows.length && !pending)) return;
    const last = container.querySelector(".stream > .received:last-child");
    if (last && last.offsetHeight > container.clientHeight * 0.7)
      last.scrollIntoView({ block: "start" });
    else container.scrollTop = container.scrollHeight;
  }, [rows.length, pending, view]);
  effect(() => {
    if (err) {
      let t = setTimeout(() => error(""), 6500);
      return () => clearTimeout(t);
    }
  }, [err]);
  const has =
    profile.skills?.length ||
    profile.projects?.length ||
    profile.education?.length ||
    profile.experience?.length;
  async function go(where, cid = "") {
    if (pending) return;
    const n = ++serial.current;
    viewAs(where);
    open(false);
    close();
    error("");
    retry(null);
    if (where === "chat") {
      if (cid && cid === id && view !== "chat" && rows.length) {
        load(false);
        return;
      }
      type("");
      change("ask");
      select(cid);
      setRows([]);
    }
    load(true);
    try {
      if (where === "jobs") {
        index(0);
        store([]);
        let data = await api("/jobs");
        if (n === serial.current) store(data);
      }
      if (cid) {
        let data = await api("/conversations/" + cid + "/messages");
        if (n === serial.current) setRows(data);
      }
    } catch (e) {
      report(e);
    } finally {
      if (n === serial.current) load(false);
    }
  }
  async function send(
    text = input,
    action = mode,
    request_id = crypto.randomUUID(),
  ) {
    text = text.trim();
    if (!text || pending) return;
    ++serial.current;
    load(false);
    viewAs("chat");
    close();
    open(false);
    type("");
    retry(null);
    error("");
    let body = { text, action, request_id };
    wait(body);
    let cid = view === "chat" ? id : "";
    if (view !== "chat") {
      select("");
      setRows([]);
    }
    try {
      if (!cid) {
        let t = await api("/conversations", "POST", {
          title: text.slice(0, 92),
        });
        cid = t.id;
        select(cid);
        list((a) => [t, ...a]);
      }
      let row = await api("/conversations/" + cid + "/messages", "POST", body);
      setRows((prev) => [...prev, row]);
      change("ask");
    } catch (e) {
      retry(body);
      report(e);
    } finally {
      wait(null);
    }
  }
  async function upload(f) {
    if (!f) return;
    file.current.value = "";
    error("");
    if (!/\.(pdf|docx)$/i.test(f.name))
      return error("Choose a PDF or DOCX resume.");
    if (f.size > 5000000) return error("Choose a file under 5 MB.");
    const data = new FormData();
    data.append("file", f);
    popup({ name: "Reading resume…" });
    try {
      let draft = await api("/resumes/preview", "POST", data);
      popup({ name: "Review resume", draft, filename: f.name });
    } catch (e) {
      close();
      report(e);
    }
  }
  async function rate(row, rating) {
    try {
      await api("/messages/" + row.id + "/feedback", "PUT", { rating });
      setRows((prev) =>
        prev.map((r) => (r.id === row.id ? { ...r, rating } : r)),
      );
    } catch (e) {
      report(e);
    }
  }
  async function memory() {
    try {
      popup({
        name: "Chat memory",
        data: await api("/conversations/" + id + "/memory"),
      });
    } catch (e) {
      report(e);
    }
  }
  async function remove() {
    try {
      await api("/conversations/" + dialog.id, "DELETE");
      list((a) => a.filter((t) => t.id !== dialog.id));
      if (view === "jobs") {
        store((a) => a.filter((s) => s.thread !== dialog.id));
        index(0);
      }
      if (dialog.id === id) go("chat");
      else close();
    } catch (e) {
      report(e);
    }
  }
  function returnToChat() {
    if (view === "chat") {
      open(false);
      textbox.current?.focus();
      return;
    }
    if (!id || rows.length) {
      ++serial.current;
      viewAs("chat");
      open(false);
      close();
      load(false);
      error("");
      return;
    }
    go("chat", id);
  }
  function keyword() {
    go("chat");
    change("keyword");
    setTimeout(() => textbox.current?.focus(), 50);
  }
  function resume() {
    open(false);
    popup({ name: "My resume", draft: profile });
  }

  const [name] = state(person?.split("@")[0] || "Workspace owner");
  const busy = pending || loading;
  const history = threads.filter((t) =>
    t.title.toLowerCase().includes((filter || "").toLowerCase()),
  );
  const shortcuts = [
    [
      GraduationCap,
      "Explore programs",
      () => send("Which programs does Alumnx offer?"),
      "Compare courses and projects",
    ],
    [
      FileUser,
      has ? "Review resume" : "Upload resume",
      resume,
      has ? "Edit skills and experience" : "Start with a PDF or DOCX",
    ],
    [
      BriefcaseBusiness,
      has ? "Match my resume" : "Find jobs",
      has ? () => send("Find jobs for my resume", "resume") : keyword,
      has ? "See roles that fit your skills" : "Search by job title or skill",
    ],
  ];
  const showUsage = (row) =>
    popup({ name: "Usage & cost", items: row ? [row] : rows });
  const bubble = (text, stamp) => (
    <div className="sent">
      {text}
      <small>
        {time(stamp)} <CheckCheck size={17} />
      </small>
    </div>
  );
  return (
    <div
      className={"shell" + (folded ? " folded" : "")}
      onDragOver={(e) => {
        if (e.dataTransfer.types.includes("Files")) {
          e.preventDefault();
          if (!dialog && !pending) drag(true);
        }
      }}
      onDragLeave={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) drag(false);
      }}
      onDrop={(e) => {
        e.preventDefault();
        drag(false);
        if (!dialog && !pending) upload(e.dataTransfer.files[0]);
      }}
    >
      {dragging && (
        <div className="drag-layer">
          <Upload />
          Drop your resume to review it<small>PDF or DOCX · up to 5 MB</small>
        </div>
      )}
      <input
        type="file"
        hidden
        ref={file}
        accept=".pdf,.docx"
        onChange={(e) => upload(e.target.files[0])}
      />
      {menu && (
        <button
          className="shade"
          aria-label="Close menu"
          onClick={() => open(false)}
        />
      )}
      <aside className={menu ? "open" : ""}>
        <Brand />
        <button disabled={!!pending} className="new" onClick={() => go("chat")}>
          <Plus /> New chat
        </button>
        <nav aria-label="Workspace">
          {[
            ["chat", MessagesSquare, "Chat"],
            ["jobs", BriefcaseBusiness, "Job matches"],
            ["resume", FileUser, "My resume"],
            ...(power
              ? [
                  ["analytics", ChartNoAxesColumn, "Analytics"],
                  ["evaluate", ScanLine, "Evaluation lab"],
                ]
              : []),
          ].map(([v, I, l]) => (
            <button
              key={v}
              disabled={!!pending}
              aria-current={view === v ? "page" : undefined}
              className={view === v ? "active" : ""}
              onClick={() =>
                v === "resume"
                  ? resume()
                  : v === "chat"
                    ? returnToChat()
                    : go(v)
              }
            >
              <I />
              {l}
              {v === "resume" && !!has && <Check size={15} />}
            </button>
          ))}
        </nav>
        <div className="recents">
          <div className="row between">
            <span>Recent chats</span>
            <button
              aria-label="Search chat history"
              title="Search chats (Ctrl + K)"
              onClick={() => find(filter === null ? "" : null)}
            >
              <Search size={17} />
            </button>
          </div>
          {filter !== null && (
            <input
              id="history-query"
              autoFocus
              placeholder="Search chats"
              aria-label="Search chats"
              value={filter}
              onChange={(e) => find(e.target.value)}
            />
          )}
          <div className="history">
            {history.map((t) => (
              <div
                className={"row " + (id === t.id ? "current" : "")}
                key={t.id}
              >
                <button onClick={() => go("chat", t.id)} title={t.title}>
                  <MessageCircle size={16} />
                  <span>{t.title}</span>
                </button>
                <button
                  disabled={!!pending}
                  aria-label="Delete chat"
                  onClick={() => popup({ name: "Delete chat?", id: t.id })}
                >
                  <Trash2 size={15} />
                </button>
              </div>
            ))}
            {!history.length && (
              <p>
                {filter
                  ? "No chats found."
                  : "Your conversations will appear here."}
              </p>
            )}
          </div>
        </div>
        <button
          className="person"
          onClick={() => {
            open(false);
            popup({ name: "Account" });
          }}
        >
          <span>{name.slice(0, 1).toUpperCase()}</span>
          <div>
            {name}
            <small>{power ? "Administrator" : "Student"}</small>
          </div>
          <Settings2 size={18} />
        </button>
      </aside>
      <main>
        <header>
          <button
            className="fold"
            aria-label={folded ? "Show sidebar" : "Hide sidebar"}
            title={folded ? "Show sidebar" : "Hide sidebar"}
            onClick={() => fold(!folded)}
          >
            <PanelLeft size={19} />
          </button>
          <button
            className="mobile"
            aria-label="Open menu"
            onClick={() => open(true)}
          >
            <Menu />
          </button>
          {view === "chat" ? (
            <>
              <div className="avatar">
                <Mark />
              </div>
              <div className="heading">
                <h3>Compass AI</h3>
                <small>
                  {status.generation ? "Online" : "Career assistant"}
                </small>
              </div>
              <div className="row tools">
                <button
                  aria-label="Conversation usage"
                  onClick={() => showUsage()}
                  title="Usage and cost"
                >
                  <Coins />
                  <span>Usage</span>
                </button>
                {id && (
                  <button
                    title="Chat memory"
                    aria-label="Chat memory"
                    onClick={memory}
                  >
                    <SlidersHorizontal />
                  </button>
                )}
                <button
                  title="New chat"
                  aria-label="Start another chat"
                  onClick={() => go("chat")}
                >
                  <Plus />
                </button>
              </div>
            </>
          ) : (
            <>
              <h2>{names[view]}</h2>
              <button className="back" onClick={returnToChat}>
                <ArrowLeft /> Chat
              </button>
            </>
          )}
        </header>
        {view === "evaluate" ? (
          <Evaluation api={api} />
        ) : view === "analytics" ? (
          <Analytics threads={threads} />
        ) : view === "jobs" ? (
          <JobBoard
            jobs={jobs}
            idx={idx}
            index={index}
            has={!!has}
            keyword={keyword}
            match={() =>
              has ? send("Find jobs for my resume", "resume") : resume()
            }
            loading={loading}
            Job={Job}
            popup={popup}
            date={date}
          />
        ) : (
          <>
            <section className="chat" ref={feed} aria-label="Conversation">
              <div className="stream">
                {!rows.length && !pending && !failed && (!id || !loading) && (
                  <Welcome
                    actions={shortcuts}
                    mode={mode}
                    change={change}
                    draft={(q) => {
                      type(q);
                      textbox.current?.focus();
                    }}
                  />
                )}
                {loading && id && <div className="day">Loading chat…</div>}
                {rows.map((r, i) => (
                  <React.Fragment key={r.id}>
                    {(!i || date(rows[i - 1].created) !== date(r.created)) && (
                      <div className="day">{label(r.created)}</div>
                    )}
                    {bubble(r.question, r.created)}
                    <div className="received">
                      <b>Compass AI</b>
                      <p>{r.answer}</p>
                      {r.category === "jobs" ? (
                        <>
                          <Cards inline items={r.evidence} />
                          {r.evidence.length > 0 && (
                            <button
                              className="link"
                              onClick={async () => {
                                try {
                                  popup({
                                    name: "Skill gaps",
                                    data: await api(
                                      "/messages/" + r.id + "/job-insights",
                                    ),
                                  });
                                } catch (e) {
                                  report(e);
                                }
                              }}
                            >
                              <Target size={16} /> Skill gaps
                            </button>
                          )}
                        </>
                      ) : (
                        r.evidence.map((d, i) => (
                          <button
                            key={i}
                            className="cite"
                            onClick={() =>
                              popup({
                                name: "Alumnx overview · Page " + d.page,
                                d,
                              })
                            }
                          >
                            <BookOpen size={14} /> Page {d.page}
                          </button>
                        ))
                      )}
                      <div className="row rating">
                        <CopyAnswer text={r.answer} />
                        {ratings.map(([k, I, t]) => (
                          <button
                            title={t}
                            key={k}
                            aria-label={t}
                            aria-pressed={r.rating === k}
                            onClick={() => rate(r, k)}
                          >
                            <I size={17} />
                          </button>
                        ))}
                        <button
                          title="Message usage"
                          onClick={() => showUsage(r)}
                        >
                          <Coins size={14} />
                          {r.usage.input_tokens + r.usage.output_tokens} tokens
                        </button>
                        <small>{time(r.created)}</small>
                      </div>
                    </div>
                  </React.Fragment>
                ))}
                {(pending || failed) &&
                  bubble((pending || failed).text, Date.now())}
                {pending && (
                  <div className="received typing" role="status">
                    {pending.action === "ask"
                      ? "Checking the Alumnx overview"
                      : "Searching Alumnx Jobs"}
                    <i>•••</i>
                  </div>
                )}
                {failed && (
                  <div className="received">
                    Message couldn’t be delivered.
                    <button
                      className="link"
                      onClick={() =>
                        send(failed.text, failed.action, failed.request_id)
                      }
                    >
                      Retry
                    </button>
                  </div>
                )}
              </div>
            </section>
            <footer>
              {mode === "keyword" && (
                <div className="searchMode">
                  Searching Alumnx Jobs{" "}
                  <button onClick={() => change("ask")}>
                    <X size={16} /> Back to chat
                  </button>
                </div>
              )}
              <form
                className="composer"
                onSubmit={(e) => {
                  e.preventDefault();
                  send();
                }}
              >
                <button
                  disabled={!!busy}
                  className="clip"
                  type="button"
                  title="Attach resume"
                  aria-label="Attach resume"
                  onClick={() => file.current.click()}
                >
                  <Paperclip />
                </button>
                <textarea
                  ref={textbox}
                  value={input}
                  rows="1"
                  maxLength={2000}
                  aria-label="Message"
                  onKeyDown={(e) => {
                    if (
                      e.key === "Enter" &&
                      !e.shiftKey &&
                      !e.nativeEvent.isComposing
                    ) {
                      e.preventDefault();
                      if (!busy) send();
                    }
                  }}
                  onChange={(e) => type(e.target.value)}
                  placeholder={
                    mode === "keyword"
                      ? "Enter a job title or skill…"
                      : "Message Compass AI…"
                  }
                />
                <button
                  type="button"
                  disabled={!!pending}
                  title="Search jobs"
                  aria-label="Search jobs"
                  onClick={() => change(mode === "ask" ? "keyword" : "ask")}
                  className={mode === "keyword" ? "selected" : ""}
                >
                  <BriefcaseBusiness />
                </button>
                <button
                  className="send"
                  aria-label="Send message"
                  disabled={!!busy || !input.trim()}
                >
                  <SendHorizontal />
                </button>
              </form>
            </footer>
          </>
        )}
      </main>
      {err && !dialog && (
        <button role="alert" className="toast" onClick={() => error("")}>
          {err}
          <X size={16} />
        </button>
      )}
      {dialog && (
        <Dialog name={dialog.name} close={close}>
          {err && (
            <p className="error" role="alert">
              {err}
            </p>
          )}
          {dialog.pair && <Compare pair={dialog.pair} />}
          {dialog.d && (
            <>
              <blockquote>{dialog.d.quote || dialog.d.body}</blockquote>
              {dialog.d.quote && <p>{dialog.d.body}</p>}
            </>
          )}
          {dialog.name === "Skill gaps" && (
            <>
              <p>
                {dialog.data.scored} of {dialog.data.jobs} jobs scored ·{" "}
                {dialog.data.experience_gaps} experience gaps
              </p>
              {dialog.data.recurring_skills.map((s) => (
                <div className="line" key={s.skill}>
                  {s.skill}
                  <b>{s.jobs} listings</b>
                </div>
              ))}
              <p>
                These skills appear in multiple listings but weren’t confirmed
                in your profile.
              </p>
            </>
          )}
          {dialog.id && (
            <>
              <p>
                This removes the conversation, job results, ratings and usage
                records.
              </p>
              <button className="danger" onClick={remove}>
                Delete permanently
              </button>
            </>
          )}
          {dialog.name === "Account" && (
            <>
              <p>{person || "Personal desktop session"}</p>
              <p>
                Gemini {status.generation ? "configured" : "unavailable"} ·{" "}
                {status.passages} passages · Jobs{" "}
                {status.jobs ? "configured" : "offline"}
              </p>
              {auth && (
                <button
                  onClick={async () => {
                    await auth.auth.signOut();
                    location.reload();
                  }}
                >
                  <LogOut /> Sign out
                </button>
              )}
            </>
          )}
          {dialog.items && <Usage items={dialog.items} />}
          {dialog.name === "Chat memory" && (
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                try {
                  await api(
                    "/conversations/" + id + "/memory",
                    "PUT",
                    Object.fromEntries(new FormData(e.target)),
                  );
                  close();
                } catch (e) {
                  report(e);
                }
              }}
            >
              <label>
                Career goal
                <input
                  name="goal"
                  maxLength={240}
                  defaultValue={dialog.data.goal}
                />
              </label>
              <label>
                Reply preference
                <input
                  name="preference"
                  maxLength={180}
                  defaultValue={dialog.data.preference}
                />
              </label>
              <button className="primary">Save memory</button>
              <button
                type="button"
                onClick={async () => {
                  try {
                    await api("/conversations/" + id + "/memory", "DELETE");
                    close();
                  } catch (e) {
                    report(e);
                  }
                }}
              >
                Reset context and keep transcript
              </button>
            </form>
          )}
          {dialog.draft && (
            <Profile
              key={dialog.filename || "profile"}
              dialog={dialog}
              upload={upload}
              pick={() => file.current.click()}
              approved={!!has}
              onSave={async (data, match) => {
                await api("/profile", "PUT", data);
                save(data);
                close();
                open(false);
                if (match) send("Find jobs for my resume", "resume");
              }}
              onDelete={async () => {
                await api("/profile", "DELETE");
                save({});
                close();
              }}
            />
          )}
        </Dialog>
      )}
    </div>
  );
}
function Usage({ items }) {
  let events = items.flatMap((i) => i.events);
  const sum = (k) => events.reduce((a, e) => a + (e[k] || 0), 0);
  return (
    <>
      <p>
        {items.length} questions · {events.length} model calls
      </p>
      {[
        ["Input tokens", sum("input_tokens")],
        ["Output tokens", sum("output_tokens")],
        ["Estimated cost", money(sum("cost_usd"))],
      ].map(([k, v]) => (
        <div key={k} className="line">
          {k}
          <b>{v}</b>
        </div>
      ))}
      {events.map((e, i) => (
        <p key={i}>
          {e.stage.replaceAll("_", " ")} · {e.model} · {e.input_tokens ?? "?"}{" "}
          in / {e.output_tokens ?? "?"} out ·{" "}
          {e.cost_usd == null ? "Unpriced" : money(e.cost_usd)}
        </p>
      ))}
    </>
  );
}
function Profile({ dialog, pick, upload, onSave, onDelete, approved }) {
  const [over, hover] = state(false);
  const [manual, enter] = state(false);
  const [error, set] = state(""),
    [working, wait] = state(false);
  async function submit(e) {
    e.preventDefault();
    let data = Object.fromEntries(new FormData(e.target));
    for (let k of ["skills", "experience", "projects", "education"])
      data[k] = data[k]
        .split(k === "skills" ? "," : "\n")
        .map((s) => s.trim())
        .filter(Boolean);
    data.years_experience =
      data.years_experience === "" ? null : Number(data.years_experience);
    if (
      !["skills", "experience", "projects", "education"].some(
        (k) => data[k].length,
      )
    )
      return set("Add a skill or professional detail first.");
    wait(true);
    try {
      await onSave(data, e.nativeEvent.submitter?.value === "match");
    } catch (err) {
      set(err.message);
      wait(false);
    }
  }
  return (
    <>
      <button
        className={"drop" + (over ? " over" : "")}
        onDragOver={(e) => {
          e.preventDefault();
          hover(true);
        }}
        onDragLeave={() => hover(false)}
        onDrop={(e) => {
          e.preventDefault();
          e.stopPropagation();
          hover(false);
          upload(e.dataTransfer.files[0]);
        }}
        onClick={pick}
      >
        <Upload /> {dialog.filename || "Drop a resume or choose a file"}
        <small>PDF or DOCX · up to 5 MB</small>
      </button>
      {!approved && !dialog.filename && !manual && (
        <button className="link" onClick={() => enter(true)}>
          Enter details manually <ChevronRight size={15} />
        </button>
      )}
      {(approved || dialog.filename || manual) && (
        <form onSubmit={submit}>
          <p>
            Review and remove personal details. Matching sends these fields to
            Alumnx Jobs.
          </p>
          {["skills", "experience", "projects", "education"].map((k) => (
            <label key={k}>
              {k}{" "}
              <small>
                {k === "skills" ? "comma separated" : "one per line"}
              </small>
              <textarea
                name={k}
                defaultValue={dialog.draft[k]?.join(
                  k === "skills" ? ", " : "\n",
                )}
              />
            </label>
          ))}
          <label>
            Years of experience
            <input
              name="years_experience"
              type="number"
              min="0"
              max="80"
              step=".1"
              defaultValue={dialog.draft.years_experience}
            />
          </label>
          {error && <p role="alert">{error}</p>}
          <button className="primary" disabled={working} value="match">
            Save & find jobs
          </button>
          <button disabled={working}>Save profile only</button>
          {approved && (
            <button
              type="button"
              className="danger"
              onClick={() => {
                if (
                  confirm(
                    "Delete this profile? Previous chats will keep their job evidence.",
                  )
                )
                  onDelete().catch((e) => set(e.message));
              }}
            >
              Delete saved profile
            </button>
          )}
        </form>
      )}
    </>
  );
}
