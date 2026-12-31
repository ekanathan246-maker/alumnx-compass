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

