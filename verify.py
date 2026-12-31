"""Compare an exported CSV with the matching workbook and check links."""
import sys
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from details import link


def verify(csv):
    opts = {"dtype":{"Property ID":str}, "keep_default_na":False}
    df = pd.read_csv(csv, **opts)
    workbook = csv.with_suffix(".xlsx")
    pd.testing.assert_frame_equal(df, pd.read_excel(workbook, **opts), check_dtype=False)
    assert df["Property ID"].is_unique
    assert df["Posted Date"].is_monotonic_decreasing
    book = load_workbook(workbook)
    for index, (key, url) in enumerate(zip(df["Property ID"],df["Property URL"]), 2):
        assert url and link(url,key) == url, index
        assert book.active.cell(index,13).hyperlink.target == url, index
    book.close()
    print(f"{len(df):,} unique records, newest first. CSV and XLSX match.")
    print("All Excel hyperlink targets match the URL and property ID.")
    print("Missing agencies:", (df["Agency Name"] == "").sum())
    print("Flagged areas:", (df["Area Review"] != "").sum())


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
