"""Command-line incident CSV analyzer; prints aggregates only."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

from services.api.incident_analysis import Analysis, IncidentCsvError, REASON_LABELS, analyze_stream, write_export


def percentage(count: int, total: int) -> float:
    return count / total * 100 if total else 0.0


def print_summary(analysis: Analysis) -> None:
    print("=" * 60)
    print("  HEALTHCORE — PATIENT INCIDENT REPORT ANALYSIS")
    print("  Source file: selected CSV")
    print("=" * 60)
    print(f"\nTOTAL RECORDS IN FILE .......... {analysis.total_records}")
    print(f"  Valid records ................ {analysis.valid_records}")
    print(f"  Invalid / incomplete ......... {analysis.invalid_records}")
    print("\nINVALID RECORDS BREAKDOWN")
    for key, label in REASON_LABELS.items():
        print(f"  {label:.<36} {analysis.invalid_reasons.get(key, 0)}")
    if "invalid_status" in analysis.invalid_reasons:
        print(f"  {'Invalid or missing status':.<36} {analysis.invalid_reasons['invalid_status']}")

    def print_section(title: str, values: dict[str, int], denominator: int) -> None:
        print(f"\n{title}")
        for label, count in values.items():
            print(f"  {label:.<30} {count:>4} ({percentage(count, denominator):.1f}%)")

    print_section("BREAKDOWN BY CATEGORY (valid records)", analysis.by_category, analysis.valid_records)
    print_section("BREAKDOWN BY STATUS (valid records)", analysis.by_status, analysis.valid_records)
    print_section("BREAKDOWN BY COUNTRY (valid records)", analysis.by_country, analysis.valid_records)
    print("\nSATISFACTION INDEX (closed cases)")
    print(f"  Scored cases: {analysis.scored_closed_cases} of {analysis.closed_cases}")
    average = f"{analysis.average_satisfaction:.2f}" if analysis.average_satisfaction is not None else "N/A"
    print(f"  Average score: {average} / 5.00")
    score_labels = {1: "Very dissatisfied", 2: "Dissatisfied", 3: "Neutral", 4: "Satisfied", 5: "Very satisfied"}
    for score, count in analysis.satisfaction_distribution.items():
        print(f"  Score {score} ({score_labels[score]}) ......... {count}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze incident CSV files without outputting patient data.")
    parser.add_argument("csv_path", type=Path, help="Path to the incident CSV file (never included in output)")
    args = parser.parse_args()
    try:
        with args.csv_path.open("r", encoding="utf-8-sig", newline="") as source:
            analysis = analyze_stream(source)
    except (OSError, UnicodeError, IncidentCsvError, csv.Error):
        # Exception details can contain the input path or untrusted CSV text.
        print("Could not analyze CSV. Check that the file is readable and valid UTF-8 CSV.", file=sys.stderr)
        return 1

    print_summary(analysis)
    try:
        should_export = input("\nExport results to CSV? [y / n]: ").strip().lower()
    except EOFError:
        should_export = "n"
    if should_export in {"y", "yes"}:
        try:
            with Path("results.csv").open("w", encoding="utf-8", newline="") as destination:
                write_export(analysis, destination)
        except OSError:
            print("Could not write aggregate results.csv", file=sys.stderr)
            return 1
        print("Aggregate results exported to results.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
