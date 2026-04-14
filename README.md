# DataProcessor

A production-ready Python CLI for cleaning, summarizing, merging, filtering, and converting CSV/Excel data with colorful terminal output.

## Installation

```bash
git clone <your-repo-url>
cd data-processor
pip install -r requirements.txt
```

## Usage

All outputs are written to the `output/` folder (created automatically).

### --clean
Remove duplicate rows, strip whitespace, and fill empty cells with `N/A`.
```bash
python data_processor.py sample.csv --clean
```

### --summary
Print a summary report (row count, column types, top 5 values, missing counts).
```bash
python data_processor.py sample.csv --summary
```

### --merge (with --on)
Merge the input file with a second file on a shared column.
```bash
python data_processor.py sample.csv --merge other.csv --on email
```

### --filter (with --column and --value)
Filter rows where a column matches a value.
```bash
python data_processor.py sample.csv --filter --column department --value Engineering
```

### --convert
Convert CSV → Excel or Excel → CSV (format auto-detected from the input extension).
```bash
python data_processor.py sample.csv --convert
python data_processor.py data.xlsx --convert
```

## Error handling

The tool reports friendly errors for: missing files, unsupported file types, empty dataframes, missing required flags (e.g. `--on` without a value), and merge/filter columns that don't exist.
