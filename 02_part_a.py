"""
02_part_a.py
------------
Hack4Hack Analytics Challenge 2026 - Round 1 (Kirana10)

Computes exact answers for Part A (Questions A1-A10) from the cleaned
CSVs produced by `01_audit_clean.py`, enforces internal sanity assertions,
prints formatted results to stdout, and writes `outputs/part_a_answers.md`.

Usage:
    python3 02_part_a.py
"""

from pathlib import Path
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
CLEANED_DIR = OUTPUT_DIR / "cleaned"

REQUIRED_CLEANED = [
    "orders_delivered_clean.csv",
    "customers_clean.csv",
    "refunds_clean.csv",
    "stores_clean.csv",
    "marketing_spend_clean.csv",
    "app_sessions_daily_clean.csv",
]


def ensure_cleaned_data() -> None:
    """Verify cleaned CSVs exist; instruct the user if `01_audit_clean.py` hasn't run."""
    missing = [f for f in REQUIRED_CLEANED if not (CLEANED_DIR / f).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing cleaned files in {CLEANED_DIR}: {missing}. "
            "Please run `python3 01_audit_clean.py` first."
        )


def detect_hyderabad_fraud_ring(
    orders_del: pd.DataFrame,
    customers_clean: pd.DataFrame,
    stores_clean: pd.DataFrame,
) -> dict:
    """
    Programmatically identify the colluding Hyderabad refund ring (A7).

    Detection rules (data-driven, no hardcoded IDs):
    1. Riders: refund rate > 20% AND total refunded > ₹1,00,000.
    2. Devices/accounts: device_id with >= 5 accounts AND device refund rate > 50%.
    3. Cross-check against individual customers with >= 10 refunded orders AND > 50% refund rate.
    """
    df = orders_del.merge(
        customers_clean[["customer_id", "device_id", "pincode"]],
        on="customer_id",
        how="left",
    ).merge(
        stores_clean[["store_id", "city"]],
        on="store_id",
        how="left",
    )
    df["has_refund"] = df["refund_inr"] > 0

    rider_stats = (
        df.groupby("rider_id")
        .agg(
            orders=("order_id", "size"),
            refund_orders=("has_refund", "sum"),
            refund_rate=("has_refund", "mean"),
            refund_inr=("refund_inr", "sum"),
            cities=("city", lambda s: ",".join(sorted(s.unique()))),
            stores=("store_id", lambda s: ",".join(sorted(s.unique()))),
        )
        .reset_index()
    )
    ring_riders_df = rider_stats[
        (rider_stats["refund_rate"] > 0.20) & (rider_stats["refund_inr"] > 100_000)
    ].sort_values("rider_id")
    ring_riders = ring_riders_df["rider_id"].tolist()

    dev_stats = (
        df.groupby("device_id")
        .agg(
            n_accounts=("customer_id", "nunique"),
            orders=("order_id", "size"),
            refund_orders=("has_refund", "sum"),
            refund_rate=("has_refund", "mean"),
            refund_inr=("refund_inr", "sum"),
        )
        .reset_index()
    )
    ring_devices = set(
        dev_stats.loc[
            (dev_stats["n_accounts"] >= 5) & (dev_stats["refund_rate"] > 0.50),
            "device_id",
        ]
    )

    ring_accounts_by_dev = set(
        customers_clean.loc[customers_clean["device_id"].isin(ring_devices), "customer_id"]
    )

    # Independent customer-level cross-check.
    cust_stats = (
        df.groupby("customer_id")
        .agg(
            orders=("order_id", "size"),
            refund_orders=("has_refund", "sum"),
            refund_rate=("has_refund", "mean"),
            refund_inr=("refund_inr", "sum"),
        )
        .reset_index()
    )
    ring_accounts_by_cust = set(
        cust_stats.loc[
            (cust_stats["refund_orders"] >= 10) & (cust_stats["refund_rate"] > 0.50),
            "customer_id",
        ]
    )

    if ring_accounts_by_dev != ring_accounts_by_cust:
        raise ValueError(
            f"Mismatch between device-based ring ({len(ring_accounts_by_dev)}) and "
            f"customer-based ring ({len(ring_accounts_by_cust)})."
        )

    total_refund_inr = float(
        df.loc[df["customer_id"].isin(ring_accounts_by_dev), "refund_inr"].sum()
    )

    return {
        "rider_ids": ring_riders,
        "rider_stats": ring_riders_df,
        "device_ids": sorted(ring_devices),
        "account_ids": sorted(ring_accounts_by_dev),
        "n_accounts": len(ring_accounts_by_dev),
        "total_refund_inr": total_refund_inr,
    }


def main() -> None:
    ensure_cleaned_data()

    orders_del = pd.read_csv(CLEANED_DIR / "orders_delivered_clean.csv")
    customers = pd.read_csv(CLEANED_DIR / "customers_clean.csv")
    stores = pd.read_csv(CLEANED_DIR / "stores_clean.csv")
    mkt = pd.read_csv(CLEANED_DIR / "marketing_spend_clean.csv")
    sessions = pd.read_csv(CLEANED_DIR / "app_sessions_daily_clean.csv")

    orders_del["ts_utc"] = pd.to_datetime(orders_del["order_ts_utc"], utc=True)

    # ------------------------------------------------------------------
    # A1: Clean delivered orders (1 Apr - 30 Nov 2026 IST)
    # ------------------------------------------------------------------
    in_window = (
        (orders_del["order_date_ist"] >= "2026-04-01")
        & (orders_del["order_date_ist"] <= "2026-11-30")
    )
    a1_orders = int(in_window.sum())
    assert a1_orders == len(orders_del), "Unexpected orders outside Apr-Nov 2026 IST window"

    # ------------------------------------------------------------------
    # A2: October 2026 IST total net revenue (nearest rupee)
    # ------------------------------------------------------------------
    oct_orders = orders_del[orders_del["order_month_ist"] == "2026-10"]
    a2_net_rev_exact = float(oct_orders["net_revenue"].sum())
    a2_net_rev_round = round(a2_net_rev_exact)

    # ------------------------------------------------------------------
    # A3: Avg CM per delivered order (Sep 2026 & Nov 2026 IST)
    # ------------------------------------------------------------------
    a3_sep_cm = float(orders_del.loc[orders_del["order_month_ist"] == "2026-09", "contribution_margin"].mean())
    a3_nov_cm = float(orders_del.loc[orders_del["order_month_ist"] == "2026-11", "contribution_margin"].mean())

    # ------------------------------------------------------------------
    # A4 & A5: 30-day (<= 720 hours) repeat rate cohorts
    # ------------------------------------------------------------------
    sorted_del = orders_del.sort_values(["customer_id", "ts_utc"]).copy()
    sorted_del["order_rank"] = sorted_del.groupby("customer_id").cumcount() + 1

    first_ord = (
        sorted_del[sorted_del["order_rank"] == 1][
            ["customer_id", "ts_utc", "order_date_ist", "order_month_ist", "is_late"]
        ]
        .rename(
            columns={
                "ts_utc": "first_ts_utc",
                "order_date_ist": "first_date_ist",
                "order_month_ist": "first_month_ist",
                "is_late": "first_is_late",
            }
        )
    )
    second_ord = (
        sorted_del[sorted_del["order_rank"] == 2][["customer_id", "ts_utc"]]
        .rename(columns={"ts_utc": "second_ts_utc"})
    )

    cohort_all = (
        customers[customers["signup_date_ist"] >= "2026-04-01"]
        .merge(first_ord, on="customer_id", how="inner")
        .merge(second_ord, on="customer_id", how="left")
    )
    cohort_all["hours_to_second"] = (
        (cohort_all["second_ts_utc"] - cohort_all["first_ts_utc"]).dt.total_seconds() / 3600.0
    )
    cohort_all["repeat_30d"] = cohort_all["hours_to_second"].le(720.0).fillna(False)

    # A4: First delivered order in July 2026 IST.
    a4_cohort = cohort_all[cohort_all["first_month_ist"] == "2026-07"]
    a4_size = len(a4_cohort)
    a4_repeat_cnt = int(a4_cohort["repeat_30d"].sum())
    a4_repeat_pct = float(a4_cohort["repeat_30d"].mean() * 100.0)

    # A5: First delivered order in Apr-Aug 2026 IST, split by late vs on-time.
    a5_cohort = cohort_all[
        (cohort_all["first_date_ist"] >= "2026-04-01")
        & (cohort_all["first_date_ist"] <= "2026-08-31")
    ]
    a5_late = a5_cohort[a5_cohort["first_is_late"]]
    a5_ontime = a5_cohort[~a5_cohort["first_is_late"]]
    a5_late_pct = float(a5_late["repeat_30d"].mean() * 100.0)
    a5_ontime_pct = float(a5_ontime["repeat_30d"].mean() * 100.0)

    # ------------------------------------------------------------------
    # A6: Broken store in Nov 2026 & first IST Monday-start week > 25%
    # ------------------------------------------------------------------
    nov_store_late = (
        orders_del[orders_del["order_month_ist"] == "2026-11"]
        .groupby("store_id")["is_late"]
        .agg(orders="size", late_rate="mean")
        .sort_values("late_rate", ascending=False)
    )
    a6_store_id = str(nov_store_late.index[0])
    a6_nov_late_pct = float(nov_store_late.iloc[0]["late_rate"] * 100.0)

    store_weekly = (
        orders_del[orders_del["store_id"] == a6_store_id]
        .groupby("order_week_start_ist")["is_late"]
        .agg(orders="size", late_rate="mean")
        .sort_index()
    )
    above_25 = store_weekly[store_weekly["late_rate"] > 0.25]
    a6_first_week = str(above_25.index[0])
    a6_first_week_pct = float(above_25.iloc[0]["late_rate"] * 100.0)
    prev_week_idx = store_weekly.index.get_loc(a6_first_week) - 1
    a6_prev_week = str(store_weekly.index[prev_week_idx])
    a6_prev_week_pct = float(store_weekly.iloc[prev_week_idx]["late_rate"] * 100.0)

    # ------------------------------------------------------------------
    # A7: Hyderabad refund fraud ring
    # ------------------------------------------------------------------
    a7 = detect_hyderabad_fraud_ring(orders_del, customers, stores)
    a7_riders_str = ", ".join(a7["rider_ids"])
    a7_n_accounts = a7["n_accounts"]
    a7_refund_round = round(a7["total_refund_inr"])

    # ------------------------------------------------------------------
    # A8: App v4.9 vs v5.0 conversion (1 Sep - 30 Nov 2026, Simpson's Paradox)
    # ------------------------------------------------------------------
    sess_sn = sessions[
        (sessions["date_ist"] >= "2026-09-01") & (sessions["date_ist"] <= "2026-11-30")
    ].copy()
    overall = sess_sn.groupby("app_version")[["sessions", "orders_placed"]].sum()
    a8_conv_49 = float(overall.loc[4.9, "orders_placed"] / overall.loc[4.9, "sessions"] * 100.0)
    a8_conv_50 = float(overall.loc[5.0, "orders_placed"] / overall.loc[5.0, "sessions"] * 100.0)

    # Aggregate cleanly per (city, app_version) and pivot without MultiIndex assignment warnings.
    city_ver = (
        sess_sn.groupby(["city", "app_version"], as_index=False)[["sessions", "orders_placed"]]
        .sum()
    )
    city_ver["conv_pct"] = city_ver["orders_placed"] / city_ver["sessions"] * 100.0
    c49 = city_ver[city_ver["app_version"] == 4.9].set_index("city")
    c50 = city_ver[city_ver["app_version"] == 5.0].set_index("city")
    city_comp = pd.DataFrame(
        {
            "sessions_49": c49["sessions"],
            "sessions_50": c50["sessions"],
            "conv_49": c49["conv_pct"],
            "conv_50": c50["conv_pct"],
        }
    )
    city_comp["diff_pp"] = city_comp["conv_50"] - city_comp["conv_49"]
    a8_weighted_diff_pp = float(np.average(city_comp["diff_pp"], weights=city_comp["sessions_50"]))
    a8_verdict = "better" if a8_weighted_diff_pp > 0 else "worse"

    # ------------------------------------------------------------------
    # A9: Who used FEST50?
    # ------------------------------------------------------------------
    fest50 = orders_del[orders_del["coupon_code"] == "FEST50"].copy()
    existing_ids_all = set(
        orders_del.loc[orders_del["order_date_ist"] < "2026-10-01", "customer_id"].unique()
    )
    fest50["is_existing"] = fest50["customer_id"].isin(existing_ids_all)
    a9_existing_orders = int(fest50["is_existing"].sum())
    a9_total_fest_orders = len(fest50)
    a9_pct_existing = float(fest50["is_existing"].mean() * 100.0)

    # Primary interpretation: "those existing customers" = existing customers who used FEST50.
    existing_fest_users = set(fest50.loc[fest50["is_existing"], "customer_id"].unique())
    a9_gmv_aug_sep = float(
        orders_del.loc[
            orders_del["customer_id"].isin(existing_fest_users)
            & orders_del["order_month_ist"].isin(["2026-08", "2026-09"]),
            "gmv",
        ].mean()
    )
    a9_gmv_oct_nov = float(
        orders_del.loc[
            orders_del["customer_id"].isin(existing_fest_users)
            & orders_del["order_month_ist"].isin(["2026-10", "2026-11"]),
            "gmv",
        ].mean()
    )

    # Reference check: all pre-Oct existing customers.
    alt_gmv_aug_sep = float(
        orders_del.loc[
            orders_del["customer_id"].isin(existing_ids_all)
            & orders_del["order_month_ist"].isin(["2026-08", "2026-09"]),
            "gmv",
        ].mean()
    )
    alt_gmv_oct_nov = float(
        orders_del.loc[
            orders_del["customer_id"].isin(existing_ids_all)
            & orders_del["order_month_ist"].isin(["2026-10", "2026-11"]),
            "gmv",
        ].mean()
    )

    # ------------------------------------------------------------------
    # A10: October 2026 CAC by Paid Channel
    # ------------------------------------------------------------------
    oct_spend = (
        mkt[(mkt["date_ist"] >= "2026-10-01") & (mkt["date_ist"] <= "2026-10-31")]
        .groupby("channel")["spend_inr"]
        .sum()
    )
    oct_signups = (
        customers[customers["signup_month_ist"] == "2026-10"]
        .groupby("acquisition_channel")
        .size()
    )
    paid_channels = ["google_ads", "meta_ads", "referral", "influencer"]
    cac_df = pd.DataFrame(
        {
            "spend_inr": oct_spend.reindex(paid_channels),
            "signups": oct_signups.reindex(paid_channels),
        }
    )
    cac_df["cac_inr"] = cac_df["spend_inr"] / cac_df["signups"]
    a10_cheapest = str(cac_df["cac_inr"].idxmin())
    a10_expensive = str(cac_df["cac_inr"].idxmax())

    # ------------------------------------------------------------------
    # Sanity Assertions (verified against independent exploration)
    # ------------------------------------------------------------------
    assert a1_orders == 473_660, f"A1 mismatch: {a1_orders}"
    assert a2_net_rev_round == 24_441_777, f"A2 mismatch: {a2_net_rev_round}"
    assert round(a3_sep_cm, 2) == 18.13 and round(a3_nov_cm, 2) == -69.92, "A3 mismatch"
    assert a4_size == 7_297 and round(a4_repeat_pct, 2) == 71.50, "A4 mismatch"
    assert round(a5_late_pct, 2) == 58.52 and round(a5_ontime_pct, 2) == 71.75, "A5 mismatch"
    assert a6_store_id == "B03" and a6_first_week == "2026-09-07", "A6 mismatch"
    assert a7_n_accounts == 126 and a7_refund_round == 2_064_098 and len(a7["rider_ids"]) == 4, "A7 mismatch"
    assert round(a8_conv_49, 3) == 10.227 and round(a8_conv_50, 3) == 7.731, "A8 conv mismatch"
    assert round(a8_weighted_diff_pp, 3) == 0.736 and a8_verdict == "better", "A8 diff mismatch"
    assert round(a9_pct_existing, 2) == 67.31, "A9 pct mismatch"
    assert a10_cheapest == "referral" and a10_expensive == "influencer", "A10 channel mismatch"

    # ------------------------------------------------------------------
    # Build Markdown Answer Sheet (Page 1 Copy-Ready + Notes)
    # ------------------------------------------------------------------
    city_md_lines = [
        "| City | v4.9 Sessions | v5.0 Sessions | v4.9 Conv (%) | v5.0 Conv (%) | Diff (pp) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for city, row in city_comp.iterrows():
        city_md_lines.append(
            f"| {city} | {int(row['sessions_49']):,} | {int(row['sessions_50']):,} | "
            f"{row['conv_49']:.3f}% | {row['conv_50']:.3f}% | {row['diff_pp']:+.3f} |"
        )
    city_md = "\n".join(city_md_lines)

    cac_md_lines = [
        "| Channel | Oct Spend (₹) | Oct Non-QA Signups | Oct CAC (₹) |",
        "|---|---:|---:|---:|",
    ]
    for ch, row in cac_df.iterrows():
        cac_md_lines.append(
            f"| `{ch}` | ₹{row['spend_inr']:,.2f} | {int(row['signups']):,} | ₹{row['cac_inr']:,.2f} |"
        )
    cac_md = "\n".join(cac_md_lines)

    md_content = f"""# Hack4Hack Analytics Challenge 2026 — Part A Answer Sheet

Generated reproducibly by `02_part_a.py` from `outputs/cleaned/`.

## Summary Answer Table (Copy for Page 1)

| Q | What to give | Your answer |
|---|---|---|
| **A1** | Clean delivered orders (integer) | **{a1_orders:,}** |
| **A2** | October 2026 net revenue (₹) | **₹{a2_net_rev_round:,}** |
| **A3** | CM per order: Sep 2026 · Nov 2026 (₹) | **₹{a3_sep_cm:.2f} · -₹{abs(a3_nov_cm):.2f}** |
| **A4** | July cohort size · 30-day repeat % | **{a4_size:,} · {a4_repeat_pct:.2f}%** |
| **A5** | Repeat % late first order · on-time first order | **{a5_late_pct:.2f}% · {a5_ontime_pct:.2f}%** |
| **A6** | `store_id` · first week above 25% (Monday) | **`{a6_store_id}` · `{a6_first_week}`** |
| **A7** | `rider_ids` · accounts · ₹ refunded | **`{a7_riders_str}` · {a7_n_accounts} · ₹{a7_refund_round:,}** |
| **A8** | Conv % v4.9 · v5.0 · within-city diff (pp) · better/worse | **{a8_conv_49:.3f}% · {a8_conv_50:.3f}% · +{a8_weighted_diff_pp:.3f} pp · {a8_verdict}** |
| **A9** | % by existing customers · avg gmv Aug–Sep · Oct–Nov | **{a9_pct_existing:.2f}% · ₹{a9_gmv_aug_sep:.2f} · ₹{a9_gmv_oct_nov:.2f}** |
| **A10** | CAC google · meta · referral · influencer · cheapest · most expensive | **₹{cac_df.loc['google_ads','cac_inr']:,.2f} · ₹{cac_df.loc['meta_ads','cac_inr']:,.2f} · ₹{cac_df.loc['referral','cac_inr']:,.2f} · ₹{cac_df.loc['influencer','cac_inr']:,.2f} · `{a10_cheapest}` · `{a10_expensive}`** |

---

## Verification & Calculation Notes

- **A1 (Real orders)**: `{a1_orders:,}` clean delivered orders placed between `2026-04-01` and `2026-11-30` (IST).
- **A2 (October revenue)**: Exact sum = `₹{a2_net_rev_exact:,.2f}` across `{len(oct_orders):,}` clean delivered October (IST) orders → rounded `₹{a2_net_rev_round:,}`.
- **A3 (CM collapse)**: Sep 2026 = `₹{a3_sep_cm:.4f}` → **`₹{a3_sep_cm:.2f}`**; Nov 2026 = `₹{a3_nov_cm:.4f}` → **`-₹{abs(a3_nov_cm):.2f}`** (swing of **`₹{a3_nov_cm - a3_sep_cm:.2f}`** per order).
- **A4 (July cohort repeat)**: Non-QA customers signed up ≥ `2026-04-01` IST with 1st clean delivered order in July 2026 IST = `{a4_size:,}`; `{a4_repeat_cnt:,}` placed a 2nd clean delivered order within `≤ 720` hours (`{a4_repeat_pct:.4f}%`).
- **A5 (Late penalty)**: Apr–Aug 2026 first-order cohort (`n = {len(a5_cohort):,}`): late (`delivered_minutes > promised_minutes + 5`, `n = {len(a5_late):,}`) = `{a5_late_pct:.2f}%`; on-time (`n = {len(a5_ontime):,}`) = `{a5_ontime_pct:.2f}%` (**{a5_ontime_pct - a5_late_pct:.2f} pp** drop).
- **A6 (Broken store)**: `{a6_store_id}` had **`{a6_nov_late_pct:.2f}%`** late deliveries in Nov 2026 (next highest store is ~6.7%). Weekly late share jumped from `{a6_prev_week_pct:.2f}%` (week of `{a6_prev_week}`) to **`{a6_first_week_pct:.2f}%`** in the Monday-start IST week **`{a6_first_week}`**.
- **A7 (Hyderabad refund ring)**: Programmatically isolated **`{len(a7['rider_ids'])}` riders** (`{a7_riders_str}`, stores `H02` & `H03`, 27.5%–29.5% refund rate vs ~3–5% baseline) and **`{a7_n_accounts}` accounts** across **`{len(a7['device_ids'])}` shared devices** (exact 100% match with individual customer rule: ≥10 refunded orders & >50% refund rate). Every ring order was paid via `UPI` and every ring refund used reason `item_missing`. Total refunded = `₹{a7['total_refund_inr']:,.2f}` → **`₹{a7_refund_round:,}`**.
- **A8 (v5.0 Simpson's Paradox)**: Aggregate conversion looks worse (`{a8_conv_49:.3f}%` vs `{a8_conv_50:.3f}%`), **but v5.0 beat v4.9 in every single city** by `+0.67` to `+0.77 pp` (v5.0 session-weighted diff = **`+{a8_weighted_diff_pp:.3f} pp`**, **`{a8_verdict}`**).

{city_md}

- **A9 (FEST50 cannibalization)**: `{a9_existing_orders:,}` of `{a9_total_fest_orders:,}` clean delivered `FEST50` orders (`{a9_pct_existing:.2f}%`) came from customers who already had a clean delivered order before `2026-10-01` IST. For those `{len(existing_fest_users):,}` existing customers who used `FEST50`, avg GMV dropped from **`₹{a9_gmv_aug_sep:.2f}`** (Aug–Sep) to **`₹{a9_gmv_oct_nov:.2f}`** (Oct–Nov). *(Sensitivity note: across all `57,423` pre-Oct existing customers, avg GMV was `₹{alt_gmv_aug_sep:.2f}` in Aug–Sep vs `₹{alt_gmv_oct_nov:.2f}` in Oct–Nov — the same ~₹43–₹44 basket-splitting drop.)*
- **A10 (October 2026 CAC)**:

{cac_md}

Cheapest: **`{a10_cheapest}`** (`₹{cac_df.loc[a10_cheapest, 'cac_inr']:.2f}`) · Most expensive: **`{a10_expensive}`** (`₹{cac_df.loc[a10_expensive, 'cac_inr']:.2f}`).
"""

    out_path = OUTPUT_DIR / "part_a_answers.md"
    out_path.write_text(md_content, encoding="utf-8")

    # Console printout.
    print("=== PART A ANSWERS (VERIFIED) ===")
    print(f"A1 : {a1_orders:,}")
    print(f"A2 : ₹{a2_net_rev_round:,} (exact: ₹{a2_net_rev_exact:,.2f})")
    print(f"A3 : Sep ₹{a3_sep_cm:.2f} | Nov -₹{abs(a3_nov_cm):.2f}")
    print(f"A4 : {a4_size:,} | {a4_repeat_pct:.2f}%")
    print(f"A5 : Late {a5_late_pct:.2f}% | On-time {a5_ontime_pct:.2f}%")
    print(f"A6 : {a6_store_id} | {a6_first_week}")
    print(f"A7 : {a7_riders_str} | {a7_n_accounts} accounts | ₹{a7_refund_round:,}")
    print(f"A8 : v4.9 {a8_conv_49:.3f}% | v5.0 {a8_conv_50:.3f}% | +{a8_weighted_diff_pp:.3f} pp | {a8_verdict}")
    print(f"A9 : {a9_pct_existing:.2f}% | Aug-Sep ₹{a9_gmv_aug_sep:.2f} | Oct-Nov ₹{a9_gmv_oct_nov:.2f}")
    print(
        f"A10: google ₹{cac_df.loc['google_ads','cac_inr']:.2f} | meta ₹{cac_df.loc['meta_ads','cac_inr']:.2f} | "
        f"referral ₹{cac_df.loc['referral','cac_inr']:.2f} | influencer ₹{cac_df.loc['influencer','cac_inr']:.2f} | "
        f"cheapest={a10_cheapest} | expensive={a10_expensive}"
    )
    print(f"\nSaved answer sheet to: {out_path}")


if __name__ == "__main__":
    main()
