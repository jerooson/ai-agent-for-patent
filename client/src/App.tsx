import { useCallback, useEffect, useRef, useState } from "react";
import axios from "axios";
import Document from "./Document";
import LoadingOverlay from "./LoadingOverlay";
import Logo from "./assets/logo.png";

const BACKEND_URL = "http://localhost:8000";

interface Version {
  id: number;
  document_id: number;
  version_number: number;
  content: string;
  label: string | null;
  created_at: string;
}

interface ChatMessage {
  role: "user" | "assistant";
  text: string;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function App() {
  const [content, setContent] = useState<string>("");
  const [documentId, setDocumentId] = useState<number>(0);
  const [versions, setVersions] = useState<Version[]>([]);
  const [activeVersionId, setActiveVersionId] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);

  // AI chat state
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState<string>("");
  const [attachedFile, setAttachedFile] = useState<{
    name: string;
    text: string;
  } | null>(null);
  const [isChatLoading, setIsChatLoading] = useState<boolean>(false);
  const [isDragging, setIsDragging] = useState<boolean>(false);

  const chatBottomRef = useRef<HTMLDivElement>(null);
  const chatInputRef = useRef<HTMLTextAreaElement>(null);

  // Scroll chat to bottom whenever messages change
  useEffect(() => {
    chatBottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatMessages, isChatLoading]);

  // Load patent 1 on mount
  useEffect(() => {
    loadPatent(1);
  }, []);

  const loadPatent = async (id: number) => {
    setIsLoading(true);
    try {
      const [docRes, versionsRes] = await Promise.all([
        axios.get(`${BACKEND_URL}/document/${id}`),
        axios.get(`${BACKEND_URL}/document/${id}/versions`),
      ]);
      const versionList: Version[] = versionsRes.data;
      const latest = versionList.at(-1) ?? null;
      setDocumentId(id);
      setVersions(versionList);
      setActiveVersionId(latest?.id ?? null);
      setContent(latest?.content ?? docRes.data.content);
      setChatMessages([]);
      setAttachedFile(null);
    } catch (err) {
      console.error("Error loading patent:", err);
    }
    setIsLoading(false);
  };

  const switchToVersion = (version: Version) => {
    setActiveVersionId(version.id);
    setContent(version.content);
  };

  const createNewVersion = async () => {
    if (!documentId) return;
    setIsLoading(true);
    try {
      const res = await axios.post(
        `${BACKEND_URL}/document/${documentId}/versions`,
        { content }
      );
      const newVersion: Version = res.data;
      setVersions((prev) => [...prev, newVersion]);
      setActiveVersionId(newVersion.id);
    } catch (err) {
      console.error("Error creating version:", err);
    }
    setIsLoading(false);
  };

  const saveCurrentVersion = async () => {
    if (!documentId || activeVersionId === null) return;
    setIsLoading(true);
    try {
      const res = await axios.put(
        `${BACKEND_URL}/document/${documentId}/versions/${activeVersionId}`,
        { content }
      );
      const updated: Version = res.data;
      setVersions((prev) =>
        prev.map((v) => (v.id === updated.id ? updated : v))
      );
    } catch (err) {
      console.error("Error saving version:", err);
    }
    setIsLoading(false);
  };

  // AI chat
  const sendChatMessage = async () => {
    const instruction = chatInput.trim();
    if (!instruction || isChatLoading) return;

    setChatMessages((prev) => [...prev, { role: "user", text: instruction }]);
    setChatInput("");
    setIsChatLoading(true);

    try {
      const res = await axios.post(`${BACKEND_URL}/ai/edit`, {
        document_html: content,
        instruction,
        context_file: attachedFile?.text ?? null,
      });
      const updatedHtml: string = res.data.updated_html;
      setContent(updatedHtml);
      setChatMessages((prev) => [
        ...prev,
        { role: "assistant", text: "Done — changes applied to the document." },
      ]);
      setAttachedFile(null);
    } catch (err) {
      console.error("AI edit error:", err);
      setChatMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: "Sorry, something went wrong. Please try again.",
        },
      ]);
    }
    setIsChatLoading(false);
  };

  const handleChatKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendChatMessage();
    }
  };

  const handleFileDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setIsDragging(false);
      const file = e.dataTransfer.files[0];
      if (!file) return;
      if (!file.name.endsWith(".txt")) {
        alert("Only .txt files are supported.");
        return;
      }
      const reader = new FileReader();
      reader.onload = (ev) => {
        setAttachedFile({ name: file.name, text: ev.target?.result as string });
      };
      reader.readAsText(file);
    },
    []
  );

  const activeVersion = versions.find((v) => v.id === activeVersionId);

  return (
    <div className="flex flex-col h-screen w-screen overflow-hidden bg-gray-50">
      {isLoading && <LoadingOverlay />}

      {/* Header */}
      <header className="flex items-center justify-between px-6 h-16 bg-black text-white shrink-0">
        <img src={Logo} alt="Solve Intelligence" className="h-8" />
        <span className="text-gray-400 text-sm">Patent Reviewer</span>
      </header>

      {/* Main layout */}
      <div className="flex flex-1 overflow-hidden">

        {/* Left sidebar — patent list + version history */}
        <aside className="flex flex-col w-56 shrink-0 border-r border-gray-200 bg-white overflow-y-auto">
          {/* Patent selector */}
          <div className="px-4 pt-5 pb-3">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-gray-400 mb-2">
              Patents
            </p>
            {[1, 2].map((id) => (
              <button
                key={id}
                onClick={() => loadPatent(id)}
                className={`w-full text-left text-sm px-3 py-2 rounded-md mb-1 transition-colors ${
                  documentId === id
                    ? "bg-black text-white font-medium"
                    : "text-gray-700 hover:bg-gray-100"
                }`}
              >
                Patent {id}
              </button>
            ))}
          </div>

          <hr className="border-gray-100 mx-4" />

          {/* Version history */}
          <div className="px-4 pt-4 pb-3 flex-1">
            <div className="flex items-center justify-between mb-2">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-gray-400">
                Versions
              </p>
            </div>

            <div className="space-y-1">
              {versions.map((v) => (
                <button
                  key={v.id}
                  onClick={() => switchToVersion(v)}
                  className={`w-full text-left px-3 py-2 rounded-md transition-colors ${
                    v.id === activeVersionId
                      ? "bg-blue-50 border border-blue-200 text-blue-800"
                      : "text-gray-600 hover:bg-gray-100"
                  }`}
                >
                  <div className="text-sm font-medium truncate">
                    {v.label ?? `Version ${v.version_number}`}
                  </div>
                  <div className="text-[11px] text-gray-400 mt-0.5">
                    {formatDate(v.created_at)}
                  </div>
                </button>
              ))}
            </div>
          </div>
        </aside>

        {/* Center — document editor */}
        <main className="flex flex-col flex-1 overflow-hidden">
          {/* Toolbar */}
          <div className="flex items-center gap-3 px-6 py-3 border-b border-gray-200 bg-white shrink-0">
            <h2 className="text-gray-700 font-semibold text-sm flex-1">
              {documentId > 0 ? `Patent ${documentId}` : ""}
              {activeVersion && (
                <span className="ml-2 text-gray-400 font-normal">
                  — {activeVersion.label ?? `Version ${activeVersion.version_number}`}
                </span>
              )}
            </h2>

            <button
              onClick={createNewVersion}
              className="text-sm px-4 py-1.5 rounded-md border border-gray-300 text-gray-700 hover:bg-gray-50 transition-colors"
            >
              + New Version
            </button>
            <button
              onClick={saveCurrentVersion}
              disabled={activeVersionId === null}
              className="text-sm px-4 py-1.5 rounded-md bg-black text-white hover:bg-gray-800 disabled:opacity-40 transition-colors"
            >
              Save
            </button>
          </div>

          {/* Editor */}
          <div className="flex-1 overflow-y-auto px-8 py-6">
            <div className="max-w-3xl mx-auto bg-white rounded-lg border border-gray-200 shadow-sm p-8 min-h-full">
              <Document content={content} onContentChange={setContent} />
            </div>
          </div>
        </main>

        {/* Right sidebar — AI assistant */}
        <aside
          className={`flex flex-col w-80 shrink-0 border-l border-gray-200 bg-white transition-colors ${
            isDragging ? "bg-blue-50 border-blue-300" : ""
          }`}
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleFileDrop}
        >
          {/* Panel header */}
          <div className="px-4 pt-5 pb-3 border-b border-gray-100 shrink-0">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-gray-400">
              AI Assistant
            </p>
            <p className="text-xs text-gray-500 mt-1">
              Describe an edit and hit Enter
            </p>
          </div>

          {/* Chat messages */}
          <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3">
            {chatMessages.length === 0 && (
              <div className="text-center text-gray-400 text-xs mt-6 space-y-2">
                <p>Try instructions like:</p>
                <p className="italic">"Make claim 1 bold"</p>
                <p className="italic">"Delete claim 3"</p>
                <p className="italic">"Add a dependent claim after claim 2"</p>
                <p className="mt-3">
                  Drop a <span className="font-mono">.txt</span> file anywhere
                  here for extra context
                </p>
              </div>
            )}

            {chatMessages.map((msg, i) => (
              <div
                key={i}
                className={`flex ${
                  msg.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[85%] px-3 py-2 rounded-lg text-sm leading-relaxed ${
                    msg.role === "user"
                      ? "bg-black text-white rounded-br-sm"
                      : "bg-gray-100 text-gray-800 rounded-bl-sm"
                  }`}
                >
                  {msg.text}
                </div>
              </div>
            ))}

            {isChatLoading && (
              <div className="flex justify-start">
                <div className="bg-gray-100 text-gray-400 px-3 py-2 rounded-lg rounded-bl-sm text-sm">
                  <span className="animate-pulse">Editing…</span>
                </div>
              </div>
            )}

            <div ref={chatBottomRef} />
          </div>

          {/* Attached file badge */}
          {attachedFile && (
            <div className="mx-4 mb-2 flex items-center gap-2 bg-blue-50 border border-blue-200 text-blue-700 text-xs rounded-md px-3 py-1.5">
              <span className="truncate flex-1">📄 {attachedFile.name}</span>
              <button
                onClick={() => setAttachedFile(null)}
                className="text-blue-400 hover:text-blue-600 font-bold"
              >
                ×
              </button>
            </div>
          )}

          {/* Drag hint overlay */}
          {isDragging && (
            <div className="mx-4 mb-2 flex items-center justify-center border-2 border-dashed border-blue-400 text-blue-500 text-xs rounded-md py-3">
              Drop .txt file to attach
            </div>
          )}

          {/* Input area */}
          <div className="px-4 pb-4 pt-2 shrink-0 border-t border-gray-100">
            <div className="flex gap-2 items-end">
              <textarea
                ref={chatInputRef}
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                onKeyDown={handleChatKeyDown}
                placeholder="Type an instruction…"
                rows={2}
                className="flex-1 resize-none text-sm border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-black focus:border-transparent placeholder-gray-400"
              />
              <button
                onClick={sendChatMessage}
                disabled={!chatInput.trim() || isChatLoading}
                className="px-3 py-2 bg-black text-white rounded-lg text-sm font-medium disabled:opacity-40 hover:bg-gray-800 transition-colors"
              >
                Send
              </button>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
