create table if not exists raw.neows_feed(
	feed_date DATE not null,
	asteroid JSONB not null,
	loaded_at TIMESTAMPTZ not null default NOW(),
	batch_id TEXT not NULL
)