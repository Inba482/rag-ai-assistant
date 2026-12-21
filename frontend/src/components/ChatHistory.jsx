import { useEffect, useState } from "react";
import api from "../api/client";

function ChatHistory() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    const loadHistory = async () => {
      setLoading(true);
      setErrorMsg("");
      try {
        const res = await api.get("/history");
        setItems(res.data || []);
      } catch (err) {
        console.error("History error:", err);
        setErrorMsg("Could not load chat history.");
      } finally {
        setLoading(false);
      }
    };
    loadHistory();
  }, []);

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-5">
      <div className="mb-4">
        <h2 className="text-base font-semibold text-slate-900">
          Chat History ({items.length})
        </h2>
        <p className="text-xs text-slate-500">
          Past questions and answers saved in SQLite.
        </p>
      </div>

      {errorMsg && (
        <div className="mb-3 text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
          {errorMsg}
        </div>
      )}

      {loading ? (
        <div className="py-8 text-center text-sm text-slate-500">
          Loading chat history...
        </div>
      ) : items.length === 0 ? (
        <div className="py-10 text-center border border-dashed border-slate-200 rounded-lg bg-slate-50/50 text-sm text-slate-500">
          No chat history yet.
        </div>
      ) : (
        <ul className="space-y-3">
          {items.map((item) => (
            <li
              key={item.id}
              className="border border-slate-200 rounded-lg p-3.5 bg-slate-50/40"
            >
              <div className="text-sm font-medium text-slate-900">
                Q: {item.question}
              </div>
              <div className="text-xs text-slate-700 mt-1.5 whitespace-pre-wrap">
                {item.answer}
              </div>
              {item.source && (
                <div className="text-[11px] text-slate-500 mt-2">
                  Sources: {item.source}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default ChatHistory;
