{{ config(materialized='table') }}

with approaches as (

    select
        f.orbiting_body,
        f.asteroid_key,
        f.asteroid_id,
        f.miss_distance_km,
        f.relative_velocity_km_s,
        f.source_name,
        d.absolute_magnitude_h
    from {{ ref('fct_neo_close_approaches') }} as f
    left join {{ ref('dim_neo_asteroid') }} as d
        on f.asteroid_key = d.asteroid_key

),

asteroid_body_mag as (

    -- Отдельно берём яркость на уровне (orbiting_body, asteroid_id),
    -- чтобы частые астероиды не перетягивали среднее по телу
    select
        orbiting_body,
        asteroid_id,
        avg(absolute_magnitude_h) as asteroid_mag_h
    from approaches
    group by
        orbiting_body,
        asteroid_id

),

agg_approaches as (

    select
        orbiting_body,
        count(*) as total_approaches,
        count(distinct asteroid_id) as unique_asteroids,
        count(*) filter (where source_name = 'feed') as feed_approaches,
        count(*) filter (where source_name = 'lookup') as lookup_approaches,
        round(avg(miss_distance_km)::numeric, 2) as avg_distance_km,
        min(miss_distance_km) as min_distance_km,
        round(avg(relative_velocity_km_s)::numeric, 4) as avg_velocity_km_s
    from approaches
    group by orbiting_body

),

agg_magnitude as (

    select
        orbiting_body,
        round(avg(asteroid_mag_h)::numeric, 2) as avg_absolute_magnitude
    from asteroid_body_mag
    group by orbiting_body

)

select
    a.orbiting_body,
    a.total_approaches,
    a.unique_asteroids,
    a.feed_approaches,
    a.lookup_approaches,
    a.avg_distance_km,
    a.min_distance_km,
    a.avg_velocity_km_s,
    m.avg_absolute_magnitude
from agg_approaches as a
left join agg_magnitude as m
    on a.orbiting_body = m.orbiting_body
order by a.total_approaches desc