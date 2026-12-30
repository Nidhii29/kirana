"""
export_dashboard_data.py
------------------------
Exports strictly aggregated, non-PII JSON metrics from `outputs/cleaned/`
into `dashboard/src/data/dashboard_data.json` for the static Vercel-ready
React + Vite + Recharts dashboard.

No raw CSV rows, customer IDs, order IDs, or device IDs are exported.

Usage:
    python3 export_dashboard_data.py
"""

import json
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
CLEANED_DIR = BASE_DIR / "outputs" / "cleaned"
OUT_PATH = BASE_DIR / "dashboard" / "src" / "data" / "dashboard_data.json"

MONTH_LABEL = {
    "2026-04": "Apr",
    "2026-05": "May",
    "2026-06": "Jun",
    "2026-07": "Jul",
    "2026-08": "Aug",
    "2026-09": "Sep",
    "2026-10": "Oct",
    "2026-11": "Nov",
}

TIER_1_CITIES = {"Bengaluru", "Delhi", "Hyderabad", "Mumbai"}


def build_monthly_city_channel(df: pd.DataFrame) -> list[dict]:
    """Aggregate clean delivered orders by (month, city, acquisition_channel)."""
    tmp = df.copy()
    tmp["is_fest50"] = (tmp["coupon_code"] == "FEST50").astype(int)
    tmp["fest50_disc"] = np.where(tmp["is_fest50"] == 1, tmp["discount"], 0.0)
    tmp["is_late_int"] = tmp["is_late"].astype(int)

    grp = (
        tmp.groupby(["order_month_ist", "city", "acquisition_channel"], as_index=False)
        .agg(
            orders=("order_id", "size"),
            gmv=("gmv", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            net_revenue=("net_revenue", "sum"),
            cogs=("cogs", "sum"),
            rider_payout=("rider_payout", "sum"),
            packaging=("packaging", "sum"),
            pg_fee=("pg_fee", "sum"),
            refund_inr=("refund_inr", "sum"),
            cm=("contribution_margin", "sum"),
            late_orders=("is_late_int", "sum"),
            delivered_minutes_sum=("delivered_minutes", "sum"),
            fest50_orders=("is_fest50", "sum"),
            fest50_discount=("fest50_disc", "sum"),
        )
        .sort_values(["order_month_ist", "city", "acquisition_channel"])
    )

    records = []
    for _, r in grp.iterrows():
        records.append(
            {
                "month_ist": r["order_month_ist"],
                "city": r["city"],
                "channel": r["acquisition_channel"],
                "orders": int(r["orders"]),
                "gmv": round(float(r["gmv"]), 2),
                "discount": round(float(r["discount"]), 2),
                "delivery_fee": round(float(r["delivery_fee"]), 2),
                "net_revenue": round(float(r["net_revenue"]), 2),
                "cogs": round(float(r["cogs"]), 2),
                "rider_payout": round(float(r["rider_payout"]), 2),
                "packaging": round(float(r["packaging"]), 2),
                "pg_fee": round(float(r["pg_fee"]), 2),
                "refund_inr": round(float(r["refund_inr"]), 2),
                "cm": round(float(r["cm"]), 2),
                "late_orders": int(r["late_orders"]),
                "delivered_minutes_sum": round(float(r["delivered_minutes_sum"]), 2),
                "fest50_orders": int(r["fest50_orders"]),
                "fest50_discount": round(float(r["fest50_discount"]), 2),
            }
        )
    return records


def build_waterfall(df: pd.DataFrame) -> dict:
    """Build exact Sep -> Nov 2026 CM bridge (both ₹/order and total ₹ Lakhs)."""
    sep = df[df["order_month_ist"] == "2026-09"]
    nov = df[df["order_month_ist"] == "2026-11"]
    apr = df[df["order_month_ist"] == "2026-04"]

    n_sep, n_nov = len(sep), len(nov)
    sep_cm = float(sep["contribution_margin"].mean())
    nov_cm = float(nov["contribution_margin"].mean())
    sep_total_lakh = float(sep["contribution_margin"].sum() / 1e5)
    nov_total_lakh = float(nov["contribution_margin"].sum() / 1e5)

    deltas_po = [
        ("FEST50 Subsidy", -(nov.loc[nov["coupon_code"] == "FEST50", "discount"].sum() / n_nov)
         + (sep.loc[sep["coupon_code"] == "FEST50", "discount"].sum() / n_sep)),
        ("Basket Splitting", 0.24 * (nov["gmv"].mean() - sep["gmv"].mean())),
        ("Delivery Fee Drop", nov["delivery_fee"].mean() - sep["delivery_fee"].mean()),
        ("Slower Delivery (Rider)", -(nov["rider_payout"].mean() - sep["rider_payout"].mean())),
        ("Lower Other Discounts", -(nov.loc[nov["coupon_code"] != "FEST50", "discount"].sum() / n_nov
                                    - sep.loc[sep["coupon_code"] != "FEST50", "discount"].sum() / n_sep)),
        ("Lower PG Fee", -(nov["pg_fee"].mean() - sep["pg_fee"].mean())),
        ("Refund Dilution (Vol.)", -(nov["refund_inr"].mean() - sep["refund_inr"].mean())),
    ]
    deltas_po = [(k, float(v)) for k, v in deltas_po]

    po_err = abs((sep_cm + sum(v for _, v in deltas_po)) - nov_cm)
    assert po_err < 1e-6, f"Per-order waterfall error too high: {po_err}"

    # Per-order steps array
    per_order_steps = [{"name": "Sep 2026 CM", "delta": round(sep_cm, 4), "type": "start"}]
    running_po = sep_cm
    for name, delta in deltas_po:
        per_order_steps.append(
            {
                "name": name,
                "delta": round(delta, 4),
                "start": round(running_po, 4),
                "end": round(running_po + delta, 4),
                "type": "pos" if delta >= 0 else "neg",
            }
        )
        running_po += delta
    per_order_steps.append({"name": "Nov 2026 CM", "delta": round(nov_cm, 4), "type": "end"})

    # Total monthly ₹ Lakhs bridge: volume effect at Sep CM/order + each rate delta * n_nov
    vol_lakh = float((n_nov - n_sep) * sep_cm / 1e5)
    deltas_lk = [("Volume Growth\n(at Sep CM)", vol_lakh)] + [
        (name, float(delta * n_nov / 1e5)) for name, delta in deltas_po
    ]
    lk_err = abs((sep_total_lakh + sum(v for _, v in deltas_lk)) - nov_total_lakh)
    assert lk_err < 1e-6, f"Total ₹ Lakhs waterfall error too high: {lk_err}"

    total_lakhs_steps = [{"name": "Sep Total CM", "delta": round(sep_total_lakh, 4), "type": "start"}]
    running_lk = sep_total_lakh
    for name, delta in deltas_lk:
        total_lakhs_steps.append(
            {
                "name": name.replace("\n", " "),
                "delta": round(delta, 4),
                "start": round(running_lk, 4),
                "end": round(running_lk + delta, 4),
                "type": "pos" if delta >= 0 else "neg",
            }
        )
        running_lk += delta
    total_lakhs_steps.append({"name": "Nov Total CM", "delta": round(nov_total_lakh, 4), "type": "end"})

    return {
        "sep_orders": n_sep,
        "nov_orders": n_nov,
        "sep_cm_per_order": round(sep_cm, 4),
        "nov_cm_per_order": round(nov_cm, 4),
        "sep_total_cm_lakh": round(sep_total_lakh, 4),
        "nov_total_cm_lakh": round(nov_total_lakh, 4),
        "per_order_error": po_err,
        "total_lakhs_error": lk_err,
        "apr_refund_per_order": round(float(apr["refund_inr"].mean()), 2),
        "nov_refund_per_order": round(float(nov["refund_inr"].mean()), 2),
        "per_order": per_order_steps,
        "total_lakhs": total_lakhs_steps,
    }


def build_fest50(df: pd.DataFrame) -> dict:
    """Compute ₹25 GMV histogram bins and existing-customer basket splitting summary."""
    sep = df[df["order_month_ist"] == "2026-09"]
    fest = df[df["coupon_code"] == "FEST50"]
    nov_fest_disc_lakh = float(
        df.loc[(df["order_month_ist"] == "2026-11") & (df["coupon_code"] == "FEST50"), "discount"].sum() / 1e5
    )

    existing_ids = set(df.loc[df["order_date_ist"] < "2026-10-01", "customer_id"].unique())
    fest_existing_ids = set(fest.loc[fest["customer_id"].isin(existing_ids), "customer_id"].unique())
    pct_existing = float(fest["customer_id"].isin(existing_ids).mean() * 100.0)

    ex_as = df[df["customer_id"].isin(fest_existing_ids) & df["order_month_ist"].isin(["2026-08", "2026-09"])]
    ex_on = df[df["customer_id"].isin(fest_existing_ids) & df["order_month_ist"].isin(["2026-10", "2026-11"])]

    # GMV bins: ₹50..₹900 step ₹25 (clipped at 899 so top bin captures >=875)
    edges = np.arange(50, 925, 25)
    sep_hist, _ = np.histogram(sep["gmv"].clip(upper=899.99), bins=edges)
    fest_hist, _ = np.histogram(fest["gmv"].clip(upper=899.99), bins=edges)
    sep_pct = sep_hist / len(sep) * 100.0
    fest_pct = fest_hist / len(fest) * 100.0

    bins = []
    for i in range(len(edges) - 1):
        b0, b1 = int(edges[i]), int(edges[i + 1])
        label = f"₹{b0}" if i < len(edges) - 2 else f"₹{b0}+"
        bins.append(
            {
                "bin_min": b0,
                "bin_max": b1,
                "bin_label": label,
                "in_bunch_zone": bool(b0 >= 275 and b0 < 350),
                "sep_pct": round(float(sep_pct[i]), 3),
                "fest50_pct": round(float(fest_pct[i]), 3),
            }
        )

    return {
        "bins": bins,
        "summary": {
            "total_orders": int(len(fest)),
            "existing_users": int(len(fest_existing_ids)),
            "existing_pct": round(pct_existing, 2),
            "existing_aov_aug_sep": round(float(ex_as["gmv"].mean()), 2),
            "existing_aov_oct_nov": round(float(ex_on["gmv"].mean()), 2),
            "existing_ord_per_cust_as": round(len(ex_as) / ex_as["customer_id"].nunique(), 2),
            "existing_ord_per_cust_on": round(len(ex_on) / ex_on["customer_id"].nunique(), 2),
            "sep_bunch_pct": round(float(((sep["gmv"] >= 299) & (sep["gmv"] <= 350)).mean() * 100.0), 2),
            "fest_bunch_pct": round(float(((fest["gmv"] >= 299) & (fest["gmv"] <= 350)).mean() * 100.0), 2),
            "nov_fest50_discount_lakh": round(nov_fest_disc_lakh, 2),
        },
    }


def build_v5_conversion(sessions: pd.DataFrame) -> dict:
    """Compute App v4.9 vs v5.0 conversion overall, by city, and by month (Sep-Nov)."""
    sn = sessions[(sessions["date_ist"] >= "2026-09-01") & (sessions["date_ist"] <= "2026-11-30")].copy()
    sn["month_ist"] = sn["date_ist"].str[:7]

    ov = sn.groupby("app_version")[["sessions", "orders_placed"]].sum()
    ov_49 = float(ov.loc[4.9, "orders_placed"] / ov.loc[4.9, "sessions"] * 100.0)
    ov_50 = float(ov.loc[5.0, "orders_placed"] / ov.loc[5.0, "sessions"] * 100.0)

    cv = sn.groupby(["city", "app_version"], as_index=False)[["sessions", "orders_placed"]].sum()
    cv["conv"] = cv["orders_placed"] / cv["sessions"] * 100.0
    c49 = cv[cv["app_version"] == 4.9].set_index("city")
    c50 = cv[cv["app_version"] == 5.0].set_index("city")
    city_df = pd.DataFrame(
        {
            "sessions_49": c49["sessions"],
            "sessions_50": c50["sessions"],
            "conv_49": c49["conv"],
            "conv_50": c50["conv"],
        }
    )
    city_df["diff_pp"] = city_df["conv_50"] - city_df["conv_49"]
    city_df["v50_share_pct"] = city_df["sessions_50"] / (city_df["sessions_49"] + city_df["sessions_50"]) * 100.0
    w_diff = float(np.average(city_df["diff_pp"], weights=city_df["sessions_50"]))

    by_city = []
    for city, r in city_df.sort_values("conv_49", ascending=False).iterrows():
        by_city.append(
            {
                "city": city,
                "tier": "Tier-1" if city in TIER_1_CITIES else "Tier-2",
                "sessions_49": int(r["sessions_49"]),
                "sessions_50": int(r["sessions_50"]),
                "v50_share_pct": round(float(r["v50_share_pct"]), 1),
                "conv_49": round(float(r["conv_49"]), 3),
                "conv_50": round(float(r["conv_50"]), 3),
                "diff_pp": round(float(r["diff_pp"]), 3),
            }
        )

    by_month = []
    for m in ["2026-09", "2026-10", "2026-11"]:
        sm = sn[sn["month_ist"] == m]
        m_ov = sm.groupby("app_version")[["sessions", "orders_placed"]].sum()
        mc = sm.groupby(["city", "app_version"], as_index=False)[["sessions", "orders_placed"]].sum()
        mc["conv"] = mc["orders_placed"] / mc["sessions"] * 100.0
        m49 = mc[mc["app_version"] == 4.9].set_index("city")
        m50 = mc[mc["app_version"] == 5.0].set_index("city")
        common_cities = m49.index.intersection(m50.index)
        mdiff = m50.loc[common_cities, "conv"] - m49.loc[common_cities, "conv"]
        mw = float(np.average(mdiff, weights=m50.loc[common_cities, "sessions"]))
        by_month.append(
            {
                "month_ist": m,
                "month_label": MONTH_LABEL[m],
                "conv_49": round(float(m_ov.loc[4.9, "orders_placed"] / m_ov.loc[4.9, "sessions"] * 100.0), 3),
                "conv_50": round(float(m_ov.loc[5.0, "orders_placed"] / m_ov.loc[5.0, "sessions"] * 100.0), 3),
                "weighted_diff_pp": round(mw, 3),
                "v50_share_pct": round(float(m_ov.loc[5.0, "sessions"] / m_ov["sessions"].sum() * 100.0), 1),
            }
        )

    # Monthly avg Tier-1 v4.9 sessions (for simulator)
    t1_v49_sess_mo = float(
        sn[(sn["app_version"] == 4.9) & (sn["city"].isin(TIER_1_CITIES))]["sessions"].sum() / 3.0
    )

    return {
        "overall": {
            "sessions_49": int(ov.loc[4.9, "sessions"]),
            "sessions_50": int(ov.loc[5.0, "sessions"]),
            "conv_49": round(ov_49, 3),
            "conv_50": round(ov_50, 3),
            "diff_pp": round(ov_50 - ov_49, 3),
            "weighted_within_city_diff_pp": round(w_diff, 3),
            "verdict": "better" if w_diff > 0 else "worse",
            "t1_v49_sessions_per_month": round(t1_v49_sess_mo),
        },
        "by_city": by_city,
        "by_month": by_month,
    }


def build_hyderabad_fraud(df: pd.DataFrame) -> dict:
    """Detect Hyderabad refund ring and aggregate monthly & top-rider totals (no PII)."""
    tmp = df.copy()
    tmp["has_refund"] = tmp["refund_inr"] > 0

    dev_stats = tmp.groupby("device_id").agg(
        n_accounts=("customer_id", "nunique"),
        refund_rate=("has_refund", "mean"),
    )
    ring_devices = set(
        dev_stats.index[(dev_stats["n_accounts"] >= 5) & (dev_stats["refund_rate"] > 0.50)]
    )

    rider_stats = (
        tmp.groupby("rider_id")
        .agg(
            store_id=("store_id", "first"),
            city=("city", "first"),
            orders=("order_id", "size"),
            refund_orders=("has_refund", "sum"),
            refund_rate=("has_refund", "mean"),
            refund_inr=("refund_inr", "sum"),
        )
        .reset_index()
    )
    ring_riders_df = rider_stats[
        (rider_stats["refund_rate"] > 0.20) & (rider_stats["refund_inr"] > 100_000)
    ].sort_values("rider_id")
    ring_riders = set(ring_riders_df["rider_id"].tolist())

    tmp["is_ring"] = tmp["device_id"].isin(ring_devices)
    n_accounts = int(tmp.loc[tmp["is_ring"], "customer_id"].nunique())
    ring_total_inr = float(tmp.loc[tmp["is_ring"], "refund_inr"].sum())
    all_total_inr = float(tmp["refund_inr"].sum())

    assert len(ring_riders) == 4, f"Expected 4 ring riders, got {len(ring_riders)}"
    assert n_accounts == 126, f"Expected 126 ring accounts, got {n_accounts}"
    assert round(ring_total_inr) == 2_064_098, f"Expected ₹2,064,098, got {ring_total_inr:.2f}"

    m_piv = (
        tmp.groupby(["order_month_ist", "is_ring"])["refund_inr"]
        .sum()
        .unstack(fill_value=0.0)
        / 1e5
    )
    monthly = []
    for m in sorted(m_piv.index):
        rl = float(m_piv.loc[m, True]) if True in m_piv.columns else 0.0
        ol = float(m_piv.loc[m, False]) if False in m_piv.columns else 0.0
        monthly.append(
            {
                "month_ist": m,
                "month_label": MONTH_LABEL[m],
                "ring_lakh": round(rl, 2),
                "other_lakh": round(ol, 2),
                "total_lakh": round(rl + ol, 2),
            }
        )

    top_riders = []
    for _, r in rider_stats.sort_values("refund_inr", ascending=False).head(12).iterrows():
        top_riders.append(
            {
                "rider_id": r["rider_id"],
                "store_id": r["store_id"],
                "city": r["city"],
                "orders": int(r["orders"]),
                "refund_orders": int(r["refund_orders"]),
                "refund_rate_pct": round(float(r["refund_rate"] * 100.0), 1),
                "refund_lakh": round(float(r["refund_inr"] / 1e5), 2),
                "is_ring": bool(r["rider_id"] in ring_riders),
            }
        )

    nov_ring_lakh = float(m_piv.loc["2026-11", True])
    return {
        "summary": {
            "rider_count": len(ring_riders),
            "rider_ids": sorted(ring_riders),
            "device_count": len(ring_devices),
            "account_count": n_accounts,
            "total_refund_inr": round(ring_total_inr),
            "total_refund_lakh": round(ring_total_inr / 1e5, 2),
            "share_of_all_refunds_pct": round(ring_total_inr / all_total_inr * 100.0, 1),
            "nov_ring_lakh": round(nov_ring_lakh, 2),
            "stores": ["H02", "H03"],
            "payment_method": "100% UPI",
            "reason": "100% item_missing",
        },
        "monthly": monthly,
        "top_riders": top_riders,
    }


def build_store_ops(df: pd.DataFrame, customers: pd.DataFrame, stores: pd.DataFrame) -> dict:
    """Build weekly late % for all 25 stores + benchmark + retention penalty."""
    nov = df[df["order_month_ist"] == "2026-11"]
    store_meta = []
    for _, s in stores.sort_values("store_id").iterrows():
        sid = s["store_id"]
        sub_nov = nov[nov["store_id"] == sid]
        wk = (
            df[df["store_id"] == sid]
            .groupby("order_week_start_ist")["is_late"]
            .mean()
            .sort_index()
        )
        gt25 = wk[wk > 0.25]
        first_gt25 = str(gt25.index[0]) if not gt25.empty else None
        store_meta.append(
            {
                "store_id": sid,
                "city": s["city"],
                "current_pickers": int(s["current_pickers"]),
                "area_sqft": int(s["area_sqft"]),
                "open_date": s["open_date"],
                "nov_orders": int(len(sub_nov)),
                "nov_late_pct": round(float(sub_nov["is_late"].mean() * 100.0), 2),
                "nov_avg_del_min": round(float(sub_nov["delivered_minutes"].mean()), 2),
                "nov_ord_per_day_per_picker": round(float((len(sub_nov) / 30.0) / s["current_pickers"]), 2),
                "first_week_gt25": first_gt25,
            }
        )
    # Sort dropdown so B03 is first, then by Nov late % desc.
    store_meta.sort(key=lambda x: x["nov_late_pct"], reverse=True)

    weekly_by_store = {}
    for sid in sorted(stores["store_id"].unique()):
        wk = (
            df[df["store_id"] == sid]
            .groupby("order_week_start_ist")
            .agg(orders=("order_id", "size"), late_rate=("is_late", "mean"), avg_del_min=("delivered_minutes", "mean"))
            .sort_index()
        )
        weekly_by_store[sid] = [
            {
                "week_start_ist": w,
                "orders": int(r["orders"]),
                "late_pct": round(float(r["late_rate"] * 100.0), 2),
                "avg_del_min": round(float(r["avg_del_min"]), 2),
            }
            for w, r in wk.iterrows()
        ]

    # Benchmark: all other 24 stores excluding B03
    wk_bench = (
        df[df["store_id"] != "B03"]
        .groupby("order_week_start_ist")
        .agg(orders=("order_id", "size"), late_rate=("is_late", "mean"), avg_del_min=("delivered_minutes", "mean"))
        .sort_index()
    )
    weekly_by_store["ALL_OTHER_24"] = [
        {
            "week_start_ist": w,
            "orders": int(r["orders"]),
            "late_pct": round(float(r["late_rate"] * 100.0), 2),
            "avg_del_min": round(float(r["avg_del_min"]), 2),
        }
        for w, r in wk_bench.iterrows()
    ]

    # Retention penalty (A5 cohort)
    sd = df.copy()
    sd["ts_utc"] = pd.to_datetime(sd["order_ts_utc"], utc=True)
    sd = sd.sort_values(["customer_id", "ts_utc"])
    sd["rank"] = sd.groupby("customer_id").cumcount() + 1
    first_o = sd[sd["rank"] == 1][["customer_id", "ts_utc", "order_date_ist", "is_late"]]
    first_o.columns = ["customer_id", "t1", "d1", "late1"]
    second_o = sd[sd["rank"] == 2][["customer_id", "ts_utc"]]
    second_o.columns = ["customer_id", "t2"]
    coh = (
        customers[customers["signup_date_ist"] >= "2026-04-01"]
        .merge(first_o, on="customer_id", how="inner")
        .merge(second_o, on="customer_id", how="left")
    )
    coh = coh[(coh["d1"] >= "2026-04-01") & (coh["d1"] <= "2026-08-31")].copy()
    coh["rep30"] = ((coh["t2"] - coh["t1"]).dt.total_seconds() / 3600.0).le(720.0).fillna(False)
    rep_on = float(coh.loc[~coh["late1"], "rep30"].mean() * 100.0)
    rep_late = float(coh.loc[coh["late1"], "rep30"].mean() * 100.0)

    # Excess rider payout in Nov
    b03_nov = nov[nov["store_id"] == "B03"]
    blr_oth = nov[(nov["city"] == "Bengaluru") & (nov["store_id"] != "B03")]
    b03_excess_min = float(b03_nov["delivered_minutes"].mean() - blr_oth["delivered_minutes"].mean())
    b03_nov_waste_lakh = float(len(b03_nov) * 1.50 * b03_excess_min / 1e5)

    sep_nb = df[(df["order_month_ist"] == "2026-09") & (df["store_id"] != "B03")]
    nov_nb = nov[nov["store_id"] != "B03"]
    nb_excess_min = float(nov_nb["delivered_minutes"].mean() - sep_nb["delivered_minutes"].mean())
    nb_nov_waste_lakh = float(len(nov_nb) * 1.50 * nb_excess_min / 1e5)

    return {
        "stores": store_meta,
        "weekly_by_store": weekly_by_store,
        "retention_penalty": {
            "ontime_repeat_pct": round(rep_on, 2),
            "late_repeat_pct": round(rep_late, 2),
            "diff_pp": round(rep_late - rep_on, 2),
            "ontime_n": int((~coh["late1"]).sum()),
            "late_n": int(coh["late1"].sum()),
        },
        "rider_waste_nov_lakh": {
            "b03": round(b03_nov_waste_lakh, 2),
            "other_24_oct_drift": round(nb_nov_waste_lakh, 2),
            "total": round(b03_nov_waste_lakh + nb_nov_waste_lakh, 2),
        },
    }


def build_marketing(df: pd.DataFrame, customers: pd.DataFrame, mkt: pd.DataFrame) -> dict:
    """Compute Oct CAC, non-fraud 90-day pre-Oct LTV, and influencer city × month CAC."""
    tmp = df.copy()
    tmp["has_refund"] = tmp["refund_inr"] > 0
    dev_stats = tmp.groupby("device_id").agg(n_acc=("customer_id", "nunique"), rr=("has_refund", "mean"))
    ring_devices = set(dev_stats.index[(dev_stats["n_acc"] >= 5) & (dev_stats["rr"] > 0.50)])

    oct_sp = mkt[(mkt["date_ist"] >= "2026-10-01") & (mkt["date_ist"] <= "2026-10-31")].groupby("channel")["spend_inr"].sum()
    oct_sg = customers[customers["signup_month_ist"] == "2026-10"].groupby("acquisition_channel").size()
    inf_monthly = mkt[mkt["channel"] == "influencer"].assign(m=lambda d: d["date_ist"].str[:7]).groupby("m")["spend_inr"].sum()

    # Non-fraud 90-day CM LTV for Apr-Jun cohorts
    nr_cust = customers[
        (~customers["device_id"].isin(ring_devices))
        & (customers["signup_month_ist"].isin(["2026-04", "2026-05", "2026-06"]))
    ][["customer_id", "acquisition_channel", "signup_ts_ist"]].copy()
    nr_cust["signup_dt"] = pd.to_datetime(nr_cust["signup_ts_ist"])

    ord_sub = df[df["customer_id"].isin(nr_cust["customer_id"])][
        ["customer_id", "order_ts_ist", "contribution_margin"]
    ].copy()
    ord_sub["order_dt"] = pd.to_datetime(ord_sub["order_ts_ist"])
    ord_m = ord_sub.merge(nr_cust[["customer_id", "signup_dt"]], on="customer_id", how="inner")
    ord_m["days"] = (ord_m["order_dt"] - ord_m["signup_dt"]).dt.total_seconds() / 86400.0
    ltv90_c = ord_m[ord_m["days"] <= 90.0].groupby("customer_id")["contribution_margin"].sum()
    nr_cust["ltv90"] = nr_cust["customer_id"].map(ltv90_c).fillna(0.0)
    ltv90_ch = nr_cust.groupby("acquisition_channel")["ltv90"].mean().to_dict()
    avg_ltv90 = float(np.mean([ltv90_ch["referral"], ltv90_ch["meta_ads"], ltv90_ch["google_ads"]]))

    paid_channels = ["referral", "meta_ads", "google_ads", "influencer"]
    channels = []
    for ch in paid_channels:
        sp = float(oct_sp.loc[ch])
        sg = int(oct_sg.loc[ch])
        cac = sp / sg
        ltv = float(ltv90_ch[ch]) if ch in ltv90_ch else None
        channels.append(
            {
                "channel": ch,
                "label": {"referral": "Referral", "meta_ads": "Meta Ads", "google_ads": "Google Ads", "influencer": "Influencer"}[ch],
                "oct_spend_lakh": round(sp / 1e5, 2),
                "oct_signups": sg,
                "oct_cac": round(cac, 2),
                "ltv_90d": round(ltv, 2) if ltv is not None else None,
                "benchmark_ltv_90d": round(avg_ltv90, 2),
                "cac_to_ltv_ratio": round(cac / (ltv if ltv is not None else avg_ltv90), 2),
            }
        )

    inf_sp = (
        mkt[mkt["channel"] == "influencer"]
        .assign(m=lambda d: d["date_ist"].str[:7])
        .pivot_table(index="city", columns="m", values="spend_inr", aggfunc="sum")
    )
    inf_sg = (
        customers[customers["acquisition_channel"] == "influencer"]
        .pivot_table(index="city", columns="signup_month_ist", values="customer_id", aggfunc="count")
    )
    inf_cac_tbl = inf_sp / inf_sg
    inf_city_month = []
    for city in sorted(inf_cac_tbl.index):
        inf_city_month.append(
            {
                "city": city,
                "tier": "Tier-1" if city in TIER_1_CITIES else "Tier-2",
                "sep_cac": round(float(inf_cac_tbl.loc[city, "2026-09"]), 0),
                "oct_cac": round(float(inf_cac_tbl.loc[city, "2026-10"]), 0),
                "nov_cac": round(float(inf_cac_tbl.loc[city, "2026-11"]), 0),
                "oct_spend_lakh": round(float(inf_sp.loc[city, "2026-10"] / 1e5), 2),
            }
        )

    return {
        "channels": channels,
        "influencer_city_month": inf_city_month,
        "inf_nov_spend_lakh": round(float(inf_monthly.loc["2026-11"] / 1e5), 2),
        "inf_avg_spend_lakh": round(float(inf_monthly.mean() / 1e5), 2),
        "avg_ltv_90d": round(avg_ltv90, 2),
    }


def build_answer_sheet() -> list[dict]:
    """Verified Page 1 answers matching `outputs/part_a_answers.md` verbatim."""
    return [
        {
            "id": "A1",
            "title": "Real Orders",
            "prompt": "Clean delivered orders between 1 Apr and 30 Nov 2026 (IST)",
            "answer": "473,660",
            "detail": "498,666 raw − 2,886 exact duplicates − 2,532 QA/S000 − 19,588 cancelled",
        },
        {
            "id": "A2",
            "title": "October Revenue",
            "prompt": "Total net revenue of clean delivered orders in Oct 2026 (IST)",
            "answer": "₹24,441,777",
            "detail": "Exact sum: ₹24,441,776.73 across 82,858 delivered orders (paise bug fixed)",
        },
        {
            "id": "A3",
            "title": "The Collapse",
            "prompt": "Average CM per delivered order: Sep 2026 · Nov 2026 (IST)",
            "answer": "₹18.13 · -₹69.92",
            "detail": "Net swing of -₹88.05 per order (driven -₹83.40 by FEST50 subsidy)",
        },
        {
            "id": "A4",
            "title": "Do They Come Back?",
            "prompt": "July 2026 new-order cohort size · 30-day repeat rate (≤720 hrs)",
            "answer": "7,297 · 71.50%",
            "detail": "5,217 of 7,297 customers reordered within 720 hours",
        },
        {
            "id": "A5",
            "title": "The Cost of Being Late",
            "prompt": "30-day repeat %: late first order · on-time first order (Apr–Aug)",
            "answer": "58.52% · 71.75%",
            "detail": "-13.22 pp retention penalty (n=1,179 late vs n=31,553 on-time)",
        },
        {
            "id": "A6",
            "title": "The Broken Store",
            "prompt": "Highest late share store in Nov 2026 · first IST week >25%",
            "answer": "B03 · 2026-09-07",
            "detail": "68.60% late in Nov; jumped 2.98% → 55.70% in Monday week 2026-09-07",
        },
        {
            "id": "A7",
            "title": "\"Just Noise\"? (Fraud Ring)",
            "prompt": "Colluding rider_ids · accounts · total ₹ refunded",
            "answer": "RD1598, RD6214, RD8567, RD9255 · 126 · ₹2,064,098",
            "detail": "9 shared devices at H02/H03 · 100% UPI · 100% item_missing (57.9% of all refunds)",
        },
        {
            "id": "A8",
            "title": "v5.0: Roll Back or Not?",
            "prompt": "Overall v4.9 · v5.0 · within-city weighted diff · verdict",
            "answer": "10.227% · 7.731% · +0.736 pp · better",
            "detail": "Classic Simpson's Paradox: v5.0 beats v4.9 in ALL 7 cities (+0.67 to +0.77 pp)",
        },
        {
            "id": "A9",
            "title": "Who Used FEST50?",
            "prompt": "% by existing customers · avg GMV Aug–Sep · Oct–Nov",
            "answer": "67.31% · ₹432.09 · ₹388.13",
            "detail": "64,802 of 96,277 orders from pre-Oct customers; AOV fell ~₹44 from basket splitting",
        },
        {
            "id": "A10",
            "title": "The Next Marketing Rupee",
            "prompt": "Oct CAC (google · meta · referral · influencer) · cheapest · costliest",
            "answer": "₹224.82 · ₹181.06 · ₹115.74 · ₹3,711.42 · referral · influencer",
            "detail": "Metro influencer bursts hit ₹5,197–₹5,735 CAC in Bengaluru/Delhi/Mumbai",
        },
    ]


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    print(f"Loading cleaned CSVs from {CLEANED_DIR}...")

    orders_del = pd.read_csv(CLEANED_DIR / "orders_delivered_clean.csv")
    customers = pd.read_csv(CLEANED_DIR / "customers_clean.csv")
    stores = pd.read_csv(CLEANED_DIR / "stores_clean.csv")
    mkt = pd.read_csv(CLEANED_DIR / "marketing_spend_clean.csv")
    sessions = pd.read_csv(CLEANED_DIR / "app_sessions_daily_clean.csv")
    recon = pd.read_csv(CLEANED_DIR / "monthly_reconciliation.csv")

    # Join non-PII attributes needed only for in-memory aggregation.
    df = orders_del.merge(stores[["store_id", "city"]], on="store_id", how="left").merge(
        customers[["customer_id", "acquisition_channel", "device_id"]],
        on="customer_id",
        how="left",
    )

    monthly_recon = [
        {
            "month_ist": r["month_ist"],
            "month_label": MONTH_LABEL[r["month_ist"]],
            "raw_rows": int(r["raw_rows"]),
            "raw_gmv_cr": round(float(r["raw_gmv_cr"]), 4),
            "paise_fixed_all_gmv_cr": round(float(r["paise_fixed_all_gmv_cr"]), 4),
            "clean_del_orders": int(r["clean_del_orders"]),
            "clean_del_gmv_cr": round(float(r["clean_del_gmv_cr"]), 4),
            "clean_del_net_rev_cr": round(float(r["clean_del_net_rev_cr"]), 4),
            "clean_del_cm_lakh": round(float(r["clean_del_cm_lakh"]), 2),
            "cm_per_order": round(float(r["cm_per_order"]), 2),
        }
        for _, r in recon.iterrows()
    ]

    waterfall = build_waterfall(df)
    fest50 = build_fest50(df)
    v5 = build_v5_conversion(sessions)
    fraud = build_hyderabad_fraud(df)
    store_ops = build_store_ops(df, customers, stores)
    marketing = build_marketing(df, customers, mkt)

    payload = {
        "meta": {
            "period": "Apr–Nov 2026 (IST)",
            "cities": sorted(stores["city"].unique().tolist()),
            "months": sorted(df["order_month_ist"].unique().tolist()),
            "channels": ["organic", "referral", "meta_ads", "google_ads", "influencer"],
            "total_clean_delivered": int(len(df)),
            "total_stores": int(len(stores)),
        },
        "monthly_reconciliation": monthly_recon,
        "monthly_city_channel": build_monthly_city_channel(df),
        "waterfall": waterfall,
        "fest50": fest50,
        "v5_conversion": v5,
        "hyderabad_fraud": fraud,
        "store_ops": store_ops,
        "marketing": marketing,
        "simulator_baseline": {
            "nov_cm_lakh": waterfall["nov_total_cm_lakh"],
            "nov_orders": waterfall["nov_orders"],
            "nov_fest50_discount_lakh": fest50["summary"]["nov_fest50_discount_lakh"],
            "nov_basket_split_loss_lakh": round(
                abs(waterfall["per_order"][2]["delta"]) * waterfall["nov_orders"] / 1e5, 2
            ),
            "nov_ring_refund_lakh": fraud["summary"]["nov_ring_lakh"],
            "monthly_t1_v49_sessions": v5["overall"]["t1_v49_sessions_per_month"],
            "v50_tier1_lift_pp": 0.72,
            "v50_healthy_cm_per_order": 20.0,
            "inf_nov_spend_lakh": marketing["inf_nov_spend_lakh"],
            "inf_avg_spend_lakh": marketing["inf_avg_spend_lakh"],
            "b03_nov_rider_waste_lakh": store_ops["rider_waste_nov_lakh"]["b03"],
            "nb_nov_rider_waste_lakh": store_ops["rider_waste_nov_lakh"]["other_24_oct_drift"],
        },
        "answer_sheet": build_answer_sheet(),
    }

    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    size_kb = OUT_PATH.stat().st_size / 1024.0

    # Safety check: guarantee zero PII keys slipped into output JSON.
    raw_text = OUT_PATH.read_text(encoding="utf-8")
    for forbidden in ["customer_id", "order_id", "device_id", "pincode", "C100", "OD05", "DV"]:
        if forbidden in raw_text:
            raise ValueError(f"Potential PII token '{forbidden}' detected in exported JSON!")

    print(f"Exported aggregated non-PII JSON -> {OUT_PATH} ({size_kb:.1f} KB)")
    print(f"  Per-order waterfall error : ₹{waterfall['per_order_error']:.10f}")
    print(f"  Total ₹L waterfall error  : ₹{waterfall['total_lakhs_error']:.10f}")
    print(f"  Ring check                : {fraud['summary']['rider_count']} riders, "
          f"{fraud['summary']['account_count']} accts, ₹{fraud['summary']['total_refund_inr']:,}")


if __name__ == "__main__":
    main()
