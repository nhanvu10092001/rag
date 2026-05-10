import { useState, useEffect, useCallback } from "react";
import {
  Box, Card, Grid, Typography, Divider, useTheme, Avatar, Chip,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Paper,
  Button, IconButton, Tooltip, Skeleton, Alert, Tabs, Tab,
  MenuItem, Select, FormControl, InputLabel, CircularProgress,
  Dialog, DialogTitle, DialogContent, DialogActions, Switch, TextField,
  FormControlLabel, Checkbox,
} from "@mui/material";
import PeopleIcon from "@mui/icons-material/People";
import ForumIcon from "@mui/icons-material/Forum";
import InsertDriveFileIcon from "@mui/icons-material/InsertDriveFile";
import TollIcon from "@mui/icons-material/Toll";
import TrendingUpIcon from "@mui/icons-material/TrendingUp";
import RefreshIcon from "@mui/icons-material/Refresh";
import PersonAddIcon from "@mui/icons-material/PersonAdd";
import SmartToyIcon from "@mui/icons-material/SmartToy";
import SecurityIcon from "@mui/icons-material/Security";
import MemoryIcon from "@mui/icons-material/Memory";
import CloudIcon from "@mui/icons-material/Cloud";
import ComputerIcon from "@mui/icons-material/Computer";
import VisibilityIcon from "@mui/icons-material/Visibility";
import AddIcon from "@mui/icons-material/Add";
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip as RTooltip, BarChart, Bar, PieChart, Pie, Cell, Legend,
} from "recharts";
import { adminApi } from "../api/authApi";
import { useAuth } from "../context/AuthContext";

// ── Design Tokens ──────────────────────────────────────────────────────────
const G = {
  indigo: "linear-gradient(135deg, #6366F1, #4F46E5)",
  emerald: "linear-gradient(135deg, #10B981, #059669)",
  amber: "linear-gradient(135deg, #F59E0B, #D97706)",
  sky: "linear-gradient(135deg, #0EA5E9, #0284C7)",
  violet: "linear-gradient(135deg, #8B5CF6, #7C3AED)",
};
const S = {
  indigo: "0 8px 16px -4px rgba(79,70,229,.4)",
  emerald: "0 8px 16px -4px rgba(5,150,105,.4)",
  amber: "0 8px 16px -4px rgba(217,119,6,.4)",
  sky: "0 8px 16px -4px rgba(2,132,199,.4)",
};
const PIE_COLORS = ["#6366F1","#10B981","#F59E0B","#0EA5E9","#F43F5E","#8B5CF6"];

const fmt = (n) => {
  if (n >= 1e6) return `${(n/1e6).toFixed(1)}M`;
  if (n >= 1e3) return `${(n/1e3).toFixed(1)}K`;
  return String(n ?? 0);
};

// ── Stat Card ──────────────────────────────────────────────────────────────
function StatCard({ gradient, shadow, icon, title, value, sub, delay = 0 }) {
  const theme = useTheme();
  return (
    <Card sx={{ overflow: "visible", height: "100%", display: "flex", flexDirection: "column",
      animation: `fadeInUp .5s ease-out ${delay}s both` }}>
      <Box display="flex" justifyContent="space-between" pt={1} px={2}>
        <Box sx={{ background: gradient, boxShadow: shadow, borderRadius: 3,
          display: "flex", justifyContent: "center", alignItems: "center",
          width: 64, height: 64, mt: -3,
          transition: "transform .3s", ".MuiCard-root:hover &": { transform: "scale(1.1) translateY(-4px)" } }}>
          {icon}
        </Box>
        <Box textAlign="right" lineHeight={1.25} pt={1}>
          <Typography variant="body2" fontWeight="500" color="text.secondary">{title}</Typography>
          <Typography variant="h4" fontWeight="bold" mt={.5}>{value}</Typography>
        </Box>
      </Box>
      <Divider sx={{ mt: 2, mb: 1, mx: 2, borderColor: theme.palette.divider }} />
      <Box pb={2} px={2} mt="auto">
        <Typography variant="body2" color="text.secondary" display="flex" alignItems="center">{sub}</Typography>
      </Box>
    </Card>
  );
}

// ── Chart wrapper ──────────────────────────────────────────────────────────
function ChartCard({ title, subtitle, gradient, children }) {
  return (
    <Card sx={{ overflow: "visible" }}>
      <Box mx={2} mt={-3} py={2.5} px={3} borderRadius={3}
        sx={{ background: gradient, boxShadow: "0 10px 20px -5px rgba(79,70,229,.3)" }}>
        <Typography variant="h6" color="#fff" fontWeight="bold">{title}</Typography>
        {subtitle && <Typography variant="body2" color="rgba(255,255,255,.75)" mt={.5}>{subtitle}</Typography>}
      </Box>
      <Box pt={3} pb={2} px={2}>{children}</Box>
    </Card>
  );
}

// ── Recharts custom tooltip ────────────────────────────────────────────────
function Tip({ active, payload, label }) {
  const theme = useTheme();
  if (!active || !payload?.length) return null;
  return (
    <Box sx={{ bgcolor: theme.palette.background.paper, border: `1px solid ${theme.palette.divider}`,
      borderRadius: 2, p: 1.5, boxShadow: "0 8px 24px rgba(0,0,0,.15)" }}>
      <Typography variant="caption" fontWeight="bold">{label}</Typography>
      {payload.map((e, i) => (
        <Typography key={i} variant="caption" display="block" sx={{ color: e.color, mt: .3 }}>
          {e.name}: {fmt(e.value)}
        </Typography>
      ))}
    </Box>
  );
}

// ══════════════════════════════════════════════════════════════════════════
export default function AdminDashboard() {
  const { user } = useAuth();
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";

  const [tab, setTab] = useState(0);
  const [period, setPeriod] = useState(30);
  const [stats, setStats] = useState(null);
  const [usage, setUsage] = useState(null);
  const [users, setUsers] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [apiKeyStats, setApiKeyStats] = useState([]);
  const [models, setModels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Role dialog
  const [editUser, setEditUser] = useState(null);
  const [roleOpen, setRoleOpen] = useState(false);
  const [newRole, setNewRole] = useState("user");

  // Add Model dialog
  const [addModelOpen, setAddModelOpen] = useState(false);
  const [newModel, setNewModel] = useState({
    model_id: "", name: "", provider: "openai", description: "",
    is_chat: true, is_vision: false, context_window: 4096, sort_order: 0,
  });
  const [addModelError, setAddModelError] = useState("");

  const fetchData = useCallback(async () => {
    setLoading(true); setError("");
    try {
      if (tab === 0) {
        const [s, u] = await Promise.all([
          adminApi.getDashboardStats(),
          adminApi.getUsageStats(period),
        ]);
        setStats(s.data); setUsage(u.data);
      } else if (tab === 1) {
        const r = await adminApi.listUsers();
        setUsers(r.data.users || []);
      } else if (tab === 2) {
        const r = await adminApi.getAuditLogs();
        setAuditLogs(r.data.logs || []);
      } else if (tab === 3) {
        const r = await adminApi.getApiKeyAnalytics();
        setApiKeyStats(r.data.by_provider || []);
      } else if (tab === 4) {
        const r = await adminApi.listModels();
        setModels(r.data.models || []);
      }
    } catch (e) {
      setError(e.response?.data?.detail || "Failed to load data");
    } finally { setLoading(false); }
  }, [tab, period]);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleRoleChange = async () => {
    try { await adminApi.updateUserRole(editUser.id, newRole); setRoleOpen(false); fetchData(); }
    catch { alert("Failed to update role"); }
  };
  const handleToggle = async (id, cur) => {
    if (!confirm(`${cur ? "Deactivate" : "Activate"} this user?`)) return;
    try { await adminApi.updateUserStatus(id, !cur); fetchData(); } catch {}
  };

  const handleModelToggle = async (modelId, currentActive) => {
    try {
      await adminApi.updateModelStatus(modelId, !currentActive);
      setModels(prev => prev.map(m => m.model_id === modelId ? { ...m, is_active: !currentActive } : m));
    } catch { alert("Failed to update model status"); }
  };

  const handleAddModel = async () => {
    setAddModelError("");
    if (!newModel.model_id.trim() || !newModel.name.trim()) {
      setAddModelError("Model ID and Name are required"); return;
    }
    try {
      const r = await adminApi.createModel(newModel);
      setModels(prev => [...prev, r.data.model]);
      setAddModelOpen(false);
      setNewModel({ model_id: "", name: "", provider: "openai", description: "", is_chat: true, is_vision: false, context_window: 4096, sort_order: 0 });
    } catch (e) {
      setAddModelError(e.response?.data?.detail || "Failed to create model");
    }
  };

  // Access gate
  if (!user?.is_superuser && user?.role !== "admin" && user?.role !== "superadmin") {
    return (
      <Box p={5} textAlign="center">
        <SecurityIcon sx={{ fontSize: 64, color: "error.main", mb: 2 }} />
        <Typography variant="h5" color="error">Access Denied</Typography>
        <Typography color="text.secondary">You do not have permission to view this page.</Typography>
      </Box>
    );
  }

  // ── Derived chart data ────────────────────────────────────────────────
  const daily = usage?.daily || [];
  const byModel = usage?.by_model || [];
  const topUsers = usage?.top_users || [];
  const provMap = {};
  byModel.forEach(({ provider, tokens }) => { provMap[provider] = (provMap[provider] || 0) + tokens; });
  const pieData = Object.entries(provMap).map(([name, value]) => ({ name, value }));

  return (
    <Box sx={{ animation: "fadeInUp .4s ease-out", overflow: "auto", maxHeight: "calc(100vh - 140px)" }}>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3} flexWrap="wrap" gap={2}>
        <Typography variant="h5" fontWeight="bold">Admin Dashboard</Typography>
        <Box display="flex" alignItems="center" gap={1.5}>
          {tab === 0 && (
            <FormControl size="small" sx={{ minWidth: 110 }}>
              <InputLabel>Period</InputLabel>
              <Select value={period} label="Period" onChange={(e) => setPeriod(e.target.value)} sx={{ borderRadius: 2.5 }}>
                {[7,14,30,90].map(d => <MenuItem key={d} value={d}>{d} days</MenuItem>)}
              </Select>
            </FormControl>
          )}
          <Tooltip title="Refresh"><IconButton onClick={fetchData}><RefreshIcon /></IconButton></Tooltip>
        </Box>
      </Box>

      {/* Tabs */}
      <Box sx={{ borderBottom: 1, borderColor: "divider", mb: 4 }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)}>
          <Tab label="Overview & Analytics" />
          <Tab label="Users & Access" />
          <Tab label="Audit Logs" />
          <Tab label="API Keys Analytics" />
          <Tab icon={<MemoryIcon sx={{ fontSize: 18 }} />} iconPosition="start" label="AI Models" />
        </Tabs>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 3, borderRadius: 3 }}>{error}</Alert>}

      {loading ? (
        <Box display="flex" justifyContent="center" p={5}><CircularProgress /></Box>
      ) : (
        <>
          {/* ═══ TAB 0: OVERVIEW ═══════════════════════════════════════════ */}
          {tab === 0 && stats && (
            <>
              {/* Stat Cards */}
              <Grid container spacing={4} sx={{ mb: 4 }}>
                <Grid item xs={12} sm={6} lg={3}>
                  <StatCard gradient={G.indigo} shadow={S.indigo}
                    icon={<PeopleIcon sx={{ color: "#fff", fontSize: 28 }} />}
                    title="Total Users" value={fmt(stats.total_users)}
                    sub={<><PersonAddIcon sx={{ fontSize: 14, mr: .5, color: "success.main" }} />
                      <Typography component="span" variant="body2" fontWeight="600" color="success.main">
                        +{stats.new_users_week || 0}</Typography>&nbsp;this week</>} />
                </Grid>
                <Grid item xs={12} sm={6} lg={3}>
                  <StatCard gradient={G.emerald} shadow={S.emerald}
                    icon={<ForumIcon sx={{ color: "#fff", fontSize: 28 }} />}
                    title="Messages" value={fmt(stats.total_messages)}
                    sub={<><TrendingUpIcon sx={{ fontSize: 14, mr: .5, color: "success.main" }} />
                      <Typography component="span" variant="body2" fontWeight="600" color="success.main">
                        {fmt(stats.messages_week || 0)}</Typography>&nbsp;this week</>}
                    delay={.05} />
                </Grid>
                <Grid item xs={12} sm={6} lg={3}>
                  <StatCard gradient={G.amber} shadow={S.amber}
                    icon={<InsertDriveFileIcon sx={{ color: "#fff", fontSize: 28 }} />}
                    title="Files" value={fmt(stats.total_files)}
                    sub={<><Typography component="span" variant="body2" fontWeight="600" color="info.main">
                      {stats.indexed_files || 0}</Typography>&nbsp;indexed for RAG</>}
                    delay={.1} />
                </Grid>
                <Grid item xs={12} sm={6} lg={3}>
                  <StatCard gradient={G.sky} shadow={S.sky}
                    icon={<TollIcon sx={{ color: "#fff", fontSize: 28 }} />}
                    title="Tokens Used" value={fmt(stats.total_tokens_used || 0)}
                    sub={<><SmartToyIcon sx={{ fontSize: 14, mr: .5 }} />{fmt(stats.total_api_requests || 0)} API calls</>}
                    delay={.15} />
                </Grid>
              </Grid>

              {/* Charts */}
              <Grid container spacing={4} sx={{ mb: 4 }}>
                <Grid item xs={12} lg={8}>
                  <ChartCard title="Daily Usage Trend" subtitle={`Last ${period} days`} gradient={G.indigo}>
                    <Box sx={{ width: "100%", height: 320 }}>
                      {daily.length > 0 ? (
                        <ResponsiveContainer>
                          <AreaChart data={daily} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                            <defs>
                              <linearGradient id="gR" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="#6366F1" stopOpacity={.3} />
                                <stop offset="95%" stopColor="#6366F1" stopOpacity={0} />
                              </linearGradient>
                              <linearGradient id="gT" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="#10B981" stopOpacity={.3} />
                                <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                              </linearGradient>
                            </defs>
                            <CartesianGrid strokeDasharray="3 3" stroke={isDark ? "rgba(255,255,255,.06)" : "rgba(0,0,0,.06)"} />
                            <XAxis dataKey="date" tick={{ fontSize: 11, fill: theme.palette.text.secondary }}
                              tickFormatter={(v) => v?.slice(5) || v} />
                            <YAxis tick={{ fontSize: 11, fill: theme.palette.text.secondary }} />
                            <RTooltip content={<Tip />} />
                            <Legend />
                            <Area type="monotone" dataKey="requests" name="API Calls" stroke="#6366F1"
                              fill="url(#gR)" strokeWidth={2.5} dot={false} />
                            <Area type="monotone" dataKey="tokens" name="Tokens" stroke="#10B981"
                              fill="url(#gT)" strokeWidth={2.5} dot={false} />
                          </AreaChart>
                        </ResponsiveContainer>
                      ) : (
                        <Box display="flex" alignItems="center" justifyContent="center" height="100%">
                          <Typography color="text.secondary">No data yet</Typography>
                        </Box>
                      )}
                    </Box>
                  </ChartCard>
                </Grid>
                <Grid item xs={12} lg={4}>
                  <ChartCard title="Provider Split" subtitle="Token distribution" gradient={G.violet}>
                    <Box sx={{ width: "100%", height: 320 }}>
                      {pieData.length > 0 ? (
                        <ResponsiveContainer>
                          <PieChart>
                            <Pie data={pieData} cx="50%" cy="45%" innerRadius={55} outerRadius={90}
                              paddingAngle={4} dataKey="value"
                              label={({ name, percent }) => `${name} ${(percent*100).toFixed(0)}%`}>
                              {pieData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                            </Pie>
                            <RTooltip content={<Tip />} />
                          </PieChart>
                        </ResponsiveContainer>
                      ) : (
                        <Box display="flex" alignItems="center" justifyContent="center" height="100%">
                          <Typography color="text.secondary">No usage data yet</Typography>
                        </Box>
                      )}
                    </Box>
                  </ChartCard>
                </Grid>
              </Grid>

              {/* Model bar chart */}
              {byModel.length > 0 && (
                <Grid container spacing={4} sx={{ mb: 4 }}>
                  <Grid item xs={12}>
                    <ChartCard title="Usage by Model" subtitle="Requests & tokens per model" gradient={G.emerald}>
                      <Box sx={{ width: "100%", height: 280 }}>
                        <ResponsiveContainer>
                          <BarChart data={byModel} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                            <CartesianGrid strokeDasharray="3 3" stroke={isDark ? "rgba(255,255,255,.06)" : "rgba(0,0,0,.06)"} />
                            <XAxis dataKey="model_id" tick={{ fontSize: 11, fill: theme.palette.text.secondary }} />
                            <YAxis tick={{ fontSize: 11, fill: theme.palette.text.secondary }} />
                            <RTooltip content={<Tip />} />
                            <Legend />
                            <Bar dataKey="requests" name="Requests" fill="#6366F1" radius={[6,6,0,0]} />
                            <Bar dataKey="tokens" name="Tokens" fill="#10B981" radius={[6,6,0,0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </Box>
                    </ChartCard>
                  </Grid>
                </Grid>
              )}

              {/* Top Users */}
              <Card sx={{ overflow: "visible", mb: 4 }}>
                <Box mx={2} mt={-3} py={2.5} px={3} borderRadius={3}
                  sx={{ background: G.sky, boxShadow: "0 10px 20px -5px rgba(2,132,199,.3)" }}>
                  <Typography variant="h6" color="#fff" fontWeight="bold">Top Users</Typography>
                  <Typography variant="body2" color="rgba(255,255,255,.75)" mt={.5}>
                    By token usage — last {period} days
                  </Typography>
                </Box>
                <Box pt={3} px={0}>
                  <Table>
                    <TableHead>
                      <TableRow>
                        {["#","User","Requests","Tokens"].map(h => (
                          <TableCell key={h} sx={{ fontWeight: 700, color: "text.secondary", fontSize: 11,
                            textTransform: "uppercase", letterSpacing: .5, borderBottom: "none", py: 1.5, px: 3 }}>{h}</TableCell>
                        ))}
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {topUsers.map((u, i) => (
                        <TableRow key={u.user_id} hover>
                          <TableCell sx={{ py: 1.5, px: 3 }}>
                            <Box sx={{ width: 28, height: 28, borderRadius: "50%", display: "flex",
                              alignItems: "center", justifyContent: "center", fontWeight: 700, fontSize: 12,
                              background: i < 3 ? [G.indigo, G.emerald, G.amber][i] : "transparent",
                              color: i < 3 ? "#fff" : "text.secondary",
                              border: i >= 3 ? `1px solid ${theme.palette.divider}` : "none" }}>
                              {i + 1}
                            </Box>
                          </TableCell>
                          <TableCell sx={{ py: 1.5, px: 3 }}>
                            <Typography variant="body2" fontWeight={600}>User #{u.user_id}</Typography>
                          </TableCell>
                          <TableCell sx={{ py: 1.5, px: 3 }}>{fmt(u.requests)}</TableCell>
                          <TableCell sx={{ py: 1.5, px: 3 }}>
                            <Chip label={fmt(u.tokens)} size="small"
                              sx={{ fontWeight: 600, background: isDark ? "rgba(99,102,241,.15)" : "rgba(99,102,241,.1)", color: "primary.main" }} />
                          </TableCell>
                        </TableRow>
                      ))}
                      {topUsers.length === 0 && (
                        <TableRow><TableCell colSpan={4} align="center" sx={{ py: 4, color: "text.secondary" }}>No data</TableCell></TableRow>
                      )}
                    </TableBody>
                  </Table>
                </Box>
              </Card>
            </>
          )}

          {/* ═══ TAB 1: USERS ══════════════════════════════════════════════ */}
          {tab === 1 && (
            <TableContainer component={Paper} sx={{ borderRadius: 3 }}>
              <Table>
                <TableHead sx={{ bgcolor: isDark ? "rgba(255,255,255,.05)" : "rgba(0,0,0,.02)" }}>
                  <TableRow>
                    {["User","Role","Status","Usage","Joined","Actions"].map(h => (
                      <TableCell key={h}><strong>{h}</strong></TableCell>
                    ))}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {users.map(u => (
                    <TableRow key={u.id}>
                      <TableCell>
                        <Typography variant="body2" fontWeight="bold">{u.username}</Typography>
                        <Typography variant="caption" color="text.secondary">{u.email}</Typography>
                      </TableCell>
                      <TableCell>
                        <Chip size="small" label={(u.role||"user").toUpperCase()}
                          color={u.role==="superadmin"?"secondary":u.role==="admin"?"primary":"default"} />
                      </TableCell>
                      <TableCell>
                        <Chip size="small" label={u.is_active?"Active":"Inactive"}
                          color={u.is_active?"success":"error"} variant="outlined" />
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">{u.total_threads} threads</Typography>
                        <Typography variant="caption" color="text.secondary">{(u.total_tokens||0).toLocaleString()} tokens</Typography>
                      </TableCell>
                      <TableCell>{u.created_at ? new Date(u.created_at).toLocaleDateString() : "—"}</TableCell>
                      <TableCell>
                        <Button size="small" onClick={() => { setEditUser(u); setNewRole(u.role||"user"); setRoleOpen(true); }}>
                          Role
                        </Button>
                        <Button size="small" color={u.is_active?"error":"success"} onClick={() => handleToggle(u.id, u.is_active)}>
                          {u.is_active ? "Deactivate" : "Activate"}
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                  {users.length === 0 && (
                    <TableRow><TableCell colSpan={6} align="center" sx={{ py: 3 }}>No users</TableCell></TableRow>
                  )}
                </TableBody>
              </Table>
            </TableContainer>
          )}

          {/* ═══ TAB 2: AUDIT ══════════════════════════════════════════════ */}
          {tab === 2 && (
            <TableContainer component={Paper} sx={{ borderRadius: 3 }}>
              <Table size="small">
                <TableHead sx={{ bgcolor: isDark ? "rgba(255,255,255,.05)" : "rgba(0,0,0,.02)" }}>
                  <TableRow>
                    {["Time","User","Action","Resource","IP","Status"].map(h => (
                      <TableCell key={h}><strong>{h}</strong></TableCell>
                    ))}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {auditLogs.map(l => (
                    <TableRow key={l.id}>
                      <TableCell sx={{ whiteSpace: "nowrap" }}>{new Date(l.created_at).toLocaleString()}</TableCell>
                      <TableCell>{l.username || `ID:${l.user_id}` || "System"}</TableCell>
                      <TableCell><Chip size="small" label={l.action} variant="outlined" /></TableCell>
                      <TableCell>{l.resource_type} {l.resource_id ? `(${l.resource_id})` : ""}</TableCell>
                      <TableCell>{l.ip_address || "—"}</TableCell>
                      <TableCell>
                        <Typography variant="caption" color={l.status==="success"?"success.main":"error.main"}>
                          {l.status?.toUpperCase()}
                        </Typography>
                      </TableCell>
                    </TableRow>
                  ))}
                  {auditLogs.length === 0 && (
                    <TableRow><TableCell colSpan={6} align="center" sx={{ py: 3 }}>No logs</TableCell></TableRow>
                  )}
                </TableBody>
              </Table>
            </TableContainer>
          )}

          {/* ═══ TAB 3: API KEYS ═══════════════════════════════════════════ */}
          {tab === 3 && (
            <TableContainer component={Paper} sx={{ borderRadius: 3 }}>
              <Table>
                <TableHead sx={{ bgcolor: isDark ? "rgba(255,255,255,.05)" : "rgba(0,0,0,.02)" }}>
                  <TableRow>
                    <TableCell><strong>Provider</strong></TableCell>
                    <TableCell><strong>Requests</strong></TableCell>
                    <TableCell><strong>Tokens Consumed</strong></TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {apiKeyStats.map((p) => (
                    <TableRow key={p.provider}>
                      <TableCell>
                        <Typography variant="body2" fontWeight="bold" textTransform="uppercase">
                          {p.provider}
                        </Typography>
                      </TableCell>
                      <TableCell>{fmt(p.requests)}</TableCell>
                      <TableCell>
                        <Chip size="small" label={fmt(p.tokens)} color="primary" variant="outlined" />
                      </TableCell>
                    </TableRow>
                  ))}
                  {apiKeyStats.length === 0 && (
                    <TableRow><TableCell colSpan={3} align="center" sx={{ py: 3 }}>No API key usage data</TableCell></TableRow>
                  )}
                </TableBody>
              </Table>
            </TableContainer>
          )}

          {/* ═══ TAB 4: AI MODELS ═══════════════════════════════════════════ */}
          {tab === 4 && (
            <>
              {/* Add Model Button */}
              <Box display="flex" justifyContent="flex-end" mb={2}>
                <Button variant="contained" startIcon={<AddIcon />}
                  onClick={() => setAddModelOpen(true)}
                  sx={{ borderRadius: 2.5, textTransform: "none", fontWeight: 600,
                    background: G.indigo, boxShadow: S.indigo }}>
                  Add Model
                </Button>
              </Box>
              {(() => {
                const grouped = {};
                models.forEach(m => {
                  if (!grouped[m.provider]) grouped[m.provider] = [];
                  grouped[m.provider].push(m);
                });
                const PROVIDER_META = {
                  openai: { label: "OpenAI", color: "#10a37f", category: "Cloud" },
                  google: { label: "Google Gemini", color: "#4285F4", category: "Cloud" },
                  anthropic: { label: "Anthropic Claude", color: "#d4a574", category: "Cloud" },
                  qwen: { label: "Alibaba Qwen", color: "#FF6A00", category: "Cloud" },
                  ollama: { label: "Ollama", color: "#ffffff", category: "Local" },
                  huggingface: { label: "HuggingFace TGI", color: "#FFD21E", category: "Local" },
                  vllm: { label: "vLLM", color: "#7C3AED", category: "Local" },
                  lmstudio: { label: "LM Studio", color: "#22D3EE", category: "Local" },
                  custom: { label: "Custom", color: "#94A3B8", category: "Cloud" },
                };
                const providerOrder = ["openai", "google", "anthropic", "qwen", "ollama", "huggingface", "vllm", "lmstudio", "custom"];
                const sortedProviders = Object.keys(grouped).sort(
                  (a, b) => (providerOrder.indexOf(a) === -1 ? 99 : providerOrder.indexOf(a))
                         - (providerOrder.indexOf(b) === -1 ? 99 : providerOrder.indexOf(b))
                );

                return sortedProviders.map(provider => {
                  const meta = PROVIDER_META[provider] || { label: provider, color: "#94A3B8", category: "Other" };
                  const provModels = grouped[provider];
                  const activeCount = provModels.filter(m => m.is_active).length;

                  return (
                    <Card key={provider} sx={{ mb: 3, overflow: "visible" }}>
                      <Box mx={2} mt={-3} py={2} px={3} borderRadius={3} display="flex" alignItems="center" justifyContent="space-between"
                        sx={{ background: meta.category === "Local"
                          ? "linear-gradient(135deg, #1E293B, #334155)"
                          : G.indigo,
                          boxShadow: "0 10px 20px -5px rgba(0,0,0,.2)" }}>
                        <Box display="flex" alignItems="center" gap={1.5}>
                          {meta.category === "Local"
                            ? <ComputerIcon sx={{ color: "#fff", fontSize: 22 }} />
                            : <CloudIcon sx={{ color: "#fff", fontSize: 22 }} />}
                          <Typography variant="h6" color="#fff" fontWeight="bold">{meta.label}</Typography>
                          <Chip label={meta.category} size="small"
                            sx={{ ml: 1, bgcolor: "rgba(255,255,255,.15)", color: "#fff", fontWeight: 600, fontSize: 11 }} />
                        </Box>
                        <Typography variant="body2" color="rgba(255,255,255,.75)">
                          {activeCount}/{provModels.length} active
                        </Typography>
                      </Box>

                      <Box pt={2} px={0}>
                        <Table size="small">
                          <TableHead>
                            <TableRow>
                              {["Active", "Model ID", "Display Name", "Vision", "Context", "Description"].map(h => (
                                <TableCell key={h} sx={{ fontWeight: 700, color: "text.secondary", fontSize: 11,
                                  textTransform: "uppercase", letterSpacing: .5, borderBottom: "none", py: 1.5, px: 2 }}>{h}</TableCell>
                              ))}
                            </TableRow>
                          </TableHead>
                          <TableBody>
                            {provModels.map(m => (
                              <TableRow key={m.model_id} hover sx={{ opacity: m.is_active ? 1 : 0.5, transition: "opacity .2s" }}>
                                <TableCell sx={{ py: 1, px: 2 }}>
                                  <Switch
                                    checked={m.is_active}
                                    onChange={() => handleModelToggle(m.model_id, m.is_active)}
                                    size="small"
                                    color="success"
                                  />
                                </TableCell>
                                <TableCell sx={{ py: 1, px: 2 }}>
                                  <Typography variant="body2" fontWeight={600}
                                    sx={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 12 }}>
                                    {m.model_id}
                                  </Typography>
                                </TableCell>
                                <TableCell sx={{ py: 1, px: 2 }}>
                                  <Typography variant="body2">{m.name}</Typography>
                                </TableCell>
                                <TableCell sx={{ py: 1, px: 2 }}>
                                  {m.is_vision && (
                                    <Chip icon={<VisibilityIcon sx={{ fontSize: 14 }} />}
                                      label="Vision" size="small" variant="outlined" color="info"
                                      sx={{ fontSize: 11 }} />
                                  )}
                                </TableCell>
                                <TableCell sx={{ py: 1, px: 2 }}>
                                  <Typography variant="caption" color="text.secondary">
                                    {m.context_window >= 1000000
                                      ? `${(m.context_window / 1000000).toFixed(0)}M`
                                      : m.context_window >= 1000
                                        ? `${(m.context_window / 1000).toFixed(0)}K`
                                        : m.context_window}
                                  </Typography>
                                </TableCell>
                                <TableCell sx={{ py: 1, px: 2, maxWidth: 280 }}>
                                  <Typography variant="caption" color="text.secondary" noWrap>
                                    {m.description || "—"}
                                  </Typography>
                                </TableCell>
                              </TableRow>
                            ))}
                          </TableBody>
                        </Table>
                      </Box>
                    </Card>
                  );
                });
              })()}

              {models.length === 0 && (
                <Box textAlign="center" py={5}>
                  <MemoryIcon sx={{ fontSize: 48, color: "text.secondary", mb: 1 }} />
                  <Typography color="text.secondary">No models found</Typography>
                </Box>
              )}
            </>
          )}
        </>
      )}

      {/* Role Dialog */}
      <Dialog open={roleOpen} onClose={() => setRoleOpen(false)}>
        <DialogTitle>Change Role</DialogTitle>
        <DialogContent sx={{ minWidth: 300, pt: 2 }}>
          <Typography variant="body2" mb={2}>Updating <strong>{editUser?.username}</strong></Typography>
          <FormControl fullWidth size="small">
            <InputLabel>Role</InputLabel>
            <Select value={newRole} label="Role" onChange={(e) => setNewRole(e.target.value)}>
              <MenuItem value="user">User</MenuItem>
              <MenuItem value="admin">Admin</MenuItem>
              <MenuItem value="superadmin">Super Admin</MenuItem>
            </Select>
          </FormControl>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRoleOpen(false)}>Cancel</Button>
          <Button onClick={handleRoleChange} variant="contained">Save</Button>
        </DialogActions>
      </Dialog>

      {/* Add Model Dialog */}
      <Dialog open={addModelOpen} onClose={() => setAddModelOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle sx={{ fontWeight: 700 }}>Add New AI Model</DialogTitle>
        <DialogContent sx={{ pt: 2, display: "flex", flexDirection: "column", gap: 2 }}>
          {addModelError && <Alert severity="error" sx={{ borderRadius: 2 }}>{addModelError}</Alert>}
          <TextField label="Model ID" required size="small" placeholder="e.g. gpt-4o-mini"
            value={newModel.model_id} onChange={e => setNewModel(p => ({ ...p, model_id: e.target.value }))} sx={{ mt: 1 }} />
          <TextField label="Display Name" required size="small" placeholder="e.g. GPT-4o Mini"
            value={newModel.name} onChange={e => setNewModel(p => ({ ...p, name: e.target.value }))} />
          <FormControl size="small">
            <InputLabel>Provider</InputLabel>
            <Select value={newModel.provider} label="Provider"
              onChange={e => setNewModel(p => ({ ...p, provider: e.target.value }))}>
              <MenuItem value="openai">OpenAI</MenuItem>
              <MenuItem value="google">Google Gemini</MenuItem>
              <MenuItem value="anthropic">Anthropic Claude</MenuItem>
              <MenuItem value="qwen">Alibaba Qwen</MenuItem>
              <MenuItem value="ollama">Ollama (Local)</MenuItem>
              <MenuItem value="huggingface">HuggingFace TGI</MenuItem>
              <MenuItem value="vllm">vLLM</MenuItem>
              <MenuItem value="lmstudio">LM Studio</MenuItem>
              <MenuItem value="custom">Custom</MenuItem>
            </Select>
          </FormControl>
          <TextField label="Description" size="small" multiline rows={2}
            value={newModel.description} onChange={e => setNewModel(p => ({ ...p, description: e.target.value }))} />
          <TextField label="Context Window" size="small" type="number"
            value={newModel.context_window} onChange={e => setNewModel(p => ({ ...p, context_window: parseInt(e.target.value) || 4096 }))} />
          <Box display="flex" gap={3}>
            <FormControlLabel control={
              <Checkbox checked={newModel.is_chat} onChange={e => setNewModel(p => ({ ...p, is_chat: e.target.checked }))} size="small" />
            } label="Chat" />
            <FormControlLabel control={
              <Checkbox checked={newModel.is_vision} onChange={e => setNewModel(p => ({ ...p, is_vision: e.target.checked }))} size="small" />
            } label="Vision" />
          </Box>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setAddModelOpen(false)}>Cancel</Button>
          <Button onClick={handleAddModel} variant="contained"
            sx={{ borderRadius: 2, textTransform: "none", background: G.indigo }}>Create Model</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
