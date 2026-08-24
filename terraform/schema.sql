CREATE TABLE patients (
    id          UUID PRIMARY KEY,
    birthdate   DATE,
    deathdate   DATE,
    first_name  TEXT,
    last_name   TEXT,
    race        TEXT,
    ethnicity   TEXT,
    gender      TEXT,
    city        TEXT,
    state       TEXT
);

CREATE TABLE organizations (
    id    UUID PRIMARY KEY,
    name  TEXT,
    city  TEXT,
    state TEXT
);

CREATE TABLE providers (
    id              UUID PRIMARY KEY,
    organization_id UUID REFERENCES organizations(id),
    name            TEXT,
    gender          TEXT,
    speciality      TEXT
);

CREATE TABLE encounters (
    id                UUID PRIMARY KEY,
    patient_id        UUID REFERENCES patients(id),
    organization_id   UUID REFERENCES organizations(id),
    provider_id       UUID REFERENCES providers(id),
    encounterclass    TEXT,
    description       TEXT,
    start_ts          TIMESTAMPTZ,
    stop_ts           TIMESTAMPTZ,
    current_unit      TEXT,
    source_loaded_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE encounters_staging (
    LIKE encounters INCLUDING DEFAULTS
);

CREATE INDEX idx_encounters_patient ON encounters(patient_id);
CREATE INDEX idx_encounters_start ON encounters(start_ts);
