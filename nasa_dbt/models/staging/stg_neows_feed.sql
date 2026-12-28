select
    feed_date as feed_date,

    case
        when trim(asteroid ->> 'id') in ('', '-') then null
        else trim(asteroid ->> 'id')
    end::text as asteroid_id,

    case
        when trim(asteroid ->> 'neo_reference_id') in ('', '-') then null
        else trim(asteroid ->> 'neo_reference_id')
    end::text as neo_reference_id,

    case
        when trim(asteroid ->> 'name') in ('', '-') then null
        else trim(asteroid ->> 'name')
    end::text as asteroid_name,

    case
        when trim(asteroid ->> 'nasa_jpl_url') in ('', '-') then null
        else trim(asteroid ->> 'nasa_jpl_url')
    end::text as nasa_jpl_url,

    case
        when trim(asteroid ->> 'absolute_magnitude_h') in ('', '-') then null
        else trim(asteroid ->> 'absolute_magnitude_h')
    end::numeric as absolute_magnitude_h,

    case
        when lower(trim(asteroid ->> 'is_potentially_hazardous_asteroid')) in ('y', 'yes', 'true', '1') then true
        when lower(trim(asteroid ->> 'is_potentially_hazardous_asteroid')) in ('n', 'no', 'false', '0') then false
        else null
    end as is_potentially_hazardous,

    case
        when lower(trim(asteroid ->> 'is_sentry_object')) in ('y', 'yes', 'true', '1') then true
        when lower(trim(asteroid ->> 'is_sentry_object')) in ('n', 'no', 'false', '0') then false
        else null
    end as is_sentry_object,

    (asteroid -> 'estimated_diameter')::jsonb as estimated_diameter,
    (asteroid -> 'close_approach_data')::jsonb as close_approach_data,

    loaded_at as loaded_at

from {{ source('nasa_raw', 'neows_feed') }}