with source_toi as (
    select
        data,
        loaded_at
    from {{ source('nasa_raw', 'exoplanet_toi') }}
),

staged as (
    select
        -- идентификаторы и статус
        nullif(nullif(trim(data ->> 'toi'), ''), '-') as toi_id,
        nullif(trim(data ->> 'tid'), '')::bigint as tic_id,
        nullif(nullif(trim(data ->> 'tfopwg_disp'), ''), '-') as disposition_code,
        nullif(trim(data ->> 'pl_pnum'), '')::integer as planets_in_system_count,

        -- параметры планеты
        nullif(trim(data ->> 'pl_orbper'), '')::numeric as orbital_period_days,
        nullif(trim(data ->> 'pl_rade'), '')::numeric as planet_radius_earth,
        nullif(trim(data ->> 'pl_eqt'), '')::numeric as planet_eq_temp_k,
        nullif(trim(data ->> 'pl_trandep'), '')::numeric as transit_depth_ppm,

        -- параметры звезды и координаты
        nullif(trim(data ->> 'st_tmag'), '')::numeric as star_tess_mag,
        nullif(trim(data ->> 'st_teff'), '')::numeric as star_eff_temp_k,
        nullif(trim(data ->> 'st_dist'), '')::numeric as star_distance_pc,
        nullif(trim(data ->> 'ra'), '')::numeric as ra_deg,
        nullif(trim(data ->> 'dec'), '')::numeric as dec_deg,

        -- технические поля
        loaded_at
    from source_toi
)

select *
from staged