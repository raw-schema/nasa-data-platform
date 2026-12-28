{{ config(materialized='table') }}

with approach_stats as (

    select
        asteroid_key,
        count(*) as total_approaches,
        count(*) filter (where source_name = 'feed') as feed_approaches,
        count(*) filter (where source_name = 'lookup') as lookup_approaches,
        count(distinct orbiting_body) as orbiting_bodies_count,
        min(close_approach_at_utc) as first_approach_at_utc,
        max(close_approach_at_utc) as last_approach_at_utc,
        min(miss_distance_km) filter (where orbiting_body = 'Earth') as min_earth_distance_km,
        max(relative_velocity_km_s) as max_relative_velocity_km_s
    from {{ ref('fct_neo_close_approaches') }}
    group by asteroid_key

)

select
    d.asteroid_key,
    d.asteroid_id,
    d.asteroid_name,
    d.absolute_magnitude_h,
    d.estimated_diameter_min_m,
    d.estimated_diameter_max_m,
    d.is_potentially_hazardous_earth,
    d.is_sentry_object,
    coalesce(s.total_approaches, 0) as total_approaches,
    coalesce(s.feed_approaches, 0) as feed_approaches,
    coalesce(s.lookup_approaches, 0) as lookup_approaches,
    coalesce(s.orbiting_bodies_count, 0) as orbiting_bodies_count,
    s.first_approach_at_utc,
    s.last_approach_at_utc,
    s.min_earth_distance_km,
    s.max_relative_velocity_km_s
from {{ ref('dim_neo_asteroid') }} as d
left join approach_stats as s
    on d.asteroid_key = s.asteroid_key
order by total_approaches desc, d.asteroid_name