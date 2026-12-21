import { useState } from "react";
import SimpleMarkdown from "./SimpleMarkdown";

function Message({
  role,
  text,
  sources,
  sourceDetails,
  followUpQuestions,
  onSelectFollowUp,
  disabled,
  onCopy,
}) {
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const [copied, setCopied] = useState(false);

  const isUser = role === "user";

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      if (onCopy) onCopy("Answer copied to clipboard.", "success");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      if (onCopy) onCopy("Could not copy text.", "error");
    }
  };

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] sm:max-w-[75%] rounded-2xl rounded-tr-sm bg-[#2563EB] text-white px-4 py-2.5 text-sm shadow-sm whitespace-pre-wrap break-words">
          {text}
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-start gap-3">
      <div className="w-7 h-7 rounded-lg bg-slate-800 text-white flex items-center justify-center text-xs font-bold shrink-0 mt-0.5">
        AI
      </div>
      <div className="flex-1 min-w-0 bg-white border border-slate-200 rounded-2xl rounded-tl-sm px-4 py-3 shadow-sm">
        <SimpleMarkdown content={text} />

        <div className="mt-2.5 pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            {((sourceDetails && sourceDetails.length > 0) || (sources && sources.length > 0)) && (
              <button
                onClick={() => setSourcesOpen((o) => !o)}
                className="inline-flex items-center gap-1 text-xs font-medium text-[#0D9488] hover:text-teal-700"
                aria-expanded={sourcesOpen}
              >
                <span>{sourcesOpen ? "▾" : "▸"}</span>
                <span>
                  Sources ({sourceDetails && sourceDetails.length > 0 ? sourceDetails.length : sources.length})
                </span>
              </button>
            )}
          </div>

          <button
            onClick={handleCopy}
            className="text-xs text-slate-500 hover:text-slate-800 font-medium px-2 py-0.5 rounded hover:bg-slate-100 transition-colors"
            title="Copy answer"
          >
            {copied ? "Copied ✓" : "Copy"}
          </button>
        </div>

        {sourcesOpen && sourceDetails && sourceDetails.length > 0 ? (
          <ul className="mt-2 space-y-2 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-3 text-xs text-[#1E293B]">
            {sourceDetails.map((src, idx) => (
              <li key={idx} className="border-b border-[#E2E8F0] last:border-b-0 pb-2 last:pb-0">
                <div className="flex flex-wrap items-center justify-between gap-1 font-medium text-[#172554]">
                  <span className="break-all">📄 {src.filename}</span>
                  <span className="text-[11px] px-2 py-0.5 rounded-full bg-[#EFF6FF] text-[#2563EB] border border-blue-200 shrink-0">
                    {src.page ? `Page ${src.page}` : "Page information unavailable"}
                  </span>
                </div>
                <p className="mt-1 text-[#64748B] italic line-clamp-3">
                  &ldquo;{src.supporting_passage}&rdquo;
                </p>
              </li>
            ))}
          </ul>
        ) : (
          sourcesOpen &&
          sources &&
          sources.length > 0 && (
            <ul className="mt-2 space-y-1 bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-2.5 text-xs text-[#1E293B]">
              {sources.map((src, idx) => (
                <li key={idx} className="flex items-center gap-1.5 break-all">
                  <span className="text-slate-400">📄</span>
                  <span>{src}</span>
                </li>
              ))}
            </ul>
          )
        )}
        {followUpQuestions && followUpQuestions.length > 0 && (
          <div className="mt-3 pt-2.5 border-t border-[#E2E8F0]">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B] mb-1.5">
              Suggested Follow-Up Questions
            </div>
            <div className="flex flex-wrap gap-1.5">
              {followUpQuestions.map((fq, idx) => (
                <button
                  key={idx}
                  type="button"
                  disabled={disabled}
                  onClick={() => onSelectFollowUp && onSelectFollowUp(fq)}
                  className="text-left text-xs px-3 py-1.5 rounded-lg bg-[#EFF6FF] hover:bg-blue-100 disabled:opacity-50 text-[#2563EB] border border-blue-200 transition-colors"
                >
                  {fq}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default Message;
