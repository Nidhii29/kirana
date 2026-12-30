import React, { useMemo, useState } from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  Cell,
} from "recharts";
import { RotateCcw, TrendingUp, AlertCircle, CheckCircle2 } from "lucide-react";
import { fmtLakh } from "../utils/format";

export default function SimulatorView({ data }) {
  const base = data.simulator_baseline;

  // 5 ranked actions with calibrated sliders (percentage of max recoverable lever)
  const initial = {
    fest50: { enabled: true, pct: 90 },
    fraud: { enabled: true, pct: 100 },
    v5: { enabled: true, pct: 100 },
    influencer: { enabled: true, pct: 100 },
    storeOps: { enabled: true, pct: 100 },
  };
  const [state, setState] = useState(initial);

  const maxV5Lakh = useMemo(() => {
    const incOrders = base.monthly_t1_v49_sessions * (base.v50_tier1_lift_pp / 100);
    return (incOrders * base.v50_healthy_cm_per_order) / 1e5;
  }, [base]);

  const maxStoreOpsLakh = base.b03_nov_rider_waste_lakh + base.nb_nov_rider_waste_lakh;

  const actions = [
    {
      key: "fest50",
      rank: 1,
      title: "Replace FEST50 with Margin-Positive Promo",
      timeline: "Days 1–7",
      maxLakh: base.nov_fest50_discount_lakh,
      desc: "Stops ₹74.26L/mo direct FEST50 discount burn (90% default allows ~10% targeted retention promo).",
      color: "#e11d48",
    },
    {
      key: "fraud",
      rank: 2,
      title: "Dismantle Hyderabad Fraud Ring + Refund Controls",
      timeline: "Days 1–14",
      maxLakh: base.nov_ring_refund_lakh,
      desc: "Blocks 4 colluding riders & 9 shared devices, plus OTP/device checks on UPI item_missing refunds.",
      color: "#f97316",
    },
    {
      key: "v5",
      rank: 3,
      title: "Roll Out App v5.0 to 100% of Tier-1 Metros",
      timeline: "Days 15–45",
      maxLakh: maxV5Lakh,
      desc: "Captures +0.72 pp lift on ~4.1M monthly v4.9 Tier-1 sessions (valued at ₹20/order healthy CM).",
      color: "#10b981",
    },
    {
      key: "influencer",
      rank: 4,
      title: "Cut Metro Influencer Burn (Nov Spend Baseline)",
      timeline: "Days 7–30",
      maxLakh: base.inf_nov_spend_lakh,
      desc: "Eliminates Nov ₹3.57L/mo negative-ROI spend (up to ₹5.30L/mo vs Sep–Nov average).",
      color: "#38bdf8",
    },
    {
      key: "storeOps",
      rank: 5,
      title: "Fix B03 Staffing (+6 Pickers) & Oct 1 Latency",
      timeline: "Days 15–60",
      maxLakh: maxStoreOpsLakh,
      desc: "Direct rider payout savings only; also protects ~13.2 pp 30-day repeat retention on new cohorts.",
      color: "#f59e0b",
    },
  ];

  const impacts = actions.map((a) => {
    const s = state[a.key];
    const value = s.enabled ? (a.maxLakh * s.pct) / 100 : 0;
    return { ...a, value };
  });

  const totalLift = impacts.reduce((sum, a) => sum + a.value, 0);
  const projectedCm = base.nov_cm_lakh + totalLift;
  const projectedCmPerOrder = (projectedCm * 1e5) / base.nov_orders;

  const chartData = [
    { name: "Nov Baseline", value: Number(base.nov_cm_lakh.toFixed(2)), fill: "#e11d48" },
    ...impacts.map((a) => ({
      name: `#${a.rank} ${a.key === "fest50" ? "FEST50" : a.key === "fraud" ? "Fraud" : a.key === "v5" ? "v5.0" : a.key === "influencer" ? "Influencer" : "Store Ops"}`,
      value: Number(a.value.toFixed(2)),
      fill: a.color,
    })),
    {
      name: "Projected CM",
      value: Number(projectedCm.toFixed(2)),
      fill: projectedCm >= 0 ? "#10b981" : "#f43f5e",
    },
  ];

  const toggle = (key) =>
    setState((prev) => ({
      ...prev,
      [key]: { ...prev[key], enabled: !prev[key].enabled },
    }));

  const setPct = (key, pct) =>
    setState((prev) => ({
      ...prev,
      [key]: { ...prev[key], enabled: true, pct: Number(pct) },
    }));

  return (
    <div className="space-y-6">
      {/* Live Outcome Banner */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-5">
          <div className="text-xs uppercase tracking-wider text-slate-400">Starting Monthly CM (Nov)</div>
          <div className="text-3xl font-bold text-rose-400 mt-1 tabular-nums">
            {fmtLakh(base.nov_cm_lakh, true)}
          </div>
          <div className="text-xs text-slate-500 mt-1">89,033 delivered orders · -₹69.92/order</div>
        </div>
        <div className="rounded-xl bg-slate-900/80 border border-sky-900/60 p-5">
          <div className="text-xs uppercase tracking-wider text-sky-400">Simulated Monthly Lift</div>
          <div className="text-3xl font-bold text-sky-300 mt-1 tabular-nums flex items-center gap-2">
            <TrendingUp className="w-6 h-6" />
            {fmtLakh(totalLift, true)}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            {impacts.filter((i) => state[i.key].enabled).length} of 5 actions active
          </div>
        </div>
        <div
          className={`rounded-xl border p-5 ${
            projectedCm >= 0
              ? "bg-emerald-950/40 border-emerald-700/60"
              : "bg-rose-950/40 border-rose-700/60"
          }`}
        >
          <div className="flex items-center justify-between text-xs uppercase tracking-wider text-slate-300">
            <span>Projected Monthly CM</span>
            {projectedCm >= 0 ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            ) : (
              <AlertCircle className="w-4 h-4 text-rose-400" />
            )}
          </div>
          <div
            className={`text-3xl font-bold mt-1 tabular-nums ${
              projectedCm >= 0 ? "text-emerald-400" : "text-rose-400"
            }`}
          >
            {fmtLakh(projectedCm, true)}
          </div>
          <div className="text-xs text-slate-300 mt-1 tabular-nums">
            ≈ {projectedCmPerOrder >= 0 ? "+" : "-"}₹{Math.abs(projectedCmPerOrder).toFixed(2)} / order
          </div>
        </div>
      </div>

      {/* Interactive Controls + Live Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Controls */}
        <div className="lg:col-span-6 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-200">
              Toggle &amp; Size the 5 Ranked Actions
            </h3>
            <button
              onClick={() => setState(initial)}
              className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-slate-200"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Reset Defaults
            </button>
          </div>
          {impacts.map((a) => {
            const s = state[a.key];
            return (
              <div
                key={a.key}
                className={`rounded-xl border p-4 transition ${
                  s.enabled
                    ? "bg-slate-900/90 border-slate-700"
                    : "bg-slate-950/60 border-slate-800/70 opacity-60"
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <label className="flex items-start gap-2.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={s.enabled}
                      onChange={() => toggle(a.key)}
                      className="mt-1 h-4 w-4 accent-sky-500 rounded"
                    />
                    <div>
                      <div className="text-sm font-semibold text-slate-100">
                        {a.rank}. {a.title}
                      </div>
                      <div className="text-[11px] text-slate-400 mt-0.5">
                        <span className="font-mono text-sky-400">{a.timeline}</span> · {a.desc}
                      </div>
                    </div>
                  </label>
                  <div className="text-right shrink-0 tabular-nums">
                    <div className="text-sm font-bold text-emerald-400">
                      {fmtLakh(a.value, true)}
                    </div>
                    <div className="text-[10px] text-slate-500">{s.pct}% captured</div>
                  </div>
                </div>
                <div className="mt-3 flex items-center gap-3">
                  <input
                    type="range"
                    min={0}
                    max={100}
                    step={5}
                    value={s.pct}
                    onChange={(e) => setPct(a.key, e.target.value)}
                    className="sim-slider w-full"
                  />
                  <span className="text-[11px] text-slate-400 w-10 text-right tabular-nums">
                    {s.pct}%
                  </span>
                </div>
              </div>
            );
          })}
        </div>

        {/* Live Bar Chart */}
        <div className="lg:col-span-6 rounded-xl bg-slate-900/80 border border-slate-800 p-5 flex flex-col">
          <h3 className="text-base font-semibold text-slate-100">
            Live Projected Monthly CM (₹ Lakhs)
          </h3>
          <p className="text-xs text-slate-400 mt-0.5 mb-4">
            November baseline vs. each enabled lever &amp; resulting projected CM
          </p>
          <div className="flex-1 min-h-[380px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 14, right: 16, left: 0, bottom: 26 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis
                  dataKey="name"
                  stroke="#94a3b8"
                  fontSize={11}
                  angle={-15}
                  textAnchor="end"
                  interval={0}
                />
                <YAxis stroke="#94a3b8" fontSize={12} tickFormatter={(v) => `₹${v}L`} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                  formatter={(v) => [fmtLakh(v, true), "Monthly Impact"]}
                />
                <ReferenceLine y={0} stroke="#64748b" strokeWidth={1.5} />
                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                  {chartData.map((entry, idx) => (
                    <Cell key={idx} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="text-[11px] text-slate-500 mt-2">
            Note: v5.0 lift assumes healthy post-FEST50 unit economics (₹20/order). Store ops excludes upside from
            recovering the 13.2 pp late first-order retention drop.
          </p>
        </div>
      </div>
    </div>
  );
}
