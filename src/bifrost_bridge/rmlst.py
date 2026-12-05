import json
from pathlib import Path

import pandas as pd

from bifrost_bridge import core
from bifrost_bridge.cli import build_parser

# rMLST species-ID JSON reports each prediction in `taxon_prediction` with the
# keys rank (e.g. SPECIES, GENUS), taxon, support and taxonomy. These are the
# bifrost column names for the values passed on to bridge_qc.
RMLST_COLUMNS = {
    "taxon": "rMLST_match",
    "support": "rMLST_support",
    "rank": "rMLST_rank",
}


def normalize_rmlst_columns(output_file: Path) -> None:
    """Rename raw rMLST columns to bifrost names and ensure all bifrost columns exist."""
    if output_file.stat().st_size == 0:
        output_file.write_text("\t".join(RMLST_COLUMNS.values()), encoding="utf-8")
        return
    df = pd.read_csv(output_file, sep="\t", dtype=str, keep_default_na=False)
    df = df.rename(
        columns={
            raw: bifrost
            for raw, bifrost in RMLST_COLUMNS.items()
            if raw in df.columns and bifrost not in df.columns
        }
    )
    for bifrost in RMLST_COLUMNS.values():
        if bifrost not in df.columns:
            df[bifrost] = ""
    df.to_csv(output_file, sep="\t", index=False)


def process_rmlst_data(
    input_path: str,
    output_path: str = "./output.tsv",
    parsed: bool = False,
    replace_header: str | None = None,
    filter_columns: str | None = None,
    add_header: str | None = None,
) -> None:
    input_file = Path(input_path)
    if not input_file.exists():
        raise FileNotFoundError(f"The input file {input_path} does not exist.")

    df = core.DataFrame()
    if parsed:
        df.import_data(input_file, file_type="tsv")
        if df.df.isna().iloc[0, 0]:
            Path(output_path).write_text("", encoding="utf-8")
            return
        if filter_columns:
            df.filter_columns(filter_columns)
        if replace_header:
            df.rename_header(replace_header)
        df.export_data(output_path, file_type="tsv")
        return

    if input_file.stat().st_size > 0:
        with input_file.open(encoding="utf-8") as rmlst_json:
            rmlst_dict = json.load(rmlst_json)
        rmlst_dict.pop("exact_matches")
        taxon_prediction_df = pd.json_normalize(rmlst_dict["taxon_prediction"])
        taxon_prediction_df = (
            taxon_prediction_df.apply(
                lambda vector: ",".join([str(item) for item in vector]), axis=0
            )
            .to_frame()
            .T
        )
        df.df = taxon_prediction_df
        if filter_columns:
            df.filter_columns(filter_columns)
        if replace_header:
            df.rename_header(replace_header)
        df.export_data(output_path, file_type="tsv")
        return

    empty_df = pd.DataFrame(
        columns=[col.strip() for col in (replace_header or "").split(",") if col.strip()]
    )
    empty_df.to_csv(output_path, index=False, sep="\t")


def process_rmlst_data_from_cli() -> None:
    parser = build_parser(
        "Process rMLST JSON or parsed TSV output into a normalized TSV.",
        [
            {
                "names": ["input_path"],
                "kwargs": {"help": "Path to the input rMLST file."},
            },
            {"names": ["--output_path"], "kwargs": {"default": "./output.tsv"}},
            {"names": ["--parsed"], "kwargs": {"action": "store_true"}},
            {"names": ["--replace_header"], "kwargs": {"default": None}},
            {"names": ["--filter_columns"], "kwargs": {"default": None}},
            {"names": ["--add_header"], "kwargs": {"default": None}},
        ],
    )
    args = parser.parse_args()
    process_rmlst_data(**vars(args))
