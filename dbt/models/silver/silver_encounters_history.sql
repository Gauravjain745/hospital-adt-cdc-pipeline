select
    id, patient_id, organization_id, provider_id, encounterclass,
    description, start_ts, stop_ts, current_unit, source_loaded_at,
    cdc_op, cdc_ts_ms, kafka_offset
from {{ ref('stg_bronze_encounters') }}
where id is not null
order by id, cdc_ts_ms
