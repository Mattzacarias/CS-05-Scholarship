"""Run the scholarship data pipeline from the command line or web page."""
import time
import database as db
from app_context import get_current_criteria
from pipeline.stages import (AcquireStage, ValidateStage, CleanStage, ProcessStage,
                             StoreStage, ServeStage, flatten_errors)

def run_pipeline(records=None):
    db.init_db()
    source = db.get_all_applications() if records is None else records
    context = {
        "criteria": get_current_criteria(),
        "errors": [],
        "use_saved_evaluations": records is None
    }
    stages = [AcquireStage(), ValidateStage(), CleanStage(), ProcessStage(), StoreStage(), ServeStage()]
    report, current, total_ms = [], source, 0.0
    overall = "done"
    for stage in stages:
        started = time.perf_counter()
        before = len(current)
        try:
            current = stage.run(current, context)
            elapsed = (time.perf_counter() - started) * 1000
            total_ms += elapsed
            report.append({"name": stage.name, "status": "done", "records_in": before,
                           "records_out": len(current), "duration_ms": round(elapsed, 2), "error": None})
        except Exception as exc:
            elapsed = (time.perf_counter() - started) * 1000
            total_ms += elapsed
            overall = "failed"
            report.append({"name": stage.name, "status": "failed", "records_in": before,
                           "records_out": 0, "duration_ms": round(elapsed, 2), "error": str(exc)})
            break
    context["errors"] = flatten_errors(context["errors"])
    db.save_pipeline_run(overall, report, len(source), len(current), total_ms)
    return {"status": overall, "stages": report, "records_in": len(source),
            "records_out": len(current), "duration_ms": round(total_ms, 2),
            "validation_errors": context["errors"], "duplicates_removed": context.get("duplicate_count", 0),
            "qualified": context.get("qualified_count", 0)}

if __name__ == "__main__":
    result = run_pipeline()
    for stage in result["stages"]:
        print(f"{stage['name']}: {stage['status']} ({stage['records_in']} -> {stage['records_out']})")
    print(result["status"], "records:", result["records_out"])
