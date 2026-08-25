import sys
import shutil
import duckdb
import great_expectations as gx
from great_expectations.core.expectation_suite import ExpectationSuite

DB_PATH = "../dbt/dbt.duckdb"


def load_table(con, name):
    return con.sql(f"select * from main.{name}").fetchdf()


def run_checks(context, table_name, df, expectations):
    data_source = context.data_sources.add_pandas(f"{table_name}_source")
    asset = data_source.add_dataframe_asset(name=table_name)
    batch_def = asset.add_batch_definition_whole_dataframe(f"{table_name}_batch")

    suite = context.suites.add(ExpectationSuite(name=f"{table_name}_suite"))
    for exp in expectations:
        suite.add_expectation(exp)

    batch = batch_def.get_batch(batch_parameters={"dataframe": df})
    result = batch.validate(suite)

    status = "PASS" if result.success else "FAIL"
    print(f"[{status}] {table_name}: {result.statistics['successful_expectations']}/{result.statistics['evaluated_expectations']} expectations passed")
    if not result.success:
        for r in result.results:
            if not r.success:
                print(f"   FAILED: {r.expectation_config.type} on {r.expectation_config.kwargs}")
    return result.success


def main():
    shutil.rmtree("gx_project", ignore_errors=True)

    con = duckdb.connect(DB_PATH, read_only=True)
    encounters = load_table(con, "silver_encounters_current")
    los = load_table(con, "gold_length_of_stay")
    census = load_table(con, "gold_census_by_class")
    con.close()

    context = gx.get_context(mode="file", project_root_dir="gx_project")

    all_passed = True

    all_passed &= run_checks(context, "silver_encounters_current", encounters, [
        gx.expectations.ExpectTableRowCountToBeBetween(min_value=30000, max_value=100000),
        gx.expectations.ExpectColumnValuesToNotBeNull(column="id"),
        gx.expectations.ExpectColumnValuesToBeUnique(column="id"),
        gx.expectations.ExpectColumnValuesToBeInSet(
            column="encounterclass",
            value_set=["ambulatory", "wellness", "outpatient", "urgentcare",
                       "emergency", "inpatient", "home", "virtual", "hospice", "snf"]
        ),
    ])

    all_passed &= run_checks(context, "gold_length_of_stay", los, [
        gx.expectations.ExpectColumnValuesToBeBetween(column="avg_los_hours", min_value=0),
        gx.expectations.ExpectColumnValuesToBeBetween(column="n", min_value=5),
    ])

    all_passed &= run_checks(context, "gold_census_by_class", census, [
        gx.expectations.ExpectColumnValuesToBeBetween(column="total_encounters", min_value=5),
    ])

    context.build_data_docs()

    if not all_passed:
        print("\nData quality checks FAILED.")
        sys.exit(1)
    print("\nAll data quality checks passed.")


if __name__ == "__main__":
    main()
