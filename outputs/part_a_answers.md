# Hack4Hack Analytics Challenge 2026 — Part A Answer Sheet

Generated reproducibly by `02_part_a.py` from `outputs/cleaned/`.

## Summary Answer Table (Copy for Page 1)

| Q | What to give | Your answer |
|---|---|---|
| **A1** | Clean delivered orders (integer) | **473,660** |
| **A2** | October 2026 net revenue (₹) | **₹24,441,777** |
| **A3** | CM per order: Sep 2026 · Nov 2026 (₹) | **₹18.13 · -₹69.92** |
| **A4** | July cohort size · 30-day repeat % | **7,297 · 71.50%** |
| **A5** | Repeat % late first order · on-time first order | **58.52% · 71.75%** |
| **A6** | `store_id` · first week above 25% (Monday) | **`B03` · `2026-09-07`** |
| **A7** | `rider_ids` · accounts · ₹ refunded | **`RD1598, RD6214, RD8567, RD9255` · 126 · ₹2,064,098** |
| **A8** | Conv % v4.9 · v5.0 · within-city diff (pp) · better/worse | **10.227% · 7.731% · +0.736 pp · better** |
| **A9** | % by existing customers · avg gmv Aug–Sep · Oct–Nov | **67.31% · ₹432.09 · ₹388.13** |
| **A10** | CAC google · meta · referral · influencer · cheapest · most expensive | **₹224.82 · ₹181.06 · ₹115.74 · ₹3,711.42 · `referral` · `influencer`** |

---

## Verification & Calculation Notes

- **A1 (Real orders)**: `473,660` clean delivered orders placed between `2026-04-01` and `2026-11-30` (IST).
- **A2 (October revenue)**: Exact sum = `₹24,441,776.73` across `82,858` clean delivered October (IST) orders → rounded `₹24,441,777`.
- **A3 (CM collapse)**: Sep 2026 = `₹18.1296` → **`₹18.13`**; Nov 2026 = `₹-69.9221` → **`-₹69.92`** (swing of **`₹-88.05`** per order).
- **A4 (July cohort repeat)**: Non-QA customers signed up ≥ `2026-04-01` IST with 1st clean delivered order in July 2026 IST = `7,297`; `5,217` placed a 2nd clean delivered order within `≤ 720` hours (`71.4951%`).
- **A5 (Late penalty)**: Apr–Aug 2026 first-order cohort (`n = 32,732`): late (`delivered_minutes > promised_minutes + 5`, `n = 1,179`) = `58.52%`; on-time (`n = 31,553`) = `71.75%` (**13.22 pp** drop).
- **A6 (Broken store)**: `B03` had **`68.60%`** late deliveries in Nov 2026 (next highest store is ~6.7%). Weekly late share jumped from `2.98%` (week of `2026-08-31`) to **`55.70%`** in the Monday-start IST week **`2026-09-07`**.
- **A7 (Hyderabad refund ring)**: Programmatically isolated **`4` riders** (`RD1598, RD6214, RD8567, RD9255`, stores `H02` & `H03`, 27.5%–29.5% refund rate vs ~3–5% baseline) and **`126` accounts** across **`9` shared devices** (exact 100% match with individual customer rule: ≥10 refunded orders & >50% refund rate). Every ring order was paid via `UPI` and every ring refund used reason `item_missing`. Total refunded = `₹2,064,098.22` → **`₹2,064,098`**.
- **A8 (v5.0 Simpson's Paradox)**: Aggregate conversion looks worse (`10.227%` vs `7.731%`), **but v5.0 beat v4.9 in every single city** by `+0.67` to `+0.77 pp` (v5.0 session-weighted diff = **`+0.736 pp`**, **`better`**).

| City | v4.9 Sessions | v5.0 Sessions | v4.9 Conv (%) | v5.0 Conv (%) | Diff (pp) |
|---|---:|---:|---:|---:|---:|
| Bengaluru | 3,749,751 | 506,914 | 11.165% | 11.874% | +0.709 |
| Delhi | 2,878,500 | 390,896 | 10.083% | 10.800% | +0.717 |
| Hyderabad | 2,308,867 | 311,715 | 9.611% | 10.357% | +0.746 |
| Jaipur | 158,723 | 899,654 | 4.808% | 5.560% | +0.752 |
| Lucknow | 158,456 | 898,143 | 4.337% | 5.010% | +0.673 |
| Mumbai | 3,306,635 | 449,206 | 10.598% | 11.336% | +0.738 |
| Pune | 269,124 | 1,525,241 | 6.078% | 6.852% | +0.774 |

- **A9 (FEST50 cannibalization)**: `64,802` of `96,277` clean delivered `FEST50` orders (`67.31%`) came from customers who already had a clean delivered order before `2026-10-01` IST. For those `20,441` existing customers who used `FEST50`, avg GMV dropped from **`₹432.09`** (Aug–Sep) to **`₹388.13`** (Oct–Nov). *(Sensitivity note: across all `57,423` pre-Oct existing customers, avg GMV was `₹429.57` in Aug–Sep vs `₹386.36` in Oct–Nov — the same ~₹43–₹44 basket-splitting drop.)*
- **A10 (October 2026 CAC)**:

| Channel | Oct Spend (₹) | Oct Non-QA Signups | Oct CAC (₹) |
|---|---:|---:|---:|
| `google_ads` | ₹641,183.22 | 2,852 | ₹224.82 |
| `meta_ads` | ₹431,818.65 | 2,385 | ₹181.06 |
| `referral` | ₹229,637.61 | 1,984 | ₹115.74 |
| `influencer` | ₹961,257.68 | 259 | ₹3,711.42 |

Cheapest: **`referral`** (`₹115.74`) · Most expensive: **`influencer`** (`₹3711.42`).
