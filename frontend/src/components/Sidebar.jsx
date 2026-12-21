import { useEffect, useState } from "react";
import api from "../api/client";

function Sidebar({
  activeTab,
  onSelectTab,
  onNewChat,
  onSelectConversation,
  activeConversationId,
  docCount,
  historyRefreshTrigger,
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
  notify,
}) {
  const [conversations, setConversations] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState(null);
  const [clearingAll, setClearingAll] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [editTitle, setEditTitle] = useState("");

  const navItems = [
    { id: "chat", label: "Chat Assistant", icon: "💬" },
    { id: "multi-doc", label: "Multi-Doc Intelligence", icon: "🧠" },
    { id: "summarize", label: "Document Summarization", icon: "📝" },
    { id: "documents", label: "My Documents", icon: "📄", badge: docCount },
    { id: "upload", label: "Upload PDFs", icon: "⬆️" },
    { id: "evaluation", label: "RAG Evaluation", icon: "📊" },
  ];

  useEffect(() => {
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const trimmed = searchQuery.trim();
        const res = trimmed
          ? await api.get("/conversations/search", { params: { q: trimmed } })
          : await api.get("/conversations");
        setConversations(res.data || []);
      } catch (err) {
        console.error("Failed to load conversations:", err);
      } finally {
        setLoading(false);
      }
    }, 200);
    return () => clearTimeout(timer);
  }, [historyRefreshTrigger, searchQuery]);

  const handleNav = (id) => {
    onSelectTab(id);
    if (onCloseMobile) onCloseMobile();
  };

  const handleRenameSubmit = async (e, convId) => {
    e.stopPropagation();
    const cleaned = editTitle.trim();
    if (!cleaned) {
      if (notify) notify("Title cannot be empty.", "error");
      return;
    }
    try {
      const res = await api.patch(`/conversations/${convId}`, { title: cleaned });
      setConversations((prev) =>
        prev.map((c) => (c.conversation_id === convId ? { ...c, title: res.data.title } : c))
      );
      setEditingId(null);
      if (notify) notify("Conversation renamed.", "success");
    } catch (err) {
      console.error("Rename error:", err);
      if (notify) notify("Failed to rename conversation.", "error");
    }
  };

  const handleExport = async (e, conv, format) => {
    e.stopPropagation();
    try {
      const res = await api.get(`/conversations/${conv.conversation_id}/export`, {
        params: { format },
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `conversation_${conv.conversation_id.slice(0, 8)}.${format}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      if (notify) notify(`Exported as ${format.toUpperCase()}.`, "success");
    } catch (err) {
      console.error("Export error:", err);
      if (notify) notify(`Failed to export ${format.toUpperCase()}.`, "error");
    }
  };

  const handleDeleteOne = async (e, conv) => {
    e.stopPropagation();
    const confirmed = window.confirm(
      `Permanently delete conversation "${conv.title}"?\n\nThis deletes all messages in this conversation. Uploaded PDFs will NOT be affected.`
    );
    if (!confirmed) return;

    setDeletingId(conv.conversation_id);
    try {
      await api.delete(`/conversations/${conv.conversation_id}`);
      setConversations((prev) => prev.filter((c) => c.conversation_id !== conv.conversation_id));
      if (activeConversationId === conv.conversation_id) {
        onNewChat();
      }
      if (notify) notify("Conversation permanently deleted.", "success");
    } catch (err) {
      console.error("Delete conversation error:", err);
      if (notify) notify("Failed to delete conversation.", "error");
    } finally {
      setDeletingId(null);
    }
  };

  const handleClearAll = async () => {
    if (conversations.length === 0) return;
    const confirmed = window.confirm(
      `Permanently delete ALL ${conversations.length} conversations?\n\nUploaded PDFs and documents will NOT be affected.`
    );
    if (!confirmed) return;

    setClearingAll(true);
    try {
      await api.delete("/history");
      setConversations([]);
      onNewChat();
      if (notify) notify("All chat history permanently cleared.", "success");
    } catch (err) {
      console.error("Clear history error:", err);
      if (notify) notify("Failed to clear chat history.", "error");
    } finally {
      setClearingAll(false);
    }
  };

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-slate-900/50 z-30 lg:hidden"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}

      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 flex flex-col bg-[#172554] text-slate-100 border-r border-blue-950 transition-all duration-200 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        } ${collapsed ? "lg:w-16" : "w-64"}`}
      >
        {/* Brand */}
        <div className="h-14 flex items-center justify-between px-4 border-b border-blue-900/70 shrink-0">
          {!collapsed && (
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-8 h-8 rounded-lg bg-[#0D9488] text-white flex items-center justify-center font-bold text-sm shrink-0">
                R
              </div>
              <span className="font-semibold text-white truncate text-sm">
                RAG Assistant
              </span>
            </div>
          )}
          <button
            onClick={onToggleCollapse}
            className="hidden lg:inline-flex items-center justify-center w-7 h-7 rounded-md text-slate-300 hover:bg-white/10 hover:text-white"
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? "»" : "«"}
          </button>
          <button
            onClick={onCloseMobile}
            className="lg:hidden inline-flex items-center justify-center w-7 h-7 rounded-md text-slate-300 hover:bg-white/10"
            aria-label="Close menu"
          >
            ✕
          </button>
        </div>

        {/* New Chat Button */}
        <div className="p-3 shrink-0">
          <button
            onClick={() => {
              onNewChat();
              if (onCloseMobile) onCloseMobile();
            }}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-[#2563EB] hover:bg-blue-500 text-white text-sm font-medium shadow-sm transition-colors"
            title="New Chat"
          >
            <span>+</span>
            {!collapsed && <span>New Chat</span>}
          </button>
        </div>

        {/* Navigation */}
        <nav className="px-2 space-y-1 shrink-0" aria-label="Main navigation">
          {navItems.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => handleNav(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-[#0D9488]/20 text-teal-300 border border-[#0D9488]/40"
                    : "text-slate-300 hover:bg-white/10 hover:text-white"
                }`}
                title={collapsed ? item.label : undefined}
              >
                <span className="flex items-center gap-2.5 min-w-0">
                  <span className="text-base shrink-0">{item.icon}</span>
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </span>
                {!collapsed && item.badge !== undefined && (
                  <span className="ml-2 px-2 py-0.5 text-xs rounded-full bg-white/10 text-slate-200 font-semibold">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Conversations */}
        {!collapsed && (
          <div className="mt-3 flex-1 flex flex-col min-h-0 border-t border-blue-900/70 pt-3 px-2">
            <div className="px-1 mb-2">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search conversations..."
                aria-label="Search conversations"
                className="w-full px-2.5 py-1.5 rounded-lg bg-blue-950/80 border border-blue-900 text-xs text-white placeholder-slate-400 focus:outline-none focus:ring-1 focus:ring-[#0D9488]"
              />
            </div>

            <div className="flex items-center justify-between px-2 mb-1.5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Conversations ({conversations.length})
              </span>
              {conversations.length > 0 && (
                <button
                  onClick={handleClearAll}
                  disabled={clearingAll}
                  className="text-[11px] text-red-300 hover:text-red-200 disabled:opacity-50"
                >
                  {clearingAll ? "Clearing..." : "Clear All"}
                </button>
              )}
            </div>

            <div className="flex-1 overflow-y-auto space-y-1 pr-1">
              {loading ? (
                <div className="px-2 py-2 text-xs text-slate-400">Loading...</div>
              ) : conversations.length === 0 ? (
                <div className="px-2 py-2 text-xs text-slate-400">
                  {searchQuery.trim() ? "No matching conversations." : "No saved conversations."}
                </div>
              ) : (
                conversations.map((conv) => {
                  const isActive = activeConversationId === conv.conversation_id;
                  const isEditing = editingId === conv.conversation_id;
                  return (
                    <div
                      key={conv.conversation_id}
                      onClick={() => {
                        if (!isEditing && onSelectConversation) {
                          onSelectConversation(conv);
                          if (onCloseMobile) onCloseMobile();
                        }
                      }}
                      className={`group rounded-lg px-2.5 py-2 text-xs cursor-pointer transition-colors ${
                        isActive
                          ? "bg-[#0D9488]/20 text-white border border-[#0D9488]/40"
                          : "text-slate-300 hover:bg-white/10 hover:text-white"
                      }`}
                    >
                      {isEditing ? (
                        <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                          <input
                            type="text"
                            value={editTitle}
                            onChange={(e) => setEditTitle(e.target.value)}
                            onKeyDown={(e) => {
                              if (e.key === "Enter") handleRenameSubmit(e, conv.conversation_id);
                              if (e.key === "Escape") setEditingId(null);
                            }}
                            maxLength={100}
                            autoFocus
                            className="flex-1 min-w-0 px-1.5 py-0.5 rounded bg-blue-950 border border-blue-700 text-white text-xs"
                          />
                          <button
                            onClick={(e) => handleRenameSubmit(e, conv.conversation_id)}
                            className="text-teal-300 hover:text-teal-200 px-1"
                            title="Save title"
                          >
                            ✓
                          </button>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              setEditingId(null);
                            }}
                            className="text-slate-400 hover:text-white px-1"
                            title="Cancel"
                          >
                            ✕
                          </button>
                        </div>
                      ) : (
                        <>
                          <div className="font-medium truncate">{conv.title}</div>
                          <div className="mt-1 flex items-center justify-between text-[10px] text-slate-400">
                            <span>
                              {new Date(conv.updated_at).toLocaleDateString()}
                            </span>
                            <div className="flex items-center gap-1 opacity-80 group-hover:opacity-100">
                              <button
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setEditingId(conv.conversation_id);
                                  setEditTitle(conv.title);
                                }}
                                title="Rename"
                                className="hover:text-white px-1"
                              >
                                ✎
                              </button>
                              <button
                                onClick={(e) => handleExport(e, conv, "txt")}
                                title="Export TXT"
                                className="hover:text-teal-300 px-1"
                              >
                                TXT
                              </button>
                              <button
                                onClick={(e) => handleExport(e, conv, "pdf")}
                                title="Export PDF"
                                className="hover:text-teal-300 px-1"
                              >
                                PDF
                              </button>
                              <button
                                onClick={(e) => handleDeleteOne(e, conv)}
                                disabled={deletingId === conv.conversation_id}
                                title="Delete"
                                className="hover:text-red-300 px-1"
                              >
                                {deletingId === conv.conversation_id ? "…" : "✕"}
                              </button>
                            </div>
                          </div>
                        </>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </div>
        )}

        {/* Footer */}
        {!collapsed && (
          <div className="p-3 border-t border-blue-900/70 text-xs text-slate-400 shrink-0">
            <div className="font-medium text-slate-200">Local RAG Pipeline</div>
            <div>FAISS · MiniLM · Qwen2.5-3B</div>
          </div>
        )}
      </aside>
    </>
  );
}

export default Sidebar;
