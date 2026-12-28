select
    t.asteroid_id,
    t.absolute_magnitude_h,
    t.loaded_at,
    case
        when nullif(trim(approach ->> 'epoch_date_close_approach'), '') is not null
        then (approach ->> 'epoch_date_close_approach')::bigint
    end as epoch_date_close_approach,
    CASE 
    	WHEN nullif(trim(approach ->> 'close_approach_date'), '') IS NOT NULL
    	THEN (approach ->> 'close_approach_date')::DATE
    END AS close_approach_date,
    nullif(nullif(trim(approach ->> 'orbiting_body'), ''), '-') as orbiting_body,
    case
        when jsonb_typeof(approach -> 'miss_distance') = 'object'
        then approach -> 'miss_distance'
    end as miss_distance,
    case
        when jsonb_typeof(approach -> 'relative_velocity') = 'object'
        then approach -> 'relative_velocity'
    end as relative_velocity
from {{ source('nasa_raw', 'neows_lookup') }} as t
cross join lateral jsonb_array_elements(
    case
        when jsonb_typeof(t.close_approach_data) = 'array' then t.close_approach_data
        else '[]'::jsonb
    end
) as approach