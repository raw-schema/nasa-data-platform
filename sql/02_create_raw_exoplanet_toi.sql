create table raw.exoplanet_toi(
	batch_id TEXT not null,
	data JSONB not null,
	loaded_at TIMESTAMPTZ not null default NOW()
);