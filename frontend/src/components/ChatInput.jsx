import { useState } from "react";
import { Send, RotateCcw } from "lucide-react";

export default function ChatInput({ onSend, onClear, disabled, hasMessages }) {
  const [value, setValue] = useState("");

  function submit() {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setValue("");
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  }

  return (
    <div className="border-t border-rule bg-paper px-6 py-4">
      <div className="flex items-end gap-2 max-w-3xl mx-auto">
        <button
          onClick={onClear}
          disabled={!hasMessages}
          title="Clear chat"
          className="shrink-0 w-9 h-9 flex items-center justify-center rounded-sm border border-rule text-ink-faint hover:text-ink hover:border-ink-faint disabled:opacity-30 disabled:pointer-events-none transition-colors"
        >
          <RotateCcw size={15} />
        </button>

        <textarea
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          placeholder="Ask a question about the indexed documents…"
          rows={1}
          className="flex-1 resize-none border border-rule rounded-sm px-3 py-2 text-sm bg-paper text-ink placeholder:text-ink-faint focus:outline-none focus:border-accent disabled:opacity-60 max-h-32"
        />

        <button
          onClick={submit}
          disabled={disabled || !value.trim()}
          className="shrink-0 w-9 h-9 flex items-center justify-center rounded-sm bg-accent text-paper hover:bg-accent-strong disabled:opacity-30 disabled:pointer-events-none transition-colors"
        >
          <Send size={15} />
        </button>
      </div>
      <p className="text-center text-[11px] text-ink-faint mt-2 font-mono">
        Answers are grounded only in uploaded documents — not general knowledge
      </p>
    </div>
  );
}
