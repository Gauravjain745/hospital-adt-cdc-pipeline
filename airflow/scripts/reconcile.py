import os
import sys

import duckdb
import psycopg2

PGHOST = os.environ.get("PGHOST", "hospital-adt-postgres")
PGPASSWORD = os.environ.get("PGPASSWORD", "change_me")

pg_conn = psycopg2.connect(host=PGHOST, port=5432, dbname="hospital", user="adt_admin", password=PGPASSWORD)
pg_cur = pg_conn.cursor()
pg_cur.execute("SELECT COUNT(*) FROM encounters")
postgres_count = pg_cur.fetchone()[0]
pg_conn.close()

duck_con = duckdb.connect("/opt/project/dbt/dbt.duckdb", read_only=True)
silver_count = duck_con.sql("select count(*) from main.silver_encounters_current").fetchone()[0]
gold_count = duck_con.sql("select sum(total_encounters) from main.gold_census_by_class").fetchone()[0]
duck_con.close()

print(f"Postgres encounters: {postgres_count}")
print(f"Silver current:      {silver_count}")
print(f"Gold census sum:     {gold_count}")

if silver_count != postgres_count:
    print(f"MISMATCH: Silver ({silver_count}) != Postgres ({postgres_count})")
    sys.exit(1)

if gold_count > postgres_count:
    print(f"WARNING: Gold sum ({gold_count}) exceeds Postgres ({postgres_count})")
    sys.exit(1)

print("Reconciliation PASSED.")
