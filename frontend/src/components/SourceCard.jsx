import { useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";

// Renders one retrieved chunk as a small "citation card" — styled like
// a library index card, since that's literally what it is: a record
// of where a piece of information was found, with a relevance score.
export default function SourceCard({ source, index }) {
  const [expanded, setExpanded] = useState(false);
  const scorePercent = Math.round(source.score * 100);

  // Color-code the score so low-confidence sources are visually
  // distinguishable even before reading the number.
  const scoreColor =
    source.score >= 0.6 ? "text-accent-strong" : source.score >= 0.4 ? "text-ink-soft" : "text-flag";

  return (
    <button
      onClick={() => setExpanded((v) => !v)}
      className="text-left w-full bg-paper border border-rule rounded-sm px-3 py-2 hover:border-ink-faint transition-colors"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 min-w-0">
          <span className="text-[10px] font-mono text-ink-faint shrink-0">
            [{index + 1}]
          </span>
          <span className="text-xs text-ink truncate">{source.document}</span>
          {source.page !== null && source.page !== undefined && (
            <span className="text-[11px] text-ink-faint font-mono shrink-0">
              p.{source.page}
            </span>
          )}
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          <span className={`text-[11px] font-mono ${scoreColor}`}>{scorePercent}%</span>
          {expanded ? (
            <ChevronUp size={13} className="text-ink-faint" />
          ) : (
            <ChevronDown size={13} className="text-ink-faint" />
          )}
        </div>
      </div>
      {expanded && (
        <p className="text-xs text-ink-soft mt-2 pt-2 border-t border-rule leading-relaxed">
          {source.chunk}
        </p>
      )}
    </button>
  );
}
