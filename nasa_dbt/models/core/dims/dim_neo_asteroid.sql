{{ config(materialized='table') }}

with source_data as (
    select
        nullif(trim(asteroid_id::text), '') as asteroid_id,
        nullif(trim(asteroid_name::text), '') as asteroid_name,
        absolute_magnitude_h::numeric as absolute_magnitude_h,
        is_potentially_hazardous::boolean as is_potentially_hazardous_earth,
        is_sentry_object::boolean as is_sentry_object,
        estimated_diameter,
        feed_date,
        loaded_at
    from {{ ref('stg_neows_feed') }}
),

filtered as (
    select *
    from source_data
    where asteroid_id is not null
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by asteroid_id
            order by loaded_at desc nulls last,
                     feed_date desc nulls last
        ) as rn
    from filtered
),

final as (
    select
        md5(asteroid_id) as asteroid_key,
        asteroid_id,
        asteroid_name,
        absolute_magnitude_h,
        is_potentially_hazardous_earth,
        is_sentry_object,

        case
            when nullif(trim(estimated_diameter #>> '{meters,estimated_diameter_min}'), '') is not null
            then (estimated_diameter #>> '{meters,estimated_diameter_min}')::numeric
        end as estimated_diameter_min_m,

        case
            when nullif(trim(estimated_diameter #>> '{meters,estimated_diameter_max}'), '') is not null
            then (estimated_diameter #>> '{meters,estimated_diameter_max}')::numeric
        end as estimated_diameter_max_m

    from deduplicated
    where rn = 1
)

select *
from final