#!/usr/bin/env python3
"""DataProcessor - a CLI tool for cleaning, summarizing, merging, filtering, and converting tabular data."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

import io
if hasattr(sys.stdout, "buffer"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)

import pandas as pd
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

console = Console(legacy_windows=False, force_terminal=True)
OUTPUT_DIR = Path("output")
SUPPORTED_EXTS = {".csv", ".xlsx", ".xls"}


def success(msg: str) -> None:
    console.print(f"[bold green][OK][/bold green] {msg}")


def error(msg: str) -> None:
    console.print(f"[bold red][ERROR][/bold red] {msg}")


def info(msg: str) -> None:
    console.print(f"[bold cyan][i][/bold cyan] {msg}")


def read_file(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTS:
        raise ValueError(f"Unsupported file type: {ext}. Use CSV or Excel.")
    if ext == ".csv":
        df = pd.read_csv(path)
    else:
        df = pd.read_excel(path)
    if df.empty:
        raise ValueError("Input dataframe is empty.")
    return df


def write_file(df: pd.DataFrame, path: Path) -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    out = OUTPUT_DIR / path.name
    if path.suffix.lower() == ".csv":
        df.to_csv(out, index=False)
    else:
        df.to_excel(out, index=False)


def with_spinner(label: str):
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    )


def print_df(df: pd.DataFrame, title: str, max_rows: int = 10) -> None:
    table = Table(title=title, show_lines=False, header_style="bold magenta")
    for col in df.columns:
        table.add_column(str(col), style="cyan")
    for _, row in df.head(max_rows).iterrows():
        table.add_row(*[str(v) for v in row.values])
    console.print(table)
    if len(df) > max_rows:
        info(f"Showing {max_rows} of {len(df)} rows.")


def op_clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates().copy()
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype(str).str.strip()
        df[col] = df[col].replace({"nan": None, "": None})
    df = df.fillna("N/A")
    return df


def op_summary(df: pd.DataFrame) -> None:
    info(f"Rows: [bold]{len(df)}[/bold]  |  Columns: [bold]{len(df.columns)}[/bold]")

    types_tbl = Table(title="Column Types", header_style="bold magenta")
    types_tbl.add_column("Column", style="cyan")
    types_tbl.add_column("Type", style="yellow")
    types_tbl.add_column("Missing", style="red")
    for col in df.columns:
        types_tbl.add_row(str(col), str(df[col].dtype), str(int(df[col].isna().sum())))
    console.print(types_tbl)

    for col in df.columns:
        top = df[col].value_counts().head(5)
        t = Table(title=f"Top 5 values: {col}", header_style="bold magenta")
        t.add_column("Value", style="cyan")
        t.add_column("Count", style="green")
        for v, c in top.items():
            t.add_row(str(v), str(c))
        console.print(t)


def op_merge(df: pd.DataFrame, other_path: Path, on: str) -> pd.DataFrame:
    other = read_file(other_path)
    if on not in df.columns or on not in other.columns:
        raise KeyError(f"Merge column '{on}' not found in both files.")
    return df.merge(other, on=on)


def op_filter(df: pd.DataFrame, column: str, value: str) -> pd.DataFrame:
    if column not in df.columns:
        raise KeyError(f"Filter column '{column}' not found.")
    return df[df[column].astype(str) == str(value)]


def op_convert(df: pd.DataFrame, input_path: Path) -> Path:
    OUTPUT_DIR.mkdir(exist_ok=True)
    if input_path.suffix.lower() == ".csv":
        out = OUTPUT_DIR / (input_path.stem + ".xlsx")
        df.to_excel(out, index=False)
    else:
        out = OUTPUT_DIR / (input_path.stem + ".csv")
        df.to_csv(out, index=False)
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="DataProcessor - clean, summarize, merge, filter, and convert tabular data.")
    p.add_argument("input", help="Input CSV or Excel file")
    p.add_argument("--clean", action="store_true", help="Remove duplicates, strip whitespace, fill empties with N/A")
    p.add_argument("--summary", action="store_true", help="Print summary report")
    p.add_argument("--merge", metavar="FILE", help="Second file to merge")
    p.add_argument("--on", help="Column to merge on (use with --merge)")
    p.add_argument("--filter", action="store_true", help="Filter rows by column/value")
    p.add_argument("--column", help="Column to filter on")
    p.add_argument("--value", help="Value to match")
    p.add_argument("--convert", action="store_true", help="Convert between CSV and Excel")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    input_path = Path(args.input)

    if not any([args.clean, args.summary, args.merge, args.filter, args.convert]):
        error("No operation flag provided. Use --clean, --summary, --merge, --filter, or --convert.")
        return 2

    try:
        with with_spinner("Loading") as prog:
            task = prog.add_task("Loading input file...", total=None)
            df = read_file(input_path)
            prog.remove_task(task)
        success(f"Loaded {len(df)} rows from {input_path.name}")

        if args.clean:
            with with_spinner("Cleaning") as prog:
                prog.add_task("Cleaning data...", total=None)
                df = op_clean(df)
            write_file(df, input_path)
            success(f"Cleaned data written to {OUTPUT_DIR / input_path.name}")
            print_df(df, "Cleaned Data")

        if args.summary:
            with with_spinner("Summarizing") as prog:
                prog.add_task("Generating summary...", total=None)
            op_summary(df)
            success("Summary generated.")

        if args.merge:
            if not args.on:
                error("--merge requires --on <column>")
                return 2
            with with_spinner("Merging") as prog:
                prog.add_task("Merging files...", total=None)
                df = op_merge(df, Path(args.merge), args.on)
            write_file(df, input_path)
            success(f"Merged {len(df)} rows written to {OUTPUT_DIR / input_path.name}")
            print_df(df, "Merged Data")

        if args.filter:
            if not args.column or args.value is None:
                error("--filter requires --column and --value")
                return 2
            with with_spinner("Filtering") as prog:
                prog.add_task("Filtering rows...", total=None)
                df = op_filter(df, args.column, args.value)
            if df.empty:
                error("Filter produced an empty dataframe.")
                return 1
            write_file(df, input_path)
            success(f"Filtered {len(df)} rows written to {OUTPUT_DIR / input_path.name}")
            print_df(df, f"Rows where {args.column} == {args.value}")

        if args.convert:
            with with_spinner("Converting") as prog:
                prog.add_task("Converting format...", total=None)
                out = op_convert(df, input_path)
            success(f"Converted file written to {out}")

        return 0
    except FileNotFoundError as e:
        error(str(e)); return 1
    except (ValueError, KeyError) as e:
        error(str(e)); return 1
    except Exception as e:  # noqa: BLE001
        error(f"Unexpected error: {e}"); return 1


if __name__ == "__main__":
    sys.exit(main())
