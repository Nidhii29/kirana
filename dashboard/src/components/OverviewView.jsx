import React, { useMemo, useState } from "react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  ComposedChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
} from "recharts";
import { AlertTriangle, TrendingUp, Package, IndianRupee, Clock, Filter } from "lucide-react";
import { MONTH_SHORT, fmtCr, fmtInr, fmtInt, fmtLakh, fmtSignedInr } from "../utils/format";

function KpiCard({ label, value, sub, icon: Icon, tone = "slate" }) {
  const toneStyles = {
    slate: "text-slate-100 border-slate-800",
    teal: "text-emerald-400 border-emerald-900/50",
    red: "text-rose-400 border-rose-900/50",
    sky: "text-sky-400 border-sky-900/50",
    amber: "text-amber-400 border-amber-900/50",
  };
  return (
    <div className={`rounded-xl bg-slate-900/80 border p-4 shadow-sm ${toneStyles[tone]}`}>
      <div className="flex items-center justify-between text-xs uppercase tracking-wider text-slate-400">
        <span>{label}</span>
        <Icon className="w-4 h-4 text-slate-500" />
      </div>
      <div className={`mt-2 text-2xl font-bold tabular-nums ${toneStyles[tone].split(" ")[0]}`}>
        {value}
      </div>
      {sub && <div className="mt-1 text-xs text-slate-400 tabular-nums">{sub}</div>}
    </div>
  );
}

export default function OverviewView({ data }) {
  const [selectedMonth, setSelectedMonth] = useState("ALL");
  const [selectedCity, setSelectedCity] = useState("ALL");
  const [showRawBug, setShowRawBug] = useState(false);

  const filtered = useMemo(() => {
    return data.monthly_city_channel.filter((r) => {
      if (selectedMonth !== "ALL" && r.month_ist !== selectedMonth) return false;
      if (selectedCity !== "ALL" && r.city !== selectedCity) return false;
      return true;
    });
  }, [data.monthly_city_channel, selectedMonth, selectedCity]);

  const kpis = useMemo(() => {
    const orders = filtered.reduce((s, r) => s + r.orders, 0);
    const gmv = filtered.reduce((s, r) => s + r.gmv, 0);
    const netRev = filtered.reduce((s, r) => s + r.net_revenue, 0);
    const cm = filtered.reduce((s, r) => s + r.cm, 0);
    const late = filtered.reduce((s, r) => s + r.late_orders, 0);
    const festDisc = filtered.reduce((s, r) => s + r.fest50_discount, 0);
    return {
      orders,
      gmvCr: gmv / 1e7,
      netRevCr: netRev / 1e7,
      cmLakh: cm / 1e5,
      cmPerOrder: orders > 0 ? cm / orders : 0,
      latePct: orders > 0 ? (late / orders) * 100 : 0,
      festDiscLakh: festDisc / 1e5,
    };
  }, [filtered]);

  const cityMonthlyTrend = useMemo(() => {
    const byMonth = {};
    data.meta.months.forEach((m) => {
      byMonth[m] = { month_ist: m, month_label: MONTH_SHORT[m], orders: 0, cm: 0, gmv: 0, net_rev: 0 };
    });
    data.monthly_city_channel.forEach((r) => {
      if (selectedCity !== "ALL" && r.city !== selectedCity) return;
      byMonth[r.month_ist].orders += r.orders;
      byMonth[r.month_ist].cm += r.cm;
      byMonth[r.month_ist].gmv += r.gmv;
      byMonth[r.month_ist].net_rev += r.net_revenue;
    });
    return data.meta.months.map((m) => ({
      month_label: MONTH_SHORT[m],
      orders_k: Number((byMonth[m].orders / 1000).toFixed(2)),
      cm_lakh: Number((byMonth[m].cm / 1e5).toFixed(2)),
      gmv_cr: Number((byMonth[m].gmv / 1e7).toFixed(3)),
      net_rev_cr: Number((byMonth[m].net_rev / 1e7).toFixed(3)),
    }));
  }, [data, selectedCity]);

  const reconChartData = useMemo(
    () =>
      data.monthly_reconciliation.map((r) => ({
        month_label: r.month_label,
        raw_gmv_cr: r.raw_gmv_cr,
        bi_gmv_cr: r.paise_fixed_all_gmv_cr,
        clean_gmv_cr: r.clean_del_gmv_cr,
        net_rev_cr: r.clean_del_net_rev_cr,
      })),
    [data.monthly_reconciliation]
  );

  return (
    <div className="space-y-6">
      {/* Filters Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl bg-slate-900/70 border border-slate-800 px-4 py-3">
        <div className="flex items-center gap-2 text-sm text-slate-300 font-medium">
          <Filter className="w-4 h-4 text-sky-400" />
          <span>Interactive Slice (KPIs &amp; Orders vs. CM)</span>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-2 text-xs text-slate-400">
            Month
            <select
              value={selectedMonth}
              onChange={(e) => setSelectedMonth(e.target.value)}
              className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
            >
              <option value="ALL">All (Apr–Nov)</option>
              {data.meta.months.map((m) => (
                <option key={m} value={m}>
                  {MONTH_SHORT[m]} 2026
                </option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-2 text-xs text-slate-400">
            City
            <select
              value={selectedCity}
              onChange={(e) => setSelectedCity(e.target.value)}
              className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
            >
              <option value="ALL">All 7 Cities</option>
              {data.meta.cities.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {/* Live KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <KpiCard
          label="Clean Delivered Orders"
          value={fmtInt(kpis.orders)}
          sub={selectedMonth === "ALL" ? "Apr–Nov 2026 (IST)" : `${MONTH_SHORT[selectedMonth]} 2026`}
          icon={Package}
          tone="sky"
        />
        <KpiCard
          label="Clean Delivered GMV"
          value={fmtCr(kpis.gmvCr)}
          sub={`Avg ₹${kpis.orders ? Math.round((kpis.gmvCr * 1e7) / kpis.orders) : 0} / order`}
          icon={TrendingUp}
          tone="slate"
        />
        <KpiCard
          label="Clean Net Revenue"
          value={fmtCr(kpis.netRevCr)}
          sub={`FEST50 disc: ${fmtLakh(kpis.festDiscLakh)}`}
          icon={IndianRupee}
          tone="amber"
        />
        <KpiCard
          label="Total Contribution Margin"
          value={fmtLakh(kpis.cmLakh, true)}
          sub={kpis.cmLakh >= 0 ? "Profitable slice" : "Loss-making slice"}
          icon={IndianRupee}
          tone={kpis.cmLakh >= 0 ? "teal" : "red"}
        />
        <KpiCard
          label="Avg CM / Order"
          value={fmtSignedInr(kpis.cmPerOrder)}
          sub={`Late share: ${kpis.latePct.toFixed(2)}%`}
          icon={Clock}
          tone={kpis.cmPerOrder >= 0 ? "teal" : "red"}
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Raw vs Clean Reconciliation */}
        <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-5">
          <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
            <div>
              <h3 className="text-base font-semibold text-slate-100">
                Dashboard vs. Clean GMV &amp; Net Revenue
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                All-India monthly reconciliation (₹ Cr) · Zero-based axis
              </p>
            </div>
            <button
              onClick={() => setShowRawBug((v) => !v)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium border transition ${
                showRawBug
                  ? "bg-amber-500/20 border-amber-500/60 text-amber-300"
                  : "bg-slate-800 border-slate-700 text-slate-300 hover:border-slate-500"
              }`}
            >
              {showRawBug ? "Hide Raw 100× Bug" : "Show Raw 100× Bug"}
            </button>
          </div>
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={reconChartData} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="month_label" stroke="#94a3b8" fontSize={12} />
                <YAxis
                  stroke="#94a3b8"
                  fontSize={12}
                  domain={[0, showRawBug ? 42 : 4.2]}
                  tickFormatter={(v) => `₹${v}`}
                />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                  formatter={(v, name) => [`₹${Number(v).toFixed(2)} Cr`, name]}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {showRawBug && (
                  <Line
                    type="monotone"
                    dataKey="raw_gmv_cr"
                    name="Uncleaned Raw GMV (Pune 100×)"
                    stroke="#f59e0b"
                    strokeWidth={2.5}
                    strokeDasharray="5 4"
                    dot={{ r: 3 }}
                  />
                )}
                <Line
                  type="monotone"
                  dataKey="bi_gmv_cr"
                  name="BI Dashboard GMV (paise-fixed)"
                  stroke="#94a3b8"
                  strokeWidth={2}
                  dot={{ r: 3 }}
                />
                <Line
                  type="monotone"
                  dataKey="clean_gmv_cr"
                  name="Clean Delivered GMV (+81.6%)"
                  stroke="#38bdf8"
                  strokeWidth={2.5}
                  dot={{ r: 3.5 }}
                />
                <Line
                  type="monotone"
                  dataKey="net_rev_cr"
                  name="Clean Net Revenue (+41.3%)"
                  stroke="#10b981"
                  strokeWidth={2.5}
                  dot={{ r: 3.5 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 flex items-start gap-2 rounded-lg bg-amber-500/10 border border-amber-500/30 px-3 py-2 text-xs text-amber-200/90">
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-400" />
            <span>
              <strong>Audit finding:</strong> Pune stores (P01–P03) logged paise instead of rupees from{" "}
              <span className="font-mono">2026-09-15</span>, inflating raw Nov GMV to <strong>₹39.94 Cr</strong>.
              Removing 2,886 duplicates &amp; 2,532 QA/S000 orders yields clean delivered GMV of{" "}
              <strong>₹3.53 Cr</strong> vs. net revenue of <strong>₹2.68 Cr</strong>.
            </span>
          </div>
        </div>

        {/* Orders vs Total CM */}
        <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-5">
          <div className="mb-4">
            <h3 className="text-base font-semibold text-slate-100">
              Orders Surged While Monthly CM Collapsed ({selectedCity === "ALL" ? "All Cities" : selectedCity})
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Clean delivered orders (&apos;000) vs. total contribution margin (₹ Lakhs)
            </p>
          </div>
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={cityMonthlyTrend} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="month_label" stroke="#94a3b8" fontSize={12} />
                <YAxis
                  yAxisId="left"
                  stroke="#38bdf8"
                  fontSize={12}
                  tickFormatter={(v) => `${v}k`}
                />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  stroke="#fb7185"
                  fontSize={12}
                  tickFormatter={(v) => `₹${v}L`}
                />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                  formatter={(v, name) =>
                    name.includes("Orders") ? [`${Number(v).toFixed(1)}k`, name] : [fmtLakh(v, true), name]
                  }
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <ReferenceLine yAxisId="right" y={0} stroke="#475569" strokeWidth={1.2} />
                <Bar
                  yAxisId="left"
                  dataKey="orders_k"
                  name="Delivered Orders ('000)"
                  fill="#0284c7"
                  fillOpacity={0.75}
                  radius={[4, 4, 0, 0]}
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="cm_lakh"
                  name="Total CM (₹ Lakhs)"
                  stroke="#f43f5e"
                  strokeWidth={2.5}
                  dot={{ r: 4, fill: "#f43f5e" }}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 text-xs text-slate-400">
            Notice the October cliff: FEST50 drove orders up <strong className="text-slate-200">+42% MoM</strong>{" "}
            (58.4k → 82.9k) while flipping monthly CM from <strong className="text-emerald-400">+₹10.59L</strong>{" "}
            to <strong className="text-rose-400">-₹61.47L</strong> (and <strong className="text-rose-400">-₹62.25L</strong> in Nov).
          </div>
        </div>
      </div>
    </div>
  );
}
