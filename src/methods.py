"""Reserving methods and the all-company back-test used in notebook 03.

Everything uses only data up to the 1997 valuation; actual unpaid comes from the later diagonals.
"""

import warnings

import chainladder as cl
import numpy as np
import pandas as pd

from src.data import VALUATION_YEAR, triangles

MATURE = (1988, 1993)  # accident years used for the BF a-priori and the Cape Cod trend (>= 95% paid by 1997)
TREND_CLAMP = 0.10  # annual; stops a noisy 6-point regression from running away


def _vals(tri):
    """Triangle -> 2-D numpy array (origin x development), NaN below the diagonal."""
    return np.squeeze(tri.values, axis=(0, 1))


def _tot(x):
    """Sum a Triangle over everything and return a plain float (chainladder returns either a Triangle or a scalar)."""
    s = x.sum()
    return float(s.to_frame().iloc[0, 0]) if hasattr(s, "to_frame") else float(s)


def cl_reserve(tri):
    m = cl.Chainladder().fit(tri)
    return _tot(m.ultimate_ - tri.latest_diagonal)


def apriori_and_trend(paid, premium):
    """BF a-priori (premium-weighted paid CL loss ratio of mature years) and an annual trend fitted to those years."""
    ult = cl.Chainladder().fit(paid).ultimate_.to_frame().iloc[:, 0]
    prem = premium.to_frame().iloc[:, 0]
    lr = (ult.values / prem.values)
    years = np.array(paid.origin.year)
    sel = (years >= MATURE[0]) & (years <= MATURE[1])
    apriori = ult.values[sel].sum() / prem.values[sel].sum()
    slope = np.polyfit(years[sel], np.log(lr[sel]), 1)[0]
    trend = float(np.clip(np.exp(slope) - 1, -TREND_CLAMP, TREND_CLAMP))
    return float(apriori), trend


def bs_proxy(paid, incurred, min_points=3):
    """Berquist-Sherman-style paid adjustment, using paid/case-incurred as the settlement-rate measure.

    The textbook adjustment regresses paid on cumulative *closed claim counts*. The CAS file has no claim counts,
    so paid/incurred stands in for the share of claims settled. Steps:
      1. selected settlement rate at each age = the latest diagonal's value (today's settlement speed);
      2. per accident year, fit ln(paid) = a + b * rate over its observed ages (needs >= min_points);
      3. restate historical paid at the selected rates (paid * exp(b * (selected - actual rate))); leave the
         latest diagonal as reported;
      4. chain ladder on the restated triangle (volume-weighted factors), applied to the reported latest diagonal.
    Accident years with fewer than min_points observations are left as reported.
    Returns the reserve plus the reported and restated age-to-age factors.
    """
    return _bs_arrays(_vals(paid).astype(float), _vals(incurred).astype(float), min_points)


def _bs_arrays(P, I, min_points=3):
    n = P.shape[0]
    obs = ~np.isnan(P)
    rate = np.where(obs & (I > 0), P / np.where(I > 0, I, np.nan), np.nan)
    sel = np.array([rate[n - 1 - k, k] for k in range(n)])  # latest diagonal: age k belongs to origin n-1-k
    adj = P.copy()
    for i in range(n):
        ks = [k for k in range(n - i) if np.isfinite(rate[i, k]) and P[i, k] > 0]
        if len(ks) < min_points or not np.isfinite(sel[ks]).all() or np.ptp(rate[i, ks]) < 1e-9:
            continue
        b = np.polyfit(rate[i, ks], np.log(P[i, ks]), 1)[0]
        for k in ks[:-1]:  # last observed cell is the latest diagonal: keep as reported
            adj[i, k] = P[i, k] * np.exp(b * (sel[k] - rate[i, k]))  # move along the fitted curve only, so no residual noise
    def factors(A):  # volume-weighted age-to-age factors
        return np.array([A[: n - 1 - k, k + 1].sum() / A[: n - 1 - k, k].sum() for k in range(n - 1)])

    f_adj = factors(adj)
    cdf = np.append(np.cumprod(f_adj[::-1])[::-1], 1.0)
    latest = np.array([P[i, n - 1 - i] for i in range(n)])
    reserve = float((latest * (np.array([cdf[n - 1 - i] for i in range(n)]) - 1)).sum())
    return {"reserve": reserve, "factors_reported": factors(P), "factors_restated": f_adj}


def bs_proxy_paid_reserve(paid, incurred):
    return bs_proxy(paid, incurred)["reserve"]


def company_reserves(df):
    """All method reserves for one company's rows (net unpaid at 1997), plus Mack SE and the actual."""
    paid, incurred, premium = triangles(df)
    apriori, trend = apriori_and_trend(paid, premium)
    with warnings.catch_warnings(), np.errstate(all="ignore"):  # chainladder's tail/Mack code warns on tiny triangles
        warnings.simplefilter("ignore")
        out = {"Chain ladder (paid)": cl_reserve(paid)}
        # incurred CL ibnr is pure IBNR on a case-incurred triangle: add case reserves to get total unpaid
        out["Chain ladder (incurred)"] = _tot(cl.Chainladder().fit(incurred).ultimate_) - _tot(paid.latest_diagonal)
        out["Bornhuetter-Ferguson"] = _tot(cl.BornhuetterFerguson(apriori=apriori).fit(paid, sample_weight=premium).ibnr_)
        out["Cape Cod"] = _tot(cl.CapeCod().fit(paid, sample_weight=premium).ibnr_)
        out["Cape Cod (trended)"] = _tot(cl.CapeCod(trend=trend).fit(paid, sample_weight=premium).ibnr_)
        out["Berquist-Sherman (proxy)"] = bs_proxy_paid_reserve(paid, incurred)
        se = float(cl.MackChainladder().fit(paid).total_mack_std_err_.values.ravel()[0])
    full = df[df.DevelopmentLag == 10].set_index("AccidentYear").CumPaidLoss_B
    paid_now = df[df.DevelopmentYear == VALUATION_YEAR].set_index("AccidentYear").CumPaidLoss_B
    return {**out, "mack_se": se, "actual": float((full - paid_now).sum()), "trend": trend, "apriori": apriori}


def backtest_all(raw, min_actual=1000):
    """Run every method on every company that has positive premium, paid and case incurred in all 100 cells.

    Companies that started writing after 1988 or ran off before 1997 have zero cells; chainladder treats zeros
    as missing, so their triangles are not comparable and they are skipped (reason recorded).
    Returns (results, skipped).
    """
    rows, skipped = [], {}
    for g, d in raw.groupby("GRCODE"):
        d = d.copy()
        d["CaseIncurred"] = d["IncurLoss_B"] - d["BulkLoss_B"]
        if len(d) != 100 or (d[["EarnedPremNet_B", "CumPaidLoss_B", "CaseIncurred"]] <= 0).any().any():
            skipped[g] = "zero or negative premium, paid or case incurred in some cell"
            continue
        try:
            r = company_reserves(d)
            rows.append({"GRCODE": g, "GRNAME": d["GRNAME"].iloc[0], **r})
        except Exception as e:  # keep going; report what failed
            skipped[g] = f"{type(e).__name__}: {e}"
    res = pd.DataFrame(rows)
    res["usable"] = res["actual"] >= min_actual
    return res, skipped


METHODS = ["Chain ladder (paid)", "Chain ladder (incurred)", "Bornhuetter-Ferguson", "Cape Cod",
           "Cape Cod (trended)", "Berquist-Sherman (proxy)"]


def summarise(res):
    """Per-method error stats over the usable companies. Error = reserve / actual - 1."""
    u = res[res.usable]
    err = u[METHODS].div(u["actual"], axis=0) - 1
    best = err.abs().idxmin(axis=1).value_counts().reindex(METHODS).fillna(0) / len(u)
    return pd.DataFrame({
        "Median error": err.median(),
        "Median absolute error": err.abs().median(),
        "Within +/-10%": (err.abs() <= 0.10).mean(),
        "Over-reserved (share)": (err > 0).mean(),
        "Closest of the six": best,
        "Portfolio error (sum)": u[METHODS].sum() / u["actual"].sum() - 1,
    }), err


def mack_calibration(res, z=1.645):
    """Where does actual fall relative to paid chain ladder +/- Mack standard error?"""
    u = res[res.usable & (res.mack_se > 0)]
    zs = (u["actual"] - u["Chain ladder (paid)"]) / u["mack_se"]
    return {"companies": int(len(u)), "median_z": float(zs.median()),
            "inside_90pct_band": float((zs.abs() <= z).mean()),
            "below_band (over-reserved)": float((zs < -z).mean()),
            "above_band (under-reserved)": float((zs > z).mean())}
