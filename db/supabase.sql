CREATE SCHEMA compass;
REVOKE ALL ON SCHEMA compass FROM PUBLIC,anon,authenticated;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;
SET LOCAL search_path=compass,extensions,public;
CREATE TABLE conversations (
 id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, title TEXT NOT NULL, created TEXT NOT NULL
);
CREATE INDEX owner_threads ON conversations(owner_id,created);
CREATE TABLE profiles (
 owner_id TEXT PRIMARY KEY, data TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE passages (
 id TEXT PRIMARY KEY, page INTEGER NOT NULL CHECK(page>0), body TEXT NOT NULL
);
CREATE TABLE turns (
 id TEXT PRIMARY KEY, thread TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
 action TEXT NOT NULL, request_id TEXT NOT NULL, question TEXT NOT NULL, category TEXT NOT NULL,
 answer TEXT NOT NULL, evidence TEXT NOT NULL, gap INTEGER NOT NULL CHECK(gap IN (0,1)),
 inferred TEXT CHECK(inferred IN ('happy','neutral','not_happy')),
 created TEXT NOT NULL, UNIQUE(thread,request_id)
);
CREATE INDEX timeline ON turns(thread,created);
CREATE TABLE feedback (
 turn_id TEXT PRIMARY KEY REFERENCES turns(id) ON DELETE CASCADE,
 rating TEXT NOT NULL CHECK(rating IN ('happy','neutral','not_happy')), updated TEXT NOT NULL
);
CREATE TABLE usage_events (
 id TEXT PRIMARY KEY, turn_id TEXT NOT NULL REFERENCES turns(id) ON DELETE CASCADE,
 stage TEXT NOT NULL, model TEXT NOT NULL, input_tokens INTEGER, output_tokens INTEGER,
 cost_usd REAL, rates TEXT, status TEXT NOT NULL
);
CREATE INDEX per_turn ON usage_events(turn_id);


-- Apply AFTER schema.sql as the backend table owner. Deny direct client access.
REVOKE ALL ON conversations, profiles, passages, turns, feedback, usage_events FROM PUBLIC;
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE turns ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE usage_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE passages ENABLE ROW LEVEL SECURITY;
CREATE INDEX passage_keywords ON passages USING gin(to_tsvector('english',body));

CREATE TABLE IF NOT EXISTS thread_memory (
 thread TEXT PRIMARY KEY REFERENCES conversations(id) ON DELETE CASCADE,
 goal TEXT NOT NULL DEFAULT '', preference TEXT NOT NULL DEFAULT '', reset_at TEXT NOT NULL DEFAULT ''
);
ALTER TABLE thread_memory ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON thread_memory FROM PUBLIC;

CREATE EXTENSION IF NOT EXISTS vector;
ALTER TABLE passages ADD COLUMN embedding vector(384);

