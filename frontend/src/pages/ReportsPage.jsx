import React from "react";
import { FileDown, FileText } from "lucide-react";
import { enterpriseApi } from "../services/enterpriseApi";
import { useToast } from "../context/ToastContext";

export default function ReportsPage() {
  const { addToast } = useToast();

  const downloadPdf = async () => {
    try {
      const blob = await enterpriseApi.downloadPdfReport();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "DRAINOVA_AI_Report.pdf";
      a.click();
      addToast("PDF Report downloaded", "success");
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-white">Automated PDF Reports</h1>
        <p className="text-xs text-emerald-300/80">Generate executive smart-city drainage intelligence reports from live database records.</p>
      </div>

      <div className="glass-card p-6 space-y-4">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-2xl emerald-gradient flex items-center justify-center">
            <FileText className="w-6 h-6 text-white" />
          </div>
          <div>
            <h2 className="text-base font-bold text-white">DRAINOVA AI Executive Report</h2>
            <p className="text-xs text-emerald-200/70">Includes Executive Summary, Network Status, AI Blockage &amp; Flood Analysis, Maintenance &amp; Conclusion.</p>
          </div>
        </div>
        <button onClick={downloadPdf} className="px-5 py-2.5 rounded-xl emerald-gradient text-white text-sm font-semibold flex items-center gap-2">
          <FileDown className="w-4 h-4" /> Download PDF Report
        </button>
      </div>
    </div>
  );
}
