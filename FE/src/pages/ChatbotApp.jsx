import { useState, useRef, useEffect } from "react";
import {
  Box, Typography, TextField, Button, Paper, CircularProgress,
  Divider, IconButton, Alert, Tooltip,
  Dialog, DialogTitle, DialogContent, DialogActions, Chip,
  Select, MenuItem, Snackbar, Skeleton, useMediaQuery,
} from "@mui/material";
import { useTheme } from "@mui/material/styles";
import SendIcon from "@mui/icons-material/Send";
import SmartToyIcon from "@mui/icons-material/SmartToy";
import PersonIcon from "@mui/icons-material/Person";
import AddIcon from "@mui/icons-material/Add";
import DeleteIcon from "@mui/icons-material/Delete";
import AttachFileIcon from "@mui/icons-material/AttachFile";
import InsertDriveFileIcon from "@mui/icons-material/InsertDriveFile";
import ChatBubbleOutlineIcon from "@mui/icons-material/ChatBubbleOutline";
import ChevronLeftIcon from "@mui/icons-material/ChevronLeft";
import ForumIcon from "@mui/icons-material/Forum";
import EditIcon from "@mui/icons-material/Edit";
import CheckIcon from "@mui/icons-material/Check";
import CloseIcon from "@mui/icons-material/Close";
import SearchIcon from "@mui/icons-material/Search";
import DownloadIcon from "@mui/icons-material/Download";
import DarkModeIcon from "@mui/icons-material/DarkMode";
import LightModeIcon from "@mui/icons-material/LightMode";
import api from "../api/authApi";
import { useThemeMode } from "../context/ThemeContext";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
const THREAD_SIDEBAR_WIDTH = 260;

export default function ChatbotApp() {
  const muiTheme = useTheme();
  const isMobile = useMediaQuery(muiTheme.breakpoints.down("md"));
  const { mode, toggleTheme } = useThemeMode();
  const isDark = mode === "dark";
  const [threads, setThreads] = useState([]);
  const [activeThreadId, setActiveThreadId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [streamingContent, setStreamingContent] = useState("");
  const [uploadMsg, setUploadMsg] = useState({ type: "", text: "" });
  const [threadFiles, setThreadFiles] = useState([]);
  const fileInputRef = useRef(null);
  const chatEndRef = useRef(null);
  const [newThreadDialog, setNewThreadDialog] = useState(false);
  const [newThreadTitle, setNewThreadTitle] = useState("");
  const [threadSidebarOpen, setThreadSidebarOpen] = useState(!isMobile);
  const [toast, setToast] = useState({ open: false, msg: "", severity: "info" });
  const [threadsLoading, setThreadsLoading] = useState(true);
  const [editingThreadId, setEditingThreadId] = useState(null);
  const [editingTitle, setEditingTitle] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const searchTimerRef = useRef(null);
  const [availableModels, setAvailableModels] = useState([]);
  const [selectedModel, setSelectedModel] = useState("gpt-4o-mini");

  useEffect(() => { loadThreads(); loadModels(); }, []);

  useEffect(() => {
    if (activeThreadId) {
      loadMessages(activeThreadId);
      loadThreadFiles(activeThreadId);
    } else {
      setMessages([]);
      setThreadFiles([]);
    }
  }, [activeThreadId]);

  // Polling for file indexing status
  useEffect(() => {
    let interval;
    if (activeThreadId && threadFiles.some(f => f.indexing_status === "pending" || f.indexing_status === "indexing")) {
      interval = setInterval(() => {
        loadThreadFiles(activeThreadId);
      }, 3000);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [activeThreadId, threadFiles]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  const loadThreads = async () => {
    setThreadsLoading(true);
    try {
      const res = await api.get("/chatbot/threads");
      setThreads(res.data);
    } catch (err) {
      console.error("Failed to load threads:", err);
      showToast("Failed to load threads", "error");
    } finally {
      setThreadsLoading(false);
    }
  };

  const showToast = (msg, severity = "info") => {
    setToast({ open: true, msg, severity });
  };

  const loadModels = async () => {
    try {
      const res = await api.get("/chatbot/models");
      setAvailableModels(res.data);
      if (res.data.length > 0 && !res.data.find((m) => m.id === selectedModel)) {
        setSelectedModel(res.data[0].id);
      }
    } catch (err) {
      console.error("Failed to load models:", err);
    }
  };

  const loadMessages = async (threadId) => {
    try {
      const res = await api.get(`/chatbot/threads/${threadId}/messages`);
      setMessages(res.data.map((m) => ({ role: m.role, content: m.content, created_at: m.created_at })));
    } catch (err) {
      console.error("Failed to load messages:", err);
      setMessages([]);
    }
  };

  const loadThreadFiles = async (threadId) => {
    try {
      const res = await api.get(`/chatbot/threads/${threadId}/files`);
      setThreadFiles(res.data);
    } catch (err) {
      setThreadFiles([]);
    }
  };

  const handleCreateThread = async () => {
    try {
      const res = await api.post("/chatbot/threads", { title: newThreadTitle || undefined });
      setNewThreadDialog(false);
      setNewThreadTitle("");
      await loadThreads();
      setActiveThreadId(res.data.thread_id);
    } catch (err) {
      console.error("Failed to create thread:", err);
    }
  };

  const handleDeleteThread = async (threadId) => {
    if (!threadId) return;
    try {
      await api.delete(`/chatbot/threads/${threadId}`);
      if (activeThreadId === threadId) {
        setActiveThreadId(null);
        setMessages([]);
        setThreadFiles([]);
      }
      await loadThreads();
    } catch (err) {
      console.error("Failed to delete thread:", err);
    }
  };

  const handleRenameThread = async (e, threadId) => {
    e.stopPropagation();
    if (!editingTitle.trim()) return;
    try {
      await api.patch(`/chatbot/threads/${threadId}`, { title: editingTitle.trim() });
      setThreads((prev) =>
        prev.map((t) => (t.thread_id === threadId ? { ...t, title: editingTitle.trim() } : t))
      );
      setEditingThreadId(null);
      setEditingTitle("");
    } catch (err) {
      console.error("Failed to rename thread:", err);
    }
  };

  const startEditing = (e, thread) => {
    e.stopPropagation();
    setEditingThreadId(thread.thread_id);
    setEditingTitle(thread.title || "Untitled");
  };

  // ─── Search handler with debounce ───
  const handleSearchChange = (value) => {
    setSearchQuery(value);
    if (searchTimerRef.current) clearTimeout(searchTimerRef.current);
    if (!value.trim()) {
      setSearchResults([]);
      setSearching(false);
      return;
    }
    setSearching(true);
    searchTimerRef.current = setTimeout(async () => {
      try {
        const res = await api.get(`/chatbot/messages/search`, { params: { q: value.trim() } });
        setSearchResults(res.data);
      } catch (err) {
        console.error("Search failed:", err);
        setSearchResults([]);
      } finally {
        setSearching(false);
      }
    }, 400);
  };

  const clearSearch = () => {
    setSearchQuery("");
    setSearchResults([]);
    setSearching(false);
  };

  const handleSearchResultClick = (threadId) => {
    setActiveThreadId(threadId);
    clearSearch();
  };

  const cancelEditing = (e) => {
    e.stopPropagation();
    setEditingThreadId(null);
    setEditingTitle("");
  };

  const handleExport = async (format) => {
    if (!activeThreadId) return;
    try {
      const token = localStorage.getItem("access_token");
      const res = await fetch(
        `${API_BASE}/chatbot/threads/${activeThreadId}/export?format=${format}`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      if (!res.ok) throw new Error("Export failed");
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `chat_${activeThreadId}.${format === "markdown" ? "md" : "json"}`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Export failed:", err);
    }
  };

  const handleFileDownload = async (fileId, fileName) => {
    if (!activeThreadId) return;
    try {
      const res = await api.get(`/chatbot/threads/${activeThreadId}/files/${fileId}/download`);
      const link = document.createElement("a");
      link.href = res.data.download_url;
      link.download = fileName;
      link.target = "_blank";
      link.click();
    } catch (err) {
      console.error("Download failed:", err);
    }
  };

  const handleFileDelete = async (fileId) => {
    if (!activeThreadId) return;
    try {
      await api.delete(`/chatbot/threads/${activeThreadId}/files/${fileId}`);
      loadThreadFiles(activeThreadId);
      showToast("File deleted", "success");
    } catch (err) {
      console.error("File delete failed:", err);
      showToast("Failed to delete file", "error");
    }
  };

  const handleSend = async () => {
    if (!input.trim() || loading) return;
    const userMsg = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMsg, created_at: new Date().toISOString() }]);
    setLoading(true);
    setStreamingContent("");

    try {
      const token = localStorage.getItem("access_token");
      const response = await fetch(`${API_BASE}/chatbot/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          message: userMsg,
          thread_id: activeThreadId || undefined,
          model: selectedModel || undefined,
        }),
      });

      if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let accumulated = "";
      let newThreadId = activeThreadId;
      let pendingSources = [];

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        const text = decoder.decode(value, { stream: true });
        for (const line of text.split("\n")) {
          if (line.startsWith("data: ")) {
            try {
              const data = JSON.parse(line.slice(6));
              if (!newThreadId && data.thread_id) {
                newThreadId = data.thread_id;
                setActiveThreadId(newThreadId);
              }
              if (data.type === "content") {
                accumulated += data.content;
                setStreamingContent(accumulated);
              } else if (data.type === "sources") {
                // Collect RAG source citations
                pendingSources = data.metadata?.sources || [];
              } else if (data.type === "end") {
                if (accumulated) {
                  setMessages((prev) => [...prev, {
                    role: "assistant",
                    content: accumulated,
                    sources: pendingSources.length > 0 ? pendingSources : undefined,
                    created_at: new Date().toISOString(),
                  }]);
                  setStreamingContent("");
                  accumulated = "";
                  pendingSources = [];
                }
              } else if (data.type === "error") {
                setMessages((prev) => [...prev, { role: "assistant", content: "❌ " + data.content }]);
                setStreamingContent("");
              }
            } catch { /* ignore incomplete chunks */ }
          }
        }
      }
      await loadThreads();
    } catch (err) {
      setMessages((prev) => [...prev, { role: "assistant", content: "❌ " + (err.message || "Connection error") }]);
      setStreamingContent("");
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e) => {
    const files = e.target.files;
    if (!files || files.length === 0 || !activeThreadId) return;
    setUploadMsg({ type: "", text: "" });
    const results = [];
    for (const file of files) {
      const formData = new FormData();
      formData.append("file", file);
      try {
        const res = await api.post(`/chatbot/threads/${activeThreadId}/files`, formData);
        results.push({ name: res.data.file_name, ok: true });
      } catch (err) {
        results.push({ name: file.name, ok: false, error: err.response?.data?.detail || "Failed" });
      }
    }
    const successes = results.filter((r) => r.ok);
    const failures = results.filter((r) => !r.ok);
    if (failures.length === 0) {
      setUploadMsg({ type: "success", text: `${successes.length} file(s) uploaded!` });
      showToast(`${successes.length} file(s) uploaded successfully`, "success");
    } else if (successes.length === 0) {
      setUploadMsg({ type: "error", text: `Upload failed: ${failures.map((f) => f.name).join(", ")}` });
      showToast("File upload failed", "error");
    } else {
      setUploadMsg({ type: "warning", text: `${successes.length} uploaded, ${failures.length} failed` });
      showToast(`${successes.length} uploaded, ${failures.length} failed`, "warning");
    }
    loadThreadFiles(activeThreadId);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const renderMessage = (content, role) => {
    if (role === "assistant") {
      return (
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={{
            p: ({ children }) => (
              <Typography variant="body2" sx={{ mb: 0.5, "&:last-child": { mb: 0 } }}>{children}</Typography>
            ),
            code: ({ inline, children, ...props }) =>
              inline ? (
                <Box component="code" sx={{ px: 0.6, py: 0.2, borderRadius: 1, bgcolor: "rgba(0,0,0,.06)", fontSize: "0.85em", fontFamily: "monospace" }} {...props}>{children}</Box>
              ) : (
                <Box component="pre" sx={{ p: 1.5, borderRadius: 2, bgcolor: "#1e1e1e", color: "#d4d4d4", overflow: "auto", fontSize: "0.85em", fontFamily: "monospace", my: 1 }}>
                  <code {...props}>{children}</code>
                </Box>
              ),
            ul: ({ children }) => <Box component="ul" sx={{ pl: 2, my: 0.5 }}>{children}</Box>,
            ol: ({ children }) => <Box component="ol" sx={{ pl: 2, my: 0.5 }}>{children}</Box>,
            li: ({ children }) => <Typography component="li" variant="body2" sx={{ mb: 0.3 }}>{children}</Typography>,
            h1: ({ children }) => <Typography variant="h6" fontWeight={700} sx={{ mt: 1, mb: 0.5 }}>{children}</Typography>,
            h2: ({ children }) => <Typography variant="subtitle1" fontWeight={700} sx={{ mt: 1, mb: 0.5 }}>{children}</Typography>,
            h3: ({ children }) => <Typography variant="subtitle2" fontWeight={700} sx={{ mt: 0.5, mb: 0.3 }}>{children}</Typography>,
            table: ({ children }) => (
              <Box component="table" sx={{ borderCollapse: "collapse", width: "100%", my: 1, "& th, & td": { border: "1px solid #ddd", px: 1, py: 0.5, fontSize: "0.85em" }, "& th": { bgcolor: "#f5f5f5", fontWeight: 600 } }}>{children}</Box>
            ),
          }}
        >
          {content}
        </ReactMarkdown>
      );
    }
    return <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>{content}</Typography>;
  };

  const activeThread = threads.find((t) => t.thread_id === activeThreadId);

  return (
    <Box sx={{ display: "flex", flex: 1, gap: 2, minHeight: 0 }}>
      {/* ─── Thread Sidebar ─── */}
      <Box
        sx={{
          width: threadSidebarOpen ? THREAD_SIDEBAR_WIDTH : 0,
          minWidth: threadSidebarOpen ? THREAD_SIDEBAR_WIDTH : 0,
          overflow: "hidden",
          display: "flex",
          flexDirection: "column",
          transition: "width 0.25s ease, min-width 0.25s ease",
          flexShrink: 0,
        }}
      >
        {/* Sidebar header */}
        <Box
          sx={{
            background: isDark ? "linear-gradient(145deg, #1A2235, #0B0F19)" : "linear-gradient(145deg, #2D3748, #1A202C)",
            borderRadius: 3,
            py: 1.5, px: 2,
            display: "flex", alignItems: "center", justifyContent: "space-between",
            boxShadow: "0 4px 20px rgba(0,0,0,.15)",
            mb: 1.5,
          }}
        >
          <Box display="flex" alignItems="center" gap={1}>
            <ForumIcon sx={{ color: "#fff", fontSize: 20 }} />
            <Typography variant="subtitle2" color="#fff" fontWeight={600} noWrap>
              Threads
            </Typography>
          </Box>
          <Box display="flex" gap={0.5}>
            <Tooltip title="New Thread">
              <IconButton size="small" onClick={() => setNewThreadDialog(true)}
                sx={{ color: "#fff", "&:hover": { bgcolor: "rgba(255,255,255,.15)" } }}>
                <AddIcon sx={{ fontSize: 18 }} />
              </IconButton>
            </Tooltip>
            <Tooltip title="Hide sidebar">
              <IconButton size="small" onClick={() => setThreadSidebarOpen(false)}
                sx={{ color: "rgba(255,255,255,.6)", "&:hover": { bgcolor: "rgba(255,255,255,.15)", color: "#fff" } }}>
                <ChevronLeftIcon sx={{ fontSize: 18 }} />
              </IconButton>
            </Tooltip>
          </Box>
        </Box>

        {/* Search bar */}
        <Box sx={{ px: 1, mb: 1 }}>
          <TextField
            size="small"
            placeholder="Search messages…"
            value={searchQuery}
            onChange={(e) => handleSearchChange(e.target.value)}
            fullWidth
            InputProps={{
              startAdornment: <SearchIcon sx={{ fontSize: 18, color: "#999", mr: 0.5 }} />,
              endAdornment: searchQuery ? (
                <IconButton size="small" onClick={clearSearch} sx={{ p: 0.3 }}>
                  <CloseIcon sx={{ fontSize: 16 }} />
                </IconButton>
              ) : null,
              sx: { fontSize: 13, borderRadius: 2, bgcolor: isDark ? "#2a2a2a" : "#fff" },
            }}
          />
        </Box>

        {/* Thread list / Search results */}
        <Box sx={{
          flex: 1, overflowY: "auto", px: 0.5,
          bgcolor: isDark ? "#1e1e1e" : "#fff", borderRadius: 3, boxShadow: 1,
        }}>
          {/* ── Search Results View ── */}
          {searchQuery.trim() ? (
            <Box sx={{ p: 1 }}>
              {searching ? (
                <Box textAlign="center" py={3}>
                  <CircularProgress size={22} />
                  <Typography variant="caption" display="block" mt={1} color="text.secondary">Searching…</Typography>
                </Box>
              ) : searchResults.length === 0 ? (
                <Box textAlign="center" py={3}>
                  <Typography variant="body2" color="text.secondary" sx={{ fontSize: 13 }}>No results found</Typography>
                </Box>
              ) : (
                searchResults.map((r) => (
                  <Box
                    key={r.id}
                    onClick={() => handleSearchResultClick(r.thread_id)}
                    sx={{
                      px: 1.5, py: 1, mb: 0.5, borderRadius: 2, cursor: "pointer",
                      transition: "all 0.15s ease",
                      "&:hover": { bgcolor: isDark ? "#333" : "#f0f2f5" },
                      borderLeft: "3px solid",
                      borderColor: r.role === "assistant" ? "#1A73E8" : "#4caf50",
                    }}
                  >
                    <Typography variant="caption" noWrap sx={{ fontSize: 11, color: "text.secondary", display: "block" }}>
                      {r.thread_title || "Untitled"} · {r.role}
                    </Typography>
                    <Typography variant="body2" sx={{ fontSize: 12, mt: 0.3, display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden" }}>
                      {r.content}
                    </Typography>
                  </Box>
                ))
              )}
            </Box>
          ) : (
          /* ── Normal Thread List View ── */
          threads.length === 0 ? (
            <Box textAlign="center" py={4} px={1}>
              <ChatBubbleOutlineIcon sx={{ fontSize: 36, color: "#d2d6da", mb: 1 }} />
              <Typography variant="body2" color="text.secondary" sx={{ fontSize: 13 }}>
                No conversations yet
              </Typography>
              <Button
                size="small" startIcon={<AddIcon />}
                onClick={() => setNewThreadDialog(true)}
                sx={{ mt: 1, textTransform: "none", fontSize: 12 }}
              >
                Start a chat
              </Button>
            </Box>
          ) : threadsLoading ? (
            /* ── Skeleton Loading (FE-4) ── */
            <Box sx={{ p: 1 }}>
              {[1, 2, 3, 4, 5].map((i) => (
                <Skeleton key={i} variant="rounded" height={40} sx={{ mb: 0.8, borderRadius: 2 }} />
              ))}
            </Box>
          ) : (
            <Box sx={{ p: 1 }}>
              {threads.map((t) => {
                const isActive = t.thread_id === activeThreadId;
                return (
                  <Box
                    key={t.thread_id}
                    onClick={() => setActiveThreadId(t.thread_id)}
                    sx={{
                      px: 1.5, py: 1.2, mb: 0.5, borderRadius: 2, cursor: "pointer",
                      display: "flex", alignItems: "center", justifyContent: "space-between",
                      transition: "all 0.15s ease",
                      ...(isActive
                        ? {
                            background: "linear-gradient(135deg, #6366F1, #4F46E5)",
                            color: "#fff",
                            boxShadow: "0 4px 14px rgba(79,70,229,.4)",
                          }
                        : {
                            "&:hover": { bgcolor: isDark ? "rgba(255,255,255,0.05)" : "rgba(0,0,0,0.04)" },
                          }),
                    }}
                  >
                    <Box sx={{ minWidth: 0, flex: 1 }}>
                      {editingThreadId === t.thread_id ? (
                        <TextField
                          value={editingTitle}
                          onChange={(e) => setEditingTitle(e.target.value)}
                          onClick={(e) => e.stopPropagation()}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") handleRenameThread(e, t.thread_id);
                            if (e.key === "Escape") cancelEditing(e);
                          }}
                          autoFocus
                          size="small"
                          variant="standard"
                          InputProps={{
                            disableUnderline: true,
                            sx: {
                              fontSize: 13,
                              fontWeight: 600,
                              color: isActive ? "#fff" : "text.primary",
                              bgcolor: isActive ? "rgba(255,255,255,0.2)" : "rgba(0,0,0,0.05)",
                              borderRadius: 1,
                              px: 0.5,
                            }
                          }}
                        />
                      ) : (
                        <Typography
                          variant="body2" fontWeight={isActive ? 600 : 400} noWrap
                          sx={{ fontSize: 13, color: isActive ? "#fff" : "text.primary" }}
                        >
                          {t.title || "Untitled"}
                        </Typography>
                      )}
                      <Typography
                        variant="caption" noWrap
                        sx={{ fontSize: 11, color: isActive ? "rgba(255,255,255,.7)" : "text.secondary" }}
                      >
                        {t.message_count || 0} messages
                      </Typography>
                    </Box>
                    <Box sx={{ display: "flex", opacity: editingThreadId === t.thread_id ? 1 : 0, transition: "opacity 0.2s", ".MuiBox-root:hover > &": { opacity: 0.9 } }}>
                      {editingThreadId === t.thread_id ? (
                        <>
                          <Tooltip title="Save">
                            <IconButton size="small" onClick={(e) => handleRenameThread(e, t.thread_id)} sx={{ p: 0.4, color: isActive ? "#fff" : "#4caf50" }}>
                              <CheckIcon sx={{ fontSize: 16 }} />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Cancel">
                            <IconButton size="small" onClick={cancelEditing} sx={{ p: 0.4, color: isActive ? "rgba(255,255,255,.7)" : "#f44336" }}>
                              <CloseIcon sx={{ fontSize: 16 }} />
                            </IconButton>
                          </Tooltip>
                        </>
                      ) : (
                        <>
                          <Tooltip title="Edit">
                            <IconButton size="small" onClick={(e) => startEditing(e, t)} sx={{ p: 0.4, color: isActive ? "rgba(255,255,255,.7)" : "#999", "&:hover": { color: isActive ? "#fff" : "#1A73E8" } }}>
                              <EditIcon sx={{ fontSize: 16 }} />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Delete">
                            <IconButton size="small" onClick={(e) => { e.stopPropagation(); handleDeleteThread(t.thread_id); }} sx={{ p: 0.4, color: isActive ? "rgba(255,255,255,.7)" : "#999", "&:hover": { color: isActive ? "#fff" : "#ff6b6b" } }}>
                              <DeleteIcon sx={{ fontSize: 16 }} />
                            </IconButton>
                          </Tooltip>
                        </>
                      )}
                    </Box>
                  </Box>
                );
              })}
            </Box>
          )
          )}
        </Box>
      </Box>

      {/* ─── Chat Area ─── */}
      <Box sx={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0, minHeight: 0 }}>
        {/* Chat header bar */}
        <Box
          sx={{
            background: isDark ? "linear-gradient(145deg, #1A2235, #0B0F19)" : "linear-gradient(145deg, #2D3748, #1A202C)",
            borderRadius: 3,
            py: 1.5, px: 2.5,
            display: "flex", alignItems: "center", gap: 1.5,
            boxShadow: "0 4px 20px rgba(0,0,0,.15)",
            mb: 1.5,
          }}
        >
          {!threadSidebarOpen && (
            <Tooltip title="Show threads">
              <IconButton size="small" onClick={() => setThreadSidebarOpen(true)}
                sx={{ color: "#fff", "&:hover": { bgcolor: "rgba(255,255,255,.15)" } }}>
                <ForumIcon sx={{ fontSize: 20 }} />
              </IconButton>
            </Tooltip>
          )}
          <SmartToyIcon sx={{ color: "#fff", fontSize: 24 }} />
          <Typography variant="subtitle1" color="#fff" fontWeight={600} noWrap sx={{ flex: 1 }}>
            {activeThread ? (activeThread.title || "Untitled") : " Chat"}
          </Typography>

          {/* Files chips inline */}
          {activeThreadId && threadFiles.length > 0 && (
            <Box display="flex" gap={0.5} flexWrap="wrap">
              {threadFiles.map((f) => (
                <Tooltip key={f.file_id} title={f.indexing_status === "failed" ? (f.indexing_error || "Indexing failed") : (f.indexing_status === "completed" ? `Indexed ${f.indexed_chunks} chunks` : "Đang xử lý...")}>
                  <Chip
                    icon={
                      (f.indexing_status === "pending" || f.indexing_status === "indexing") ? (
                        <CircularProgress size={12} sx={{ color: "rgba(255,255,255,.7)", ml: 1 }} />
                      ) : f.indexing_status === "failed" ? (
                        <CloseIcon sx={{ fontSize: 13, color: "#ff6b6b !important" }} />
                      ) : (
                        <InsertDriveFileIcon sx={{ fontSize: 13, color: "rgba(255,255,255,.7) !important" }} />
                      )
                    }
                    label={f.file_name}
                    size="small"
                    onClick={() => handleFileDownload(f.file_id, f.file_name)}
                    onDelete={() => handleFileDelete(f.file_id)}
                    deleteIcon={<CloseIcon sx={{ fontSize: 14, color: "rgba(255,255,255,.5) !important", "&:hover": { color: "#fff !important" } }} />}
                    sx={{ 
                      fontSize: 11, 
                      color: "#fff", 
                      borderColor: f.indexing_status === "failed" ? "#ff6b6b" : "rgba(255,255,255,.3)", 
                      height: 24, 
                      cursor: "pointer", 
                      "&:hover": { bgcolor: "rgba(255,255,255,.15)" },
                      opacity: (f.indexing_status === "pending" || f.indexing_status === "indexing") ? 0.7 : 1
                    }}
                    variant="outlined"
                  />
                </Tooltip>
              ))}
            </Box>
          )}

          {/* Model selector */}
          <Select
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            size="small"
            variant="outlined"
            sx={{
              fontSize: 12,
              color: "#fff",
              height: 30,
              minWidth: 140,
              ".MuiOutlinedInput-notchedOutline": { borderColor: "rgba(255,255,255,.25)" },
              "&:hover .MuiOutlinedInput-notchedOutline": { borderColor: "rgba(255,255,255,.5)" },
              "&.Mui-focused .MuiOutlinedInput-notchedOutline": { borderColor: "rgba(255,255,255,.6)" },
              ".MuiSelect-icon": { color: "rgba(255,255,255,.6)" },
            }}
          >
            {availableModels.map((m) => (
              <MenuItem key={m.id} value={m.id} sx={{ fontSize: 12 }}>
                {m.name}
              </MenuItem>
            ))}
          </Select>

          {/* Export button */}
          {activeThreadId && (
            <Box display="flex" gap={0.3}>
              <Tooltip title="Export as JSON">
                <IconButton size="small" onClick={() => handleExport("json")}
                  sx={{ color: "rgba(255,255,255,.6)", "&:hover": { bgcolor: "rgba(255,255,255,.15)", color: "#fff" } }}>
                  <DownloadIcon sx={{ fontSize: 18 }} />
                </IconButton>
              </Tooltip>
              <Tooltip title="Export as Markdown">
                <IconButton size="small" onClick={() => handleExport("markdown")}
                  sx={{ color: "rgba(255,255,255,.6)", "&:hover": { bgcolor: "rgba(255,255,255,.15)", color: "#fff" } }}>
                  <Typography sx={{ fontSize: 11, fontWeight: 700, color: "inherit" }}>MD</Typography>
                </IconButton>
              </Tooltip>
            </Box>
          )}

          {/* Dark mode toggle (FE-1) */}
          <Tooltip title={isDark ? "Switch to light mode" : "Switch to dark mode"}>
            <IconButton size="small" onClick={toggleTheme}
              sx={{ color: "rgba(255,255,255,.6)", "&:hover": { bgcolor: "rgba(255,255,255,.15)", color: "#fff" } }}>
              {isDark ? <LightModeIcon sx={{ fontSize: 18 }} /> : <DarkModeIcon sx={{ fontSize: 18 }} />}
            </IconButton>
          </Tooltip>
        </Box>

        {/* Messages + Input — fills remaining space */}
        <Box sx={{
          flex: 1, display: "flex", flexDirection: "column", minHeight: 0,
          bgcolor: isDark ? "#1e1e1e" : "#fff", borderRadius: 3, boxShadow: 1, overflow: "hidden",
        }}>
          {/* Message area */}
          <Box sx={{ flex: 1, overflowY: "auto", px: isMobile ? 1.5 : 3, py: 2 }}>
            {!activeThreadId && messages.length === 0 ? (
              <Box textAlign="center" py={10}>
                <SmartToyIcon sx={{ fontSize: 72, color: "#d2d6da", mb: 2 }} />
                <Typography variant="h5" color="text.secondary" fontWeight={500}>
                  Welcome to  Assistant
                </Typography>
                <Typography variant="body1" color="text.secondary" sx={{ mt: 1, mb: 3 }}>
                  Create a new thread to start chatting
                </Typography>
                <Button
                  variant="contained"
                  startIcon={<AddIcon />}
                  onClick={() => setNewThreadDialog(true)}
                  sx={{ textTransform: "none", px: 4, py: 1.2 }}
                >
                  New Conversation
                </Button>
              </Box>
            ) : messages.length === 0 && activeThreadId ? (
              <Box textAlign="center" py={10}>
                <SmartToyIcon sx={{ fontSize: 56, color: "#d2d6da", mb: 1 }} />
                <Typography variant="body1" color="text.secondary">
                  Send a message to start the conversation
                </Typography>
              </Box>
            ) : (
              messages.map((msg, i) => (
                <Box
                  key={i}
                  sx={{
                    display: "flex",
                    justifyContent: msg.role === "user" ? "flex-end" : "flex-start",
                    mb: 2,
                  }}
                >
                  <Paper
                    className={msg.role === "assistant" ? "animate-fade-in-up" : ""}
                    elevation={0}
                    sx={{
                      px: 2.5, py: 1.5, maxWidth: "80%", borderRadius: 4,
                      ...(msg.role === "user"
                        ? { 
                            background: "linear-gradient(135deg, #6366F1, #4F46E5)", 
                            color: "#fff",
                            borderBottomRightRadius: 4,
                            boxShadow: "0 4px 14px rgba(79,70,229,.3)",
                          }
                        : { 
                            background: isDark ? "rgba(255,255,255,0.05)" : "#fff", 
                            color: "text.primary",
                            borderBottomLeftRadius: 4,
                            border: `1px solid ${isDark ? "rgba(255,255,255,0.1)" : "rgba(0,0,0,0.05)"}`,
                            boxShadow: "0 4px 20px rgba(0,0,0,0.05)",
                            backdropFilter: isDark ? "blur(10px)" : "none",
                          }),
                    }}
                  >
                    <Box display="flex" alignItems="center" gap={0.5} mb={0.5}>
                      {msg.role === "user" ? <PersonIcon sx={{ fontSize: 15 }} /> : <SmartToyIcon sx={{ fontSize: 15 }} />}
                      <Typography variant="caption" fontWeight={600}>
                        {msg.role === "user" ? "You" : ""}
                      </Typography>
                      {msg.created_at && (
                        <Typography variant="caption" sx={{ fontSize: 10, color: msg.role === "user" ? "rgba(255,255,255,.6)" : "text.disabled", ml: "auto" }}>
                          {new Date(msg.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                        </Typography>
                      )}
                    </Box>
                    {renderMessage(msg.content, msg.role)}
                    {msg.sources && msg.sources.length > 0 && (
                      <Box sx={{ mt: 1.5, pt: 1, borderTop: "1px solid rgba(0,0,0,0.08)" }}>
                        <Typography variant="caption" sx={{ fontSize: 10, color: "text.secondary", display: "block", mb: 0.5, fontWeight: 600 }}>
                          📎 Sources
                        </Typography>
                        <Box sx={{ display: "flex", flexWrap: "wrap", gap: 0.5 }}>
                          {msg.sources.map((src, idx) => (
                            <Chip
                              key={idx}
                              icon={<InsertDriveFileIcon sx={{ fontSize: "14px !important" }} />}
                              label={src}
                              size="small"
                              variant="outlined"
                              sx={{
                                fontSize: 11,
                                height: 24,
                                bgcolor: "rgba(26,115,232,0.06)",
                                borderColor: "rgba(26,115,232,0.2)",
                                color: "#1A73E8",
                                "& .MuiChip-icon": { color: "#1A73E8" },
                              }}
                            />
                          ))}
                        </Box>
                      </Box>
                    )}
                  </Paper>
                </Box>
              ))
            )}

            {/* Streaming */}
            {streamingContent && (
              <Box sx={{ display: "flex", justifyContent: "flex-start", mb: 2 }}>
                <Paper elevation={0} sx={{ 
                  px: 2.5, py: 1.5, maxWidth: "80%", borderRadius: 4, borderBottomLeftRadius: 4,
                  background: isDark ? "rgba(255,255,255,0.05)" : "#fff",
                  border: `1px solid ${isDark ? "rgba(255,255,255,0.1)" : "rgba(0,0,0,0.05)"}`,
                  boxShadow: "0 4px 20px rgba(0,0,0,0.05)",
                  backdropFilter: isDark ? "blur(10px)" : "none"
                }}>
                  <Box display="flex" alignItems="center" gap={0.5} mb={0.5}>
                    <SmartToyIcon sx={{ fontSize: 15 }} />
                    <Typography variant="caption" fontWeight={600}></Typography>
                    <CircularProgress size={10} sx={{ ml: 0.5 }} />
                  </Box>
                  {renderMessage(streamingContent, "assistant")}
                </Paper>
              </Box>
            )}

            {loading && !streamingContent && (
              <Box display="flex" justifyContent="flex-start" mb={1}>
                <Paper className="animate-fade-in-up" elevation={0} sx={{ 
                  px: 2.5, py: 1.5, borderRadius: 4, borderBottomLeftRadius: 4,
                  background: isDark ? "rgba(255,255,255,0.05)" : "#fff",
                  border: `1px solid ${isDark ? "rgba(255,255,255,0.1)" : "rgba(0,0,0,0.05)"}`,
                  boxShadow: "0 4px 20px rgba(0,0,0,0.05)",
                  display: "flex", alignItems: "center", gap: 1 
                }}>
                  <CircularProgress size={16} />
                  <Typography variant="caption" color="text.secondary">Thinking...</Typography>
                </Paper>
              </Box>
            )}
            <div ref={chatEndRef} />
          </Box>

          {/* Upload alert */}
          {uploadMsg.text && (
            <Alert
              severity={uploadMsg.type}
              sx={{ mx: 3, mt: 1, borderRadius: 2, py: 0 }}
              onClose={() => setUploadMsg({ type: "", text: "" })}
            >
              {uploadMsg.text}
            </Alert>
          )}

          {/* Floating Input bar */}
          <Box sx={{ px: 3, pb: 3, pt: 1, flexShrink: 0, zIndex: 10, position: "relative" }}>
            <Box sx={{ 
              display: "flex", gap: 1.5, alignItems: "center", p: 1, 
              borderRadius: 4, 
              background: isDark ? "rgba(30, 30, 30, 0.95)" : "#fff",
              border: `1px solid ${isDark ? "rgba(255,255,255,0.15)" : "rgba(0,0,0,0.12)"}`,
              boxShadow: "0 4px 20px rgba(0,0,0,0.08)",
            }}>
              <input type="file" ref={fileInputRef} hidden multiple accept=".pdf,.xlsx,.xls,.txt,.csv,.png,.jpg,.jpeg,.gif,.webp" onChange={handleFileUpload} />
              <Tooltip title={activeThreadId ? "Upload file" : "Select a thread first"}>
                <span>
                  <IconButton
                    onClick={() => fileInputRef.current?.click()}
                    disabled={!activeThreadId}
                    sx={{
                      color: activeThreadId ? "text.secondary" : "text.disabled",
                      "&:hover": { color: "primary.main", bgcolor: "rgba(99,102,241,0.1)" },
                    }}
                  >
                    <AttachFileIcon />
                  </IconButton>
                </span>
              </Tooltip>

              <TextField
                fullWidth
                size="small"
                placeholder={activeThreadId ? "Message ..." : "Create a thread to start chatting..."}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSend(); }
                }}
                multiline
                maxRows={4}
                sx={{ 
                  "& .MuiOutlinedInput-root": { 
                    borderRadius: 3, 
                    fieldset: { border: "none" },
                    bgcolor: "transparent"
                  } 
                }}
              />
              <Button
                onClick={handleSend}
                disabled={loading || !input.trim()}
                sx={{
                  minWidth: 44, height: 44, borderRadius: 3, color: "#fff",
                  background: "linear-gradient(135deg, #6366F1, #4F46E5)",
                  boxShadow: "0 4px 10px rgba(79,70,229,0.3)",
                  "&:hover": { background: "linear-gradient(135deg, #4338CA, #6D28D9)" },
                  "&.Mui-disabled": { background: isDark ? "rgba(255,255,255,0.1)" : "rgba(0,0,0,0.1)", color: "text.disabled", boxShadow: "none" },
                }}
              >
                <SendIcon sx={{ fontSize: 20 }} />
              </Button>
            </Box>
          </Box>
        </Box>
      </Box>

      {/* New Thread Dialog */}
      <Dialog open={newThreadDialog} onClose={() => setNewThreadDialog(false)} maxWidth="xs" fullWidth PaperProps={{ sx: { borderRadius: 3, zIndex: 9999 } }}>
        <DialogTitle sx={{ fontWeight: 600 }}>New Conversation</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus fullWidth size="small" label="Title (optional)" placeholder="e.g. Project Discussion"
            value={newThreadTitle} onChange={(e) => setNewThreadTitle(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleCreateThread()} sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setNewThreadDialog(false)} sx={{ textTransform: "none" }}>Cancel</Button>
          <Button variant="contained" onClick={handleCreateThread} sx={{ textTransform: "none" }}>Create</Button>
        </DialogActions>
      </Dialog>

      {/* Toast Notifications (FE-3) */}
      <Snackbar
        open={toast.open}
        autoHideDuration={3500}
        onClose={() => setToast({ ...toast, open: false })}
        anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
      >
        <Alert
          onClose={() => setToast({ ...toast, open: false })}
          severity={toast.severity}
          variant="filled"
          sx={{ width: "100%", borderRadius: 2 }}
        >
          {toast.msg}
        </Alert>
      </Snackbar>
    </Box>
  );
}
