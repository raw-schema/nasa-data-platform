with confirmed_planets as (
    select
        pl_name,
        hostname,
        tic_id,
        disc_year,
        discoverymethod,
        pl_orbper,
        pl_rade,
        pl_eqt,
        pl_insol,
        pl_dens,
        pl_orbeccen,
        loaded_at
    from {{ ref('stg_exoplanet_pscomppars') }}
    where nullif(btrim(pl_name), '') is not null
),

with_keys as (
    select
        pl_name,
        case
            when tic_id is not null then md5('TIC_' || tic_id::text)
            when nullif(btrim(hostname), '') is not null
                then md5('HOST_' || upper(regexp_replace(btrim(hostname), '\s+', ' ', 'g')))
        end as star_key,
        tic_id,
        nullif(btrim(hostname), '') as hostname,
        disc_year,
        discoverymethod,
        pl_orbper,
        pl_rade,
        pl_eqt,
        pl_insol,
        pl_dens,
        pl_orbeccen,
        loaded_at
    from confirmed_planets
)

select
    pl_name,
    star_key,
    tic_id,
    hostname,
    disc_year,
    discoverymethod,
    pl_orbper,
    pl_rade,
    pl_eqt,
    pl_insol,
    pl_dens,
    pl_orbeccen,
    loaded_at
from with_keys