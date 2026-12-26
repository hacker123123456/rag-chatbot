import { useEffect, useRef, useState } from "react";
import Header from "./components/Header.jsx";
import DocumentSidebar from "./components/DocumentSidebar.jsx";
import ChatMessage from "./components/ChatMessage.jsx";
import ThinkingIndicator from "./components/ThinkingIndicator.jsx";
import ChatInput from "./components/ChatInput.jsx";
import {
  checkHealth,
  uploadDocument,
  ingestDocument,
  listDocuments,
  deleteDocument,
  sendChatMessage,
} from "./services/api.js";

export default function App() {
  // --- Chat state ---
  const [messages, setMessages] = useState([]);
  const [isThinking, setIsThinking] = useState(false);
  const scrollRef = useRef(null);

  // A conversation_id groups this browser session's messages together
  // so the backend's short-term memory (chat_memory.py) can resolve
  // follow-up questions like "what are ITS applications?". Generating
  // a fresh one when the user clicks "Clear chat" is enough to reset
  // memory -- the backend just never hears from the old id again.
  const [conversationId, setConversationId] = useState(() => crypto.randomUUID());

  // --- Knowledge base / sidebar state ---
  const [documents, setDocuments] = useState([]);
  const [isBusy, setIsBusy] = useState(false);
  const [busyLabel, setBusyLabel] = useState("");

  // --- System status (health check) ---
  const [status, setStatus] = useState(null);
  const [banner, setBanner] = useState(null); // { type: "error" | "info", text }

  // Load documents + health on first render, then poll health periodically
  // so the header's status dots stay accurate if Ollama is started/stopped
  // while the page is open.
  useEffect(() => {
    refreshDocuments();
    refreshHealth();
    const interval = setInterval(refreshHealth, 15000);
    return () => clearInterval(interval);
  }, []);

  // Auto-scroll to the latest message
  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isThinking]);

  async function refreshHealth() {
    try {
      const data = await checkHealth();
      setStatus(data);
    } catch {
      setStatus(null);
    }
  }

  async function refreshDocuments() {
    try {
      const data = await listDocuments();
      setDocuments(data.documents || []);
    } catch (err) {
      setBanner({ type: "error", text: `Could not load documents: ${err.message}` });
    }
  }

  // Upload -> Ingest, run back-to-back so a single "drop a file" action
  // results in a fully searchable document. Errors from either step are
  // surfaced clearly rather than silently failing.
  async function handleUploadAndIngest(file) {
    setBanner(null);
    setIsBusy(true);
    try {
      setBusyLabel("Extracting text…");
      const uploadResult = await uploadDocument(file);

      setBusyLabel("Embedding & indexing…");
      await ingestDocument(uploadResult.filename);

      await refreshDocuments();
      setBanner({ type: "info", text: `"${uploadResult.filename}" indexed successfully.` });
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setIsBusy(false);
      setBusyLabel("");
    }
  }

  async function handleDeleteDocument(filename) {
    try {
      await deleteDocument(filename);
      await refreshDocuments();
    } catch (err) {
      setBanner({ type: "error", text: `Could not delete "${filename}": ${err.message}` });
    }
  }

  async function handleSendMessage(query) {
    setBanner(null);
    setMessages((prev) => [...prev, { role: "user", content: query }]);
    setIsThinking(true);

    try {
      const result = await sendChatMessage(query, undefined, conversationId);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: result.answer,
          sources: result.sources || [],
          isConfident: result.is_confident,
          isError: result.error === true,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Something went wrong: ${err.message}`,
          sources: [],
          isConfident: false,
          isError: true,
        },
      ]);
    } finally {
      setIsThinking(false);
    }
  }

  function handleClearChat() {
    setMessages([]);
    setConversationId(crypto.randomUUID());
  }

  return (
    <div className="h-screen flex flex-col">
      <Header status={status} />

      <div className="flex-1 flex min-h-0">
        <DocumentSidebar
          documents={documents}
          onUploadAndIngest={handleUploadAndIngest}
          onDelete={handleDeleteDocument}
          isBusy={isBusy}
          busyLabel={busyLabel}
        />

        <main className="flex-1 flex flex-col min-w-0">
          {banner && (
            <div
              className={`px-6 py-2 text-xs font-mono border-b ${
                banner.type === "error"
                  ? "bg-flag-soft text-flag border-rule"
                  : "bg-accent-soft text-accent-strong border-rule"
              }`}
            >
              {banner.text}
            </div>
          )}

          <div ref={scrollRef} className="flex-1 overflow-y-auto px-6 py-6">
            <div className="max-w-3xl mx-auto space-y-4">
              {messages.length === 0 && (
                <EmptyState hasDocuments={documents.length > 0} />
              )}
              {messages.map((message, i) => (
                <ChatMessage key={i} message={message} />
              ))}
              {isThinking && <ThinkingIndicator />}
            </div>
          </div>

          <ChatInput
            onSend={handleSendMessage}
            onClear={handleClearChat}
            disabled={isThinking}
            hasMessages={messages.length > 0}
          />
        </main>
      </div>
    </div>
  );
}

function EmptyState({ hasDocuments }) {
  return (
    <div className="text-center py-16">
      <p className="font-serif text-lg text-ink-soft mb-1.5">
        {hasDocuments ? "Ask something about your documents" : "Start by indexing a document"}
      </p>
      <p className="text-xs text-ink-faint font-mono max-w-sm mx-auto">
        {hasDocuments
          ? "Every answer below will cite the exact source chunks it was retrieved from."
          : "Upload a PDF, DOCX, or TXT file from the sidebar to build the knowledge base."}
      </p>
    </div>
  );
}
