
# DAYEW ISKO - Comparative Performance Benchmark

## 1. Objective

Evaluate the local scholarship processing pipeline performance
and qualified applicant reporting correctness of the preserved
pre-redesign implementation and the engineered DAYEW ISKO system.

## 2. Benchmark Environment

| Item | Configuration |
|---|---|
| Test Date | December 6, 2026 |
| Operating System | Windows 11 |
| Python Version | 3.14.7 |
| Before Version | Git commit 9121d95 |
| After Version | Current engineered implementation |
| Benchmark Script | benchmark_pipeline.py |
| Database | Isolated temporary SQLite database |
| Input Records | 20 synthetic applications |
| Warm-up Runs | 3 per version |
| Measured Runs | 30 per version |
| Total Measured Executions | 60 |

Both versions were tested on the same computer using the same
benchmark script, synthetic dataset and scholarship criteria.

Existing scholarship databases were not modified.

## 3. Scholarship Criteria

| Criteria | Value |
|---|---|
| Scholarship Type | Standard |
| Maximum GWA | 2.00 |
| Maximum Annual Income | PHP 250,000 |
| Required Residency | Pangasinan |
| Academic Weight | 60% |
| Financial Weight | 40% |

## 4. Benchmark Dataset

| Applicant Group | Count | GWA | Annual Income |
|---|---:|---:|---:|
| Qualified | 14 | 1.50 | PHP 100,000 |
| Unqualified | 6 | 2.50 | PHP 100,000 |
| Total | 20 | - | - |

All synthetic applicants have Pangasinan residency.

Expected qualified applicant count: 14.

## 5. Performance Results

| Metric | Before | After |
|---|---:|---:|
| Successful Executions | 30/30 | 30/30 |
| Mean Pipeline Time | 5.371 ms | 7.374 ms |
| Median Pipeline Time | 5.085 ms | 7.070 ms |
| Minimum Pipeline Time | 3.920 ms | 3.980 ms |
| Maximum Pipeline Time | 9.130 ms | 14.120 ms |
| Pipeline Standard Deviation | 1.097 ms | 2.068 ms |
| Mean End-to-End Time | 15.832 ms | 25.366 ms |
| Median End-to-End Time | 15.468 ms | 24.000 ms |
| Minimum End-to-End Time | 13.728 ms | 17.035 ms |
| Maximum End-to-End Time | 20.033 ms | 55.989 ms |
| End-to-End Standard Deviation | 1.614 ms | 7.288 ms |

## 6. Mean Stage Execution Time

| Processing Stage | Before | After |
|---|---:|---:|
| Acquire | 0.001 ms | 0.002 ms |
| Validate | 0.081 ms | 0.102 ms |
| Clean / Preprocess | 0.042 ms | 0.053 ms |
| Process / Eligibility and Ranking | 0.131 ms | 0.161 ms |
| Store | 5.111 ms | 7.036 ms |
| Serve / Visualize | 0.001 ms | 0.020 ms |

The Store stage accounted for the largest proportion of
measured pipeline execution time in both versions.

## 7. Qualified Applicant Reporting Correctness

| Measurement | Before | After |
|---|---:|---:|
| Total Input Records | 20 | 20 |
| Expected Qualified Applicants | 14 | 14 |
| Reported Qualified Applicants | 20 | 14 |
| Stored Qualified Applicants | 14 | 14 |
| Correct Reporting Runs | 0/30 | 30/30 |
| Reporting Correctness | FAIL | PASS |

Both implementations correctly stored 14 eligible applicants.

However, the pre-redesign implementation incorrectly
reported all 20 processed records as qualified.

The engineered implementation correctly counted only
eligible applicants.

### Before Implementation

```python
context["qualified_count"] = len(records)
```

### Engineered Implementation

```python
context["qualified_count"] = sum(
    1 for row in records if row["eligible"]
)
```

## 8. Comparative Analysis

The engineered implementation recorded an average
pipeline duration of 7.374 milliseconds, compared
with 5.371 milliseconds in the pre-redesign version.

The absolute increase was 2.003 milliseconds,
representing approximately 37.29%.

The average end-to-end duration increased from
15.832 milliseconds to 25.366 milliseconds.

The absolute end-to-end increase was 9.534 milliseconds,
representing approximately 60.22%.

Both versions completed all 30 measured executions.

Although the engineered implementation was slower
in this benchmark, it correctly reported qualified
applicant counts in all measured executions.

The benchmark demonstrates a verified improvement
in reporting correctness rather than an improvement
in execution speed.

## 9. Limitations

- The benchmark measures local pipeline performance,
  not complete website response time.
- The benchmark uses twenty synthetic application records.
- Results may vary depending on computer activity,
  storage performance and operating conditions.
- The benchmark does not measure production server
  performance, concurrent users or network latency.
- Individual causes of execution time differences
  were not independently isolated.
- The benchmark does not establish full scalability,
  accessibility or production security.
- The preserved pre-redesign snapshot has not been
  independently verified as the first unreviewed
  AI-generated implementation.

## 10. Conclusion

Both versions successfully completed all measured
pipeline executions under the specified local
benchmark conditions.

The pre-redesign version achieved lower measured
execution times but incorrectly reported the total
number of qualified applicants.

The engineered DAYEW ISKO implementation achieved
correct qualified applicant reporting in all thirty
measured executions.

The results provide reproducible engineering evidence
of improved reporting correctness while documenting
the observed increase in local execution time.
