import { useEffect, useRef, useState } from "react";
import api from "../api/client";
import Message from "./Message";

const SUGGESTED_QUESTIONS = [
  "Summarize the main topic of the uploaded documents.",
  "What technologies or tools are mentioned in the documents?",
  "List the key objectives or features described in the PDFs.",
];

function ChatBox({
  messages,
  setMessages,
  notify,
  onChatSent,
  selectedDocIds = null,
  conversationId = null,
  onConversationId = null,
}) {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sendQuestion = async (overrideText) => {
    const textToSend = (overrideText ?? question).trim();
    if (!textToSend || loading) return;

    setMessages((prev) => [...prev, { role: "user", text: textToSend }]);
    if (!overrideText) setQuestion("");
    setLoading(true);

    try {
      const payload = { question: textToSend };
      if (selectedDocIds && selectedDocIds.length > 0) {
        payload.doc_ids = selectedDocIds;
      }
      if (conversationId) {
        payload.conversation_id = conversationId;
      }
      const res = await api.post("/chat", payload);
      if (onConversationId && res.data.conversation_id) {
        onConversationId(res.data.conversation_id);
      }
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.data.answer,
          sources: res.data.sources || [],
          sourceDetails: res.data.source_details || [],
          followUpQuestions: res.data.follow_up_questions || [],
        },
      ]);
      if (onChatSent) onChatSent();
    } catch (error) {
      console.error("Chat error:", error);
      const errDetail =
        error?.response?.data?.detail ||
        "Could not reach the backend or Ollama service. Please ensure both are running.";
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: `**Error:** ${errDetail}`,
          sources: [],
        },
      ]);
      if (notify) notify("Failed to get a response from the assistant.", "error");
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendQuestion();
    }
  };

  return (
    <div className="flex flex-col h-full bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4 bg-slate-50/40">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center max-w-lg mx-auto py-8">
            <div className="w-12 h-12 rounded-2xl bg-indigo-50 border border-indigo-100 text-indigo-600 flex items-center justify-center text-2xl mb-4">
              💬
            </div>
            <h2 className="text-lg font-semibold text-slate-900">
              Ask questions about your PDFs
            </h2>
            <p className="text-sm text-slate-500 mt-1 mb-6">
              Answers are grounded in your uploaded documents using local FAISS retrieval and Qwen2.5-3B.
            </p>
            <div className="w-full space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Suggested Questions
              </div>
              {SUGGESTED_QUESTIONS.map((q, idx) => (
                <button
                  key={idx}
                  onClick={() => sendQuestion(q)}
                  disabled={loading}
                  className="w-full text-left px-4 py-2.5 rounded-lg border border-slate-200 bg-white hover:border-indigo-300 hover:bg-indigo-50/40 text-xs sm:text-sm text-slate-700 transition-colors shadow-sm"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg, i) => (
            <Message
              key={i}
              role={msg.role}
              text={msg.text}
              sources={msg.sources}
              sourceDetails={msg.sourceDetails}
              followUpQuestions={msg.followUpQuestions}
              onSelectFollowUp={(q) => sendQuestion(q)}
              disabled={loading}
              onCopy={notify}
            />
          ))
        )}

        {loading && (
          <div className="flex items-start gap-3">
            <div className="w-7 h-7 rounded-lg bg-slate-800 text-white flex items-center justify-center text-xs font-bold shrink-0">
              AI
            </div>
            <div className="bg-white border border-slate-200 rounded-2xl rounded-tl-sm px-4 py-3 text-sm text-slate-500 shadow-sm">
              Thinking with Qwen2.5-3B...
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Area */}
      <div className="border-t border-slate-200 bg-white p-3 sm:p-4">
        <div className="flex items-end gap-2">
          <textarea
            rows={2}
            value={question}
            disabled={loading}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question... (Enter to send, Shift+Enter for new line)"
            aria-label="Ask a question"
            className="flex-1 resize-none border border-slate-300 rounded-xl px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 disabled:bg-slate-50"
          />
          <button
            onClick={() => sendQuestion()}
            disabled={!question.trim() || loading}
            className="px-4 py-2.5 rounded-xl bg-[#2563EB] hover:bg-blue-700 disabled:bg-slate-300 text-white text-sm font-medium shadow-sm transition-colors shrink-0"
          >
            {loading ? "Sending..." : "Send"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default ChatBox;
