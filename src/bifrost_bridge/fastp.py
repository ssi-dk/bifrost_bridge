from pathlib import Path

import pandas as pd

from bifrost_bridge.cli import build_parser
from bifrost_bridge import core


def process_fastp_data(
    input_path: str,
    output_path: str = "./output.tsv",
    replace_header: str | None = None,
    filter_columns: str | None = None,
) -> None:
    input_file = Path(input_path)
    if not input_file.exists():
        raise FileNotFoundError(f"The input file {input_path} does not exist.")

    df = core.DataFrame()
    df.import_data(input_file, file_type="json")
    if filter_columns:
        requested_columns = [column.strip() for column in filter_columns.split(",")]
        missing = pd.Series(index=df.df.index, dtype=float)

        def percentage(count_column: str, total_column: str) -> pd.Series:
            count = pd.to_numeric(df.df.get(count_column, missing), errors="coerce")
            total = pd.to_numeric(df.df.get(total_column, missing), errors="coerce")
            return 100 * count / total.where(total > 0)

        for read in ("read1_before_filtering", "read2_before_filtering"):
            if f"{read}£q30_pct" in requested_columns:
                df.df[f"{read}£q30_pct"] = percentage(f"{read}£q30_bases", f"{read}£total_bases")

        total_bases = "summary£before_filtering£total_bases"
        if "summary£before_filtering£q30_pct" in requested_columns:
            rate = pd.to_numeric(
                df.df.get("summary£before_filtering£q30_rate", missing), errors="coerce"
            )
            bases = pd.to_numeric(df.df.get(total_bases, missing), errors="coerce")
            df.df["summary£before_filtering£q30_pct"] = 100 * rate.where(bases > 0)
        if total_bases in requested_columns and total_bases not in df.df.columns:
            df.df[total_bases] = missing
        if "filtering_result£passed_filter_pct" in requested_columns:
            df.df["filtering_result£passed_filter_pct"] = percentage(
                "filtering_result£passed_filter_reads", "summary£before_filtering£total_reads"
            )
        df.filter_columns(filter_columns)
    if replace_header:
        df.rename_header(replace_header)
    df.export_data(output_path, file_type="tsv")


def process_fastp_data_from_cli() -> None:
    parser = build_parser(
        "Process FASTP JSON output into a normalized TSV.",
        [
            {
                "names": ["input_path"],
                "kwargs": {"help": "Path to the input FASTP JSON file."},
            },
            {"names": ["--output_path"], "kwargs": {"default": "./output.tsv"}},
            {"names": ["--replace_header"], "kwargs": {"default": None}},
            {"names": ["--filter_columns"], "kwargs": {"default": None}},
        ],
    )
    args = parser.parse_args()
    process_fastp_data(**vars(args))
