import React, { useState } from "react";
import { Check, Copy, FileCheck2 } from "lucide-react";

export default function AnswerSheetView({ data }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    const text = data.answer_sheet
      .map((a) => `${a.id} | ${a.title} | ${a.answer}`)
      .join("\n");
    navigator.clipboard.writeText(text).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    });
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl bg-slate-900/80 border border-slate-800 p-5">
        <div className="flex items-start gap-3">
          <div className="p-2.5 rounded-lg bg-emerald-500/15 border border-emerald-500/30">
            <FileCheck2 className="w-5 h-5 text-emerald-400" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-slate-100">
              Part A Answer Sheet (Page 1 Submission Table)
            </h2>
            <p className="text-sm text-slate-400 mt-0.5">
              Verified directly by <span className="font-mono text-slate-300">02_part_a.py</span> against cleaned IST data (0 integrity failures).
            </p>
          </div>
        </div>
        <button
          onClick={handleCopy}
          className="inline-flex items-center gap-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 px-3.5 py-2 text-xs font-medium text-slate-100 transition"
        >
          {copied ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
          {copied ? "Copied A1–A10" : "Copy All Answers"}
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {data.answer_sheet.map((item) => (
          <div
            key={item.id}
            className="rounded-xl bg-slate-900/80 border border-slate-800 hover:border-slate-700 p-4 transition"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center justify-center rounded-md bg-sky-500/15 border border-sky-500/30 px-2 py-0.5 text-xs font-bold text-sky-400 font-mono">
                  {item.id}
                </span>
                <span className="text-sm font-semibold text-slate-100">{item.title}</span>
              </div>
              <span className="text-[11px] text-emerald-400 font-medium">4 marks</span>
            </div>
            <p className="text-xs text-slate-400 mt-2">{item.prompt}</p>
            <div className="mt-3 rounded-lg bg-slate-950/80 border border-slate-800 px-3 py-2 text-sm font-bold text-white tabular-nums">
              {item.answer}
            </div>
            <p className="text-[11px] text-slate-500 mt-2">{item.detail}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
