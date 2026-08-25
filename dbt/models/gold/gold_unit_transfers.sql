with transitions as (
    select
        id,
        current_unit,
        lag(current_unit) over (partition by id order by cdc_ts_ms) as previous_unit
    from {{ ref('silver_encounters_history') }}
    where current_unit is not null
)
select
    previous_unit as from_unit,
    current_unit as to_unit,
    count(*) as transfer_count
from transitions
where previous_unit is not null
  and previous_unit != current_unit
group by 1, 2
having count(*) >= 3
order by transfer_count desc
