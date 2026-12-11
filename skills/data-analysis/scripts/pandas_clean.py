"""Safe snippet for basic pandas cleaning. Copy and adapt for your dataset."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean and summarize a CSV with pandas.")
    parser.add_argument("csv_path", nargs="?", type=Path, default=Path("data.csv"))
    args = parser.parse_args()

    try:
        import pandas as pd

        df = pd.read_csv(args.csv_path)
    except ImportError:
        print("Could not clean CSV. Install pandas and check that the file is readable and valid CSV.", file=sys.stderr)
        return 1
    except Exception as exc:
        # Keep paths, parser excerpts, and source values out of diagnostics.
        try:
            import pandas as pd
            parse_error = isinstance(exc, pd.errors.ParserError)
        except ImportError:
            parse_error = False
        if isinstance(exc, (OSError, UnicodeError)) or parse_error or isinstance(exc, ValueError):
            print("Could not clean CSV. Check that the file is readable and valid UTF-8 CSV.", file=sys.stderr)
            return 1
        print("Could not clean CSV due to an unexpected processing error.", file=sys.stderr)
        return 1

    print("df_shape", df.shape)
    print("df_dtypes", df.dtypes)

    # Drop fully null columns
    df = df.dropna(axis=1, how="all")
    print("df_shape_after_drop_all_null_cols", df.shape)

    # Fill or drop nulls in key columns (customise columns)
    # df = df.dropna(subset=["required_col"])
    # df["optional_col"] = df["optional_col"].fillna(0)

    # Normalise column names (optional)
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    print("df_columns", list(df.columns))

    # Deduplicate (optional)
    before = len(df)
    df = df.drop_duplicates()
    print("rows_dropped_duplicates", before - len(df))

    # Report sample dimensions only; never print raw source records.
    print("df_head_shape", df.head().shape)
    return 0


if __name__ == "__main__":
	raise SystemExit(main())
