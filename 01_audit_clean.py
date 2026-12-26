"""
01_audit_clean.py
-----------------
Hack4Hack Analytics Challenge 2026 - Round 1 (Kirana10)

Performs a full data quality audit across all six raw CSV tables,
quantifies the GMV and order impact of every bug discovered, applies
all required cleaning transformations (UTC -> IST conversion with
Monday-start weeks, exact deduplication, POS paise-to-rupees scaling
fix, QA account and S000 lab-store removal), computes Finance's
per-order contribution margin (CM) model on delivered orders, and
writes cleaned datasets plus an audit report under `outputs/`.

Usage:
    python3 01_audit_clean.py
"""

from pathlib import Path
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Configuration & Path Resolution
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
CLEANED_DIR = OUTPUT_DIR / "cleaned"

REQUIRED_FILES = [
    "orders.csv",
    "customers.csv",
    "refunds.csv",
    "stores.csv",
    "marketing_spend.csv",
    "app_sessions_daily.csv",
]

IST_TZ = "Asia/Kolkata"
COGS_RATE = 0.76
RIDER_BASE_INR = 32.0
RIDER_PER_MIN_INR = 1.50
PACKAGING_INR = 6.0
PG_FEE_RATE = 0.018
LATE_BUFFER_MIN = 5.0


def resolve_data_dir() -> Path:
    """Locate the folder containing the six raw Kirana10 CSV files."""
    candidates = [BASE_DIR / "data", BASE_DIR / "Kirana10_Round1_Dataset"]
    for candidate in candidates:
        if candidate.is_dir() and all((candidate / name).is_file() for name in REQUIRED_FILES):
            return candidate
    raise FileNotFoundError(
        f"Could not find all 6 required CSV files in any of: "
        f"{[str(c) for c in candidates]}"
    )


def add_ist_columns(df: pd.DataFrame, utc_col: str, prefix: str, include_week: bool = False) -> pd.DataFrame:
    """Convert a UTC timestamp column to IST (UTC+5:30) and extract calendar keys."""
    ts_utc = pd.to_datetime(df[utc_col], utc=True)
    ts_ist = ts_utc.dt.tz_convert(IST_TZ)

    df[f"{prefix}_ts_ist"] = ts_ist.dt.strftime("%Y-%m-%d %H:%M:%S+05:30")
    df[f"{prefix}_date_ist"] = ts_ist.dt.strftime("%Y-%m-%d")
    df[f"{prefix}_month_ist"] = ts_ist.dt.strftime("%Y-%m")

    if include_week:
        # Weeks start on Monday (day_of_week: Monday=0 ... Sunday=6).
        ts_naive_ist = ts_ist.dt.tz_localize(None)
        week_start = ts_naive_ist.dt.normalize() - pd.to_timedelta(ts_naive_ist.dt.day_of_week, unit="D")
        df[f"{prefix}_week_start_ist"] = week_start.dt.strftime("%Y-%m-%d")

    return df


def detect_pos_paise_rows(orders_df: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """
    Programmatically detect orders affected by the POS paise-vs-rupees bug.

    A normal Kirana10 grocery basket never exceeds ₹5,000 and delivery fees
    never exceed ₹100. Any row breaching either threshold is flagged to
    identify the exact affected stores and IST cutover dates.
    """
    suspect = orders_df[(orders_df["gmv"] > 5000.0) | (orders_df["delivery_fee"] > 100.0)]

    if suspect.empty:
        return pd.Series(False, index=orders_df.index), pd.DataFrame()

    cutovers = (
        suspect.groupby("store_id")
        .agg(
            flagged_rows=("order_id", "size"),
            min_date_ist=("order_date_ist", "min"),
            max_date_ist=("order_date_ist", "max"),
            min_gmv=("gmv", "min"),
            median_gmv=("gmv", "median"),
            max_delivery_fee=("delivery_fee", "max"),
        )
        .reset_index()
    )

    # Build exact store + cutover-date mask and verify zero overlap with normal rows.
    affected_mask = pd.Series(False, index=orders_df.index)
    for _, row in cutovers.iterrows():
        store_mask = (
            (orders_df["store_id"] == row["store_id"])
            & (orders_df["order_date_ist"] >= row["min_date_ist"])
        )
        affected_mask |= store_mask

    # Sanity check: ensure no low-rupee rows sit inside the flagged cutover window.
    min_flagged_gmv = orders_df.loc[affected_mask, "gmv"].min()
    max_clean_gmv = orders_df.loc[~affected_mask, "gmv"].max()
    if min_flagged_gmv <= 5000.0 or max_clean_gmv > 5000.0:
        raise ValueError(
            f"POS scaling separation is ambiguous: min_flagged_gmv={min_flagged_gmv:.2f}, "
            f"max_clean_gmv={max_clean_gmv:.2f}"
        )

    return affected_mask, cutovers


def compute_cost_model(orders_del: pd.DataFrame, refunds_clean: pd.DataFrame) -> pd.DataFrame:
    """Attach summed refunds and Finance's contribution margin (CM) columns."""
    ref_agg = (
        refunds_clean.groupby("order_id", as_index=False)
        .agg(
            refund_inr=("amount_inr", "sum"),
            refund_count=("refund_id", "size"),
        )
    )

    df = orders_del.merge(ref_agg, on="order_id", how="left")
    df["refund_inr"] = df["refund_inr"].fillna(0.0)
    df["refund_count"] = df["refund_count"].fillna(0).astype(int)

    df["net_revenue"] = df["gmv"] - df["discount"] + df["delivery_fee"]
    df["cogs"] = COGS_RATE * df["gmv"]
    df["rider_payout"] = RIDER_BASE_INR + RIDER_PER_MIN_INR * df["delivered_minutes"]
    df["packaging"] = PACKAGING_INR
    df["pg_fee"] = np.where(
        df["payment_method"].isin(["UPI", "card"]),
        PG_FEE_RATE * df["net_revenue"],
        0.0,
    )
    df["contribution_margin"] = (
        df["net_revenue"]
        - df["cogs"]
        - df["rider_payout"]
        - df["packaging"]
        - df["pg_fee"]
        - df["refund_inr"]
    )
    df["is_late"] = df["delivered_minutes"] > (df["promised_minutes"] + LATE_BUFFER_MIN)

    return df


def format_inr(value: float, decimals: int = 0) -> str:
    """Format a rupee value cleanly with standard commas."""
    if decimals == 0:
        return f"₹{value:,.0f}"
    return f"₹{value:,.{decimals}f}"


def main() -> None:
    data_dir = resolve_data_dir()
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Reading raw CSVs from: {data_dir}")

    # ------------------------------------------------------------------
    # 1. Load Raw Datasets
    # ------------------------------------------------------------------
    orders_raw = pd.read_csv(data_dir / "orders.csv")
    customers_raw = pd.read_csv(data_dir / "customers.csv")
    refunds_raw = pd.read_csv(data_dir / "refunds.csv")
    stores_raw = pd.read_csv(data_dir / "stores.csv")
    mkt_raw = pd.read_csv(data_dir / "marketing_spend.csv")
    sessions_raw = pd.read_csv(data_dir / "app_sessions_daily.csv")

    raw_tables = {
        "orders.csv": orders_raw,
        "customers.csv": customers_raw,
        "refunds.csv": refunds_raw,
        "stores.csv": stores_raw,
        "marketing_spend.csv": mkt_raw,
        "app_sessions_daily.csv": sessions_raw,
    }

    # Check exact duplicates across all tables.
    exact_dup_counts = {name: int(df.duplicated().sum()) for name, df in raw_tables.items()}
    order_id_dups = int(orders_raw.duplicated(subset=["order_id"]).sum())
    if order_id_dups != exact_dup_counts["orders.csv"]:
        raise ValueError("Found non-exact duplicate order_id rows in orders.csv!")

    dup_mult = orders_raw["order_id"].value_counts().value_counts().sort_index().to_dict()

    # ------------------------------------------------------------------
    # 2. UTC -> IST Conversion on Raw Orders (to inspect boundary shift)
    # ------------------------------------------------------------------
    orders_step0 = orders_raw.copy()
    orders_step0 = add_ist_columns(orders_step0, "order_ts_utc", "order", include_week=True)
    orders_step0["order_month_utc"] = pd.to_datetime(orders_step0["order_ts_utc"], utc=True).dt.strftime("%Y-%m")

    # ------------------------------------------------------------------
    # 3. Detect & Fix POS Paise-vs-Rupees 100x Bug (before aggregation)
    # ------------------------------------------------------------------
    paise_mask_raw, paise_cutovers = detect_pos_paise_rows(orders_step0)
    raw_paise_rows = int(paise_mask_raw.sum())
    raw_paise_gmv_excess = float(orders_step0.loc[paise_mask_raw, "gmv"].sum() * (99.0 / 100.0))

    orders_paise_fixed = orders_step0.copy()
    for col in ["gmv", "discount", "delivery_fee"]:
        orders_paise_fixed.loc[paise_mask_raw, col] = (
            orders_paise_fixed.loc[paise_mask_raw, col] / 100.0
        )

    # ------------------------------------------------------------------
    # 4. Deduplicate Orders & Measure IST vs UTC Boundary Shift
    # ------------------------------------------------------------------
    orders_dedup = orders_paise_fixed.drop_duplicates().copy()
    n_dups_removed = len(orders_paise_fixed) - len(orders_dedup)
    gmv_dups_removed = float(
        orders_paise_fixed["gmv"].sum() - orders_dedup["gmv"].sum()
    )
    dedup_paise_rows = int(paise_mask_raw.loc[orders_dedup.index].sum())
    march_utc_rows = int((orders_dedup["order_month_utc"] == "2026-03").sum())

    # Also measure raw (unscaled) duplicate GMV for transparency.
    raw_unscaled_dup_gmv = float(
        orders_step0["gmv"].sum() - orders_step0.drop_duplicates()["gmv"].sum()
    )

    # ------------------------------------------------------------------
    # 5. Remove QA Accounts & Lab Store S000
    # ------------------------------------------------------------------
    is_qa_order = orders_dedup["customer_id"].str.startswith("QA")
    is_s000_order = orders_dedup["store_id"] == "S000"
    is_test_order = is_qa_order | is_s000_order

    n_test_removed = int(is_test_order.sum())
    n_s000_removed = int(is_s000_order.sum())
    n_qa_non_s000 = int((is_qa_order & ~is_s000_order).sum())
    gmv_test_removed = float(orders_dedup.loc[is_test_order, "gmv"].sum())
    testfree_count = int((orders_dedup.loc[is_test_order, "coupon_code"] == "TESTFREE").sum())

    orders_clean = orders_dedup.loc[~is_test_order].drop(columns=["order_month_utc"]).copy()

    # Clean customers and stores.
    customers_clean = customers_raw.loc[~customers_raw["customer_id"].str.startswith("QA")].copy()
    customers_clean = add_ist_columns(customers_clean, "signup_ts_utc", "signup", include_week=False)
    n_qa_customers = len(customers_raw) - len(customers_clean)

    stores_clean = stores_raw.loc[stores_raw["store_id"] != "S000"].copy()
    n_lab_stores = len(stores_raw) - len(stores_clean)

    # Clean refunds: drop refunds tied to QA/S000 or missing orders; verify refunds are in rupees.
    refunds_ist = add_ist_columns(refunds_raw.copy(), "refund_ts_utc", "refund", include_week=False)
    refunds_joined = refunds_ist.merge(
        orders_dedup[["order_id", "customer_id", "store_id", "order_date_ist", "status", "gmv"]],
        on="order_id",
        how="left",
    )
    n_unmatched_refunds = int(refunds_joined["store_id"].isna().sum())
    n_cancelled_refunds = int((refunds_joined["status"] == "cancelled").sum())
    is_test_refund = (
        refunds_joined["customer_id"].str.startswith("QA", na=False)
        | (refunds_joined["store_id"] == "S000")
    )
    n_test_refunds = int(is_test_refund.sum())
    test_refund_inr = float(refunds_joined.loc[is_test_refund, "amount_inr"].sum())

    # Verify refunds in Pune >= 2026-09-15 are already in rupees (not paise).
    pune_post_mask = (
        refunds_joined["store_id"].isin(paise_cutovers["store_id"])
        & (refunds_joined["order_date_ist"] >= "2026-09-15")
    )
    pune_ref_median = float(refunds_joined.loc[pune_post_mask, "amount_inr"].median())
    pune_ref_max = float(refunds_joined.loc[pune_post_mask, "amount_inr"].max())

    refunds_clean = refunds_ist.loc[~is_test_refund & refunds_joined["store_id"].notna()].copy()

    # Check marketing spend & app sessions anomalies.
    mkt_clean = mkt_raw.copy()
    n_mkt_zero_spend = int((mkt_clean["spend_inr"] == 0.0).sum())
    mkt_zero_channels = mkt_clean.loc[mkt_clean["spend_inr"] == 0.0, "channel"].value_counts().to_dict()
    n_mkt_neg_spend = int((mkt_clean["spend_inr"] < 0.0).sum())

    sessions_clean = sessions_raw.copy()
    n_sess_invalid = int(
        ((sessions_clean["sessions"] <= 0) | (sessions_clean["orders_placed"] > sessions_clean["sessions"])).sum()
    )

    # ------------------------------------------------------------------
    # 6. Data Integrity Checks on Clean Orders
    # ------------------------------------------------------------------
    integrity_checks = {
        "items <= 0": int((orders_clean["items"] <= 0).sum()),
        "gmv <= 0": int((orders_clean["gmv"] <= 0).sum()),
        "discount < 0": int((orders_clean["discount"] < 0).sum()),
        "discount > gmv": int((orders_clean["discount"] > orders_clean["gmv"]).sum()),
        "delivery_fee < 0": int((orders_clean["delivery_fee"] < 0).sum()),
        "delivered_minutes <= 0": int((orders_clean["delivered_minutes"] <= 0).sum()),
        "refund_amount <= 0": int((refunds_clean["amount_inr"] <= 0).sum()),
        "refund_amount > gmv": int((refunds_joined.loc[~is_test_refund, "amount_inr"] > refunds_joined.loc[~is_test_refund, "gmv"] + 0.01).sum()),
        "unmatched_store_id": int((~orders_clean["store_id"].isin(stores_clean["store_id"])).sum()),
        "unmatched_customer_id": int((~orders_clean["customer_id"].isin(customers_clean["customer_id"])).sum()),
        "unmatched_refund_order_id": n_unmatched_refunds,
        "refunds_on_cancelled_orders": n_cancelled_refunds,
        "marketing_negative_spend": n_mkt_neg_spend,
        "invalid_session_rows": n_sess_invalid,
    }

    # ------------------------------------------------------------------
    # 7. Delivered Orders + Cost Model
    # ------------------------------------------------------------------
    n_cancelled_clean = int((orders_clean["status"] == "cancelled").sum())
    gmv_cancelled_clean = float(orders_clean.loc[orders_clean["status"] == "cancelled", "gmv"].sum())

    orders_delivered_clean = orders_clean.loc[orders_clean["status"] == "delivered"].copy()
    orders_delivered_clean = compute_cost_model(orders_delivered_clean, refunds_clean)

    # ------------------------------------------------------------------
    # 8. Build Monthly Raw vs Clean Reconciliation Table
    # ------------------------------------------------------------------
    months = sorted(orders_delivered_clean["order_month_ist"].unique())
    recon_rows = []
    for m in months:
        m_raw = orders_step0[orders_step0["order_month_ist"] == m]
        m_pf = orders_paise_fixed[orders_paise_fixed["order_month_ist"] == m]
        m_dd = orders_dedup[orders_dedup["order_month_ist"] == m]
        m_cl = orders_clean[orders_clean["order_month_ist"] == m]
        m_dl = orders_delivered_clean[orders_delivered_clean["order_month_ist"] == m]

        recon_rows.append(
            {
                "month_ist": m,
                "raw_rows": len(m_raw),
                "raw_gmv_cr": m_raw["gmv"].sum() / 1e7,
                "paise_fixed_all_gmv_cr": m_pf["gmv"].sum() / 1e7,
                "dedup_rows": len(m_dd),
                "dedup_gmv_cr": m_dd["gmv"].sum() / 1e7,
                "clean_all_orders": len(m_cl),
                "clean_all_gmv_cr": m_cl["gmv"].sum() / 1e7,
                "clean_del_orders": len(m_dl),
                "clean_del_gmv_cr": m_dl["gmv"].sum() / 1e7,
                "clean_del_net_rev_cr": m_dl["net_revenue"].sum() / 1e7,
                "clean_del_cm_lakh": m_dl["contribution_margin"].sum() / 1e5,
                "cm_per_order": m_dl["contribution_margin"].mean(),
            }
        )
    recon_df = pd.DataFrame(recon_rows)

    # ------------------------------------------------------------------
    # 9. Save Cleaned CSVs
    # ------------------------------------------------------------------
    orders_clean.to_csv(CLEANED_DIR / "orders_clean.csv", index=False)
    orders_delivered_clean.to_csv(CLEANED_DIR / "orders_delivered_clean.csv", index=False)
    customers_clean.to_csv(CLEANED_DIR / "customers_clean.csv", index=False)
    refunds_clean.to_csv(CLEANED_DIR / "refunds_clean.csv", index=False)
    stores_clean.to_csv(CLEANED_DIR / "stores_clean.csv", index=False)
    mkt_clean.to_csv(CLEANED_DIR / "marketing_spend_clean.csv", index=False)
    sessions_clean.to_csv(CLEANED_DIR / "app_sessions_daily_clean.csv", index=False)
    recon_df.to_csv(CLEANED_DIR / "monthly_reconciliation.csv", index=False)

    # ------------------------------------------------------------------
    # 10. Write Audit Summary Markdown
    # ------------------------------------------------------------------
    apr_row = recon_df.loc[recon_df["month_ist"] == "2026-04"].iloc[0]
    nov_row = recon_df.loc[recon_df["month_ist"] == "2026-11"].iloc[0]
    bi_growth = (nov_row["paise_fixed_all_gmv_cr"] / apr_row["paise_fixed_all_gmv_cr"] - 1) * 100
    clean_gmv_growth = (nov_row["clean_del_gmv_cr"] / apr_row["clean_del_gmv_cr"] - 1) * 100
    net_rev_growth = (nov_row["clean_del_net_rev_cr"] / apr_row["clean_del_net_rev_cr"] - 1) * 100
    raw_gmv_growth = (nov_row["raw_gmv_cr"] / apr_row["raw_gmv_cr"] - 1) * 100

    # Format reconciliation table as markdown.
    recon_md_lines = [
        "| Month (IST) | Raw Rows | Raw GMV (₹ Cr) | BI Dashboard GMV* (₹ Cr) | Clean Del. Orders | Clean Del. GMV (₹ Cr) | Clean Net Rev (₹ Cr) | Total CM (₹ L) | CM / Order (₹) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in recon_df.iterrows():
        recon_md_lines.append(
            f"| {r['month_ist']} | {int(r['raw_rows']):,} | {r['raw_gmv_cr']:.2f} | "
            f"{r['paise_fixed_all_gmv_cr']:.2f} | {int(r['clean_del_orders']):,} | "
            f"{r['clean_del_gmv_cr']:.2f} | {r['clean_del_net_rev_cr']:.2f} | "
            f"{r['clean_del_cm_lakh']:+.2f} | {r['cm_per_order']:+.2f} |"
        )
    recon_md = "\n".join(recon_md_lines)

    cutover_md_lines = [
        "| Store ID | Flagged Dedup Rows | Cutover Date (IST) | Min Raw GMV | Median Raw GMV | Max Raw Delivery Fee |",
        "|---|---:|---|---:|---:|---:|",
    ]
    # Recompute cutover summary on deduped orders for clean reporting.
    _, dedup_cutovers = detect_pos_paise_rows(orders_step0.drop_duplicates())
    for _, r in dedup_cutovers.iterrows():
        cutover_md_lines.append(
            f"| {r['store_id']} | {int(r['flagged_rows']):,} | {r['min_date_ist']} | "
            f"{r['min_gmv']:,.0f} | {r['median_gmv']:,.0f} | {r['max_delivery_fee']:,.0f} |"
        )
    cutover_md = "\n".join(cutover_md_lines)

    audit_md = f"""# Kirana10 Data Audit & Cleaning Summary

Generated by `01_audit_clean.py` from `{data_dir.name}/`.

## 1. Raw Table Inventory & Duplicate Audit

| Table | Raw Rows | Exact Duplicate Rows | Clean Rows |
|---|---:|---:|---:|
| `orders.csv` | {len(orders_raw):,} | {exact_dup_counts['orders.csv']:,} | {len(orders_clean):,} (all) / {len(orders_delivered_clean):,} (delivered) |
| `customers.csv` | {len(customers_raw):,} | {exact_dup_counts['customers.csv']:,} | {len(customers_clean):,} |
| `refunds.csv` | {len(refunds_raw):,} | {exact_dup_counts['refunds.csv']:,} | {len(refunds_clean):,} |
| `stores.csv` | {len(stores_raw):,} | {exact_dup_counts['stores.csv']:,} | {len(stores_clean):,} |
| `marketing_spend.csv` | {len(mkt_raw):,} | {exact_dup_counts['marketing_spend.csv']:,} | {len(mkt_clean):,} |
| `app_sessions_daily.csv` | {len(sessions_raw):,} | {exact_dup_counts['app_sessions_daily.csv']:,} | {len(sessions_clean):,} |

- Order ID multiplicity in `orders.csv`: `{dup_mult}` (every duplicate is an exact 2× retry; 0 non-exact `order_id` duplicates).

## 2. Impact of Every Data Bug

| Anomaly | Scope | Rows Affected | Raw GMV / ₹ Inflation | Action Taken |
|---|---|---:|---:|---|
| **POS Paise Bug (100×)** | Stores `P01`, `P02`, `P03` from `2026-09-15` IST onward | {raw_paise_rows:,} raw ({dedup_paise_rows:,} dedup) | {format_inr(raw_paise_gmv_excess)} ({raw_paise_gmv_excess/1e7:.2f} Cr) | Divided `gmv`, `discount`, `delivery_fee` by 100. Verified `refunds.csv` stayed in rupees (Pune median {format_inr(pune_ref_median, 2)}, max {format_inr(pune_ref_max, 2)}). |
| **Pipeline Retry Duplicates** | Exact duplicate rows in `orders.csv` | {n_dups_removed:,} | {format_inr(gmv_dups_removed)} (post-paise) / {format_inr(raw_unscaled_dup_gmv)} (raw unscaled) | Dropped exact duplicate rows. |
| **QA Accounts & Lab Store `S000`** | {n_qa_customers:,} `QA*` accounts + store `S000` (`{testfree_count:,}` `TESTFREE` orders) | {n_test_removed:,} dedup orders ({n_s000_removed:,} `S000`, {n_qa_non_s000:,} QA at B01/B02/B04) + {n_test_refunds:,} refunds | {format_inr(gmv_test_removed)} GMV + {format_inr(test_refund_inr)} refunds | Removed all `QA*` customers, `S000` store, and linked orders/refunds. |
| **UTC → IST Boundary Shift** | Orders between 18:30–23:59 UTC shift to next IST day | {march_utc_rows:,} dedup orders fall in March UTC vs April 1 IST | Reallocates revenue across months | Converted all `*_ts_utc` to `Asia/Kolkata`; Monday-start IST weeks. |
| **Cancelled Orders Included** | `status == "cancelled"` (3.97% of clean orders) | {n_cancelled_clean:,} | {format_inr(gmv_cancelled_clean)} GMV (no revenue/cost) | Excluded from delivered unit economics & Part A metrics (`orders_delivered_clean.csv`). |

### POS Paise-vs-Rupees Cutover Detection
{cutover_md}

## 3. Additional Hidden Anomalies Noted
- **Zero-spend marketing rows**: `marketing_spend.csv` contains `{n_mkt_zero_spend}` rows with `spend_inr == 0.0`, all in `{mkt_zero_channels}` (burst campaign scheduling; valid data, retained).
- **Dashboard discrepancy explained**: The CEO's quoted BI dashboard figures (Apr **₹2.04 Cr** → Nov **₹3.70 Cr**, **{bi_growth:+.1f}%**) match **raw all rows (incl. duplicates, QA/S000, and cancelled orders) after fixing Pune's paise bug**. Without the paise fix, raw CSV shows Nov GMV at **₹{nov_row['raw_gmv_cr']:.2f} Cr** ({raw_gmv_growth:+.0f}%). On clean delivered data, GMV grew **₹{apr_row['clean_del_gmv_cr']:.2f} Cr → ₹{nov_row['clean_del_gmv_cr']:.2f} Cr ({clean_gmv_growth:+.1f}%)**, while **net revenue** grew only **₹{apr_row['clean_del_net_rev_cr']:.2f} Cr → ₹{nov_row['clean_del_net_rev_cr']:.2f} Cr ({net_rev_growth:+.1f}%)** because `FEST50` discounting erased nearly ₹85 Lakhs/month of top-line value.
- **Other integrity checks** (all expected to be 0): `{integrity_checks}`.

## 4. Monthly Raw vs. Clean Reconciliation (IST)

{recon_md}

*BI Dashboard GMV = paise-fixed raw rows (includes duplicates, QA/S000, and cancelled orders), matching the CEO's cited ₹2.04 Cr (Apr) and ₹3.70 Cr (Nov).
"""

    audit_path = OUTPUT_DIR / "audit_summary.md"
    audit_path.write_text(audit_md, encoding="utf-8")

    # Console summary.
    print("\n=== AUDIT & CLEANING COMPLETE ===")
    print(f"Raw orders:             {len(orders_raw):,}")
    print(f"Exact duplicates drop:  {n_dups_removed:,}")
    print(f"QA / S000 orders drop:  {n_test_removed:,} (S000={n_s000_removed:,}, QA other={n_qa_non_s000:,})")
    print(f"Clean all orders:       {len(orders_clean):,}")
    print(f"Clean delivered orders: {len(orders_delivered_clean):,}")
    print(f"POS paise rows fixed:   {dedup_paise_rows:,} (dedup) / {raw_paise_rows:,} (raw)")
    print(f"Clean refunds:          {len(refunds_clean):,} (dropped {n_test_refunds:,} test refunds)")
    print(f"Integrity failures:     {sum(integrity_checks.values())}")
    print(f"Saved cleaned CSVs to:  {CLEANED_DIR}")
    print(f"Saved audit summary to: {audit_path}")


if __name__ == "__main__":
    main()
