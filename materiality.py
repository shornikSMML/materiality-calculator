#!/usr/bin/env python3
"""Financial Audit Materiality Calculator.

Reads financial data from a CSV or Excel file and calculates materiality
levels across six standard audit benchmarks.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

BENCHMARKS = {
    "Revenue":          (0.005, 0.01),
    "Total Assets":     (0.005, 0.01),
    "Net Income (PBT)": (0.05,  0.10),
    "Equity":           (0.01,  0.02),
    "Total Expenses":   (0.005, 0.01),
    "Gross Profit":     (0.01,  0.02),
}


def calculate_materiality(benchmark, value, performance_pct=(0.50, 0.75), trivial_pct=(0.03, 0.05)):
    """Calculate materiality levels for a single benchmark.

    Returns a dict with overall, performance, and trivial materiality ranges.
    """
    low_pct, high_pct = BENCHMARKS[benchmark]
    overall_low = value * low_pct
    overall_high = value * high_pct

    return {
        "benchmark": benchmark,
        "value": value,
        "overall_low": overall_low,
        "overall_high": overall_high,
        "perf_low_at_low": overall_low * performance_pct[0],
        "perf_low_at_high": overall_low * performance_pct[1],
        "perf_high_at_low": overall_high * performance_pct[0],
        "perf_high_at_high": overall_high * performance_pct[1],
        "trivial_low_at_low": overall_low * trivial_pct[0],
        "trivial_low_at_high": overall_low * trivial_pct[1],
        "trivial_high_at_low": overall_high * trivial_pct[0],
        "trivial_high_at_high": overall_high * trivial_pct[1],
    }


def load_input(filepath):
    """Load benchmark/value pairs from a CSV or Excel file."""
    path = Path(filepath)
    if not path.exists():
        print(f"Error: file not found: {filepath}", file=sys.stderr)
        sys.exit(1)

    ext = path.suffix.lower()
    if ext == ".csv":
        df = pd.read_csv(filepath)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(filepath)
    else:
        print(f"Error: unsupported file type '{ext}'. Use .csv or .xlsx", file=sys.stderr)
        sys.exit(1)

    required = {"benchmark", "value"}
    if not required.issubset(df.columns):
        print(f"Error: input file must have columns: {required}", file=sys.stderr)
        sys.exit(1)

    rows = []
    for _, row in df.iterrows():
        name = str(row["benchmark"]).strip()
        if name not in BENCHMARKS:
            print(f"Warning: unknown benchmark '{name}' — skipping", file=sys.stderr)
            continue
        rows.append((name, float(row["value"])))

    if not rows:
        print("Error: no valid benchmarks found in input file", file=sys.stderr)
        sys.exit(1)

    return rows


def fmt(n):
    """Format a number with comma separators and two decimal places."""
    return f"{n:,.2f}"


def print_results(results):
    """Print formatted materiality results to stdout."""
    for r in results:
        print("=" * 70)
        print(f"  Benchmark: {r['benchmark']}")
        print(f"  Base Value: {fmt(r['value'])}")
        print("-" * 70)
        print(f"  Overall Materiality:      {fmt(r['overall_low']):>16}  —  {fmt(r['overall_high']):>16}")
        print(f"  Performance Mat. (low):   {fmt(r['perf_low_at_low']):>16}  —  {fmt(r['perf_low_at_high']):>16}")
        print(f"  Performance Mat. (high):  {fmt(r['perf_high_at_low']):>16}  —  {fmt(r['perf_high_at_high']):>16}")
        print(f"  Trivial / SAD (low):      {fmt(r['trivial_low_at_low']):>16}  —  {fmt(r['trivial_low_at_high']):>16}")
        print(f"  Trivial / SAD (high):     {fmt(r['trivial_high_at_low']):>16}  —  {fmt(r['trivial_high_at_high']):>16}")
    print("=" * 70)


def parse_range(s):
    """Parse a 'low-high' string into a (float, float) tuple."""
    parts = s.split("-")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError(f"expected format 'low-high', got '{s}'")
    try:
        low, high = float(parts[0]), float(parts[1])
    except ValueError:
        raise argparse.ArgumentTypeError(f"non-numeric values in '{s}'")
    if not (0 < low <= high <= 1):
        raise argparse.ArgumentTypeError(f"values must satisfy 0 < low <= high <= 1, got {low}-{high}")
    return (low, high)


def main():
    parser = argparse.ArgumentParser(
        description="Calculate audit materiality levels from financial data."
    )
    parser.add_argument("input_file", help="Path to CSV or Excel file with benchmark data")
    parser.add_argument(
        "--performance-pct", type=parse_range, default="0.50-0.75",
        help="Performance materiality range as 'low-high' (default: 0.50-0.75)",
    )
    parser.add_argument(
        "--trivial-pct", type=parse_range, default="0.03-0.05",
        help="Trivial/SAD threshold range as 'low-high' (default: 0.03-0.05)",
    )
    args = parser.parse_args()

    rows = load_input(args.input_file)
    results = [
        calculate_materiality(name, value, args.performance_pct, args.trivial_pct)
        for name, value in rows
    ]
    print_results(results)


if __name__ == "__main__":
    main()
