with source_pscomppars as (
    select
        data,
        loaded_at
    from {{ source('nasa_raw', 'exoplanet_pscomppars') }}
),

staged as (
    select
        nullif(nullif(trim(data ->> 'pl_name'), ''), '-') as pl_name,
        nullif(regexp_replace(trim(data ->> 'tic_id'), '^TIC\s*', '', 'i'), '')::bigint as tic_id,
        nullif(nullif(trim(data ->> 'hostname'), ''), '-') as hostname,
        nullif(trim(data ->> 'disc_year'), '')::integer as disc_year,
        nullif(nullif(trim(data ->> 'discoverymethod'), ''), '-') as discoverymethod,

        nullif(trim(data ->> 'pl_orbper'), '')::numeric as pl_orbper,
        nullif(trim(data ->> 'pl_rade'), '')::numeric as pl_rade,
        nullif(trim(data ->> 'pl_eqt'), '')::numeric as pl_eqt,
        nullif(trim(data ->> 'pl_insol'), '')::numeric as pl_insol,
        nullif(trim(data ->> 'pl_dens'), '')::numeric as pl_dens,
        nullif(trim(data ->> 'pl_orbeccen'), '')::numeric as pl_orbeccen,

        nullif(trim(data ->> 'st_teff'), '')::numeric as st_teff,
        nullif(trim(data ->> 'sy_dist'), '')::numeric as sy_dist,
        nullif(trim(data ->> 'sy_pnum'), '')::integer as sy_pnum,

        loaded_at
    from source_pscomppars
)

select *
from staged