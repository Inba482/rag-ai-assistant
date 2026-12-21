import { useEffect, useState } from "react";
import api from "../api/client";

function formatPct(val) {
  return `${Math.round((val || 0) * 100)}%`;
}

function EvaluationDashboard({ notify }) {
  const [dashboard, setDashboard] = useState({ total_questions: 0, latest_run: null, latest_results: [] });
  const [questions, setQuestions] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [selectedResult, setSelectedResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  // Form state for adding/editing evaluation questions
  const [editingId, setEditingId] = useState(null);
  const [qText, setQText] = useState("");
  const [expAnswer, setExpAnswer] = useState("");
  const [selectedDocId, setSelectedDocId] = useState("");
  const [pageNum, setPageNum] = useState("");
  const [refText, setRefText] = useState("");

  const loadAll = async () => {
    setLoading(true);
    setErrorMsg("");
    try {
      const [dashRes, qRes, docRes] = await Promise.all([
        api.get("/evaluation/dashboard"),
        api.get("/evaluation/questions"),
        api.get("/documents"),
      ]);
      setDashboard(dashRes.data);
      setQuestions(qRes.data || []);
      const docs = docRes.data || [];
      setDocuments(docs);
      if (docs.length > 0 && !selectedDocId) {
        setSelectedDocId(docs[0].doc_id);
      }
    } catch (err) {
      console.error("Failed to load evaluation data:", err);
      setErrorMsg("Could not load evaluation dashboard. Check that the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const resetForm = () => {
    setEditingId(null);
    setQText("");
    setExpAnswer("");
    setPageNum("");
    setRefText("");
  };

  const handleSaveQuestion = async (e) => {
    e.preventDefault();
    const doc = documents.find((d) => d.doc_id === selectedDocId);
    if (!qText.trim() || !expAnswer.trim() || !refText.trim() || !doc) {
      if (notify) notify("Please fill in question, expected answer, document, and reference text.", "error");
      return;
    }

    const payload = {
      question: qText.trim(),
      expected_answer: expAnswer.trim(),
      doc_id: doc.doc_id,
      filename: doc.filename,
      page: pageNum ? parseInt(pageNum, 10) : null,
      reference_text: refText.trim(),
    };

    try {
      if (editingId) {
        await api.put(`/evaluation/questions/${editingId}`, payload);
        if (notify) notify("Evaluation question updated.", "success");
      } else {
        await api.post("/evaluation/questions", payload);
        if (notify) notify("Evaluation question added.", "success");
      }
      resetForm();
      loadAll();
    } catch (err) {
      console.error("Save question error:", err);
      if (notify) notify("Failed to save evaluation question.", "error");
    }
  };

  const handleEdit = (q) => {
    setEditingId(q.id);
    setQText(q.question);
    setExpAnswer(q.expected_answer);
    setSelectedDocId(q.doc_id || (documents[0]?.doc_id ?? ""));
    setPageNum(q.page ? String(q.page) : "");
    setRefText(q.reference_text);
  };

  const handleDeleteQuestion = async (id) => {
    if (!window.confirm("Delete this evaluation question?")) return;
    try {
      await api.delete(`/evaluation/questions/${id}`);
      if (notify) notify("Evaluation question deleted.", "success");
      loadAll();
    } catch (err) {
      console.error("Delete question error:", err);
      if (notify) notify("Failed to delete question.", "error");
    }
  };

  const handleRunEvaluation = async () => {
    if (questions.length === 0 || running) return;
    setRunning(true);
    setErrorMsg("");
    try {
      await api.post("/evaluation/run");
      if (notify) notify("Evaluation run completed.", "success");
      await loadAll();
    } catch (err) {
      console.error("Run evaluation error:", err);
      const detail = err?.response?.data?.detail || "Evaluation failed.";
      setErrorMsg(detail);
      if (notify) notify(detail, "error");
    } finally {
      setRunning(false);
    }
  };

  const run = dashboard.latest_run;

  const summaryCards = [
    { label: "Total Questions", value: dashboard.total_questions },
    { label: "Avg Precision@K", value: run ? formatPct(run.avg_precision) : "—" },
    { label: "Avg Recall@K", value: run ? formatPct(run.avg_recall) : "—" },
    { label: "MRR", value: run ? run.mrr.toFixed(2) : "—" },
    { label: "Answer Quality", value: run ? formatPct(run.avg_answer_quality) : "—" },
    { label: "Grounding Score", value: run ? formatPct(run.avg_grounding_score) : "—" },
    { label: "Avg Response Time", value: run ? `${(run.avg_response_time_ms / 1000).toFixed(1)}s` : "—" },
  ];

  return (
    <div className="space-y-6">
      {/* Header & Run Button */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl shadow-sm p-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-[#1E293B]">
            RAG Evaluation Dashboard
          </h2>
          <p className="text-xs text-[#64748B] mt-0.5">
            Measure retrieval accuracy (Precision@K, Recall@K, MRR), answer quality, grounding, and latency.
          </p>
        </div>
        <button
          onClick={handleRunEvaluation}
          disabled={running || questions.length === 0}
          className="px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 disabled:bg-slate-300 text-white text-sm font-medium shadow-sm transition-colors"
        >
          {running ? "Running Evaluation..." : "Run Evaluation"}
        </button>
      </div>

      {errorMsg && (
        <div className="text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg px-4 py-3">
          {errorMsg}
        </div>
      )}

      {/* Summary Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
        {summaryCards.map((c, idx) => (
          <div
            key={idx}
            className="bg-white border border-[#E2E8F0] rounded-xl p-3 shadow-sm"
          >
            <div className="text-[11px] font-medium text-[#64748B]">{c.label}</div>
            <div className="text-lg font-bold text-[#172554] mt-1">{c.value}</div>
          </div>
        ))}
      </div>

      {/* Performance Bars */}
      {run && (
        <div className="bg-white border border-[#E2E8F0] rounded-xl shadow-sm p-5">
          <h3 className="text-sm font-semibold text-[#1E293B] mb-3">
            Latest Run Performance (Run #{run.id} · {run.status})
          </h3>
          <div className="space-y-3">
            {[
              { name: "Precision@K", val: run.avg_precision, color: "bg-[#2563EB]" },
              { name: "Recall@K", val: run.avg_recall, color: "bg-[#0D9488]" },
              { name: "Mean Reciprocal Rank", val: run.mrr, color: "bg-indigo-600" },
              { name: "Answer Quality", val: run.avg_answer_quality, color: "bg-sky-600" },
              { name: "Grounding Score", val: run.avg_grounding_score, color: "bg-emerald-600" },
            ].map((bar, idx) => (
              <div key={idx}>
                <div className="flex justify-between text-xs mb-1">
                  <span className="font-medium text-[#1E293B]">{bar.name}</span>
                  <span className="text-[#64748B]">{formatPct(bar.val)}</span>
                </div>
                <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className={`h-full ${bar.color} rounded-full transition-all`}
                    style={{ width: `${Math.min(100, Math.round((bar.val || 0) * 100))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Detailed Results Table */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl shadow-sm p-5">
        <h3 className="text-sm font-semibold text-[#1E293B] mb-3">
          Detailed Evaluation Results
        </h3>
        {loading ? (
          <div className="text-xs text-[#64748B]">Loading...</div>
        ) : !run || dashboard.latest_results.length === 0 ? (
          <div className="py-8 text-center text-xs text-[#64748B] border border-dashed border-[#E2E8F0] rounded-lg">
            No evaluation run yet. Add questions below and click &ldquo;Run Evaluation&rdquo;.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-xs text-left border-collapse">
              <thead className="bg-[#172554] text-white">
                <tr>
                  <th className="px-3 py-2">Question</th>
                  <th className="px-3 py-2">Retrieval (P / R / RR)</th>
                  <th className="px-3 py-2">Answer Quality</th>
                  <th className="px-3 py-2">Grounding</th>
                  <th className="px-3 py-2">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {dashboard.latest_results.map((r) => (
                  <tr
                    key={r.id}
                    onClick={() => setSelectedResult(r)}
                    className="hover:bg-[#EFF6FF] cursor-pointer"
                  >
                    <td className="px-3 py-2 font-medium text-[#1E293B] max-w-xs truncate">
                      {r.question}
                    </td>
                    <td className="px-3 py-2 text-[#64748B]">
                      {formatPct(r.precision_at_k)} / {formatPct(r.recall_at_k)} / {r.reciprocal_rank.toFixed(2)}
                    </td>
                    <td className="px-3 py-2">{formatPct(r.answer_quality_score)}</td>
                    <td className="px-3 py-2">
                      <span className="px-2 py-0.5 rounded-full text-[11px] bg-[#EFF6FF] text-[#2563EB] border border-blue-200">
                        {r.grounding_status}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-[#64748B]">
                      {(r.total_time_ms / 1000).toFixed(2)}s
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Selected Result Inspector */}
      {selectedResult && (
        <div className="bg-white border border-[#0D9488] rounded-xl shadow-sm p-5 space-y-2 text-xs">
          <div className="flex justify-between items-center">
            <h4 className="font-semibold text-sm text-[#172554]">Result Inspection</h4>
            <button
              onClick={() => setSelectedResult(null)}
              className="text-[#64748B] hover:text-[#1E293B]"
            >
              ✕ Close
            </button>
          </div>
          <div><strong>Question:</strong> {selectedResult.question}</div>
          <div><strong>Expected:</strong> {selectedResult.expected_answer}</div>
          <div><strong>Generated:</strong> {selectedResult.generated_answer}</div>
          <div><strong>Target Document:</strong> {selectedResult.relevant_filename}</div>
          <div>
            <strong>Timing:</strong> Retrieval {selectedResult.retrieval_time_ms}ms · Generation {selectedResult.generation_time_ms}ms · Total {selectedResult.total_time_ms}ms
          </div>
        </div>
      )}

      {/* Dataset Management */}
      <div className="bg-white border border-[#E2E8F0] rounded-xl shadow-sm p-5">
        <h3 className="text-sm font-semibold text-[#1E293B] mb-3">
          Evaluation Dataset ({questions.length})
        </h3>
        <form onSubmit={handleSaveQuestion} className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
          <input
            type="text"
            value={qText}
            onChange={(e) => setQText(e.target.value)}
            placeholder="Evaluation question..."
            className="border border-[#E2E8F0] rounded-lg px-3 py-2 text-xs"
          />
          <select
            value={selectedDocId}
            onChange={(e) => setSelectedDocId(e.target.value)}
            className="border border-[#E2E8F0] rounded-lg px-3 py-2 text-xs bg-white"
          >
            {documents.map((d) => (
              <option key={d.doc_id} value={d.doc_id}>
                {d.filename}
              </option>
            ))}
          </select>
          <input
            type="text"
            value={expAnswer}
            onChange={(e) => setExpAnswer(e.target.value)}
            placeholder="Expected answer..."
            className="border border-[#E2E8F0] rounded-lg px-3 py-2 text-xs"
          />
          <input
            type="text"
            value={refText}
            onChange={(e) => setRefText(e.target.value)}
            placeholder="Reference passage/keywords from PDF..."
            className="border border-[#E2E8F0] rounded-lg px-3 py-2 text-xs"
          />
          <input
            type="number"
            min="1"
            value={pageNum}
            onChange={(e) => setPageNum(e.target.value)}
            placeholder="Page number (optional)"
            className="border border-[#E2E8F0] rounded-lg px-3 py-2 text-xs"
          />
          <div className="flex gap-2">
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-700 text-white text-xs font-medium"
            >
              {editingId ? "Update Question" : "Add Question"}
            </button>
            {editingId && (
              <button
                type="button"
                onClick={resetForm}
                className="px-3 py-2 rounded-lg border border-[#E2E8F0] text-xs"
              >
                Cancel
              </button>
            )}
          </div>
        </form>

        {questions.length > 0 && (
          <ul className="divide-y divide-[#E2E8F0] text-xs">
            {questions.map((q) => (
              <li key={q.id} className="py-2 flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="font-medium text-[#1E293B] truncate">{q.question}</div>
                  <div className="text-[#64748B] truncate">
                    {q.filename} {q.page ? `(p.${q.page})` : ""} · Expected: {q.expected_answer}
                  </div>
                </div>
                <div className="flex gap-2 shrink-0">
                  <button
                    onClick={() => handleEdit(q)}
                    className="text-[#2563EB] hover:underline"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => handleDeleteQuestion(q.id)}
                    className="text-red-600 hover:underline"
                  >
                    Delete
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

export default EvaluationDashboard;
