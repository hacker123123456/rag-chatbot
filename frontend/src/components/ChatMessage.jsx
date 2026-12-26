import { AlertCircle } from "lucide-react";
import SourceCard from "./SourceCard.jsx";

// Renders one turn of the conversation. User messages are simple,
// right-aligned text. Assistant messages are styled like an index
// card (the catalog-tab notch) and, when sources were retrieved,
// show them as a row of citation cards underneath the answer.
export default function ChatMessage({ message }) {
  const isUser = message.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[70%] bg-ink text-paper rounded-sm px-4 py-2.5 text-sm">
          {message.content}
        </div>
      </div>
    );
  }

  const notFound = message.isConfident === false && !message.isError;

  return (
    <div className="flex justify-start">
      <div className="max-w-[78%] w-full">
        <div className="catalog-tab bg-paper border border-rule shadow-card rounded-sm px-4 py-3">
          {message.isError && (
            <div className="flex items-center gap-1.5 text-flag text-xs font-mono mb-1.5">
              <AlertCircle size={13} />
              generation error
            </div>
          )}
          <p
            className={`text-sm leading-relaxed ${
              notFound ? "text-ink-faint italic" : "text-ink"
            }`}
          >
            {message.content}
          </p>
        </div>

        {message.sources && message.sources.length > 0 && (
          <div className="mt-2 space-y-1.5 pl-1">
            <p className="text-[10px] uppercase tracking-wider text-ink-faint font-mono">
              Retrieved sources
            </p>
            {message.sources.map((source, i) => (
              <SourceCard key={`${source.document}-${i}`} source={source} index={i} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
