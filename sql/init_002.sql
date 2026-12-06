-- 通知開關
CREATE TABLE IF NOT EXISTS notify_settings (
    name        TEXT        PRIMARY KEY,     -- pre_market_tw / post_market_tw / post_market_us
    enabled     BOOLEAN     NOT NULL DEFAULT true,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO notify_settings (name, enabled) VALUES
    ('pre_market_tw', true),
    ('post_market_tw', true),
    ('post_market_us', true)
ON CONFLICT (name) DO NOTHING;

-- 關閉某個通知: UPDATE notify_settings SET enabled = false, updated_at = now() WHERE name = 'post_market_us';