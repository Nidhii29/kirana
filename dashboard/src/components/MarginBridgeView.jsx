import React, { useMemo, useState } from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
  ReferenceLine,
  LabelList,
} from "recharts";
import { CheckCircle2, Info } from "lucide-react";
import { fmtLakh, fmtSignedInr } from "../utils/format";

export default function MarginBridgeView({ data }) {
  const [unit, setUnit] = useState("per_order"); // "per_order" | "total_lakhs"
  const wf = data.waterfall;

  const chartData = useMemo(() => {
    const steps = unit === "per_order" ? wf.per_order : wf.total_lakhs;
    return steps.map((s) => {
      let base = 0;
      let val = 0;
      let fill = "#38bdf8";

      if (s.type === "start") {
        base = Math.min(0, s.delta);
        val = Math.abs(s.delta);
        fill = "#3b82f6";
      } else if (s.type === "end") {
        base = Math.min(0, s.delta);
        val = Math.abs(s.delta);
        fill = s.delta >= 0 ? "#10b981" : "#e11d48";
      } else {
        base = Math.min(s.start, s.end);
        val = Math.abs(s.delta);
        fill = s.delta >= 0 ? "#10b981" : "#f97316";
      }

      const labelText =
        unit === "per_order"
          ? `${s.delta > 0 ? "+" : s.delta < 0 ? "-" : ""}₹${Math.abs(s.delta).toFixed(2)}`
          : `${s.delta > 0 ? "+" : s.delta < 0 ? "-" : ""}₹${Math.abs(s.delta).toFixed(1)}L`;

      return {
        name: s.name,
        base: Number(base.toFixed(4)),
        val: Number(val.toFixed(4)),
        delta: s.delta,
        type: s.type,
        fill,
        labelText,
      };
    });
  }, [unit, wf]);

  const err = unit === "per_order" ? wf.per_order_error : wf.total_lakhs_error;
  const startVal = unit === "per_order" ? wf.sep_cm_per_order : wf.sep_total_cm_lakh;
  const endVal = unit === "per_order" ? wf.nov_cm_per_order : wf.nov_total_cm_lakh;
  const netDelta = endVal - startVal;

  return (
    <div className="space-y-6">
      {/* Header + Toggle */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl bg-slate-900/80 border border-slate-800 p-5">
        <div>
          <h2 className="text-lg font-bold text-slate-100">
            Exact Sep → Nov 2026 Contribution Margin Bridge
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            {unit === "per_order"
              ? `Per delivered order: ${fmtSignedInr(startVal)} → ${fmtSignedInr(endVal)} (net ${fmtSignedInr(netDelta)})`
              : `Total monthly CM: ${fmtLakh(startVal, true)} → ${fmtLakh(endVal, true)} (net ${fmtLakh(netDelta, true)})`}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="inline-flex rounded-lg bg-slate-950 border border-slate-800 p-1">
            <button
              onClick={() => setUnit("per_order")}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                unit === "per_order"
                  ? "bg-sky-500 text-slate-950"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              ₹ / Order
            </button>
            <button
              onClick={() => setUnit("total_lakhs")}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                unit === "total_lakhs"
                  ? "bg-sky-500 text-slate-950"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              ₹ Lakhs (Total)
            </button>
          </div>
          <div className="hidden sm:flex items-center gap-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 px-3 py-1.5 text-xs text-emerald-300 tabular-nums">
            <CheckCircle2 className="w-3.5 h-3.5" />
            Error: ₹{err.toFixed(6)}
          </div>
        </div>
      </div>

      {/* Waterfall Chart */}
      <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-5">
        <div className="h-[410px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 28, right: 20, left: 10, bottom: 28 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis
                dataKey="name"
                stroke="#94a3b8"
                fontSize={11}
                interval={0}
                angle={-18}
                textAnchor="end"
                height={62}
              />
              <YAxis
                stroke="#94a3b8"
                fontSize={12}
                domain={unit === "per_order" ? [-92, 30] : [-82, 26]}
                tickFormatter={(v) => (unit === "per_order" ? `₹${v}` : `₹${v}L`)}
              />
              <Tooltip
                cursor={{ fill: "rgba(148, 163, 184, 0.08)" }}
                content={({ active, payload }) => {
                  if (!active || !payload || !payload.length) return null;
                  const row = payload[0].payload;
                  return (
                    <div className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs shadow-lg">
                      <div className="font-semibold text-slate-100">{row.name}</div>
                      <div className="mt-1 tabular-nums text-slate-300">
                        {row.type === "start" || row.type === "end" ? "Level: " : "Impact: "}
                        <span
                          className={
                            row.delta >= 0 ? "text-emerald-400 font-bold" : "text-rose-400 font-bold"
                          }
                        >
                          {row.labelText}
                        </span>
                      </div>
                    </div>
                  );
                }}
              />
              <ReferenceLine y={0} stroke="#64748b" strokeWidth={1.5} />
              {/* Transparent offset stack creates floating waterfall bars */}
              <Bar dataKey="base" stackId="wf" fill="transparent" isAnimationActive={false} />
              <Bar dataKey="val" stackId="wf" radius={[3, 3, 3, 3]}>
                {chartData.map((entry, idx) => (
                  <Cell key={idx} fill={entry.fill} />
                ))}
                <LabelList
                  dataKey="labelText"
                  position="top"
                  fill="#e2e8f0"
                  fontSize={11}
                  fontWeight={600}
                />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Fraud & Packaging Footnote */}
        <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div className="flex items-start gap-2.5 rounded-lg bg-rose-500/10 border border-rose-500/30 p-3 text-rose-200/90">
            <Info className="w-4 h-4 shrink-0 mt-0.5 text-rose-400" />
            <span>
              <strong>Why do refunds look slightly positive (+₹1.66/order) Sep → Nov?</strong> Pure volume dilution:
              orders grew <strong>+52.5%</strong> (58,386 → 89,033). Compared with April&apos;s clean baseline (
              <strong>₹{wf.apr_refund_per_order.toFixed(2)}/order</strong>), total refunds in Nov (
              <strong>₹{wf.nov_refund_per_order.toFixed(2)}/order</strong>) still drag CM by{" "}
              <strong>-₹{(wf.nov_refund_per_order - wf.apr_refund_per_order).toFixed(2)}/order</strong>.
            </span>
          </div>
          <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3 text-slate-300">
            <strong>Exact decomposition check:</strong> Packaging is constant at ₹6.00/order (Δ = ₹0.00). In total ₹
            Lakhs mode, <em>Volume Growth (+₹{((wf.nov_orders - wf.sep_orders) * wf.sep_cm_per_order / 1e5).toFixed(2)}L)</em>{" "}
            shows how much extra profit Nov&apos;s volume would have earned at September unit economics — before FEST50
            erased <strong>₹74.26L</strong> in direct discounts.
          </div>
        </div>
      </div>

      {/* Exact Reconciliation Table */}
      <div className="rounded-xl bg-slate-900/80 border border-slate-800 overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-950/70 text-xs uppercase text-slate-400 border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">Component</th>
              <th className="px-4 py-3 text-right">₹ / Order</th>
              <th className="px-4 py-3 text-right">Share of Δ</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80 tabular-nums">
            {wf.per_order.map((s) => {
              const isEndpoint = s.type === "start" || s.type === "end";
              return (
                <tr key={s.name} className={isEndpoint ? "bg-slate-950/40 font-semibold" : "hover:bg-slate-800/40"}>
                  <td className="px-4 py-2.5 text-slate-200">{s.name}</td>
                  <td
                    className={`px-4 py-2.5 text-right ${
                      isEndpoint
                        ? "text-slate-100"
                        : s.delta >= 0
                        ? "text-emerald-400"
                        : "text-rose-400"
                    }`}
                  >
                    {fmtSignedInr(s.delta)}
                  </td>
                  <td className="px-4 py-2.5 text-right text-slate-400">
                    {isEndpoint ? "—" : `${((s.delta / (wf.nov_cm_per_order - wf.sep_cm_per_order)) * 100).toFixed(1)}%`}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
