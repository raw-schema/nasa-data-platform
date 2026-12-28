{{ config(materialized='table') }}

with feed_approaches as (
    select
        nullif(trim(f.asteroid_id), '') as asteroid_id,
        case
            when nullif(trim(approach ->> 'epoch_date_close_approach'), '') is not null
            then (approach ->> 'epoch_date_close_approach')::bigint
        end as epoch_date_close_approach,
        nullif(nullif(trim(approach ->> 'orbiting_body'), ''), '-') as orbiting_body,
        case
            when jsonb_typeof(approach -> 'miss_distance') = 'object'
            then approach -> 'miss_distance'
        end as miss_distance,
        case
            when jsonb_typeof(approach -> 'relative_velocity') = 'object'
            then approach -> 'relative_velocity'
        end as relative_velocity,
        f.loaded_at,
        'feed'::text as source_name
    from {{ ref('stg_neows_feed') }} as f
    cross join lateral jsonb_array_elements(
        case
            when jsonb_typeof(f.close_approach_data) = 'array' then f.close_approach_data
            else '[]'::jsonb
        end
    ) as approach
    where nullif(trim(f.asteroid_id), '') is not null
),

lookup_approaches as (
    select
        nullif(trim(l.asteroid_id::text), '') as asteroid_id,
        l.epoch_date_close_approach,
        l.orbiting_body,
        l.miss_distance,
        l.relative_velocity,
        l.loaded_at,
        'lookup'::text as source_name
    from {{ ref('stg_neows_lookup') }} as l
    where nullif(trim(l.asteroid_id::text), '') is not null
),

unioned as (
    select * from feed_approaches
    union all
    select * from lookup_approaches
),

valid_approaches as (
    select *
    from unioned
    where epoch_date_close_approach is not null
      and orbiting_body is not null
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by asteroid_id, epoch_date_close_approach, orbiting_body
            order by loaded_at desc nulls last
        ) as rn
    from valid_approaches
),

unique_approaches as (
    select *
    from deduplicated
    where rn = 1
),
dims as (
    select
        asteroid_id,
        asteroid_key
    from {{ ref('dim_neo_asteroid') }}
)

select
    md5(
        d.asteroid_id || '|' ||
        d.epoch_date_close_approach::text || '|' ||
        d.orbiting_body
    ) as close_approach_key,

    dm.asteroid_key,
    d.asteroid_id,
    d.epoch_date_close_approach,

    to_timestamp(
        d.epoch_date_close_approach::numeric / 1000.0
    ) as close_approach_at_utc,

    d.orbiting_body,

    case
        when nullif(trim(d.miss_distance ->> 'kilometers'), '') is not null
        then (d.miss_distance ->> 'kilometers')::numeric
    end as miss_distance_km,

    case
        when nullif(trim(d.miss_distance ->> 'astronomical'), '') is not null
        then (d.miss_distance ->> 'astronomical')::numeric
    end as miss_distance_au,

    case
        when nullif(trim(d.relative_velocity ->> 'kilometers_per_second'), '') is not null
        then (d.relative_velocity ->> 'kilometers_per_second')::numeric
    end as relative_velocity_km_s,

    case
        when nullif(trim(d.relative_velocity ->> 'kilometers_per_hour'), '') is not null
        then (d.relative_velocity ->> 'kilometers_per_hour')::numeric
    end as relative_velocity_km_h,

    d.source_name,
    d.loaded_at

from unique_approaches as d

left join dims as dm
    on d.asteroid_id = dm.asteroid_id