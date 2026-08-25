select
    date_trunc('day', start_ts::timestamp) as day,
    encounterclass,
    count(*) as event_count
from {{ ref('silver_encounters_current') }}
where encounterclass in ('inpatient', 'emergency', 'urgentcare')
group by 1, 2
having count(*) >= 3
order by 1, 2
