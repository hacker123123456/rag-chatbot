export default function ThinkingIndicator() {
  return (
    <div className="flex justify-start">
      <div className="catalog-tab bg-paper border border-rule shadow-card rounded-sm px-4 py-3 flex items-center gap-1">
        <span className="w-1.5 h-1.5 rounded-full bg-ink-faint thinking-dot" style={{ animationDelay: "0ms" }} />
        <span className="w-1.5 h-1.5 rounded-full bg-ink-faint thinking-dot" style={{ animationDelay: "150ms" }} />
        <span className="w-1.5 h-1.5 rounded-full bg-ink-faint thinking-dot" style={{ animationDelay: "300ms" }} />
      </div>
    </div>
  );
}
