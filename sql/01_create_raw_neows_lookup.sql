create table if not exists raw.neows_lookup (
    asteroid_id text not null,
    absolute_magnitude_h numeric,
    close_approach_data jsonb not null,
    loaded_at timestamptz not null default now(),
    batch_id text not null
);