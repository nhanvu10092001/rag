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
import TuneIcon from "@mui/icons-material/Tune";
import AutoFixHighIcon from "@mui/icons-material/AutoFixHigh";
import ImageIcon from "@mui/icons-material/Image";
import PublicIcon from "@mui/icons-material/Public";
import ThumbUpAltOutlinedIcon from "@mui/icons-material/ThumbUpAltOutlined";
import ThumbDownAltOutlinedIcon from "@mui/icons-material/ThumbDownAltOutlined";
import ThumbUpAltIcon from "@mui/icons-material/ThumbUpAlt";
import ThumbDownAltIcon from "@mui/icons-material/ThumbDownAlt";
import CalculateIcon from "@mui/icons-material/Calculate";
import AccessTimeIcon from "@mui/icons-material/AccessTime";
import FolderOpenIcon from "@mui/icons-material/FolderOpen";
import SummarizeIcon from "@mui/icons-material/Summarize";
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
  const [newThreadPrompt, setNewThreadPrompt] = useState("");
  const [promptDialogOpen, setPromptDialogOpen] = useState(false);
  const [editingPrompt, setEditingPrompt] = useState("");
  const [toolActivity, setToolActivity] = useState(null); // { tool, query } or null
  const [chatImage, setChatImage] = useState(null); // AI-7: base64 data URL of image attached for vision
  const chatImageInputRef = useRef(null);
  const [useMultiAgent, setUseMultiAgent] = useState(false); // AI-2: Multi-agent toggle
  const [agentPhase, setAgentPhase] = useState(null); // AI-2: Phase indicator
  const [feedbackMap, setFeedbackMap] = useState({}); // RT-5: {messageId: rating}
  const [feedbackDialogOpen, setFeedbackDialogOpen] = useState(false); // RT-5: text feedback dialog
  const [feedbackTarget, setFeedbackTarget] = useState(null); // RT-5: message being rated
  const [feedbackText, setFeedbackText] = useState(""); // RT-5: written feedback

  useEffect(() => { loadThreads(); loadModels(); }, []);

  useEffect(() => {
    if (activeThreadId) {
      // Don't reload messages from DB while streaming — it would wipe
      // the optimistically-added user message and the in-progress response.
      if (!loading) {
        loadMessages(activeThreadId);
      }
      loadThreadFiles(activeThreadId);
    } else {
      setMessages([]);
      setThreadFiles([]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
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
      const payload = { title: newThreadTitle || undefined };
      if (newThreadPrompt.trim()) payload.system_prompt = newThreadPrompt.trim();
      const res = await api.post("/chatbot/threads", payload);
      setNewThreadDialog(false);
      setNewThreadTitle("");
      setNewThreadPrompt("");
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

  // ─── System prompt handlers ───
  const openPromptDialog = () => {
    const prompt = activeThread?.system_prompt || "";
    setEditingPrompt(prompt);
    setPromptDialogOpen(true);
  };

  const handleSavePrompt = async () => {
    if (!activeThreadId) return;
    try {
      await api.patch(`/chatbot/threads/${activeThreadId}`, {
        system_prompt: editingPrompt.trim() || null,
      });
      setThreads((prev) =>
        prev.map((t) =>
          t.thread_id === activeThreadId
            ? { ...t, system_prompt: editingPrompt.trim() || null }
            : t
        )
      );
      setPromptDialogOpen(false);
      showToast(editingPrompt.trim() ? "System prompt updated" : "System prompt cleared", "success");
    } catch (err) {
      console.error("Failed to update system prompt:", err);
      showToast("Failed to update system prompt", "error");
    }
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

  // ─── RT-5: Feedback handlers ───
  const handleFeedback = async (messageId, rating) => {
    try {
      await api.post(`/chatbot/messages/${messageId}/feedback`, {
        rating,
        feedback_text: null,
      });
      setFeedbackMap((prev) => ({ ...prev, [messageId]: rating }));
      showToast(rating >= 4 ? "Thanks for the feedback! 👍" : "Thanks for the feedback!", "success");

      // If thumbs down, open text feedback dialog
      if (rating <= 2) {
        setFeedbackTarget(messageId);
        setFeedbackText("");
        setFeedbackDialogOpen(true);
      }
    } catch (err) {
      console.error("Failed to submit feedback:", err);
      showToast("Failed to submit feedback", "error");
    }
  };

  const handleSubmitFeedbackText = async () => {
    if (!feedbackTarget) return;
    try {
      await api.post(`/chatbot/messages/${feedbackTarget}/feedback`, {
        rating: feedbackMap[feedbackTarget] || 1,
        feedback_text: feedbackText.trim() || null,
      });
      setFeedbackDialogOpen(false);
      setFeedbackTarget(null);
      setFeedbackText("");
      showToast("Feedback submitted", "success");
    } catch (err) {
      console.error("Failed to submit feedback text:", err);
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
          image_data: chatImage || undefined,
          use_multi_agent: useMultiAgent,
        }),
      });
      setChatImage(null); // Clear image after sending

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
              if (data.type === "typing_start") {
                // RT-3: Show typing indicator
                setToolActivity({ tool: "typing", toolCategory: "typing", query: "", label: "AI is thinking..." });
              } else if (data.type === "content") {
                // Clear typing indicator on first content chunk
                setToolActivity(null);
                accumulated += data.content;
                setStreamingContent(accumulated);
              } else if (data.type === "tool_start") {
                // AI-8: Show tool activity indicator with category
                setToolActivity({
                  tool: data.metadata?.tool || "rag_query",
                  toolCategory: data.metadata?.tool_category || "search",
                  query: data.metadata?.query || "",
                  label: data.content || "Working...",
                });
              } else if (data.type === "tool_end") {
                // AI-8: Clear tool activity indicator
                setToolActivity(null);
              } else if (data.type === "sources") {
                // Collect RAG source citations
                pendingSources = data.metadata?.sources || [];
              } else if (data.type === "agent_phase_start") {
                // AI-2: Phase indicator
                setAgentPhase({
                  label: data.content || "Processing...",
                  phase: data.metadata?.phase || "unknown",
                });
              } else if (data.type === "agent_phase_end") {
                // AI-2: End phase indicator
                setAgentPhase(null);
              } else if (data.type === "end") {
                setToolActivity(null);
                setAgentPhase(null);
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
      // Reload messages from the DB to sync with persisted state
      if (newThreadId) {
        await loadMessages(newThreadId);
      }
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
                      <Box display="flex" alignItems="center" gap={0.5}>
                        <Typography
                          variant="caption" noWrap
                          sx={{ fontSize: 11, color: isActive ? "rgba(255,255,255,.7)" : "text.secondary" }}
                        >
                          {t.message_count || 0} messages
                        </Typography>
                        {t.conversation_summary && (
                          <Tooltip title="Conversation summarized">
                            <SummarizeIcon sx={{ fontSize: 12, color: isActive ? "rgba(255,255,255,.5)" : "text.disabled" }} />
                          </Tooltip>
                        )}
                      </Box>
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

          {/* System prompt indicator + edit button */}
          {activeThreadId && (
            <Tooltip title={activeThread?.system_prompt ? "Edit system prompt" : "Set custom system prompt"}>
              <IconButton size="small" onClick={openPromptDialog}
                sx={{
                  color: activeThread?.system_prompt ? "#A78BFA" : "rgba(255,255,255,.4)",
                  "&:hover": { bgcolor: "rgba(255,255,255,.15)", color: activeThread?.system_prompt ? "#C4B5FD" : "rgba(255,255,255,.7)" },
                }}>
                <TuneIcon sx={{ fontSize: 18 }} />
              </IconButton>
            </Tooltip>
          )}

          {/* Files chips inline */}
          {activeThreadId && threadFiles.length > 0 && (
            <Box display="flex" gap={0.5} flexWrap="wrap">
              {threadFiles.map((f) => (
                <Tooltip key={f.file_id} title={f.indexing_status === "failed" ? (f.indexing_error || "Indexing failed") : (f.indexing_status === "completed" ? `Indexed ${f.indexed_chunks} chunks` : f.indexing_status === "skipped" ? "File uploaded (indexing skipped — no API key)" : "Đang xử lý...")}>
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
                    {/* RT-5: Feedback buttons for assistant messages */}
                    {msg.role === "assistant" && msg.id && (
                      <Box sx={{ display: "flex", alignItems: "center", gap: 0.5, mt: 1, pt: 0.5, borderTop: `1px solid ${isDark ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.04)"}` }}>
                        <Tooltip title="Good response">
                          <IconButton
                            size="small"
                            onClick={() => handleFeedback(msg.id, 5)}
                            sx={{
                              p: 0.5,
                              color: feedbackMap[msg.id] === 5 ? "#10B981" : "text.disabled",
                              transition: "all 0.2s",
                              "&:hover": { color: "#10B981", transform: "scale(1.15)" },
                            }}
                          >
                            {feedbackMap[msg.id] === 5 ? <ThumbUpAltIcon sx={{ fontSize: 16 }} /> : <ThumbUpAltOutlinedIcon sx={{ fontSize: 16 }} />}
                          </IconButton>
                        </Tooltip>
                        <Tooltip title="Bad response">
                          <IconButton
                            size="small"
                            onClick={() => handleFeedback(msg.id, 1)}
                            sx={{
                              p: 0.5,
                              color: feedbackMap[msg.id] === 1 ? "#EF4444" : "text.disabled",
                              transition: "all 0.2s",
                              "&:hover": { color: "#EF4444", transform: "scale(1.15)" },
                            }}
                          >
                            {feedbackMap[msg.id] === 1 ? <ThumbDownAltIcon sx={{ fontSize: 16 }} /> : <ThumbDownAltOutlinedIcon sx={{ fontSize: 16 }} />}
                          </IconButton>
                        </Tooltip>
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

            {loading && !streamingContent && !toolActivity && !agentPhase && (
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

            {/* AI-2: Agent phase indicator */}
            {agentPhase && (
              <Box display="flex" justifyContent="flex-start" mb={1}>
                <Paper
                  className="animate-fade-in-up"
                  elevation={0}
                  sx={{
                    px: 2.5, py: 1.5, borderRadius: 4, borderBottomLeftRadius: 4,
                    background: isDark 
                      ? "linear-gradient(135deg, rgba(236,72,153,0.12), rgba(236,72,153,0.05))" 
                      : "linear-gradient(135deg, rgba(236,72,153,0.08), rgba(236,72,153,0.02))",
                    border: `1px solid ${isDark ? "rgba(236,72,153,0.25)" : "rgba(236,72,153,0.15)"}`,
                    boxShadow: "0 4px 20px rgba(236,72,153,0.1)",
                    display: "flex", alignItems: "center", gap: 1.5,
                  }}
                >
                  <Box
                    sx={{
                      display: "flex", alignItems: "center", gap: 0.5,
                      "@keyframes pulse": {
                        "0%, 100%": { opacity: 1 },
                        "50%": { opacity: 0.4 },
                      },
                      animation: "pulse 1.5s ease-in-out infinite",
                      color: "#EC4899",
                    }}
                  >
                    <AutoFixHighIcon sx={{ fontSize: 16 }} />
                  </Box>
                  <Box>
                    <Typography variant="caption" sx={{ fontWeight: 600, color: "#EC4899", display: "block", fontSize: 12 }}>
                      {agentPhase.label}
                    </Typography>
                    <Typography variant="caption" sx={{ color: "text.secondary", fontSize: 11, fontStyle: "italic" }}>
                      Multi-agent reasoning
                    </Typography>
                  </Box>
                  <CircularProgress size={14} sx={{ color: "#EC4899", ml: "auto" }} />
                </Paper>
              </Box>
            )}

            {/* AI-8: Tool activity indicator — dynamic per tool type */}
            {toolActivity && (() => {
              const TOOL_ICONS = {
                search: { icon: <SearchIcon sx={{ fontSize: 16 }} />, emoji: "🔍", color: "#6366F1" },
                web_search: { icon: <PublicIcon sx={{ fontSize: 16 }} />, emoji: "🌐", color: "#10B981" },
                vision: { icon: <ImageIcon sx={{ fontSize: 16 }} />, emoji: "📷", color: "#F59E0B" },
                calculator: { icon: <CalculateIcon sx={{ fontSize: 16 }} />, emoji: "🧮", color: "#8B5CF6" },
                datetime: { icon: <AccessTimeIcon sx={{ fontSize: 16 }} />, emoji: "🕐", color: "#3B82F6" },
                file_io: { icon: <FolderOpenIcon sx={{ fontSize: 16 }} />, emoji: "📁", color: "#EC4899" },
                tool: { icon: <AutoFixHighIcon sx={{ fontSize: 16 }} />, emoji: "⚙️", color: "#6366F1" },
              };
              const cat = TOOL_ICONS[toolActivity.toolCategory] || TOOL_ICONS.tool;
              return (
                <Box display="flex" justifyContent="flex-start" mb={1}>
                  <Paper
                    className="animate-fade-in-up"
                    elevation={0}
                    sx={{
                      px: 2.5, py: 1.5, borderRadius: 4, borderBottomLeftRadius: 4,
                      background: isDark
                        ? `linear-gradient(135deg, ${cat.color}1F, ${cat.color}14)`
                        : `linear-gradient(135deg, ${cat.color}14, ${cat.color}0A)`,
                      border: `1px solid ${isDark ? `${cat.color}40` : `${cat.color}26`}`,
                      boxShadow: `0 4px 20px ${cat.color}1A`,
                      display: "flex", alignItems: "center", gap: 1.5,
                    }}
                  >
                    <Box
                      sx={{
                        display: "flex", alignItems: "center", gap: 0.5,
                        "@keyframes pulse": {
                          "0%, 100%": { opacity: 1 },
                          "50%": { opacity: 0.4 },
                        },
                        animation: "pulse 1.5s ease-in-out infinite",
                        color: cat.color,
                      }}
                    >
                      {cat.icon}
                    </Box>
                    <Box>
                      <Typography variant="caption" sx={{ fontWeight: 600, color: cat.color, display: "block", fontSize: 12 }}>
                        {cat.emoji} {toolActivity.label}
                      </Typography>
                      {toolActivity.query && (
                        <Typography variant="caption" sx={{ color: "text.secondary", fontSize: 11, fontStyle: "italic" }}>
                          "{toolActivity.query.length > 60 ? toolActivity.query.slice(0, 60) + "..." : toolActivity.query}"
                        </Typography>
                      )}
                    </Box>
                    <CircularProgress size={14} sx={{ color: cat.color, ml: "auto" }} />
                  </Paper>
                </Box>
              );
            })()}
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

              {/* AI-7: Image preview */}
              {chatImage && (
                <Box sx={{ display: "flex", alignItems: "center", gap: 1, px: 1, py: 0.5 }}>
                  <Box
                    component="img"
                    src={chatImage}
                    alt="Attached"
                    sx={{ width: 48, height: 48, borderRadius: 2, objectFit: "cover", border: "1px solid rgba(99,102,241,0.3)" }}
                  />
                  <Typography variant="caption" color="text.secondary" sx={{ fontSize: 11 }}>Image attached for analysis</Typography>
                  <IconButton size="small" onClick={() => setChatImage(null)} sx={{ p: 0.3, color: "text.secondary" }}>
                    <CloseIcon sx={{ fontSize: 16 }} />
                  </IconButton>
                </Box>
              )}

              <Box sx={{ display: "flex", gap: 0.5, alignItems: "center", flex: 1 }}>
              <input type="file" ref={fileInputRef} hidden multiple accept=".pdf,.xlsx,.xls,.txt,.csv,.png,.jpg,.jpeg,.gif,.webp" onChange={handleFileUpload} />
              <input type="file" ref={chatImageInputRef} hidden accept="image/png,image/jpeg,image/gif,image/webp" onChange={(e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                const reader = new FileReader();
                reader.onload = () => setChatImage(reader.result);
                reader.readAsDataURL(file);
                if (chatImageInputRef.current) chatImageInputRef.current.value = "";
              }} />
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

              {/* AI-7: Image attach for vision */}
              <Tooltip title="Attach image for analysis">
                <IconButton
                  onClick={() => chatImageInputRef.current?.click()}
                  sx={{
                    color: chatImage ? "#6366F1" : "text.secondary",
                    "&:hover": { color: "primary.main", bgcolor: "rgba(99,102,241,0.1)" },
                  }}
                >
                  <ImageIcon />
                </IconButton>
              </Tooltip>

              {/* AI-2: Multi-agent toggle */}
              <Tooltip title="Multi-agent Reasoning (Deeper analysis)">
                <IconButton
                  onClick={() => setUseMultiAgent(!useMultiAgent)}
                  sx={{
                    color: useMultiAgent ? "#EC4899" : "text.secondary",
                    "&:hover": { color: "#EC4899", bgcolor: "rgba(236,72,153,0.1)" },
                    position: "relative",
                  }}
                >
                  <AutoFixHighIcon />
                  {useMultiAgent && (
                    <Box
                      sx={{
                        position: "absolute",
                        top: 6,
                        right: 6,
                        width: 8,
                        height: 8,
                        bgcolor: "#EC4899",
                        borderRadius: "50%",
                        boxShadow: "0 0 4px #EC4899",
                      }}
                    />
                  )}
                </IconButton>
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
                onPaste={(e) => {
                  // AI-7: Handle pasted images
                  const items = e.clipboardData?.items;
                  if (!items) return;
                  for (const item of items) {
                    if (item.type.startsWith("image/")) {
                      e.preventDefault();
                      const file = item.getAsFile();
                      if (!file) return;
                      const reader = new FileReader();
                      reader.onload = () => setChatImage(reader.result);
                      reader.readAsDataURL(file);
                      return;
                    }
                  }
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
      </Box>

      {/* New Thread Dialog */}
      <Dialog open={newThreadDialog} onClose={() => { setNewThreadDialog(false); setNewThreadPrompt(""); }} maxWidth="sm" fullWidth PaperProps={{ sx: { borderRadius: 3, zIndex: 9999 } }}>
        <DialogTitle sx={{ fontWeight: 600 }}>New Conversation</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus fullWidth size="small" label="Title (optional)" placeholder="e.g. Project Discussion"
            value={newThreadTitle} onChange={(e) => setNewThreadTitle(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleCreateThread()} sx={{ mt: 1 }}
          />
          <TextField
            fullWidth size="small" label="System Prompt (optional)" placeholder="e.g. You are a legal expert. Always cite relevant laws."
            value={newThreadPrompt} onChange={(e) => setNewThreadPrompt(e.target.value)}
            multiline minRows={3} maxRows={6}
            sx={{ mt: 2 }}
            inputProps={{ maxLength: 2000 }}
            helperText={`${newThreadPrompt.length}/2000 — Customize how  behaves in this thread`}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => { setNewThreadDialog(false); setNewThreadPrompt(""); }} sx={{ textTransform: "none" }}>Cancel</Button>
          <Button variant="contained" onClick={handleCreateThread} sx={{ textTransform: "none" }}>Create</Button>
        </DialogActions>
      </Dialog>

      {/* System Prompt Edit Dialog (AI-5) */}
      <Dialog open={promptDialogOpen} onClose={() => setPromptDialogOpen(false)} maxWidth="sm" fullWidth PaperProps={{ sx: { borderRadius: 3 } }}>
        <DialogTitle sx={{ fontWeight: 600, display: "flex", alignItems: "center", gap: 1 }}>
          <AutoFixHighIcon sx={{ color: "#6366F1" }} />
          System Prompt
        </DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2, fontSize: 13 }}>
            Customize how  behaves in this thread. The AI will follow these instructions for every message.
          </Typography>
          <TextField
            autoFocus fullWidth
            placeholder={"e.g. You are a senior Python developer. Review my code for bugs, performance issues, and best practices. Always explain your reasoning."}
            value={editingPrompt} onChange={(e) => setEditingPrompt(e.target.value)}
            multiline minRows={4} maxRows={10}
            inputProps={{ maxLength: 2000 }}
            helperText={`${editingPrompt.length}/2000`}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          {editingPrompt && (
            <Button onClick={() => setEditingPrompt("")} color="error" sx={{ textTransform: "none", mr: "auto" }}>
              Clear prompt
            </Button>
          )}
          <Button onClick={() => setPromptDialogOpen(false)} sx={{ textTransform: "none" }}>Cancel</Button>
          <Button variant="contained" onClick={handleSavePrompt} sx={{ textTransform: "none" }}>Save</Button>
        </DialogActions>
      </Dialog>

      {/* RT-5: Text Feedback Dialog (appears after thumbs down) */}
      <Dialog open={feedbackDialogOpen} onClose={() => setFeedbackDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>What went wrong?</DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            Help us improve by sharing what was wrong with this response.
          </Typography>
          <TextField
            fullWidth
            placeholder="The response was inaccurate because..."
            value={feedbackText}
            onChange={(e) => setFeedbackText(e.target.value)}
            multiline
            minRows={3}
            maxRows={6}
            inputProps={{ maxLength: 2000 }}
            helperText={`${feedbackText.length}/2000 (optional)`}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setFeedbackDialogOpen(false)} sx={{ textTransform: "none" }}>Skip</Button>
          <Button variant="contained" onClick={handleSubmitFeedbackText} sx={{ textTransform: "none" }}>Submit</Button>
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
