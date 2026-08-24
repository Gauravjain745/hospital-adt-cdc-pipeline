import os
import random
import time
from datetime import datetime, timezone

import psycopg2
import psycopg2.extras

DB_CONFIG = {
    "host": os.environ.get("PGHOST", "localhost"),
    "port": os.environ.get("PGPORT", "5432"),
    "dbname": os.environ.get("PGDATABASE", "hospital"),
    "user": os.environ.get("PGUSER", "adt_admin"),
    "password": os.environ.get("PGPASSWORD", "change_me"),
}

ADMISSION_CLASSES = {"inpatient", "emergency", "urgentcare"}
UNITS = ["ED", "ICU", "Med-Surg", "Telemetry", "PACU", "General Ward"]
SECONDS_PER_DAY = float(os.environ.get("SIM_SECONDS_PER_DAY", "15"))


def fetch_pending(conn):
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("""
            SELECT id, patient_id, organization_id, provider_id,
                   encounterclass, description, start_ts, stop_ts
            FROM encounters_staging
            ORDER BY start_ts
        """)
        return cur.fetchall()


def insert_admission(conn, enc):
    unit = "ED" if enc["encounterclass"] in ADMISSION_CLASSES else "Outpatient"
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO encounters
                (id, patient_id, organization_id, provider_id,
                 encounterclass, description, start_ts, stop_ts, current_unit)
            VALUES (%s, %s, %s, %s, %s, %s, %s, NULL, %s)
        """, (enc["id"], enc["patient_id"], enc["organization_id"], enc["provider_id"],
              enc["encounterclass"], enc["description"], enc["start_ts"], unit))
        cur.execute("DELETE FROM encounters_staging WHERE id = %s", (enc["id"],))
    conn.commit()


def transfer_unit(conn, enc_id, unit):
    with conn.cursor() as cur:
        cur.execute("UPDATE encounters SET current_unit = %s WHERE id = %s", (unit, enc_id))
    conn.commit()


def discharge(conn, enc_id, stop_ts):
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE encounters SET current_unit = 'Discharged', stop_ts = %s WHERE id = %s",
            (stop_ts, enc_id),
        )
    conn.commit()


def sim_delay(real_seconds):
    return max(real_seconds, 0) / 86400 * SECONDS_PER_DAY


def run(conn):
    pending = fetch_pending(conn)
    if not pending:
        print("No pending encounters in encounters_staging.")
        return

    print(f"Replaying {len(pending)} encounters, 1 day = {SECONDS_PER_DAY}s")
    prev_start = pending[0]["start_ts"]

    for enc in pending:
        gap = (enc["start_ts"] - prev_start).total_seconds()
        time.sleep(sim_delay(gap))
        prev_start = enc["start_ts"]

        insert_admission(conn, enc)
        print(f"[ADMIT] {enc['encounterclass']:<10} {enc['id']}")

        if enc["encounterclass"] in ADMISSION_CLASSES:
            stay_seconds = (enc["stop_ts"] - enc["start_ts"]).total_seconds() if enc["stop_ts"] else 3600
            n_transfers = random.randint(1, 3)
            for _ in range(n_transfers):
                time.sleep(sim_delay(stay_seconds / (n_transfers + 1)))
                unit = random.choice(UNITS)
                transfer_unit(conn, enc["id"], unit)
                print(f"[TRANSFER] {enc['id']} -> {unit}")

            time.sleep(sim_delay(stay_seconds / (n_transfers + 1)))
            discharge(conn, enc["id"], enc["stop_ts"] or datetime.now(timezone.utc))
            print(f"[DISCHARGE] {enc['id']}")

    print("Replay complete.")


if __name__ == "__main__":
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        run(conn)
    finally:
        conn.close()
