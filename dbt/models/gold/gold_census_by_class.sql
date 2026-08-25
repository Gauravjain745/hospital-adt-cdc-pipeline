select
    encounterclass,
    count(*) as total_encounters,
    count(*) filter (where stop_ts is null) as currently_active
from {{ ref('silver_encounters_current') }}
group by encounterclass
having count(*) >= 5
order by total_encounters desc
