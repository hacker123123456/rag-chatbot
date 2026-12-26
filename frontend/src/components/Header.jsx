import { BookOpenText, Circle } from "lucide-react";

// Small colored dot + label showing whether the backend (and Ollama)
// are reachable. Polls /health via the `status` prop passed from App.
export default function Header({ status }) {
  const ollamaUp = status?.ollama === "running";
  const backendUp = status !== null;

  return (
    <header className="catalog-tab border border-rule bg-paper shadow-card px-6 py-4 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div className="w-9 h-9 rounded-sm bg-accent flex items-center justify-center shrink-0">
          <BookOpenText size={18} className="text-paper" strokeWidth={2} />
        </div>
        <div>
          <h1 className="font-serif text-lg font-semibold leading-tight text-ink">
            Knowledge Base Retrieval
          </h1>
          <p className="text-xs text-ink-faint font-mono tracking-tight">
            RAG · Information Storage &amp; Retrieval PBL
          </p>
        </div>
      </div>

      <div className="flex items-center gap-4 text-xs font-mono">
        <span className="flex items-center gap-1.5 text-ink-soft">
          <Circle
            size={8}
            className={backendUp ? "fill-accent text-accent" : "fill-flag text-flag"}
          />
          backend
        </span>
        <span className="flex items-center gap-1.5 text-ink-soft">
          <Circle
            size={8}
            className={ollamaUp ? "fill-accent text-accent" : "fill-flag text-flag"}
          />
          ollama
        </span>
      </div>
    </header>
  );
}
