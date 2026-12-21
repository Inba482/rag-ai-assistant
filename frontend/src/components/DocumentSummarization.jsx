import { useEffect, useState } from "react";
import api from "../api/client";
import SimpleMarkdown from "./SimpleMarkdown";

const SUMMARY_TYPES = [
  { id: "quick", label: "Quick Summary", desc: "Concise overview, key points & conclusion" },
  { id: "detailed", label: "Detailed Summary", desc: "Comprehensive breakdown with objectives & methods" },
  { id: "section", label: "Section-wise Summary", desc: "Organized by the PDF's actual headings & pages" },
];

function DocumentSummarization({ notify }) {
  const [documents, setDocuments] = useState([]);
  const [selectedDocId, setSelectedDocId] = useState("");
  const [summaryType, setSummaryType] = useState("quick");
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState(null);
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    const fetchDocs = async () => {
      setLoadingDocs(true);
      try {
        const res = await api.get("/documents");
        const list = res.data || [];
        setDocuments(list);
        if (list.length > 0) setSelectedDocId(list[0].doc_id);
      } catch (err) {
        console.error("Failed to load documents:", err);
        setErrorMsg("Could not load documents. Please check that the backend is running.");
      } finally {
        setLoadingDocs(false);
      }
    };
    fetchDocs();
  }, []);

  const handleGenerate = async () => {
    if (!selectedDocId || generating) return;
    setGenerating(true);
    setErrorMsg("");
    setSourcesOpen(false);
    try {
      const res = await api.post("/summarize", {
        doc_id: selectedDocId,
        summary_type: summaryType,
      });
      setResult(res.data);
      if (notify) notify("Summary generated successfully.", "success");
    } catch (err) {
      console.error("Summarization error:", err);
      const detail =
        err?.response?.data?.detail ||
        "Failed to generate summary. Ensure Ollama and the backend are running.";
      setErrorMsg(detail);
      if (notify) notify("Summarization failed.", "error");
    } finally {
      setGenerating(false);
    }
  };

  const handleCopy = async () => {
    if (!result?.summary) return;
    try {
      await navigator.clipboard.writeText(result.summary);
      setCopied(true);
      if (notify) notify("Summary copied to clipboard.", "success");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      if (notify) notify("Could not copy summary.", "error");
    }
  };

  return (
    <div className="space-y-5">
      {/* Controls Card */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl shadow-sm p-5">
        <h2 className="text-base font-semibold text-[#1E293B]">
          Document Summarization
        </h2>
        <p className="text-xs text-[#64748B] mt-0.5 mb-4">
          Generate grounded summaries of any uploaded PDF using Qwen2.5-3B.
        </p>

        {loadingDocs ? (
          <div className="text-xs text-[#64748B]">Loading documents...</div>
        ) : documents.length === 0 ? (
          <div className="text-xs text-[#64748B]">
            No documents uploaded yet. Upload a PDF first.
          </div>
        ) : (
          <div className="space-y-4">
            {/* Document Selector */}
            <div>
              <label
                htmlFor="summarize-doc-select"
                className="block text-xs font-medium text-[#1E293B] mb-1"
              >
                Select PDF Document
              </label>
              <select
                id="summarize-doc-select"
                value={selectedDocId}
                disabled={generating}
                onChange={(e) => setSelectedDocId(e.target.value)}
                className="w-full border border-[#E2E8F0] rounded-lg px-3 py-2 text-sm text-[#1E293B] bg-white focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
              >
                {documents.map((doc) => (
                  <option key={doc.doc_id} value={doc.doc_id}>
                    {doc.filename} ({doc.chunks_count} chunks)
                  </option>
                ))}
              </select>
            </div>

            {/* Summary Type */}
            <div>
              <span className="block text-xs font-medium text-[#1E293B] mb-1.5">
                Summary Type
              </span>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                {SUMMARY_TYPES.map((t) => {
                  const active = summaryType === t.id;
                  return (
                    <button
                      key={t.id}
                      type="button"
                      disabled={generating}
                      onClick={() => setSummaryType(t.id)}
                      className={`text-left p-3 rounded-lg border transition-colors ${
                        active
                          ? "border-[#0D9488] bg-[#0D9488]/10 text-[#1E293B]"
                          : "border-[#E2E8F0] bg-white hover:bg-[#EFF6FF] text-[#1E293B]"
                      }`}
                    >
                      <div className="text-xs font-semibold">{t.label}</div>
                      <div className="text-[11px] text-[#64748B] mt-0.5">{t.desc}</div>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={handleGenerate}
                disabled={!selectedDocId || generating}
                className="px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 disabled:bg-slate-300 text-white text-sm font-medium shadow-sm transition-colors"
              >
                {generating ? "Generating Summary..." : "Generate Summary"}
              </button>
              {generating && (
                <span className="text-xs text-[#64748B]">
                  Processing with Qwen2.5-3B on CPU...
                </span>
              )}
            </div>
          </div>
        )}

        {errorMsg && (
          <div className="mt-3 text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
            {errorMsg}
          </div>
        )}
      </div>

      {/* Result Card */}
      {result && (
        <div className="bg-white border border-[#E2E8F0] rounded-xl shadow-sm p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 mb-3 border-b border-[#E2E8F0]">
            <div>
              <h3 className="text-sm font-semibold text-[#172554]">
                {result.filename}
              </h3>
              <span className="text-xs text-[#64748B] capitalize">
                {result.summary_type} summary
              </span>
            </div>
            <button
              onClick={handleCopy}
              className="text-xs text-[#64748B] hover:text-[#1E293B] font-medium px-2.5 py-1 rounded-lg border border-[#E2E8F0] hover:bg-[#EFF6FF]"
            >
              {copied ? "Copied ✓" : "Copy Summary"}
            </button>
          </div>

          <SimpleMarkdown content={result.summary} />

          {result.sources && result.sources.length > 0 && (
            <div className="mt-4 pt-3 border-t border-[#E2E8F0]">
              <button
                onClick={() => setSourcesOpen((o) => !o)}
                className="inline-flex items-center gap-1 text-xs font-medium text-[#0D9488] hover:text-teal-700"
                aria-expanded={sourcesOpen}
              >
                <span>{sourcesOpen ? "▾" : "▸"}</span>
                <span>Source References ({result.sources.length} pages)</span>
              </button>

              {sourcesOpen && (
                <ul className="mt-2 space-y-2 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-3 text-xs text-[#1E293B]">
                  {result.sources.map((src, idx) => (
                    <li
                      key={idx}
                      className="border-b border-[#E2E8F0] last:border-b-0 pb-2 last:pb-0"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-1 font-medium text-[#172554]">
                        <span>📄 {src.filename}</span>
                        <span className="text-[11px] px-2 py-0.5 rounded-full bg-[#EFF6FF] text-[#2563EB] border border-blue-200">
                          {src.page ? `Page ${src.page}` : "Page information unavailable"}
                        </span>
                      </div>
                      <p className="mt-1 text-[#64748B] italic line-clamp-2">
                        &ldquo;{src.supporting_passage}&rdquo;
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default DocumentSummarization;
