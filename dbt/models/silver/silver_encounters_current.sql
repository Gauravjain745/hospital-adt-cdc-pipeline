with ranked as (
    select *,
        row_number() over (partition by id order by cdc_ts_ms desc, kafka_offset desc) as rn
    from {{ ref('stg_bronze_encounters') }}
    where id is not null
)
select
    id, patient_id, organization_id, provider_id, encounterclass,
    description, start_ts, stop_ts, current_unit, source_loaded_at,
    cdc_op, cdc_ts_ms
from ranked
where rn = 1
  and cdc_op != 'd'
