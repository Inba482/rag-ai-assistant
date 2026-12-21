import { useCallback, useState } from "react";
import api from "../api/client";
import Sidebar from "../components/Sidebar";
import Upload from "../components/Upload";
import DocumentList from "../components/DocumentList";
import ChatBox from "../components/ChatBox";
import MultiDocIntelligence from "../components/MultiDocIntelligence";
import DocumentSummarization from "../components/DocumentSummarization";
import EvaluationDashboard from "../components/EvaluationDashboard";
import Toast from "../components/Toast";

function Home() {
  const [activeTab, setActiveTab] = useState("chat");
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [historyRefreshTrigger, setHistoryRefreshTrigger] = useState(0);
  const [docCount, setDocCount] = useState(0);
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [toasts, setToasts] = useState([]);

  const notify = useCallback((message, type = "info") => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
  }, []);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const handleNewChat = () => {
    setMessages([]);
    setConversationId(null);
    setActiveTab("chat");
  };

  const handleSelectConversation = async (conv) => {
    try {
      const res = await api.get(`/conversations/${conv.conversation_id}`);
      const loaded = [];
      (res.data.messages || []).forEach((m) => {
        const sources = m.source
          ? m.source.split(",").map((s) => s.trim()).filter(Boolean)
          : [];
        loaded.push({ role: "user", text: m.question });
        loaded.push({ role: "assistant", text: m.answer, sources });
      });
      setMessages(loaded);
      setConversationId(conv.conversation_id);
      setActiveTab("chat");
    } catch (err) {
      console.error("Failed to load conversation:", err);
      notify("Could not load conversation.", "error");
    }
  };

  return (
    <div className="h-screen flex bg-[#F8FAFC] text-[#1E293B] overflow-hidden">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onNewChat={handleNewChat}
        onSelectConversation={handleSelectConversation}
        activeConversationId={conversationId}
        docCount={docCount}
        historyRefreshTrigger={historyRefreshTrigger}
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((c) => !c)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
        notify={notify}
      />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="h-14 bg-white border-b border-[#E2E8F0] px-4 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-lg border border-[#E2E8F0] text-[#64748B] hover:bg-[#EFF6FF]"
              aria-label="Open navigation menu"
            >
              ☰
            </button>
            <h1 className="text-sm sm:text-base font-semibold text-[#1E293B] truncate">
              RAG AI Assistant
            </h1>
          </div>
          <span className="text-xs text-[#64748B] hidden sm:inline">
            {docCount} {docCount === 1 ? "document" : "documents"} indexed
          </span>
        </header>

        {/* Main Content */}
        <main className="flex-1 overflow-y-auto p-4 sm:p-6">
          <div className="max-w-4xl mx-auto h-full">
            {activeTab === "chat" && (
              <ChatBox
                messages={messages}
                setMessages={setMessages}
                notify={notify}
                onChatSent={() => setHistoryRefreshTrigger((n) => n + 1)}
                conversationId={conversationId}
                onConversationId={setConversationId}
              />
            )}

            {activeTab === "multi-doc" && (
              <MultiDocIntelligence
                notify={notify}
                onChatSent={() => setHistoryRefreshTrigger((n) => n + 1)}
              />
            )}

            {activeTab === "summarize" && (
              <DocumentSummarization notify={notify} />
            )}

            {activeTab === "evaluation" && (
              <EvaluationDashboard notify={notify} />
            )}

            {activeTab === "documents" && (
              <DocumentList
                refreshTrigger={refreshTrigger}
                onCountChange={setDocCount}
                notify={notify}
              />
            )}

            {activeTab === "upload" && (
              <div className="space-y-6">
                <Upload
                  onUploadSuccess={() => setRefreshTrigger((n) => n + 1)}
                  notify={notify}
                />
                <DocumentList
                  refreshTrigger={refreshTrigger}
                  onCountChange={setDocCount}
                  notify={notify}
                />
              </div>
            )}
          </div>
        </main>
      </div>

      <Toast toasts={toasts} onDismiss={dismissToast} />
    </div>
  );
}

export default Home;
