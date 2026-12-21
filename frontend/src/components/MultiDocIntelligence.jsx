import { useEffect, useState } from "react";
import api from "../api/client";
import ChatBox from "./ChatBox";

function MultiDocIntelligence({ notify, onChatSent }) {
  const [documents, setDocuments] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    const fetchDocs = async () => {
      setLoadingDocs(true);
      setErrorMsg("");
      try {
        const res = await api.get("/documents");
        setDocuments(res.data || []);
      } catch (err) {
        console.error("Failed to load documents:", err);
        setErrorMsg("Could not load documents. Please check that the backend is running.");
      } finally {
        setLoadingDocs(false);
      }
    };
    fetchDocs();
  }, []);

  const toggleDoc = (docId) => {
    setSelectedIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  };

  const selectAll = () => setSelectedIds(documents.map((d) => d.doc_id));
  const clearSelection = () => setSelectedIds([]);

  const selectedDocs = documents.filter((d) => selectedIds.includes(d.doc_id));

  return (
    <div className="flex flex-col gap-4 h-full">
      {/* Document Selection Panel */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl shadow-sm p-4 shrink-0">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h2 className="text-sm sm:text-base font-semibold text-[#1E293B]">
              Multi-Document Intelligence ({selectedIds.length} selected)
            </h2>
            <p className="text-xs text-[#64748B]">
              Select specific PDFs to compare, synthesize, or query exclusively.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={selectAll}
              disabled={documents.length === 0}
              className="px-2.5 py-1 rounded-lg border border-[#E2E8F0] text-xs font-medium text-[#1E293B] hover:bg-[#EFF6FF] disabled:opacity-50"
            >
              Select All
            </button>
            <button
              onClick={clearSelection}
              disabled={selectedIds.length === 0}
              className="px-2.5 py-1 rounded-lg border border-[#E2E8F0] text-xs font-medium text-[#64748B] hover:bg-[#EFF6FF] disabled:opacity-50"
            >
              Clear Selection
            </button>
          </div>
        </div>

        {errorMsg && (
          <div className="mb-2 text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
            {errorMsg}
          </div>
        )}

        {loadingDocs ? (
          <div className="text-xs text-[#64748B]">Loading documents...</div>
        ) : documents.length === 0 ? (
          <div className="text-xs text-[#64748B]">
            No documents uploaded yet. Upload PDFs first.
          </div>
        ) : (
          <div className="max-h-36 overflow-y-auto grid grid-cols-1 sm:grid-cols-2 gap-2">
            {documents.map((doc) => {
              const checked = selectedIds.includes(doc.doc_id);
              return (
                <label
                  key={doc.doc_id}
                  className={`flex items-center gap-2 px-3 py-2 rounded-lg border text-xs cursor-pointer transition-colors ${
                    checked
                      ? "border-[#0D9488] bg-[#0D9488]/10 text-[#1E293B] font-medium"
                      : "border-[#E2E8F0] bg-white hover:bg-[#EFF6FF] text-[#1E293B]"
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleDoc(doc.doc_id)}
                    className="accent-[#0D9488]"
                  />
                  <span className="truncate">{doc.filename}</span>
                </label>
              );
            })}
          </div>
        )}

        {/* Selected Chips */}
        {selectedDocs.length > 0 && (
          <div className="mt-3 pt-2.5 border-t border-[#E2E8F0] flex flex-wrap gap-1.5">
            {selectedDocs.map((doc) => (
              <span
                key={doc.doc_id}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#EFF6FF] border border-blue-200 text-xs text-[#1E293B]"
              >
                <span className="truncate max-w-[180px]">{doc.filename}</span>
                <button
                  onClick={() => toggleDoc(doc.doc_id)}
                  aria-label={`Remove ${doc.filename}`}
                  className="text-[#64748B] hover:text-red-600 font-semibold"
                >
                  ✕
                </button>
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Chat Area */}
      <div className="flex-1 min-h-[320px]">
        {selectedIds.length === 0 ? (
          <div className="h-full bg-white border border-[#E2E8F0] rounded-xl shadow-sm flex flex-col items-center justify-center text-center p-6">
            <div className="text-2xl mb-2">🧠</div>
            <p className="text-sm font-medium text-[#1E293B]">
              Select one or more PDFs above to begin
            </p>
            <p className="text-xs text-[#64748B] mt-1">
              Questions will only search inside your selected documents.
            </p>
          </div>
        ) : (
          <ChatBox
            messages={messages}
            setMessages={setMessages}
            notify={notify}
            onChatSent={onChatSent}
            selectedDocIds={selectedIds}
            conversationId={conversationId}
            onConversationId={setConversationId}
          />
        )}
      </div>
    </div>
  );
}

export default MultiDocIntelligence;
