# Kirana10 Analytics Challenge 2026 — Round 1 Solution

Reproducible Python pipeline solving Hack4Hack Analytics Challenge 2026 Round 1 (Part A exact answer sheet + Part B Board Report analysis and charts).

## Project Structure

```text
.
├── 01_audit_clean.py       # Audits raw CSVs, fixes bugs, computes CM model, saves cleaned data
├── 02_part_a.py            # Computes & verifies exact answers A1–A10
├── 03_part_b.py            # Generates 8 board-ready charts + quantified 90-day plan summary
├── requirements.txt        # Minimal Python dependencies (pandas, numpy, matplotlib)
├── README.md
└── outputs/
    ├── cleaned/            # Cleaned CSV datasets + monthly reconciliation table
    ├── charts/             # 8 PNG charts (200 DPI, honest zero-based axes)
    ├── audit_summary.md    # Full data audit & raw-vs-clean GMV/orders bridge
    ├── part_a_answers.md   # Copy-ready Page 1 Answer Sheet + derivation notes
    └── part_b_summary.md   # Waterfall reconciliation, verdicts & ranked 90-day plan
```

## Setup & Reproduce

Install dependencies:

```bash
pip install -r requirements.txt
```

Each script automatically looks for the 6 raw CSVs in `data/` first, falling back to `Kirana10_Round1_Dataset/`. Run all three stages in order:

```bash
python3 01_audit_clean.py
python3 02_part_a.py
python3 03_part_b.py
```

## Data Cleaning Rules Applied (`01_audit_clean.py`)

1. **POS Paise-vs-Rupees (100×) Fix**: Stores `P01`, `P02`, `P03` from `2026-09-15` IST onward (`21,321` deduped rows) divided by `100` on `gmv`, `discount`, and `delivery_fee`. Confirmed `refunds.csv` stayed in rupees.
2. **Exact Deduplication**: Removed `2,886` exact duplicate retry rows from `orders.csv`.
3. **Test Data Removal**: Removed `240` `QA*` customer accounts, lab store `S000`, `2,532` linked deduped orders (incl. `TESTFREE`), and `66` linked refunds.
4. **Timezone & Weeks**: Converted all `*_ts_utc` timestamps to IST (`Asia/Kolkata`, UTC+5:30) with Monday-start weeks.
5. **Cost Model**: Computed Finance's exact contribution margin formula on the `473,660` clean delivered orders.

## Key Generated Outputs

- `outputs/audit_summary.md` — Quantifies how each bug distorts raw vs. clean GMV/orders.
- `outputs/part_a_answers.md` — Verified answers A1–A10 formatted to exact PDF precision.
- `outputs/part_b_summary.md` — Exact Sep→Nov CM/order waterfall bridge, executive verdicts, and ranked 90-day plan.
- `outputs/charts/*.png` — 8 Board Report figures covering dashboard trust, waterfall bridge, FEST50, App v5.0 Simpson's Paradox, Hyderabad fraud ring, store operations (`B03`), marketing CAC vs. LTV, and the 90-day action plan.

## Interactive Board Dashboard (`dashboard/`)

Static, Vercel-ready React + Vite + Tailwind + Recharts app powered strictly by aggregated, non-PII JSON (`dashboard/src/data/dashboard_data.json`):

```bash
python3 export_dashboard_data.py
cd dashboard && npm install && npm run build
```

Deploy to Vercel by setting the **Root Directory** to `dashboard` (Vite preset auto-detected; `vercel.json` handles SPA routing).

