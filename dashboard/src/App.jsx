import React, { useState } from "react";
import { LayoutDashboard, GitCompare, SearchCheck, SlidersHorizontal, FileCheck2 } from "lucide-react";
import dashboardData from "./data/dashboard_data.json";
import OverviewView from "./components/OverviewView";
import MarginBridgeView from "./components/MarginBridgeView";
import DiagnosticsView from "./components/DiagnosticsView";
import SimulatorView from "./components/SimulatorView";
import AnswerSheetView from "./components/AnswerSheetView";

const TABS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "bridge", label: "Margin Bridge", icon: GitCompare },
  { id: "diagnostics", label: "Diagnostics", icon: SearchCheck },
  { id: "simulator", label: "90-Day Simulator", icon: SlidersHorizontal },
  { id: "answers", label: "Answer Sheet", icon: FileCheck2 },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("overview");

  return (
    <div className="min-h-screen bg-[#0B1120] text-slate-100">
      {/* Sticky Top Header */}
      <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-[#0B1120]/95 backdrop-blur">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-lg bg-gradient-to-br from-sky-500 to-emerald-500 flex items-center justify-center font-black text-slate-950 text-sm shadow">
              K10
            </div>
            <div>
              <h1 className="text-base sm:text-lg font-bold tracking-tight text-white">
                Kirana10 Executive Board Dashboard
              </h1>
              <p className="text-[11px] text-slate-400">
                Hack4Hack Analytics Challenge 2026 · Round 1 · Aggregated Non-PII Data
              </p>
            </div>
          </div>
          <div className="hidden md:flex items-center gap-2 rounded-full bg-slate-900 border border-slate-800 px-3 py-1 text-xs text-slate-300 tabular-nums">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            {dashboardData.meta.total_clean_delivered.toLocaleString("en-IN")} Clean Orders ·{" "}
            {dashboardData.meta.period}
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="max-w-7xl mx-auto px-4 sm:px-6 flex gap-1 overflow-x-auto pb-2">
          {TABS.map(({ id, label, icon: Icon }) => {
            const active = activeTab === id;
            return (
              <button
                key={id}
                onClick={() => setActiveTab(id)}
                className={`inline-flex items-center gap-2 whitespace-nowrap rounded-lg px-3.5 py-2 text-xs sm:text-sm font-medium transition ${
                  active
                    ? "bg-slate-800 text-sky-400 border border-slate-700"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/80 border border-transparent"
                }`}
              >
                <Icon className="w-4 h-4" />
                {label}
              </button>
            );
          })}
        </nav>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6">
        {activeTab === "overview" && <OverviewView data={dashboardData} />}
        {activeTab === "bridge" && <MarginBridgeView data={dashboardData} />}
        {activeTab === "diagnostics" && <DiagnosticsView data={dashboardData} />}
        {activeTab === "simulator" && <SimulatorView data={dashboardData} />}
        {activeTab === "answers" && <AnswerSheetView data={dashboardData} />}
      </main>

      {/* Footer */}
      <footer className="max-w-7xl mx-auto px-4 sm:px-6 py-6 border-t border-slate-800/70 text-[11px] text-slate-500 flex flex-wrap justify-between gap-2">
        <span>Kirana10 Analytics Challenge 2026 — Fictional dataset, reproduced from cleaned IST exports.</span>
        <span>Built with React · Vite · Tailwind · Recharts (Vercel-ready)</span>
      </footer>
    </div>
  );
}
