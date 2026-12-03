"""Load the CAS Schedule P private passenger auto data as chainladder triangles."""

import chainladder as cl
import pandas as pd

from src.config import RAW

FILE = RAW / "ppauto_pos.csv"
COMPANY = 2003  # GRCODE for United Services Automobile Asn Grp (USAA), the second-largest writer in the file
VALUATION_YEAR = 1997  # the last calendar year an actuary at the time would have seen


def load_company(grcode=COMPANY):
    """All rows for one company, with case incurred (reported incurred minus bulk/IBNR reserves)."""
    df = pd.read_csv(FILE)
    df = df[df["GRCODE"] == grcode].copy()
    # IncurLoss_B already includes the company's own IBNR (BulkLoss_B); strip it so we estimate IBNR ourselves
    df["CaseIncurred"] = df["IncurLoss_B"] - df["BulkLoss_B"]
    return df


def triangles(df, full=False):
    """Cumulative paid and case-incurred triangles plus net earned premium.

    full=False keeps only what was known at the end of 1997 (the upper-left triangle);
    full=True keeps the later development too, which we only use for back-testing.
    """
    if not full:
        df = df[df["DevelopmentYear"] <= VALUATION_YEAR]
    tri = cl.Triangle(
        df,
        origin="AccidentYear",
        development="DevelopmentYear",
        columns=["CumPaidLoss_B", "CaseIncurred", "EarnedPremNet_B"],
        cumulative=True,
    )
    return tri["CumPaidLoss_B"], tri["CaseIncurred"], tri["EarnedPremNet_B"].latest_diagonal
