import { useEffect, useState } from "react";
import api from "../api/client";

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatISTDate(isoString) {
  if (!isoString) return "";
  const hasTimezone = /([zZ]|[+-]\d{2}:\d{2})$/.test(isoString);
  const utcDate = new Date(hasTimezone ? isoString : `${isoString}Z`);
  return utcDate
    .toLocaleString("en-GB", {
      timeZone: "Asia/Kolkata",
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      hour12: true,
    })
    .replace(/\b(am|pm)\b/i, (m) => m.toUpperCase());
}

function DocumentList({ refreshTrigger, onCountChange, notify }) {
  const [documents, setDocuments] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  const fetchDocuments = async () => {
    setLoading(true);
    setErrorMsg("");
    try {
      const res = await api.get("/documents");
      const list = res.data || [];
      setDocuments(list);
      if (onCountChange) onCountChange(list.length);
    } catch (err) {
      console.error("Failed to load documents:", err);
      setErrorMsg("Could not load documents. Please check that the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, [refreshTrigger]);

  const handleDelete = async (doc) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${doc.filename}"? This will remove it from the AI's knowledge base.`
    );
    if (!confirmed) return;

    setDeletingId(doc.doc_id);
    setErrorMsg("");
    try {
      await api.delete(`/documents/${doc.doc_id}`);
      const updated = documents.filter((item) => item.doc_id !== doc.doc_id);
      setDocuments(updated);
      if (onCountChange) onCountChange(updated.length);
      if (notify) notify(`Deleted "${doc.filename}".`, "success");
    } catch (err) {
      console.error("Delete error:", err);
      const detail = err?.response?.data?.detail;
      const msg = detail
        ? `Failed to delete "${doc.filename}": ${detail}`
        : `Failed to delete "${doc.filename}". Please try again.`;
      setErrorMsg(msg);
      if (notify) notify(msg, "error");
    } finally {
      setDeletingId(null);
    }
  };

  const filtered = documents.filter((doc) =>
    doc.filename.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            My Documents ({documents.length})
          </h2>
          <p className="text-xs text-slate-500">
            Manage indexed PDFs stored in your local knowledge base.
          </p>
        </div>
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search by filename..."
          aria-label="Search documents by filename"
          className="border border-slate-300 px-3 py-1.5 rounded-lg text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-indigo-500 w-full sm:w-56"
        />
      </div>

      {errorMsg && (
        <div className="mb-3 text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
          {errorMsg}
        </div>
      )}

      {loading ? (
        <div className="py-8 text-center text-sm text-slate-500">
          Loading documents...
        </div>
      ) : filtered.length === 0 ? (
        <div className="py-10 text-center border border-dashed border-slate-200 rounded-lg bg-slate-50/50">
          <div className="text-2xl mb-2">📂</div>
          <p className="text-sm font-medium text-slate-700">
            {documents.length === 0
              ? "No documents uploaded yet"
              : "No documents match your search"}
          </p>
          <p className="text-xs text-slate-500 mt-1">
            {documents.length === 0
              ? "Upload a PDF to start asking questions."
              : "Try a different filename keyword."}
          </p>
        </div>
      ) : (
        <ul className="divide-y divide-slate-100">
          {filtered.map((doc) => (
            <li
              key={doc.doc_id}
              className="py-3 flex flex-wrap items-center justify-between gap-3"
            >
              <div className="min-w-0 flex-1">
                <div className="font-medium text-sm text-slate-900 truncate">
                  {doc.filename}
                </div>
                <div className="text-xs text-slate-500 mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-1">
                  <span>{formatISTDate(doc.uploaded_at)}</span>
                  <span>·</span>
                  <span>{formatBytes(doc.file_size)}</span>
                  <span>·</span>
                  <span>{doc.chunks_count} chunks</span>
                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
                    {doc.status}
                  </span>
                </div>
              </div>
              <button
                onClick={() => handleDelete(doc)}
                disabled={deletingId === doc.doc_id}
                className="px-3 py-1.5 rounded-lg border border-red-200 bg-red-50 hover:bg-red-100 disabled:opacity-50 text-red-700 text-xs font-medium transition-colors shrink-0"
              >
                {deletingId === doc.doc_id ? "Deleting..." : "Delete"}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default DocumentList;
