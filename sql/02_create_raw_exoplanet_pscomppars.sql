create table if not exists raw.exoplanet_pscomppars(
	batch_id TEXT not null,
	data JSONB not null,
	loaded_at TIMESTAMPTZ not null default NOW()
);