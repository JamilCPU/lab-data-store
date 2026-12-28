-- Apply as nutrition_owner after provisioning the source schema.
CREATE TABLE nutrition.events (
    entry_key text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    device text NOT NULL,
    payload jsonb NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (entry_key, revision),
    CHECK (jsonb_typeof(payload) = 'object' AND payload ?& ARRAY['key','revision','status','when','items']),
    CHECK (payload->>'key' = entry_key AND payload->>'revision' = revision::text)
);
