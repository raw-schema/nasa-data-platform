with candidates as (
    select
        toi_id,
        tic_id,
        disposition_code,
        orbital_period_days,
        planet_radius_earth,
        planet_eq_temp_k,
        transit_depth_ppm,
        loaded_at
    from {{ ref('stg_exoplanet_toi') }}
    where toi_id is not null
),

with_keys as (
    select
        toi_id,
        case
            when tic_id is not null then md5('TIC_' || tic_id::text)
        end as star_key,
        tic_id,
        disposition_code,
        orbital_period_days,
        planet_radius_earth,
        planet_eq_temp_k,
        transit_depth_ppm,
        loaded_at
    from candidates
)

select
    toi_id,
    star_key,
    tic_id,
    disposition_code,
    orbital_period_days,
    planet_radius_earth,
    planet_eq_temp_k,
    transit_depth_ppm,
    loaded_at
from with_keys