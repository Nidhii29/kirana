"""
03_part_b.py
------------
Hack4Hack Analytics Challenge 2026 - Round 1 (Kirana10)

Generates 8 clean, honest, board-ready matplotlib charts in `outputs/charts/`
and writes a quantified Board Report executive summary (verdicts, exact
Sep->Nov CM/order waterfall bridge, and ranked 90-day plan) to
`outputs/part_b_summary.md`.

All charts follow strict data visualization integrity:
- Zero-based axes on bar charts (no truncated baselines)
- No 3D pies or chartjunk
- Clear titles, subtitles, rupee-denominated labels, colorblind-safe palette

Usage:
    python3 03_part_b.py
"""

import os
from pathlib import Path

# Avoid Matplotlib cache warnings when $HOME is read-only.
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Configuration & Visual Style (Colorblind-safe Okabe-Ito-inspired palette)
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
CLEANED_DIR = OUTPUT_DIR / "cleaned"
CHARTS_DIR = OUTPUT_DIR / "charts"

PALETTE = {
    "navy": "#1B365D",
    "blue": "#0072B2",
    "sky": "#56B4E9",
    "teal": "#009E73",
    "amber": "#E69F00",
    "vermilion": "#D55E00",
    "crimson": "#B22222",
    "gray": "#6C757D",
    "light_gray": "#D9DEE3",
    "bg_tint": "#F8F9FA",
}

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#CCCCCC",
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "figure.facecolor": "white",
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    }
)


def identify_ring_devices(orders_del: pd.DataFrame) -> tuple[set, list]:
    """Identify Hyderabad fraud ring devices and riders directly from data."""
    df = orders_del.copy()
    df["has_refund"] = df["refund_inr"] > 0

    dev_stats = df.groupby("device_id").agg(
        n_accounts=("customer_id", "nunique"),
        refund_rate=("has_refund", "mean"),
    )
    ring_devices = set(
        dev_stats.index[(dev_stats["n_accounts"] >= 5) & (dev_stats["refund_rate"] > 0.50)]
    )

    rider_stats = df.groupby("rider_id").agg(
        refund_rate=("has_refund", "mean"),
        refund_inr=("refund_inr", "sum"),
    )
    ring_riders = sorted(
        rider_stats.index[
            (rider_stats["refund_rate"] > 0.20) & (rider_stats["refund_inr"] > 100_000)
        ]
    )
    return ring_devices, ring_riders


def month_labels(months: list[str]) -> list[str]:
    """Convert '2026-04' -> 'Apr'."""
    return [pd.Timestamp(m + "-01").strftime("%b") for m in months]


# ---------------------------------------------------------------------------
# Chart 1: Raw vs Clean Monthly GMV, Orders & Total CM
# ---------------------------------------------------------------------------
def plot_raw_vs_clean(recon: pd.DataFrame) -> None:
    months = recon["month_ist"].tolist()
    labels = month_labels(months)
    x = np.arange(len(months))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4))
    fig.suptitle(
        "Dashboard vs. Reality: Headline Growth Hides a Margin Collapse",
        fontsize=14,
        fontweight="bold",
        y=1.02,
    )

    # Left panel: GMV & Net Revenue (zero-based)
    ax1.plot(x, recon["paise_fixed_all_gmv_cr"], marker="o", lw=2.3, color=PALETTE["gray"],
             label="BI Dashboard GMV (paise-fixed raw, +81.5%)")
    ax1.plot(x, recon["clean_del_gmv_cr"], marker="s", lw=2.3, color=PALETTE["blue"],
             label="Clean Delivered GMV (+81.6%)")
    ax1.plot(x, recon["clean_del_net_rev_cr"], marker="^", lw=2.3, color=PALETTE["teal"],
             label="Clean Delivered Net Revenue (+41.3%)")

    # End-point annotations (cleanly offset with no overlap)
    ax1.annotate(
        f"₹{recon['paise_fixed_all_gmv_cr'].iloc[0]:.2f}Cr",
        (0, recon["paise_fixed_all_gmv_cr"].iloc[0]),
        xytext=(-4, 9), textcoords="offset points",
        ha="left", va="bottom", fontsize=7.8, color=PALETTE["gray"], fontweight="bold",
    )
    ax1.annotate(
        f"₹{recon['clean_del_gmv_cr'].iloc[0]:.2f}Cr / ₹{recon['clean_del_net_rev_cr'].iloc[0]:.2f}Cr",
        (0, recon["clean_del_net_rev_cr"].iloc[0]),
        xytext=(-4, -12), textcoords="offset points",
        ha="left", va="top", fontsize=7.4, color=PALETTE["teal"], fontweight="bold",
    )
    for y_series, col, dy in [
        (recon["paise_fixed_all_gmv_cr"], PALETTE["gray"], 4),
        (recon["clean_del_gmv_cr"], PALETTE["blue"], -10),
        (recon["clean_del_net_rev_cr"], PALETTE["teal"], -10),
    ]:
        ax1.annotate(
            f"₹{y_series.iloc[-1]:.2f}Cr",
            (x[-1], y_series.iloc[-1]),
            xytext=(6, dy), textcoords="offset points",
            ha="left", va="center", fontsize=7.8, color=col, fontweight="bold",
        )

    ax1.text(
        0.04,
        0.28,
        "Raw CSV bug note:\nBefore fixing Pune's 100× paise\nerror (P01–P03, Sep 15+), raw\nNov GMV reads ₹39.94 Cr (+1,858%).",
        transform=ax1.transAxes,
        fontsize=8.2,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#FFF3CD", edgecolor=PALETTE["amber"]),
        va="top",
    )

    ax1.set_title("Monthly GMV vs. Net Revenue (₹ Crore)")
    ax1.set_xticks(x, labels)
    ax1.set_xlim(-0.45, 8.15)
    ax1.set_ylabel("₹ Crore")
    ax1.set_ylim(0, 4.4)
    ax1.legend(loc="upper left", fontsize=8, frameon=True, facecolor="white")

    # Right panel: Clean Delivered Orders (bars) vs Total Monthly CM (line)
    bars = ax2.bar(x, recon["clean_del_orders"] / 1000.0, width=0.58,
                   color=PALETTE["sky"], alpha=0.85, label="Clean Delivered Orders ('000)")
    ax2.set_ylabel("Delivered Orders ('000)", color=PALETTE["blue"])
    ax2.tick_params(axis="y", labelcolor=PALETTE["blue"])
    ax2.set_ylim(0, 112)
    ax2.set_xticks(x, labels)
    ax2.set_title("Orders Surged +95% While Monthly CM Turned Deeply Negative")

    for i, bar in enumerate(bars):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5,
                 f"{bar.get_height():.1f}k", ha="center", va="bottom", fontsize=7.5, color=PALETTE["navy"])

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    cm_l = recon["clean_del_cm_lakh"]
    ax2_r.plot(x, cm_l, marker="D", lw=2.5, color=PALETTE["crimson"], label="Total CM (₹ Lakhs)")
    ax2_r.axhline(0, color="#333333", lw=0.9, linestyle="-")
    ax2_r.set_ylabel("Total Contribution Margin (₹ Lakhs)", color=PALETTE["crimson"])
    ax2_r.tick_params(axis="y", labelcolor=PALETTE["crimson"])
    ax2_r.set_ylim(-80, 30)
    ax2_r.grid(False)

    for i in [0, 5, 6, 7]:
        val = cm_l.iloc[i]
        va = "bottom" if val >= 0 else "top"
        dy = 6 if val >= 0 else -8
        ax2_r.annotate(
            f"₹{val:+.1f}L",
            (x[i], val),
            xytext=(0, dy),
            textcoords="offset points",
            ha="center",
            va=va,
            fontsize=8,
            fontweight="bold",
            color=PALETTE["crimson"],
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.85),
        )

    # Combine legends cleanly
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2_r.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8, frameon=True, facecolor="white")

    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "01_raw_vs_clean_gmv_orders.png")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Chart 2: Exact Sep -> Nov CM/Order Waterfall Bridge
# ---------------------------------------------------------------------------
def plot_cm_waterfall(orders_del: pd.DataFrame) -> dict:
    sep = orders_del[orders_del["order_month_ist"] == "2026-09"]
    nov = orders_del[orders_del["order_month_ist"] == "2026-11"]
    apr = orders_del[orders_del["order_month_ist"] == "2026-04"]

    n_sep, n_nov = len(sep), len(nov)
    sep_cm = float(sep["contribution_margin"].mean())
    nov_cm = float(nov["contribution_margin"].mean())
    apr_ref = float(apr["refund_inr"].mean())
    nov_ref = float(nov["refund_inr"].mean())

    # Exact algebraic decomposition of Δ(CM/order) = Nov - Sep.
    # CM = 0.24*GMV - FEST50_disc - Other_disc + Delivery_fee - Rider_payout - Packaging - PG_fee - Refund
    fest50_delta = -(nov.loc[nov["coupon_code"] == "FEST50", "discount"].sum() / n_nov) + (
        sep.loc[sep["coupon_code"] == "FEST50", "discount"].sum() / n_sep
    )
    basket_split_delta = 0.24 * (nov["gmv"].mean() - sep["gmv"].mean())
    other_disc_delta = -(
        nov.loc[nov["coupon_code"] != "FEST50", "discount"].sum() / n_nov
        - sep.loc[sep["coupon_code"] != "FEST50", "discount"].sum() / n_sep
    )
    dfee_delta = nov["delivery_fee"].mean() - sep["delivery_fee"].mean()
    rider_delta = -(nov["rider_payout"].mean() - sep["rider_payout"].mean())
    pg_delta = -(nov["pg_fee"].mean() - sep["pg_fee"].mean())
    refund_delta = -(nov["refund_inr"].mean() - sep["refund_inr"].mean())

    components = [
        ("FEST50\nSubsidy", float(fest50_delta)),
        ("Basket Split\n(24% × ΔGMV)", float(basket_split_delta)),
        ("Delivery Fee\nDrop", float(dfee_delta)),
        ("Slower Deliv.\n(Rider Payout)", float(rider_delta)),
        ("Lower Other\nDiscounts", float(other_disc_delta)),
        ("Lower PG Fee\n(1.8% Net Rev)", float(pg_delta)),
        ("Refund Dilution\n(Vol. Effect)*", float(refund_delta)),
    ]

    # Exact reconciliation check!
    total_delta = sum(val for _, val in components)
    recon_err = abs((sep_cm + total_delta) - nov_cm)
    assert recon_err < 1e-9, f"Waterfall does not reconcile! Error={recon_err}"

    labels = ["Sep 2026\nCM / Order"] + [c[0] for c in components] + ["Nov 2026\nCM / Order"]
    x = np.arange(len(labels))

    fig, ax = plt.subplots(figsize=(13.2, 6.0))
    running = sep_cm
    bottoms, heights, colors = [0.0], [sep_cm], [PALETTE["navy"]]
    val_texts = [f"+₹{sep_cm:.2f}"]

    for _, delta in components:
        if delta < 0:
            bottoms.append(running + delta)
            heights.append(abs(delta))
            colors.append(PALETTE["vermilion"])
            val_texts.append(f"-₹{abs(delta):.2f}")
        else:
            bottoms.append(running)
            heights.append(delta)
            colors.append(PALETTE["teal"])
            val_texts.append(f"+₹{delta:.2f}")
        running += delta

    bottoms.append(min(0.0, nov_cm))
    heights.append(abs(nov_cm))
    colors.append(PALETTE["crimson"])
    val_texts.append(f"-₹{abs(nov_cm):.2f}")

    ax.bar(x, heights, bottom=bottoms, width=0.62, color=colors, edgecolor="white", linewidth=0.8)

    # Connector lines between waterfall steps
    levels = [sep_cm]
    cur = sep_cm
    for _, d in components:
        cur += d
        levels.append(cur)
    for i in range(len(levels)):
        ax.plot([i + 0.31, i + 0.69], [levels[i], levels[i]], color="#888888", lw=0.8, ls=":")

    # Direct bar labels
    for i, (b, h, txt) in enumerate(zip(bottoms, heights, val_texts)):
        if i == 0:
            y_pos, va = b + h + 2.2, "bottom"
        elif i == len(labels) - 1:
            y_pos, va = b - 2.2, "top"
        elif components[i - 1][1] < 0:
            y_pos, va = b - 2.0, "top"
        else:
            y_pos, va = b + h + 2.0, "bottom"
        ax.text(x[i], y_pos, txt, ha="center", va=va, fontsize=8.8, fontweight="bold", color="#222222")

    ax.axhline(0, color="#222222", lw=1.0)
    ax.set_xticks(x, labels, fontsize=8.8)
    ax.set_ylabel("₹ per Delivered Order")
    ax.set_ylim(-92, 34)
    ax.set_title(
        f"Exact CM/Order Bridge: Sep 2026 (+₹{sep_cm:.2f}) → Nov 2026 (-₹{abs(nov_cm):.2f})   |   Net Change: -₹{abs(nov_cm - sep_cm):.2f}",
        fontsize=12.5,
        pad=14,
    )

    ax.text(
        0.99,
        0.96,
        f"*Context vs. Apr baseline (₹{apr_ref:.2f}/order):\n"
        f"Refunds/order dipped Sep→Nov only because\n"
        f"volume grew +52.5%. Total refunds/order\n"
        f"still drag Nov CM by -₹{nov_ref - apr_ref:.2f}/order vs. Apr.",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8.2,
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#FDF2F2", edgecolor=PALETTE["crimson"], alpha=0.9),
    )

    fig.text(
        0.01,
        -0.02,
        f"Note: Arithmetic reconciliation error = ₹{recon_err:.10f}. Packaging is constant at ₹6.00/order (Δ = ₹0.00). "
        "Clean delivered orders only (Sep n=58,386; Nov n=89,033).",
        fontsize=8,
        color=PALETTE["gray"],
    )

    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "02_sep_to_nov_cm_waterfall.png")
    plt.close(fig)

    return {
        "sep_cm": sep_cm,
        "nov_cm": nov_cm,
        "components": components,
        "recon_err": recon_err,
    }


# ---------------------------------------------------------------------------
# Chart 3: FEST50 Threshold Bunching & Basket Splitting
# ---------------------------------------------------------------------------
def plot_fest50(orders_del: pd.DataFrame) -> dict:
    sep = orders_del[orders_del["order_month_ist"] == "2026-09"]
    fest = orders_del[orders_del["coupon_code"] == "FEST50"]
    existing_ids = set(orders_del.loc[orders_del["order_date_ist"] < "2026-10-01", "customer_id"].unique())
    fest_existing_ids = set(fest.loc[fest["customer_id"].isin(existing_ids), "customer_id"].unique())
    pct_existing = float(fest["customer_id"].isin(existing_ids).mean() * 100.0)

    ex_as = orders_del[
        orders_del["customer_id"].isin(fest_existing_ids)
        & orders_del["order_month_ist"].isin(["2026-08", "2026-09"])
    ]
    ex_on = orders_del[
        orders_del["customer_id"].isin(fest_existing_ids)
        & orders_del["order_month_ist"].isin(["2026-10", "2026-11"])
    ]

    aov_as, aov_on = float(ex_as["gmv"].mean()), float(ex_on["gmv"].mean())
    ord_as = len(ex_as) / ex_as["customer_id"].nunique()
    ord_on = len(ex_on) / ex_on["customer_id"].nunique()

    sep_bunch = float(((sep["gmv"] >= 299) & (sep["gmv"] <= 350)).mean() * 100.0)
    fest_bunch = float(((fest["gmv"] >= 299) & (fest["gmv"] <= 350)).mean() * 100.0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})
    fig.suptitle(
        f"FEST50 Cannibalized Existing Customers ({pct_existing:.1f}% of Redemptions) & Induced Basket Splitting",
        fontsize=13,
        fontweight="bold",
        y=1.02,
    )

    bins = np.arange(50, 925, 25)
    ax1.hist(sep["gmv"].clip(upper=900), bins=bins, density=True, alpha=0.55,
             color=PALETTE["blue"], label="Sep Baseline (no FEST50)", edgecolor="white")
    ax1.hist(fest["gmv"].clip(upper=900), bins=bins, density=True, alpha=0.60,
             color=PALETTE["vermilion"], label="Oct–Nov FEST50 Orders", edgecolor="white")
    ax1.axvline(299, color="#111111", lw=1.6, ls="--", label="₹299 Min. Cart Threshold")
    ax1.annotate(
        f"{fest_bunch:.1f}% of FEST50\norders bunch in\n₹299–₹350\n(vs. {sep_bunch:.1f}% in Sep)",
        xy=(325, 0.011),
        xytext=(500, 0.0095),
        arrowprops=dict(arrowstyle="->", color="#222222", lw=1.1),
        fontsize=8.5,
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFF3CD", edgecolor=PALETTE["amber"]),
    )
    ax1.set_title("Order GMV Distribution: Massive Spike Right Above ₹299")
    ax1.set_xlabel("Order GMV (₹, clipped at ₹900)")
    ax1.set_ylabel("Density")
    ax1.set_ylim(0, ax1.get_ylim()[1] * 1.12)
    ax1.legend(fontsize=8.2, frameon=True, facecolor="white")

    # Right panel: dual normalized comparison (separate clean sub-metrics as side-by-side subplots? Use normalized twin text!)
    ax2.remove()
    sub = fig.add_gridspec(1, 2, left=0.61, right=0.98, wspace=0.38)
    ax2a = fig.add_subplot(sub[0, 0])
    ax2b = fig.add_subplot(sub[0, 1])

    b1 = ax2a.bar(["Aug–Sep", "Oct–Nov"], [aov_as, aov_on], color=[PALETTE["blue"], PALETTE["vermilion"]], width=0.58)
    ax2a.set_title("Avg GMV / Order\n(₹)", fontsize=10.5)
    ax2a.set_ylim(0, 520)
    for b in b1:
        ax2a.text(b.get_x() + b.get_width() / 2, b.get_height() + 10, f"₹{b.get_height():.0f}",
                  ha="center", fontweight="bold", fontsize=9)
    ax2a.text(0.5, 0.08, f"{(aov_on/aov_as - 1)*100:+.1f}%", transform=ax2a.transAxes,
              ha="center", color=PALETTE["crimson"], fontweight="bold", fontsize=10,
              bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=PALETTE["crimson"]))

    b2 = ax2b.bar(["Aug–Sep", "Oct–Nov"], [ord_as, ord_on], color=[PALETTE["blue"], PALETTE["amber"]], width=0.58)
    ax2b.set_title("Orders / Active\nCustomer (2 mo)", fontsize=10.5)
    ax2b.set_ylim(0, 5.6)
    for b in b2:
        ax2b.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.12, f"{b.get_height():.2f}",
                  ha="center", fontweight="bold", fontsize=9)
    ax2b.text(0.5, 0.08, f"{(ord_on/ord_as - 1)*100:+.1f}%", transform=ax2b.transAxes,
              ha="center", color=PALETTE["navy"], fontweight="bold", fontsize=10,
              bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=PALETTE["navy"]))

    fig.text(
        0.79,
        0.01,
        f"Existing FEST50 users (n={len(fest_existing_ids):,}): split baskets to hit ₹299 twice",
        ha="center",
        fontsize=8.2,
        color=PALETTE["gray"],
    )

    fig.savefig(CHARTS_DIR / "03_fest50_basket_splitting.png")
    plt.close(fig)

    return {
        "pct_existing": pct_existing,
        "aov_as": aov_as,
        "aov_on": aov_on,
        "ord_as": ord_as,
        "ord_on": ord_on,
        "sep_bunch": sep_bunch,
        "fest_bunch": fest_bunch,
    }


# ---------------------------------------------------------------------------
# Chart 4: App v5.0 Simpson's Paradox
# ---------------------------------------------------------------------------
def plot_v5_simpsons(sessions: pd.DataFrame) -> dict:
    sn = sessions[(sessions["date_ist"] >= "2026-09-01") & (sessions["date_ist"] <= "2026-11-30")].copy()
    overall = sn.groupby("app_version")[["sessions", "orders_placed"]].sum()
    ov_49 = float(overall.loc[4.9, "orders_placed"] / overall.loc[4.9, "sessions"] * 100.0)
    ov_50 = float(overall.loc[5.0, "orders_placed"] / overall.loc[5.0, "sessions"] * 100.0)

    cv = sn.groupby(["city", "app_version"], as_index=False)[["sessions", "orders_placed"]].sum()
    cv["conv"] = cv["orders_placed"] / cv["sessions"] * 100.0
    c49 = cv[cv["app_version"] == 4.9].set_index("city")
    c50 = cv[cv["app_version"] == 5.0].set_index("city")
    df = pd.DataFrame(
        {
            "s49": c49["sessions"],
            "s50": c50["sessions"],
            "c49": c49["conv"],
            "c50": c50["conv"],
        }
    ).sort_values("c49", ascending=True)
    df["diff_pp"] = df["c50"] - df["c49"]
    df["share_50"] = df["s50"] / (df["s49"] + df["s50"]) * 100.0
    w_diff = float(np.average(df["diff_pp"], weights=df["s50"]))

    # Plot labels: aggregate at bottom visually separated.
    cities = list(df.index)
    plot_labels = ["OVERALL\n(Misleading)"] + cities
    vals_49 = [ov_49] + df["c49"].tolist()
    vals_50 = [ov_50] + df["c50"].tolist()
    y = np.arange(len(plot_labels))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1.35, 1]})
    fig.suptitle(
        "App v5.0 Verdict: Do NOT Roll Back — Classic Simpson's Paradox!",
        fontsize=13.5,
        fontweight="bold",
        y=1.02,
    )

    h = 0.36
    ax1.barh(y - h / 2, vals_49, height=h, color=PALETTE["gray"], label="v4.9")
    ax1.barh(y + h / 2, vals_50, height=h, color=PALETTE["teal"], label="v5.0")
    ax1.axhline(0.5, color="#333333", lw=1.0, ls="--")

    for i, (v49, v50) in enumerate(zip(vals_49, vals_50)):
        d = v50 - v49
        col = PALETTE["crimson"] if d < 0 else PALETTE["teal"]
        ax1.text(max(v49, v50) + 0.18, y[i], f"{d:+.2f} pp", va="center", fontsize=8.5,
                 fontweight="bold", color=col)

    ax1.set_yticks(y, plot_labels)
    ax1.set_xlabel("Conversion Rate (Orders ÷ Sessions, %)")
    ax1.set_xlim(0, 14.5)
    ax1.set_title(f"v5.0 Beats v4.9 in ALL 7 Cities (Weighted Lift: +{w_diff:.3f} pp)")
    ax1.legend(loc="lower right", frameon=True, facecolor="white")

    # Right panel: Rollout mix bias
    shares_50 = [float(overall.loc[5.0, "sessions"] / overall["sessions"].sum() * 100.0)] + df["share_50"].tolist()
    shares_49 = [100.0 - s for s in shares_50]
    ax2.barh(y, shares_50, color=PALETTE["teal"], label="v5.0 Session Share")
    ax2.barh(y, shares_49, left=shares_50, color=PALETTE["light_gray"], label="v4.9 Session Share")
    ax2.axhline(0.5, color="#333333", lw=1.0, ls="--")

    for i, s50 in enumerate(shares_50):
        ax2.text(s50 / 2 if s50 > 18 else s50 + 2.0, y[i], f"{s50:.0f}%",
                 va="center", ha="center" if s50 > 18 else "left",
                 fontsize=8.2, fontweight="bold",
                 color="white" if s50 > 18 else PALETTE["navy"])

    ax2.set_yticks(y, [""] * len(plot_labels))
    ax2.set_xlabel("Share of Sessions (%)")
    ax2.set_xlim(0, 100)
    ax2.set_title("Why Aggregate Lies: v5.0 Skewed to Tier-2 Cities")
    ax2.legend(loc="lower right", frameon=True, facecolor="white")

    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "04_v5_simpsons_paradox.png")
    plt.close(fig)

    return {"ov_49": ov_49, "ov_50": ov_50, "w_diff": w_diff, "city_df": df}


# ---------------------------------------------------------------------------
# Chart 5: Hyderabad Refund Fraud Ring
# ---------------------------------------------------------------------------
def plot_hyderabad_fraud(orders_del: pd.DataFrame, ring_devices: set, ring_riders: list) -> dict:
    df = orders_del.copy()
    df["is_ring"] = df["device_id"].isin(ring_devices)
    df["has_refund"] = df["refund_inr"] > 0

    rider_top = (
        df.groupby("rider_id")
        .agg(refund_inr=("refund_inr", "sum"), refund_rate=("has_refund", "mean"))
        .sort_values("refund_inr", ascending=False)
        .head(12)
        .iloc[::-1]
    )

    monthly_ref = (
        df.groupby(["order_month_ist", "is_ring"])["refund_inr"]
        .sum()
        .unstack(fill_value=0.0)
        / 1e5
    )
    labels = month_labels(list(monthly_ref.index))
    x = np.arange(len(labels))

    ring_total_inr = float(df.loc[df["is_ring"], "refund_inr"].sum())
    all_total_inr = float(df["refund_inr"].sum())
    ring_share_pct = ring_total_inr / all_total_inr * 100.0
    nov_ring_lakh = float(monthly_ref.loc["2026-11", True])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4))
    fig.suptitle(
        f"Hyderabad Refunds Are NOT Noise: 1 Ring = ₹{ring_total_inr/1e5:.2f}L ({ring_share_pct:.1f}% of All Refunds)",
        fontsize=13.5,
        fontweight="bold",
        y=1.02,
    )

    colors_r = [
        PALETTE["crimson"] if r in ring_riders else PALETTE["light_gray"]
        for r in rider_top.index
    ]
    bars_r = ax1.barh(rider_top.index, rider_top["refund_inr"] / 1e5, color=colors_r)
    for bar, (_, row) in zip(bars_r, rider_top.iterrows()):
        w = bar.get_width()
        ax1.text(w + 0.08, bar.get_y() + bar.get_height() / 2,
                 f"₹{w:.2f}L ({row['refund_rate']*100:.0f}%)",
                 va="center", fontsize=8,
                 fontweight="bold" if row["refund_rate"] > 0.2 else "normal",
                 color=PALETTE["crimson"] if row["refund_rate"] > 0.2 else "#444444")

    ax1.set_title("Top 12 Riders by Total Refunded ₹ (Apr–Nov)")
    ax1.set_xlabel("Total Refunds on Rider's Orders (₹ Lakhs)")
    ax1.set_xlim(0, 6.2)

    non_ring = monthly_ref.get(False, pd.Series(0.0, index=monthly_ref.index))
    ring = monthly_ref.get(True, pd.Series(0.0, index=monthly_ref.index))
    ax2.bar(x, non_ring, color=PALETTE["blue"], alpha=0.85, label="All Other Customers (25 stores)")
    ax2.bar(x, ring, bottom=non_ring, color=PALETTE["crimson"],
            label="Hyderabad Ring (126 accts · 9 devices · H02/H03)")

    for i in range(len(x)):
        if ring.iloc[i] > 0.5:
            ax2.text(x[i], non_ring.iloc[i] + ring.iloc[i] / 2, f"₹{ring.iloc[i]:.1f}L",
                     ha="center", va="center", color="white", fontsize=8, fontweight="bold")
        ax2.text(x[i], non_ring.iloc[i] + ring.iloc[i] + 0.2,
                 f"₹{non_ring.iloc[i] + ring.iloc[i]:.1f}L",
                 ha="center", va="bottom", fontsize=7.6, color="#333333")

    ax2.set_xticks(x, labels)
    ax2.set_ylabel("Monthly Refund Payout (₹ Lakhs)")
    ax2.set_ylim(0, 11.8)
    ax2.set_title("Monthly Refunds: Ring Launched Aug 2026 & Never Stopped")
    ax2.legend(loc="upper left", fontsize=8.2, frameon=True, facecolor="white")

    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "05_hyderabad_fraud_ring.png")
    plt.close(fig)

    return {
        "ring_total_inr": ring_total_inr,
        "ring_share_pct": ring_share_pct,
        "nov_ring_lakh": nov_ring_lakh,
    }


# ---------------------------------------------------------------------------
# Chart 6: Store Ops (B03 Breakdown) & Late First-Order Retention Penalty
# ---------------------------------------------------------------------------
def plot_store_ops(orders_del: pd.DataFrame, customers: pd.DataFrame, stores: pd.DataFrame) -> dict:
    b03_wk = (
        orders_del[orders_del["store_id"] == "B03"]
        .groupby("order_week_start_ist")["is_late"]
        .mean()
        * 100.0
    )
    oth_wk = (
        orders_del[orders_del["store_id"] != "B03"]
        .groupby("order_week_start_ist")["is_late"]
        .mean()
        * 100.0
    )
    dates = pd.to_datetime(b03_wk.index)

    # Late first-order repeat penalty (same logic as A5)
    sorted_del = orders_del.copy()
    sorted_del["ts_utc"] = pd.to_datetime(sorted_del["order_ts_utc"], utc=True)
    sorted_del = sorted_del.sort_values(["customer_id", "ts_utc"])
    sorted_del["rank"] = sorted_del.groupby("customer_id").cumcount() + 1
    first_o = sorted_del[sorted_del["rank"] == 1][["customer_id", "ts_utc", "order_date_ist", "is_late"]]
    first_o.columns = ["customer_id", "t1", "d1", "late1"]
    second_o = sorted_del[sorted_del["rank"] == 2][["customer_id", "ts_utc"]]
    second_o.columns = ["customer_id", "t2"]
    coh = (
        customers[customers["signup_date_ist"] >= "2026-04-01"]
        .merge(first_o, on="customer_id", how="inner")
        .merge(second_o, on="customer_id", how="left")
    )
    coh = coh[(coh["d1"] >= "2026-04-01") & (coh["d1"] <= "2026-08-31")].copy()
    coh["rep30"] = ((coh["t2"] - coh["t1"]).dt.total_seconds() / 3600.0).le(720.0).fillna(False)
    rep_ontime = float(coh.loc[~coh["late1"], "rep30"].mean() * 100.0)
    rep_late = float(coh.loc[coh["late1"], "rep30"].mean() * 100.0)

    # Direct B03 excess rider payout in Nov (vs rest of Bengaluru avg delivery min)
    nov = orders_del[orders_del["order_month_ist"] == "2026-11"].merge(
        stores[["store_id", "city", "current_pickers"]], on="store_id", how="left"
    )
    b03_nov = nov[nov["store_id"] == "B03"]
    blr_oth = nov[(nov["city"] == "Bengaluru") & (nov["store_id"] != "B03")]
    b03_excess_min = float(b03_nov["delivered_minutes"].mean() - blr_oth["delivered_minutes"].mean())
    b03_nov_rider_waste = float(len(b03_nov) * 1.50 * b03_excess_min)

    # System-wide Oct-Nov latency jump (+1 min across all 24 non-B03 stores)
    sep_nb = orders_del[(orders_del["order_month_ist"] == "2026-09") & (orders_del["store_id"] != "B03")]
    nov_nb = orders_del[(orders_del["order_month_ist"] == "2026-11") & (orders_del["store_id"] != "B03")]
    nb_excess_min = float(nov_nb["delivered_minutes"].mean() - sep_nb["delivered_minutes"].mean())
    nb_nov_rider_waste = float(len(nov_nb) * 1.50 * nb_excess_min)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.55, 1]})
    fig.suptitle(
        "Store B03 Broke in Week of 7 Sep — Late First Orders Cut Repeat Rate by 13.2 pp",
        fontsize=13,
        fontweight="bold",
        y=1.02,
    )

    ax1.plot(dates, b03_wk.values, marker="o", ms=3.5, lw=2.3, color=PALETTE["crimson"],
             label="B03 (Bengaluru, 7 pickers)")
    ax1.plot(dates, oth_wk.values, marker="s", ms=3.0, lw=1.8, color=PALETTE["blue"],
             label="Other 24 Stores (avg)")
    ax1.axhline(25, color="#333333", lw=1.0, ls="--", label="25% Alert Threshold")

    ax1.annotate(
        "Sep 7: B03 jumps\n3.0% → 55.7% late",
        xy=(pd.Timestamp("2026-09-07"), 55.7),
        xytext=(pd.Timestamp("2026-06-15"), 52),
        arrowprops=dict(arrowstyle="->", color=PALETTE["crimson"], lw=1.2),
        fontsize=8.3,
        fontweight="bold",
        color=PALETTE["crimson"],
    )
    ax1.annotate(
        "Jul: Mumbai\nmonsoon spike",
        xy=(pd.Timestamp("2026-07-13"), oth_wk.loc["2026-07-13"]),
        xytext=(pd.Timestamp("2026-05-15"), 14),
        arrowprops=dict(arrowstyle="->", color=PALETTE["blue"], lw=1.0),
        fontsize=7.8,
        color=PALETTE["blue"],
    )
    ax1.annotate(
        "Oct 1: +1 min\nsystem-wide",
        xy=(pd.Timestamp("2026-10-05"), oth_wk.loc["2026-10-05"]),
        xytext=(pd.Timestamp("2026-09-18"), 15.5),
        arrowprops=dict(arrowstyle="->", color="#444444", lw=1.0),
        fontsize=7.8,
        color="#444444",
    )

    ax1.set_title("Weekly Late Delivery Share (%, Monday-start IST Weeks)")
    ax1.set_ylabel("Late Deliveries (%)")
    ax1.set_ylim(0, 80)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax1.legend(loc="upper left", fontsize=8.2, frameon=True, facecolor="white")

    bars = ax2.bar(
        ["On-Time\n1st Order\n(n=31,553)", "Late\n1st Order\n(n=1,179)"],
        [rep_ontime, rep_late],
        color=[PALETTE["teal"], PALETTE["vermilion"]],
        width=0.56,
    )
    for b in bars:
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5,
                 f"{b.get_height():.2f}%", ha="center", fontweight="bold", fontsize=10.5)

    ax2.annotate(
        f"-{rep_ontime - rep_late:.2f} pp\nrepeat drop",
        xy=(1, rep_late + 2),
        xytext=(0.5, 42),
        ha="center",
        fontsize=9.5,
        fontweight="bold",
        color=PALETTE["crimson"],
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FDF2F2", edgecolor=PALETTE["crimson"]),
    )
    ax2.set_title("30-Day Repeat Rate (Apr–Aug New Cohorts)")
    ax2.set_ylabel("30-Day Repeat Rate (%)")
    ax2.set_ylim(0, 85)

    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "06_store_ops_b03_and_retention.png")
    plt.close(fig)

    return {
        "rep_ontime": rep_ontime,
        "rep_late": rep_late,
        "b03_nov_rider_waste": b03_nov_rider_waste,
        "nb_nov_rider_waste": nb_nov_rider_waste,
        "b03_excess_min": b03_excess_min,
        "nb_excess_min": nb_excess_min,
    }


# ---------------------------------------------------------------------------
# Chart 7: Marketing CAC vs 90-Day LTV & Influencer City×Month Blowup
# ---------------------------------------------------------------------------
def plot_marketing(
    orders_del: pd.DataFrame,
    customers: pd.DataFrame,
    mkt: pd.DataFrame,
    ring_devices: set,
) -> dict:
    # Oct 2026 CAC
    oct_sp = mkt[(mkt["date_ist"] >= "2026-10-01") & (mkt["date_ist"] <= "2026-10-31")].groupby("channel")["spend_inr"].sum()
    oct_sg = customers[customers["signup_month_ist"] == "2026-10"].groupby("acquisition_channel").size()
    channels = ["referral", "meta_ads", "google_ads", "influencer"]
    oct_cac = (oct_sp / oct_sg).reindex(channels)

    # Non-fraud 90-day pre-Oct LTV for Apr-Jun cohorts (zero FEST50 distortion)
    nr_cust = customers[
        (~customers["device_id"].isin(ring_devices))
        & (customers["signup_month_ist"].isin(["2026-04", "2026-05", "2026-06"]))
    ][["customer_id", "acquisition_channel", "signup_ts_ist"]].copy()
    nr_cust["signup_dt"] = pd.to_datetime(nr_cust["signup_ts_ist"])

    ord_sub = orders_del[orders_del["customer_id"].isin(nr_cust["customer_id"])][
        ["customer_id", "order_ts_ist", "contribution_margin"]
    ].copy()
    ord_sub["order_dt"] = pd.to_datetime(ord_sub["order_ts_ist"])
    ord_m = ord_sub.merge(nr_cust[["customer_id", "signup_dt"]], on="customer_id", how="inner")
    ord_m["days"] = (ord_m["order_dt"] - ord_m["signup_dt"]).dt.total_seconds() / 86400.0
    ltv90_by_c = ord_m[ord_m["days"] <= 90.0].groupby("customer_id")["contribution_margin"].sum()
    nr_cust["ltv90"] = nr_cust["customer_id"].map(ltv90_by_c).fillna(0.0)
    ltv90_ch = nr_cust.groupby("acquisition_channel")["ltv90"].mean()

    # Influencer CAC by city x month (Sep, Oct, Nov)
    inf_sp = (
        mkt[mkt["channel"] == "influencer"]
        .assign(m=lambda d: d["date_ist"].str[:7])
        .pivot_table(index="city", columns="m", values="spend_inr", aggfunc="sum")
    )
    inf_sg = (
        customers[customers["acquisition_channel"] == "influencer"]
        .pivot_table(index="city", columns="signup_month_ist", values="customer_id", aggfunc="count")
    )
    inf_cac = (inf_sp / inf_sg).reindex(columns=["2026-09", "2026-10", "2026-11"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), gridspec_kw={"width_ratios": [1.05, 1.25]})
    fig.suptitle(
        "Marketing Verdict: Scale Referral, Hold Google/Meta, Cut Metro Influencer Burn",
        fontsize=13,
        fontweight="bold",
        y=1.02,
    )

    # Left: Oct CAC vs 90-day LTV (cap bar visually with clear callout for ₹3,711 so referral/meta/google remain legible)
    labels_ch = ["Referral", "Meta Ads", "Google Ads", "Influencer\n(Oct Burst)"]
    x = np.arange(len(labels_ch))
    w = 0.36
    cac_vals = oct_cac.values
    ltv_vals = [float(ltv90_ch.get(ch, np.nan)) for ch in channels]
    avg_ltv = float(np.nanmean(ltv_vals[:3]))

    # Plot true scale on clean horizontal bar? Better: plot full true scale with inset?
    # Let's keep ZERO-based HONEST scale — use log-free true bars, annotate clearly!
    bars_cac = ax1.bar(x - w / 2, cac_vals, width=w, color=[PALETTE["teal"], PALETTE["blue"], PALETTE["amber"], PALETTE["crimson"]],
                       label="Oct 2026 CAC (₹)")
    bars_ltv = ax1.bar(x[:3] + w / 2, ltv_vals[:3], width=w, color=PALETTE["light_gray"],
                       edgecolor="#555555", lw=0.7, label="90-Day CM LTV (₹, Apr–Jun cohorts)")
    ax1.axhline(avg_ltv, color="#444444", lw=1.0, ls=":", label=f"Avg 90-Day LTV (~₹{avg_ltv:.0f})")

    for b in bars_cac:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 55, f"₹{b.get_height():,.0f}",
                 ha="center", fontsize=8.3, fontweight="bold", color="#222222")
    for b in bars_ltv:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 55, f"₹{b.get_height():.0f}",
                 ha="center", fontsize=7.6, color="#555555")

    ax1.set_xticks(x, labels_ch)
    ax1.set_ylabel("₹ per Customer")
    ax1.set_ylim(0, 4300)
    ax1.set_title("Oct 2026 CAC vs. Non-Fraud 90-Day LTV\n(Influencer = 32× 90-day LTV!)")
    ax1.legend(loc="upper left", fontsize=8, frameon=True, facecolor="white")

    # Right: Heatmap of Influencer CAC by City x Month
    data_hm = inf_cac.values
    im = ax2.imshow(data_hm, cmap="YlOrRd", aspect="auto", vmin=1000, vmax=6000)
    ax2.grid(False)
    ax2.set_xticks([0, 1, 2], ["Sep 2026", "Oct 2026", "Nov 2026"])
    ax2.set_yticks(np.arange(len(inf_cac.index)), inf_cac.index)
    ax2.set_title("Influencer CAC by City × Month (₹)\nBengaluru, Delhi & Mumbai = 85% of Oct Spend")

    for i in range(data_hm.shape[0]):
        for j in range(data_hm.shape[1]):
            val = data_hm[i, j]
            txt_col = "white" if val > 3500 else "#222222"
            ax2.text(j, i, f"₹{val:,.0f}", ha="center", va="center",
                     fontsize=9.2, fontweight="bold", color=txt_col)

    cbar = fig.colorbar(im, ax=ax2, shrink=0.88)
    cbar.set_label("CAC (₹ / signup)")

    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "07_marketing_cac_vs_ltv.png")
    plt.close(fig)

    inf_monthly_sp = mkt[mkt["channel"] == "influencer"].assign(m=lambda d: d["date_ist"].str[:7]).groupby("m")["spend_inr"].sum()
    return {
        "oct_cac": oct_cac.to_dict(),
        "ltv90_ch": ltv90_ch.to_dict(),
        "inf_nov_spend": float(inf_monthly_sp.loc["2026-11"]),
        "inf_avg_spend": float(inf_monthly_sp.mean()),
    }


# ---------------------------------------------------------------------------
# Chart 8: Quantified 90-Day Action Plan (5 Ranked Actions)
# ---------------------------------------------------------------------------
def plot_90_day_plan(
    orders_del: pd.DataFrame,
    v5_stats: dict,
    fraud_stats: dict,
    ops_stats: dict,
    mkt_stats: dict,
) -> list[dict]:
    # 1. Replace FEST50 with margin-positive promo (Nov direct FEST50 discount = ₹74.3L/mo)
    nov = orders_del[orders_del["order_month_ist"] == "2026-11"]
    fest_nov_disc_lakh = float(nov.loc[nov["coupon_code"] == "FEST50", "discount"].sum() / 1e5)
    # Conservative 80-100% recovery range (allowing for modest retention promo investment)
    a1_low = round(fest_nov_disc_lakh * 0.80, 1)
    a1_high = round(fest_nov_disc_lakh * 1.00, 1)
    a1_mid = (a1_low + a1_high) / 2.0

    # 2. Dismantle Hyderabad fraud ring (Nov run-rate)
    a2_val = fraud_stats["nov_ring_lakh"]

    # 3. Roll out v5.0 to 100% of Tier-1 metros (monthly avg v4.9 Tier-1 sessions × +0.72 pp × ₹18–₹22 healthy CM)
    # Tier-1 cities: Bengaluru, Delhi, Hyderabad, Mumbai (3 months Sep-Nov -> /3 for monthly)
    sessions = pd.read_csv(CLEANED_DIR / "app_sessions_daily_clean.csv")
    sn_t1_49 = sessions[
        (sessions["date_ist"] >= "2026-09-01")
        & (sessions["date_ist"] <= "2026-11-30")
        & (sessions["app_version"] == 4.9)
        & (sessions["city"].isin(["Bengaluru", "Delhi", "Hyderabad", "Mumbai"]))
    ]
    monthly_t1_v49_sess = float(sn_t1_49["sessions"].sum() / 3.0)
    inc_orders_mo = monthly_t1_v49_sess * 0.0072  # conservative +0.72 pp Tier-1 lift
    a3_low = (inc_orders_mo * 18.13) / 1e5  # at Sep CM/order (pre-FEST50)
    a3_high = (inc_orders_mo * 22.00) / 1e5  # at healthy post-fraud CM
    a3_mid = (a3_low + a3_high) / 2.0

    # 4. Cut metro influencer burn (Nov spend ₹3.57L; Sep-Nov avg ₹5.30L)
    a4_low = mkt_stats["inf_nov_spend"] / 1e5
    a4_high = mkt_stats["inf_avg_spend"] / 1e5
    a4_mid = (a4_low + a4_high) / 2.0

    # 5. Fix B03 staffing (+6 pickers) & Oct 1 delivery latency (direct rider payout savings)
    a5_val = (ops_stats["b03_nov_rider_waste"] + ops_stats["nb_nov_rider_waste"]) / 1e5

    actions = [
        {
            "rank": 1,
            "label": "1. Replace FEST50 with\nmargin-positive promo (Days 1–7)",
            "impact_lakh": a1_mid,
            "range_str": f"+₹{a1_low:.1f}–₹{a1_high:.1f}L/mo",
            "color": PALETTE["crimson"],
            "kpi": "FEST50 disc/order, AOV, net rev/order, CM/order > ₹15",
        },
        {
            "rank": 2,
            "label": "2. Dismantle Hyderabad fraud\nring + refund controls (Days 1–14)",
            "impact_lakh": a2_val,
            "range_str": f"+₹{a2_val:.1f}L/mo",
            "color": PALETTE["vermilion"],
            "kpi": "Hyderabad refund/order (<₹4), flagged device blocks",
        },
        {
            "rank": 3,
            "label": "3. Roll out App v5.0 to 100%\nof Tier-1 metros (Days 15–45)",
            "impact_lakh": a3_mid,
            "range_str": f"+₹{a3_low:.1f}–₹{a3_high:.1f}L/mo*",
            "color": PALETTE["teal"],
            "kpi": "City-stratified conversion (+0.7pp lift vs v4.9 holdout)",
        },
        {
            "rank": 4,
            "label": "4. Cut metro influencer burn;\nshift to referral/meta (Days 7–30)",
            "impact_lakh": a4_mid,
            "range_str": f"+₹{a4_low:.1f}–₹{a4_high:.1f}L/mo",
            "color": PALETTE["blue"],
            "kpi": "Blended paid CAC < ₹175; 90-day LTV/CAC ≥ 1.0×",
        },
        {
            "rank": 5,
            "label": "5. Fix B03 (+6 pickers) &\nOct 1 latency drift (Days 15–60)",
            "impact_lakh": a5_val,
            "range_str": f"+₹{a5_val:.1f}L/mo + retention",
            "color": PALETTE["amber"],
            "kpi": "B03 late % (<6%), network avg delivery time (~10.3 min)",
        },
    ]

    # Plot top-down ranked.
    total_low = a1_low + a2_val + a3_low + a4_low + a5_val
    total_high = a1_high + a2_val + a3_high + a4_high + a5_val

    plot_actions = list(reversed(actions))
    y = np.arange(len(plot_actions))
    vals = [a["impact_lakh"] for a in plot_actions]
    cols = [a["color"] for a in plot_actions]
    lbls = [a["label"] for a in plot_actions]

    fig, ax = plt.subplots(figsize=(12.2, 5.5))
    bars = ax.barh(y, vals, color=cols, height=0.60)
    for b, a in zip(bars, plot_actions):
        ax.text(b.get_width() + 1.1, b.get_y() + b.get_height() / 2,
                a["range_str"], va="center", fontsize=9.8, fontweight="bold", color="#222222")

    ax.set_yticks(y, lbls, fontsize=9.5)
    ax.set_xlabel("Estimated Monthly Contribution Margin / Cash Impact (₹ Lakhs)")
    ax.set_xlim(0, 86)
    ax.set_title(
        f"90-Day Turnaround Plan: Ranked by Monthly ₹ Impact (Total ~₹{total_low:.0f}–₹{total_high:.0f}L/mo Turnaround)",
        fontsize=13,
        fontweight="bold",
        pad=12,
    )

    fig.text(
        0.01,
        -0.02,
        "*v5.0 incremental order CM valued at healthy post-FEST50 unit economics (~₹18–₹22/order). "
        "Action 5 shows direct rider payout savings only; reducing B03 late orders also protects ~13 pp 30-day repeat retention.",
        fontsize=8,
        color=PALETTE["gray"],
    )

    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "08_90_day_action_plan.png")
    plt.close(fig)

    return actions


# ---------------------------------------------------------------------------
# Main Runner & Executive Summary Markdown
# ---------------------------------------------------------------------------
def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    orders_del = pd.read_csv(CLEANED_DIR / "orders_delivered_clean.csv")
    customers = pd.read_csv(CLEANED_DIR / "customers_clean.csv")
    stores = pd.read_csv(CLEANED_DIR / "stores_clean.csv")
    mkt = pd.read_csv(CLEANED_DIR / "marketing_spend_clean.csv")
    sessions = pd.read_csv(CLEANED_DIR / "app_sessions_daily_clean.csv")
    recon = pd.read_csv(CLEANED_DIR / "monthly_reconciliation.csv")

    # Attach device_id for fraud-ring attribution.
    orders_del = orders_del.merge(customers[["customer_id", "device_id"]], on="customer_id", how="left")

    ring_devices, ring_riders = identify_ring_devices(orders_del)

    print("Generating Part B Board Report charts...")
    plot_raw_vs_clean(recon)
    wf_stats = plot_cm_waterfall(orders_del)
    fest_stats = plot_fest50(orders_del)
    v5_stats = plot_v5_simpsons(sessions)
    fraud_stats = plot_hyderabad_fraud(orders_del, ring_devices, ring_riders)
    ops_stats = plot_store_ops(orders_del, customers, stores)
    mkt_stats = plot_marketing(orders_del, customers, mkt, ring_devices)
    actions = plot_90_day_plan(orders_del, v5_stats, fraud_stats, ops_stats, mkt_stats)

    # Write concise Part B Board Summary markdown.
    wf_lines = [
        "| Waterfall Component | ₹ / Order |",
        "|---|---:|",
        f"| **Sep 2026 Starting CM / Order** | **₹{wf_stats['sep_cm']:+.2f}** |",
    ]
    for name, val in wf_stats["components"]:
        clean_name = name.replace("\n", " ")
        wf_lines.append(f"| {clean_name} | ₹{val:+.2f} |")
    wf_lines.append(f"| **Nov 2026 Ending CM / Order** | **₹{wf_stats['nov_cm']:+.2f}** |")
    wf_lines.append(f"| *Reconciliation Error* | *₹{wf_stats['recon_err']:.10f}* |")
    wf_md = "\n".join(wf_lines)

    action_lines = [
        "| Rank | Action | Monthly ₹ Impact | How to Measure |",
        "|---:|---|---:|---|",
    ]
    for a in actions:
        action_lines.append(
            f"| {a['rank']} | {a['label'].replace(chr(10), ' ')} | {a['range_str']} | {a['kpi']} |"
        )
    actions_md = "\n".join(action_lines)

    summary_md = f"""# Hack4Hack Analytics Challenge 2026 — Part B Board Report Summary

Generated by `03_part_b.py`. All 8 charts are saved in `outputs/charts/`.

## 1. Exact Sep → Nov 2026 CM/Order Waterfall Bridge

{wf_md}

## 2. Executive Verdicts (with Confidence Statements)

- **Dashboard Trust**: **Low without cleaning; misleading on net revenue.** Raw CSV inflates Nov GMV to **₹39.94 Cr** due to Pune's 100× paise bug (stores `P01–P03`, Sep 15+). The CEO's quoted BI dashboard (**₹2.04 Cr → ₹3.70 Cr, +81.5%**) matches paise-fixed raw rows (incl. duplicates, QA/S000, cancelled). Clean delivered GMV grew **+81.6%** (₹1.94 Cr → ₹3.53 Cr), but **net revenue grew only +41.3%** (₹1.90 Cr → ₹2.68 Cr). *Confidence: Very High (exact row-level audit).*
- **FEST50**: **Destroyer of unit economics — end immediately.** Accounts for **-₹83.40/order** direct subsidy plus **-₹8.26/order** from basket splitting. **{fest_stats['pct_existing']:.2f}%** of redemptions came from existing customers whose AOV dropped from **₹{fest_stats['aov_as']:.2f}** to **₹{fest_stats['aov_on']:.2f}** while orders/customer rose **+{(fest_stats['ord_on']/fest_stats['ord_as']-1)*100:.1f}%** (**{fest_stats['fest_bunch']:.1f}%** bunched in ₹299–₹350 vs **{fest_stats['sep_bunch']:.1f}%** in Sep). *Confidence: High (strong threshold bunching + within-customer drop).*
- **App v5.0**: **Keep and scale to 100% — do NOT roll back.** Apparent `-2.50 pp` aggregate drop (`{v5_stats['ov_49']:.3f}% → {v5_stats['ov_50']:.3f}%`) is pure Simpson's Paradox caused by skewed rollout (~85% Tier-2 vs ~12% Tier-1). Within every single city, v5.0 outperforms v4.9 by `+0.67` to `+0.77 pp` (weighted **+{v5_stats['w_diff']:.3f} pp**). *Confidence: High (consistent across all 7 cities; confirm via clean metro A/B holdout).*
- **Hyderabad Refunds**: **Organized insider fraud ring — not noise.** **4 riders** (`{', '.join(ring_riders)}`) and **126 accounts** on **9 devices** (`H02`/`H03`, 100% `UPI`, 100% `item_missing`) stole **₹{fraud_stats['ring_total_inr']/1e5:.2f} Lakhs** (**{fraud_stats['ring_share_pct']:.1f}%** of all 8-month refunds across 25 stores; **₹{fraud_stats['nov_ring_lakh']:.2f}L** in Nov alone). *Confidence: Very High (100% device/customer separation).*
- **Store Operations**: **B03 staffing collapse + Oct 1 congestion.** `B03` spiked from 3.0% to 55.7% late in week **`2026-09-07`** (68.6% late in Nov; only 7 pickers = 14.8 orders/day/picker). Across the other 24 stores, delivery time rose by **+{ops_stats['nb_excess_min']:.2f} min** on Oct 1. Late first orders slash 30-day repeat rate by **{ops_stats['rep_ontime'] - ops_stats['rep_late']:.2f} pp** (`{ops_stats['rep_ontime']:.2f}% → {ops_stats['rep_late']:.2f}%`). *Confidence: High (note: `current_pickers` has no historical snapshot, so verify past shift rosters operationally).*
- **Marketing Channels**: **Reallocate to Referral & Meta/Google; stop Metro Influencer burst.** Oct CAC: `referral` **₹{mkt_stats['oct_cac']['referral']:.2f}**, `meta_ads` **₹{mkt_stats['oct_cac']['meta_ads']:.2f}**, `google_ads` **₹{mkt_stats['oct_cac']['google_ads']:.2f}**, vs `influencer` **₹{mkt_stats['oct_cac']['influencer']:,.2f}** (over **₹5,197–₹5,735** in Bengaluru/Delhi/Mumbai). All non-fraud channels have nearly identical 90-day pre-Oct LTV (**₹114–₹117**). *Confidence: Medium-High (observational correlation; true incrementality requires geo-lift tests).*

## 3. Quantified 90-Day Action Plan

{actions_md}

## 4. Charts Generated in `outputs/charts/`
1. `01_raw_vs_clean_gmv_orders.png` — BI Dashboard vs Clean GMV, Net Revenue, Orders & Total CM
2. `02_sep_to_nov_cm_waterfall.png` — Exact Sep → Nov CM/Order Waterfall Bridge
3. `03_fest50_basket_splitting.png` — FEST50 ₹299 Threshold Bunching & Basket Splitting
4. `04_v5_simpsons_paradox.png` — App v5.0 Simpson's Paradox & Rollout Mix Skew
5. `05_hyderabad_fraud_ring.png` — Colluding Riders & Monthly Refund Decomposition
6. `06_store_ops_b03_and_retention.png` — Store B03 Weekly Late % & 30-Day Retention Penalty
7. `07_marketing_cac_vs_ltv.png` — Channel CAC vs 90-Day LTV & Influencer City×Month Heatmap
8. `08_90_day_action_plan.png` — Ranked 90-Day Turnaround Plan (₹ Lakhs/month)
"""

    summary_path = OUTPUT_DIR / "part_b_summary.md"
    summary_path.write_text(summary_md, encoding="utf-8")

    print(f"Saved 8 charts to: {CHARTS_DIR}")
    print(f"Saved Board Report summary to: {summary_path}")


if __name__ == "__main__":
    main()
