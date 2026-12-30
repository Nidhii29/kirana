import React, { useMemo, useState } from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
  Cell,
} from "recharts";
import { ShieldAlert, Smartphone, Tag, Store, Megaphone } from "lucide-react";
import { fmtInr, fmtLakh } from "../utils/format";

const SUB_TABS = [
  { id: "fest50", label: "FEST50", icon: Tag },
  { id: "v5", label: "App v5.0", icon: Smartphone },
  { id: "fraud", label: "Hyderabad Fraud", icon: ShieldAlert },
  { id: "stores", label: "Store Ops", icon: Store },
  { id: "marketing", label: "Marketing CAC", icon: Megaphone },
];

function MiniStat({ label, value, sub, tone = "slate" }) {
  const color =
    tone === "red"
      ? "text-rose-400"
      : tone === "teal"
      ? "text-emerald-400"
      : tone === "amber"
      ? "text-amber-400"
      : "text-slate-100";
  return (
    <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3.5">
      <div className="text-[11px] uppercase tracking-wider text-slate-400">{label}</div>
      <div className={`text-xl font-bold mt-1 tabular-nums ${color}`}>{value}</div>
      {sub && <div className="text-[11px] text-slate-500 mt-0.5 tabular-nums">{sub}</div>}
    </div>
  );
}

function Fest50Panel({ fest50 }) {
  const s = fest50.summary;
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <MiniStat
          label="Existing Customer Share"
          value={`${s.existing_pct.toFixed(2)}%`}
          sub={`${s.existing_users.toLocaleString("en-IN")} existing users`}
          tone="red"
        />
        <MiniStat
          label="₹299–₹350 Bunching"
          value={`${s.fest_bunch_pct.toFixed(1)}%`}
          sub={`vs. ${s.sep_bunch_pct.toFixed(1)}% in Sep baseline`}
          tone="amber"
        />
        <MiniStat
          label="Existing User AOV"
          value={`₹${s.existing_aov_aug_sep.toFixed(0)} → ₹${s.existing_aov_oct_nov.toFixed(0)}`}
          sub={`${((s.existing_aov_oct_nov / s.existing_aov_aug_sep - 1) * 100).toFixed(1)}% basket split`}
          tone="red"
        />
        <MiniStat
          label="Orders / Active User (2 mo)"
          value={`${s.existing_ord_per_cust_as.toFixed(2)} → ${s.existing_ord_per_cust_on.toFixed(2)}`}
          sub={`+${((s.existing_ord_per_cust_on / s.existing_ord_per_cust_as - 1) * 100).toFixed(1)}% frequency`}
          tone="slate"
        />
      </div>

      <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-5">
        <h3 className="text-base font-semibold text-slate-100">
          Order GMV Distribution: Massive Threshold Bunching Above ₹299
        </h3>
        <p className="text-xs text-slate-400 mt-0.5 mb-4">
          Share of orders in ₹25 GMV bins (Sep baseline vs. Oct–Nov FEST50 orders, clipped at ₹900)
        </p>
        <div className="h-[320px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={fest50.bins} margin={{ top: 10, right: 16, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="bin_label" stroke="#94a3b8" fontSize={10} interval={2} />
              <YAxis stroke="#94a3b8" fontSize={12} tickFormatter={(v) => `${v}%`} />
              <Tooltip
                contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                formatter={(v, name) => [`${Number(v).toFixed(2)}%`, name]}
              />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <ReferenceLine
                x="₹300"
                stroke="#f59e0b"
                strokeWidth={2}
                strokeDasharray="4 4"
                label={{ value: "₹299 min", fill: "#fbbf24", fontSize: 11, position: "top" }}
              />
              <Bar dataKey="sep_pct" name="Sep Baseline (%)" fill="#38bdf8" fillOpacity={0.75} />
              <Bar dataKey="fest50_pct" name="FEST50 Orders (%)" fill="#f97316" fillOpacity={0.88} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="text-xs text-slate-400 mt-3">
          <strong className="text-amber-300">Verdict (High Confidence):</strong> Kill FEST50 immediately. Existing
          customers split baskets to qualify twice, erasing{" "}
          <strong className="text-rose-400">{fmtLakh(s.nov_fest50_discount_lakh)}</strong> in November discounts alone.
        </p>
      </div>
    </div>
  );
}

function V5Panel({ v5 }) {
  const [mode, setMode] = useState("city"); // "overall" | "city"
  const ov = v5.overall;

  const overallData = [
    {
      name: "ALL CITIES AGGREGATE",
      conv_49: ov.conv_49,
      conv_50: ov.conv_50,
      diff_pp: ov.diff_pp,
      v50_share_pct: 28.0,
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl bg-slate-900/80 border border-slate-800 p-4">
        <div>
          <h3 className="text-base font-semibold text-slate-100">
            App v5.0 Conversion Test (Sep–Nov 2026) — Simpson&apos;s Paradox Check
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            {mode === "overall"
              ? "Misleading aggregate view: v5.0 looks -2.50 pp WORSE because 85% of Tier-2 traffic got v5.0 vs. only 12% of Tier-1."
              : `True within-city view: v5.0 BEATS v4.9 in all 7 cities (weighted lift +${ov.weighted_within_city_diff_pp.toFixed(3)} pp).`}
          </p>
        </div>
        <div className="inline-flex rounded-lg bg-slate-950 border border-slate-800 p-1">
          <button
            onClick={() => setMode("overall")}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
              mode === "overall" ? "bg-rose-500 text-white" : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Overall Aggregate (-2.50 pp)
          </button>
          <button
            onClick={() => setMode("city")}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
              mode === "city" ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Within-City (+0.736 pp)
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-5">
        <div className="lg:col-span-3 rounded-xl bg-slate-900/80 border border-slate-800 p-5">
          <h4 className="text-sm font-semibold text-slate-200 mb-3">
            {mode === "overall"
              ? "Pooled Conversion Rate (%) — Naive Rollback Trap"
              : "City-by-City Conversion Rate (%) — Consistent Lift Everywhere"}
          </h4>
          <div className="h-[310px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={mode === "overall" ? overallData : v5.by_city}
                layout="vertical"
                margin={{ top: 6, right: 24, left: 20, bottom: 6 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" domain={[0, 14]} stroke="#94a3b8" fontSize={12} tickFormatter={(v) => `${v}%`} />
                <YAxis
                  type="category"
                  dataKey={mode === "overall" ? "name" : "city"}
                  stroke="#cbd5e1"
                  fontSize={mode === "overall" ? 10 : 12}
                  width={mode === "overall" ? 120 : 86}
                />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                  formatter={(v, name) => [`${Number(v).toFixed(3)}%`, name]}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="conv_49" name="App v4.9" fill="#64748b" radius={[0, 3, 3, 0]} />
                <Bar dataKey="conv_50" name="App v5.0" fill={mode === "overall" ? "#f43f5e" : "#10b981"} radius={[0, 3, 3, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-2 rounded-xl bg-slate-900/80 border border-slate-800 p-5">
          <h4 className="text-sm font-semibold text-slate-200 mb-3">
            Why Overall Lies: v5.0 Rollout Share (%)
          </h4>
          <div className="h-[310px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={v5.by_city} layout="vertical" margin={{ top: 6, right: 20, left: 10, bottom: 6 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" domain={[0, 100]} stroke="#94a3b8" fontSize={12} tickFormatter={(v) => `${v}%`} />
                <YAxis type="category" dataKey="city" stroke="#cbd5e1" fontSize={12} width={80} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                  formatter={(v) => [`${Number(v).toFixed(1)}%`, "v5.0 Session Share"]}
                />
                <Bar dataKey="v50_share_pct" radius={[0, 4, 4, 0]}>
                  {v5.by_city.map((c) => (
                    <Cell key={c.city} fill={c.tier === "Tier-1" ? "#38bdf8" : "#f59e0b"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="text-[11px] text-slate-400 mt-2">
            Blue = Tier-1 metros (~12% on v5.0) · Amber = Tier-2 cities (~85% on v5.0).
          </p>
        </div>
      </div>

      <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/30 px-4 py-2.5 text-xs text-emerald-200">
        <strong>Verdict (High Confidence):</strong> <strong>Do NOT roll back v5.0.</strong> Roll it out to 100% of
        Bengaluru, Mumbai, Delhi, and Hyderabad (~4.1M monthly v4.9 sessions left at +0.72 pp lift).
      </div>
    </div>
  );
}

function FraudPanel({ fraud }) {
  const s = fraud.summary;
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <MiniStat
          label="Total Stolen by Ring"
          value={`₹${s.total_refund_lakh.toFixed(2)}L`}
          sub={`${s.share_of_all_refunds_pct.toFixed(1)}% of ALL 8-mo refunds`}
          tone="red"
        />
        <MiniStat
          label="November Run-Rate"
          value={`₹${s.nov_ring_lakh.toFixed(2)}L/mo`}
          sub={`Stores ${s.stores.join(" & ")}`}
          tone="red"
        />
        <MiniStat
          label="Colluding Riders"
          value={`${s.rider_count} riders`}
          sub={s.rider_ids.join(", ")}
          tone="amber"
        />
        <MiniStat
          label="Accounts & Pattern"
          value={`${s.account_count} accts / ${s.device_count} devices`}
          sub={`${s.payment_method} · ${s.reason}`}
          tone="slate"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-5">
          <h3 className="text-sm font-semibold text-slate-100 mb-3">
            Top 12 Riders by Total Refunded ₹ (Apr–Nov)
          </h3>
          <div className="h-[320px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={[...fraud.top_riders].reverse()}
                layout="vertical"
                margin={{ top: 4, right: 20, left: 10, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#94a3b8" fontSize={12} tickFormatter={(v) => `₹${v}L`} />
                <YAxis type="category" dataKey="rider_id" stroke="#cbd5e1" fontSize={11} width={66} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                  formatter={(v, _n, p) => [
                    `₹${Number(v).toFixed(2)}L (${p.payload.refund_rate_pct}% rate · ${p.payload.store_id})`,
                    "Total Refunded",
                  ]}
                />
                <Bar dataKey="refund_lakh" radius={[0, 4, 4, 0]}>
                  {[...fraud.top_riders].reverse().map((r) => (
                    <Cell key={r.rider_id} fill={r.is_ring ? "#e11d48" : "#475569"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-5">
          <h3 className="text-sm font-semibold text-slate-100 mb-3">
            Monthly Refunds: Ring vs. All Other Customers (₹ Lakhs)
          </h3>
          <div className="h-[320px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={fraud.monthly} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="month_label" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} tickFormatter={(v) => `₹${v}L`} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                  formatter={(v, name) => [fmtLakh(v), name]}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="other_lakh" stackId="r" name="All Other Customers" fill="#0284c7" />
                <Bar dataKey="ring_lakh" stackId="r" name="Hyderabad Ring" fill="#e11d48" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

function StoreOpsPanel({ storeOps }) {
  const [selectedStore, setSelectedStore] = useState("B03");
  const meta = storeOps.stores.find((s) => s.store_id === selectedStore) || storeOps.stores[0];

  const weeklyData = useMemo(() => {
    const storeWk = storeOps.weekly_by_store[selectedStore] || [];
    const benchMap = Object.fromEntries(
      (storeOps.weekly_by_store.ALL_OTHER_24 || []).map((w) => [w.week_start_ist, w.late_pct])
    );
    return storeWk.map((w) => ({
      week: w.week_start_ist.slice(5),
      full_week: w.week_start_ist,
      store_late: w.late_pct,
      bench_late: benchMap[w.week_start_ist] ?? null,
      orders: w.orders,
    }));
  }, [storeOps, selectedStore]);

  const rp = storeOps.retention_penalty;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl bg-slate-900/80 border border-slate-800 p-4">
        <div>
          <h3 className="text-base font-semibold text-slate-100">
            Weekly Late Delivery % — All 25 Dark Stores
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Monday-start IST weeks · Late = delivered &gt; promised + 5 min
          </p>
        </div>
        <label className="flex items-center gap-2 text-xs text-slate-400">
          Select Store
          <select
            value={selectedStore}
            onChange={(e) => setSelectedStore(e.target.value)}
            className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
          >
            {storeOps.stores.map((st) => (
              <option key={st.store_id} value={st.store_id}>
                {st.store_id} · {st.city} ({st.nov_late_pct.toFixed(1)}% Nov late)
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <MiniStat
          label={`${meta.store_id} Nov Late Share`}
          value={`${meta.nov_late_pct.toFixed(2)}%`}
          sub={meta.first_week_gt25 ? `First >25%: ${meta.first_week_gt25}` : "Never breached 25%"}
          tone={meta.nov_late_pct > 25 ? "red" : "teal"}
        />
        <MiniStat
          label="Avg Delivery Time (Nov)"
          value={`${meta.nov_avg_del_min.toFixed(1)} min`}
          sub={`${meta.nov_orders.toLocaleString("en-IN")} delivered orders`}
        />
        <MiniStat
          label="Picker Staffing Today"
          value={`${meta.current_pickers} pickers`}
          sub={`${meta.nov_ord_per_day_per_picker.toFixed(1)} orders/day/picker`}
          tone={meta.nov_ord_per_day_per_picker > 13 ? "amber" : "slate"}
        />
        <MiniStat
          label="Late 1st-Order Penalty"
          value={`${rp.diff_pp.toFixed(2)} pp`}
          sub={`30d repeat: ${rp.ontime_repeat_pct}% vs ${rp.late_repeat_pct}%`}
          tone="red"
        />
      </div>

      <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-5">
        <div className="h-[320px]">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={weeklyData} margin={{ top: 10, right: 20, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="week" stroke="#94a3b8" fontSize={10} interval={3} />
              <YAxis stroke="#94a3b8" fontSize={12} domain={[0, meta.nov_late_pct > 25 ? 80 : 28]} tickFormatter={(v) => `${v}%`} />
              <Tooltip
                contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                labelFormatter={(_, p) => (p && p[0] ? `Week of ${p[0].payload.full_week}` : "")}
                formatter={(v, name) => [`${Number(v).toFixed(2)}%`, name]}
              />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <ReferenceLine
                y={25}
                stroke="#f59e0b"
                strokeDasharray="5 4"
                label={{ value: "25% alert", fill: "#fbbf24", fontSize: 11, position: "insideTopRight" }}
              />
              <Line
                type="monotone"
                dataKey="store_late"
                name={`${selectedStore} Late %`}
                stroke="#f43f5e"
                strokeWidth={2.5}
                dot={{ r: 2.5 }}
              />
              <Line
                type="monotone"
                dataKey="bench_late"
                name="Other 24 Stores Benchmark (%)"
                stroke="#38bdf8"
                strokeWidth={2}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <p className="text-xs text-slate-400 mt-3">
          Across the other 24 stores, median delivery time also jumped <strong className="text-amber-300">+0.99 min</strong>{" "}
          starting October 1 when FEST50 overloaded dark stores (direct rider cost: ₹{storeOps.rider_waste_nov_lakh.total.toFixed(2)}L/mo total across B03 + network drift).
        </p>
      </div>
    </div>
  );
}

function MarketingPanel({ marketing }) {
  const getHeatBg = (val) => {
    if (val >= 5000) return "bg-rose-600/80 text-white";
    if (val >= 2000) return "bg-amber-600/60 text-amber-50";
    if (val >= 1400) return "bg-amber-500/20 text-amber-200";
    return "bg-slate-800/70 text-slate-200";
  };

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-5">
          <h3 className="text-base font-semibold text-slate-100">
            Oct 2026 CAC vs. Non-Fraud 90-Day LTV (₹)
          </h3>
          <p className="text-xs text-slate-400 mt-0.5 mb-4">
            Pre-Oct CM LTV of Apr–Jun cohorts averages ₹{marketing.avg_ltv_90d.toFixed(0)} across channels
          </p>
          <div className="h-[310px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={marketing.channels} margin={{ top: 10, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="label" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} tickFormatter={(v) => `₹${v}`} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                  formatter={(v, name) => [fmtInr(v), name]}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <ReferenceLine y={marketing.avg_ltv_90d} stroke="#10b981" strokeDasharray="4 4" />
                <Bar dataKey="oct_cac" name="Oct 2026 CAC" radius={[4, 4, 0, 0]}>
                  {marketing.channels.map((c) => (
                    <Cell
                      key={c.channel}
                      fill={c.channel === "influencer" ? "#e11d48" : c.channel === "referral" ? "#10b981" : "#38bdf8"}
                    />
                  ))}
                </Bar>
                <Bar dataKey="benchmark_ltv_90d" name="90-Day CM LTV (~₹115)" fill="#64748b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-5">
          <h3 className="text-base font-semibold text-slate-100">
            Influencer CAC Heatmap (City × Month, ₹)
          </h3>
          <p className="text-xs text-slate-400 mt-0.5 mb-4">
            Bengaluru, Delhi &amp; Mumbai drove 85% of October influencer burn at ₹5,197–₹5,735 CAC
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-center border-separate border-spacing-1.5 tabular-nums">
              <thead>
                <tr className="text-xs uppercase text-slate-400">
                  <th className="text-left px-2 py-1">City</th>
                  <th className="px-2 py-1">Sep 2026</th>
                  <th className="px-2 py-1">Oct 2026</th>
                  <th className="px-2 py-1">Nov 2026</th>
                </tr>
              </thead>
              <tbody>
                {marketing.influencer_city_month.map((row) => (
                  <tr key={row.city}>
                    <td className="text-left px-2 py-1.5 font-medium text-slate-200 whitespace-nowrap">
                      {row.city}
                      <span className="ml-1.5 text-[10px] text-slate-500">{row.tier}</span>
                    </td>
                    <td className={`rounded-md px-2 py-1.5 font-semibold ${getHeatBg(row.sep_cac)}`}>
                      ₹{row.sep_cac.toLocaleString("en-IN")}
                    </td>
                    <td className={`rounded-md px-2 py-1.5 font-bold ${getHeatBg(row.oct_cac)}`}>
                      ₹{row.oct_cac.toLocaleString("en-IN")}
                    </td>
                    <td className={`rounded-md px-2 py-1.5 font-semibold ${getHeatBg(row.nov_cac)}`}>
                      ₹{row.nov_cac.toLocaleString("en-IN")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-xs text-slate-400 mt-3">
            <strong className="text-emerald-400">Action:</strong> Cut metro influencer spend (Nov: ₹
            {marketing.inf_nov_spend_lakh.toFixed(2)}L/mo; Sep–Nov avg: ₹{marketing.inf_avg_spend_lakh.toFixed(2)}L/mo)
            and reallocate to <strong className="text-slate-200">Referral (₹115.74 CAC)</strong> and Meta Ads.
          </p>
        </div>
      </div>
    </div>
  );
}

export default function DiagnosticsView({ data }) {
  const [subTab, setSubTab] = useState("fest50");

  return (
    <div className="space-y-5">
      {/* Sub-navigation pills */}
      <div className="flex flex-wrap gap-2">
        {SUB_TABS.map(({ id, label, icon: Icon }) => {
          const active = subTab === id;
          return (
            <button
              key={id}
              onClick={() => setSubTab(id)}
              className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium border transition ${
                active
                  ? "bg-sky-500/15 border-sky-500/60 text-sky-300"
                  : "bg-slate-900/70 border-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700"
              }`}
            >
              <Icon className="w-4 h-4" />
              {label}
            </button>
          );
        })}
      </div>

      {subTab === "fest50" && <Fest50Panel fest50={data.fest50} />}
      {subTab === "v5" && <V5Panel v5={data.v5_conversion} />}
      {subTab === "fraud" && <FraudPanel fraud={data.hyderabad_fraud} />}
      {subTab === "stores" && <StoreOpsPanel storeOps={data.store_ops} />}
      {subTab === "marketing" && <MarketingPanel marketing={data.marketing} />}
    </div>
  );
}
