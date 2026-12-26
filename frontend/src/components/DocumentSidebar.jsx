import { useRef, useState } from "react";
import { Upload, FileText, Trash2, Loader2, CheckCircle2 } from "lucide-react";

// Shows the "drawer" of indexed documents (the knowledge base contents)
// and handles the upload -> ingest flow for new files.
export default function DocumentSidebar({
  documents,
  onUploadAndIngest,
  onDelete,
  isBusy,
  busyLabel,
}) {
  const fileInputRef = useRef(null);
  const [dragOver, setDragOver] = useState(false);

  function handleFilePicked(e) {
    const file = e.target.files?.[0];
    if (file) onUploadAndIngest(file);
    e.target.value = ""; // allow re-selecting the same file later
  }

  function handleDrop(e) {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file) onUploadAndIngest(file);
  }

  return (
    <aside className="w-72 shrink-0 border-r border-rule bg-paper-dim flex flex-col h-full">
      <div className="px-4 pt-5 pb-3">
        <h2 className="font-serif text-sm font-semibold text-ink-soft tracking-wide">
          Knowledge Base
        </h2>
        <p className="text-xs text-ink-faint mt-0.5">
          {documents.length} document{documents.length === 1 ? "" : "s"} indexed
        </p>
      </div>

      <div className="px-4 pb-3">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          onClick={() => !isBusy && fileInputRef.current?.click()}
          className={`border border-dashed rounded-sm px-3 py-5 text-center cursor-pointer transition-colors ${
            dragOver ? "border-accent bg-accent-soft" : "border-rule hover:border-ink-faint"
          } ${isBusy ? "opacity-60 pointer-events-none" : ""}`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.txt"
            className="hidden"
            onChange={handleFilePicked}
          />
          {isBusy ? (
            <div className="flex flex-col items-center gap-2 text-ink-soft">
              <Loader2 size={18} className="animate-spin" />
              <span className="text-xs font-mono">{busyLabel || "Processing…"}</span>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-1.5 text-ink-soft">
              <Upload size={18} />
              <span className="text-xs">
                <span className="text-accent-strong font-medium">Upload</span> or drop a file
              </span>
              <span className="text-[11px] text-ink-faint font-mono">PDF · DOCX · TXT</span>
            </div>
          )}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 pb-4 space-y-2">
        {documents.length === 0 && (
          <p className="text-xs text-ink-faint italic px-1 py-6 text-center">
            No documents indexed yet. Upload a file to build the knowledge base.
          </p>
        )}
        {documents.map((doc) => (
          <div
            key={doc.document}
            className="group bg-paper border border-rule rounded-sm px-3 py-2.5 flex items-start gap-2.5"
          >
            <FileText size={15} className="text-accent shrink-0 mt-0.5" />
            <div className="min-w-0 flex-1">
              <p className="text-xs text-ink truncate" title={doc.document}>
                {doc.document}
              </p>
              <p className="text-[11px] text-ink-faint font-mono flex items-center gap-1 mt-0.5">
                <CheckCircle2 size={11} className="text-accent" />
                {doc.chunk_count} chunk{doc.chunk_count === 1 ? "" : "s"} indexed
              </p>
            </div>
            <button
              onClick={() => onDelete(doc.document)}
              title="Remove document"
              className="opacity-0 group-hover:opacity-100 text-ink-faint hover:text-flag transition-opacity shrink-0"
            >
              <Trash2 size={14} />
            </button>
          </div>
        ))}
      </div>
    </aside>
  );
}
