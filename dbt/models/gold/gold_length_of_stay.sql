select
    encounterclass,
    count(*) as n,
    avg(epoch(stop_ts::timestamp - start_ts::timestamp) / 3600.0) as avg_los_hours,
    median(epoch(stop_ts::timestamp - start_ts::timestamp) / 3600.0) as median_los_hours
from {{ ref('silver_encounters_current') }}
where encounterclass in ('inpatient', 'emergency', 'urgentcare')
  and stop_ts is not null
group by encounterclass
having count(*) >= 5
