with toi_stars as (
    select
        tic_id,
        null::text as hostname,
        ra_deg,
        dec_deg,
        star_eff_temp_k,
        star_tess_mag,
        star_distance_pc,
        planets_in_system_count,
        loaded_at
    from {{ ref('stg_exoplanet_toi') }}
    where tic_id is not null
),

ps_stars as (
    select
        tic_id,
        nullif(btrim(hostname), '') as hostname,
        null::numeric as ra_deg,
        null::numeric as dec_deg,
        st_teff as star_eff_temp_k,
        null::numeric as star_tess_mag,
        sy_dist as star_distance_pc,
        sy_pnum as planets_in_system_count,
        loaded_at
    from {{ ref('stg_exoplanet_pscomppars') }}
    where tic_id is not null
       or nullif(btrim(hostname), '') is not null
),

unioned_stars as (
    select
        'toi' as source_system,
        tic_id,
        hostname,
        ra_deg,
        dec_deg,
        star_eff_temp_k,
        star_tess_mag,
        star_distance_pc,
        planets_in_system_count,
        loaded_at
    from toi_stars

    union all

    select
        'pscomppars' as source_system,
        tic_id,
        hostname,
        ra_deg,
        dec_deg,
        star_eff_temp_k,
        star_tess_mag,
        star_distance_pc,
        planets_in_system_count,
        loaded_at
    from ps_stars
),

with_star_key as (
    select
        *,
        case
            when tic_id is not null then md5('TIC_' || tic_id::text)
            else md5('HOST_' || upper(regexp_replace(hostname, '\s+', ' ', 'g')))
        end as star_key
    from unioned_stars
),

aggregated_by_key as (
    select
        star_key,

        -- идентификатор и название звезды
        (array_agg(tic_id order by
            case when source_system = 'toi' then 1 else 2 end,
            loaded_at desc nulls last,
            tic_id nulls last
        ) filter (where tic_id is not null))[1] as tic_id,

        (array_agg(hostname order by
            case when source_system = 'pscomppars' then 1 else 2 end,
            loaded_at desc nulls last,
            hostname nulls last
        ) filter (where hostname is not null))[1] as hostname,

        -- координаты и яркость в TESS (приоритет у TOI)
        (array_agg(ra_deg order by
            case when source_system = 'toi' then 1 else 2 end,
            loaded_at desc nulls last
        ) filter (where ra_deg is not null))[1] as ra_deg,

        (array_agg(dec_deg order by
            case when source_system = 'toi' then 1 else 2 end,
            loaded_at desc nulls last
        ) filter (where dec_deg is not null))[1] as dec_deg,

        (array_agg(star_tess_mag order by
            case when source_system = 'toi' then 1 else 2 end,
            loaded_at desc nulls last
        ) filter (where star_tess_mag is not null))[1] as tess_magnitude,

        -- температура и расстояние: сначала TOI, при отсутствии — PSCOMPPARS (при желании можно поменять приоритет)
        (array_agg(star_eff_temp_k order by
            case when source_system = 'toi' then 1 else 2 end,
            loaded_at desc nulls last
        ) filter (where star_eff_temp_k is not null))[1] as effective_temp_k,

        (array_agg(star_distance_pc order by
            case when source_system = 'toi' then 1 else 2 end,
            loaded_at desc nulls last
        ) filter (where star_distance_pc is not null))[1] as distance_pc,

        -- число планет в системе (приоритет у сводного каталога PSCOMPPARS)
        (array_agg(planets_in_system_count order by
            case when source_system = 'pscomppars' then 1 else 2 end,
            loaded_at desc nulls last
        ) filter (where planets_in_system_count is not null))[1] as planets_in_system,

        -- флаги наличия звезды в источниках
        bool_or(source_system = 'toi') as in_toi,
        bool_or(source_system = 'pscomppars') as in_pscomppars,

        -- время последней загрузки из любого источника
        max(loaded_at) as last_loaded_at
    from with_star_key
    group by star_key
)

select
    star_key,
    tic_id,
    hostname,
    ra_deg,
    dec_deg,
    effective_temp_k,
    tess_magnitude,
    distance_pc,
    planets_in_system,
    in_toi,
    in_pscomppars,
    last_loaded_at
from aggregated_by_key