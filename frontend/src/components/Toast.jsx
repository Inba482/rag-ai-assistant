import { useEffect } from "react";

function Toast({ toasts, onDismiss }) {
  if (!toasts || toasts.length === 0) return null;

  return (
    <div
      aria-live="polite"
      className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-full px-4 sm:px-0"
    >
      {toasts.map((toast) => (
        <ToastItem key={toast.id} toast={toast} onDismiss={onDismiss} />
      ))}
    </div>
  );
}

function ToastItem({ toast, onDismiss }) {
  useEffect(() => {
    const timer = setTimeout(() => onDismiss(toast.id), 4000);
    return () => clearTimeout(timer);
  }, [toast.id, onDismiss]);

  const styles =
    toast.type === "error"
      ? "bg-red-50 border-red-200 text-red-800"
      : toast.type === "success"
      ? "bg-emerald-50 border-emerald-200 text-emerald-800"
      : "bg-slate-800 border-slate-700 text-white";

  return (
    <div
      role="status"
      className={`flex items-center justify-between gap-3 px-4 py-3 rounded-lg border shadow-md text-sm transition-all ${styles}`}
    >
      <span>{toast.message}</span>
      <button
        onClick={() => onDismiss(toast.id)}
        aria-label="Dismiss notification"
        className="opacity-70 hover:opacity-100 text-xs font-semibold"
      >
        ✕
      </button>
    </div>
  );
}

export default Toast;
