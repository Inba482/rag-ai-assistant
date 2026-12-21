import { useRef, useState } from "react";
import api from "../api/client";

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function Upload({ onUploadSuccess, notify }) {
  const inputRef = useRef(null);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");
  const [results, setResults] = useState({ uploaded: [], failed: [] });
  const [errorMsg, setErrorMsg] = useState("");

  const setFiles = (fileList) => {
    const files = Array.from(fileList || []);
    setSelectedFiles(files);
    setErrorMsg("");
    setStatusMsg("");
    setResults({ uploaded: [], failed: [] });
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (!uploading && e.dataTransfer?.files?.length) {
      setFiles(e.dataTransfer.files);
    }
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0) {
      setErrorMsg("Please select at least one PDF file.");
      return;
    }

    const validPdfs = selectedFiles.filter((f) =>
      f.name.toLowerCase().endsWith(".pdf")
    );
    const invalidFiles = selectedFiles.filter(
      (f) => !f.name.toLowerCase().endsWith(".pdf")
    );

    if (validPdfs.length === 0) {
      setErrorMsg("Invalid file type. Only .pdf files are allowed.");
      return;
    }

    setUploading(true);
    setErrorMsg("");
    setStatusMsg(`Uploading and indexing ${validPdfs.length} PDF(s)...`);

    const formData = new FormData();
    validPdfs.forEach((file) => {
      formData.append("files", file);
    });

    try {
      const res = await api.post("/upload", formData);
      const localInvalid = invalidFiles.map((f) => ({
        filename: f.name,
        status: "Rejected: Only PDF files are allowed",
        chunks: 0,
      }));

      const uploadedList = res.data.uploaded || [];
      const failedList = [...(res.data.failed || []), ...localInvalid];

      setResults({ uploaded: uploadedList, failed: failedList });
      setStatusMsg("Upload complete.");
      setSelectedFiles([]);
      if (inputRef.current) inputRef.current.value = "";

      if (notify) {
        if (uploadedList.length > 0) {
          notify(`Processed ${uploadedList.length} PDF(s) successfully.`, "success");
        } else if (failedList.length > 0) {
          notify("Some files could not be processed.", "error");
        }
      }
      if (onUploadSuccess) onUploadSuccess();
    } catch (err) {
      console.error("Upload error:", err);
      setErrorMsg("Upload failed. Please check that the backend is running.");
      setStatusMsg("");
      if (notify) notify("Upload failed. Check backend connection.", "error");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl shadow-sm p-5">
      <div className="mb-4">
        <h2 className="text-base font-semibold text-slate-900">Upload PDF Documents</h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Add one or more PDF files to index them into your local FAISS knowledge base.
        </p>
      </div>

      {/* Drag & Drop Zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!uploading) setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={handleDrop}
        className={`border-2 border-dashed rounded-xl p-6 text-center transition-colors ${
          dragActive
            ? "border-indigo-500 bg-indigo-50/60"
            : "border-slate-300 bg-slate-50/60 hover:border-slate-400"
        }`}
      >
        <div className="text-2xl mb-2">📄</div>
        <p className="text-sm font-medium text-slate-700">
          Drag and drop PDF files here
        </p>
        <p className="text-xs text-slate-500 mt-1 mb-3">
          Supports multiple PDFs at once
        </p>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf"
          multiple
          disabled={uploading}
          onChange={(e) => setFiles(e.target.files)}
          className="hidden"
          id="pdf-file-input"
        />
        <label
          htmlFor="pdf-file-input"
          className={`inline-flex items-center px-4 py-2 rounded-lg text-xs font-medium border border-slate-300 bg-white text-slate-700 hover:bg-slate-100 cursor-pointer shadow-sm ${
            uploading ? "opacity-50 pointer-events-none" : ""
          }`}
        >
          Browse Files
        </label>
      </div>

      {/* Selected Files */}
      {selectedFiles.length > 0 && (
        <div className="mt-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-semibold text-slate-700">
              Selected Files ({selectedFiles.length})
            </span>
            <button
              onClick={handleUpload}
              disabled={uploading}
              className="px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-400 text-white text-xs font-medium shadow-sm transition-colors"
            >
              {uploading ? "Uploading & Indexing..." : "Upload PDF(s)"}
            </button>
          </div>
          <ul className="divide-y divide-slate-100 border border-slate-200 rounded-lg bg-slate-50/50">
            {selectedFiles.map((file, idx) => (
              <li
                key={idx}
                className="px-3 py-2 flex items-center justify-between text-xs"
              >
                <span className="font-medium text-slate-800 truncate pr-2">
                  {file.name}
                </span>
                <span className="text-slate-500 shrink-0">
                  {formatBytes(file.size)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {statusMsg && (
        <div className="mt-3 text-xs font-medium text-indigo-700 bg-indigo-50 border border-indigo-200 rounded-lg px-3 py-2">
          {statusMsg}
        </div>
      )}

      {errorMsg && (
        <div className="mt-3 text-xs font-medium text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
          {errorMsg}
        </div>
      )}

      {results.uploaded.length > 0 && (
        <ul className="mt-3 space-y-1.5">
          {results.uploaded.map((item, i) => (
            <li
              key={i}
              className="text-xs text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2"
            >
              <span className="font-semibold">{item.filename}:</span> {item.status}
            </li>
          ))}
        </ul>
      )}

      {results.failed.length > 0 && (
        <ul className="mt-3 space-y-1.5">
          {results.failed.map((item, i) => (
            <li
              key={i}
              className="text-xs text-red-800 bg-red-50 border border-red-200 rounded-lg px-3 py-2"
            >
              <span className="font-semibold">{item.filename}:</span> {item.status}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default Upload;
