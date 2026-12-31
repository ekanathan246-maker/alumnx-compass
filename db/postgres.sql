-- Apply AFTER schema.sql as the backend table owner. Deny direct client access.
REVOKE ALL ON conversations, profiles, passages, turns, feedback, usage_events FROM PUBLIC;
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE turns ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE usage_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE passages ENABLE ROW LEVEL SECURITY;
CREATE INDEX passage_keywords ON passages USING gin(to_tsvector('english',body));
