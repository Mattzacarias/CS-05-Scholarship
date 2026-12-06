
"""
DAYEW ISKO - Comparative Pipeline Performance Benchmark

Uses identical synthetic application records and scholarship
criteria in an isolated temporary SQLite database.

No existing scholarship database is modified.
"""

import os
import sys
import json
import time
import platform
import statistics
import tempfile

from pathlib import Path
from datetime import datetime


# Load modules from the currently selected project directory.
sys.path.insert(0, str(Path.cwd()))


WARMUP_RUNS = 3
MEASURED_RUNS = 30
TOTAL_RECORDS = 20
EXPECTED_QUALIFIED = 14


BENCHMARK_SETTINGS = {
    "scholarship_type": "standard",
    "max_gwa": 2.0,
    "max_income": 250000.0,
    "required_residency": "Pangasinan",
    "academic_weight": 60.0,
    "financial_weight": 40.0,
}


def insert_record(conn, table, values):
    """Insert supported fields into the temporary database."""

    schema = conn.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    columns = {row["name"] for row in schema}

    selected = {
        key: value
        for key, value in values.items()
        if key in columns
    }

    for row in schema:
        name = row["name"]

        if (
            row["notnull"]
            and row["dflt_value"] is None
            and not row["pk"]
            and name not in selected
        ):
            raise RuntimeError(
                f"Missing required benchmark field: "
                f"{table}.{name}"
            )

    names = ", ".join(selected.keys())

    placeholders = ", ".join(
        "?" for _ in selected
    )

    return conn.execute(
        f"INSERT INTO {table} ({names}) "
        f"VALUES ({placeholders})",
        tuple(selected.values())
    ).lastrowid


def create_benchmark_dataset(db):
    """Create twenty fictional applications."""

    conn = db.get_connection()

    try:
        for number in range(1, TOTAL_RECORDS + 1):

            email = (
                f"benchmark{number:02d}@example.test"
            )

            full_name = (
                f"Benchmark Applicant {number:02d}"
            )

            created_at = "2026-01-01 08:00:00"

            user_id = insert_record(
                conn,
                "users",
                {
                    "full_name": full_name,
                    "email": email,
                    "password_hash": "benchmark-only",
                    "role": "applicant",
                    "created_at": created_at,
                }
            )

            insert_record(
                conn,
                "applications",
                {
                    "user_id": user_id,
                    "applicant_id": user_id,
                    "full_name": full_name,
                    "email": email,
                    "contact_number": (
                        f"0917000{number:04d}"
                    ),
                    "address": (
                        "Bugallon, Pangasinan"
                    ),
                    "course": (
                        "BS Information Technology"
                    ),
                    "year_level": 2,
                    "gwa": (
                        1.50
                        if number <= EXPECTED_QUALIFIED
                        else 2.50
                    ),
                    "annual_income": 100000.0,
                    "created_at": created_at,
                    "updated_at": created_at,
                    "submitted_at": created_at,
                }
            )

        conn.commit()

        count = conn.execute(
            "SELECT COUNT(*) FROM applications"
        ).fetchone()[0]

        if count != TOTAL_RECORDS:
            raise RuntimeError(
                f"Expected {TOTAL_RECORDS} records, "
                f"but found {count}."
            )

    finally:
        conn.close()


def summarize(values):

    return {
        "mean_ms": round(
            statistics.mean(values), 3
        ),
        "median_ms": round(
            statistics.median(values), 3
        ),
        "minimum_ms": round(min(values), 3),
        "maximum_ms": round(max(values), 3),
        "stddev_ms": round(
            statistics.stdev(values), 3
        ),
    }


def run_benchmark(version):

    previous_database = os.environ.get(
        "DATABASE_PATH"
    )

    try:
        with tempfile.TemporaryDirectory(
            prefix="dayewisko_benchmark_"
        ) as temp_dir:

            temporary_database = (
                Path(temp_dir) / "benchmark.sqlite"
            )

            os.environ["DATABASE_PATH"] = str(
                temporary_database
            )

            # Import after configuring the temporary DB.
            import database as db
            from pipeline.run import run_pipeline

            actual_path = Path(
                db.get_db_path()
            ).resolve()

            if actual_path != temporary_database.resolve():
                raise RuntimeError(
                    "Database isolation verification failed."
                )

            db.init_db()

            db.save_settings(
                BENCHMARK_SETTINGS
            )

            actual_settings = dict(
                db.get_settings()
            )

            for key, expected in BENCHMARK_SETTINGS.items():

                if actual_settings.get(key) != expected:
                    raise RuntimeError(
                        f"Benchmark settings mismatch: {key}"
                    )

            create_benchmark_dataset(db)

            print("=" * 65)
            print("DAYEW ISKO PERFORMANCE BENCHMARK")
            print("=" * 65)
            print(f"Version: {version}")
            print(f"Project: {Path.cwd()}")
            print(f"Python: {platform.python_version()}")
            print(f"System: {platform.platform()}")
            print(f"Input records: {TOTAL_RECORDS}")
            print(f"Expected qualified: {EXPECTED_QUALIFIED}")
            print(f"Warm-up runs: {WARMUP_RUNS}")
            print(f"Measured runs: {MEASURED_RUNS}")
            print("Database isolation: VERIFIED")
            print("Settings consistency: VERIFIED")
            print()

            # Warm-up runs are excluded from measurements.
            for number in range(WARMUP_RUNS):

                result = run_pipeline()

                if result["status"] != "done":
                    raise RuntimeError(
                        f"Warm-up failed: {result}"
                    )

                print(
                    f"Warm-up {number + 1}: completed"
                )

            pipeline_times = []
            end_to_end_times = []
            qualified_counts = []
            stage_times = {}

            print()
            print("MEASURED EXECUTIONS")
            print("-" * 65)

            for number in range(1, MEASURED_RUNS + 1):

                started = time.perf_counter()

                result = run_pipeline()

                end_to_end = (
                    time.perf_counter() - started
                ) * 1000

                if result["status"] != "done":
                    raise RuntimeError(
                        f"Execution {number} failed: "
                        f"{result}"
                    )

                if result["records_in"] != TOTAL_RECORDS:
                    raise RuntimeError(
                        "Unexpected input record count."
                    )

                if result["records_out"] != TOTAL_RECORDS:
                    raise RuntimeError(
                        "Unexpected output record count."
                    )

                if len(result["stages"]) != 6:
                    raise RuntimeError(
                        "Unexpected pipeline stage count."
                    )

                if result["validation_errors"]:
                    raise RuntimeError(
                        f"Unexpected validation errors: "
                        f"{result['validation_errors']}"
                    )

                pipeline_time = float(
                    result["duration_ms"]
                )

                pipeline_times.append(pipeline_time)

                end_to_end_times.append(end_to_end)

                qualified_counts.append(
                    result["qualified"]
                )

                for stage in result["stages"]:

                    stage_times.setdefault(
                        stage["name"], []
                    ).append(
                        float(stage["duration_ms"])
                    )

                print(
                    f"Run {number:02d} | "
                    f"Pipeline: {pipeline_time:8.2f} ms | "
                    f"End-to-end: {end_to_end:8.2f} ms | "
                    f"Qualified: {result['qualified']}"
                )

            # Independently inspect stored eligibility results.
            conn = db.get_connection()

            try:
                stored = conn.execute(
                    """
                    SELECT
                        COUNT(*) AS total,
                        SUM(
                            CASE WHEN eligible = 1
                                 THEN 1 ELSE 0 END
                        ) AS qualified
                    FROM pipeline_results
                    """
                ).fetchone()

                stored_total = stored["total"]
                stored_qualified = stored["qualified"]

            finally:
                conn.close()

            summary = {
                "version": version,
                "timestamp": datetime.now().isoformat(
                    timespec="seconds"
                ),
                "python_version": platform.python_version(),
                "settings": BENCHMARK_SETTINGS,
                "input_records": TOTAL_RECORDS,
                "warmup_runs": WARMUP_RUNS,
                "measured_runs": MEASURED_RUNS,
                "successful_runs": len(pipeline_times),
                "expected_qualified": EXPECTED_QUALIFIED,
                "reported_qualified_counts": sorted(
                    set(qualified_counts)
                ),
                "stored_results": stored_total,
                "stored_qualified": stored_qualified,
                "qualified_count_correct": all(
                    count == EXPECTED_QUALIFIED
                    for count in qualified_counts
                ),
                "pipeline": summarize(pipeline_times),
                "end_to_end": summarize(end_to_end_times),
                "stage_mean_ms": {
                    name: round(
                        statistics.mean(values), 3
                    )
                    for name, values in stage_times.items()
                },
            }

            print()
            print("=" * 65)
            print("FINAL BENCHMARK RESULTS")
            print("=" * 65)

            print(
                json.dumps(
                    summary,
                    indent=4
                )
            )

            print()
            print("Benchmark completed successfully.")

    finally:
        if previous_database is None:
            os.environ.pop(
                "DATABASE_PATH", None
            )
        else:
            os.environ["DATABASE_PATH"] = (
                previous_database
            )


if __name__ == "__main__":

    version = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "Engineered"
    )

    run_benchmark(version)
