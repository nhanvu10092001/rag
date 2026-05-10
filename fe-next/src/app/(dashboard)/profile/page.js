"use client";
import { useState, useEffect } from "react";
import {
  Card, Typography, Box, TextField, Button, Alert, Grid, Avatar, Divider,
  InputAdornment, IconButton, Chip, Collapse,
} from "@mui/material";
import SaveIcon from "@mui/icons-material/Save";
import LockIcon from "@mui/icons-material/Lock";
import KeyIcon from "@mui/icons-material/Key";
import VisibilityIcon from "@mui/icons-material/Visibility";
import VisibilityOffIcon from "@mui/icons-material/VisibilityOff";
import DeleteOutlineIcon from "@mui/icons-material/DeleteOutlined";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import CancelIcon from "@mui/icons-material/Cancel";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import ExpandLessIcon from "@mui/icons-material/ExpandLess";
import { authApi } from "@/api/authApi";
import { useAuth } from "@/context/AuthContext";

// Provider config with colors and icons
const PROVIDER_CONFIG = {
  openai: { name: "OpenAI", color: "#10a37f", gradient: "linear-gradient(195deg, #10a37f, #0d8c6d)", placeholder: "sk-proj-..." },
  google: { name: "Google (Gemini)", color: "#4285F4", gradient: "linear-gradient(195deg, #4285F4, #2b6cb0)", placeholder: "AIza..." },
  anthropic: { name: "Anthropic (Claude)", color: "#d97757", gradient: "linear-gradient(195deg, #d97757, #c05a3c)", placeholder: "sk-ant-..." },
  qwen: { name: "Alibaba (Qwen)", color: "#ff6a00", gradient: "linear-gradient(195deg, #ff6a00, #e05500)", placeholder: "sk-..." },
};

export default function Profile() {
  const { user, fetchUser } = useAuth();
  const [profileForm, setProfileForm] = useState({ email: user?.email || "", full_name: user?.full_name || "" });
  const [passwordForm, setPasswordForm] = useState({ old_password: "", new_password: "" });
  const [profileMsg, setProfileMsg] = useState({ type: "", text: "" });
  const [passwordMsg, setPasswordMsg] = useState({ type: "", text: "" });
  const [loading, setLoading] = useState(false);

  // ── Multi-Provider API Key state ────────────────────────────────────────
  const [apiKeys, setApiKeys] = useState([]);
  const [keyForms, setKeyForms] = useState({});  // { provider: "key_value" }
  const [keyMsgs, setKeyMsgs] = useState({});    // { provider: { type, text } }
  const [showKeys, setShowKeys] = useState({});   // { provider: true/false }
  const [keyLoading, setKeyLoading] = useState({});
  const [expandedProvider, setExpandedProvider] = useState(null);

  useEffect(() => { loadApiKeys(); }, []);

  const loadApiKeys = async () => {
    try {
      const res = await authApi.getApiKeys();
      setApiKeys(res.data.keys || []);
    } catch { /* ignore */ }
  };

  const handleProfileSave = async () => {
    setLoading(true); setProfileMsg({ type: "", text: "" });
    try {
      await authApi.updateAccount(user.id, profileForm);
      await fetchUser();
      setProfileMsg({ type: "success", text: "Profile updated!" });
    } catch (err) {
      setProfileMsg({ type: "error", text: err.response?.data?.detail || "Failed" });
    } finally { setLoading(false); }
  };

  const handlePasswordChange = async () => {
    setLoading(true); setPasswordMsg({ type: "", text: "" });
    try {
      await authApi.changePassword(user.id, passwordForm);
      setPasswordForm({ old_password: "", new_password: "" });
      setPasswordMsg({ type: "success", text: "Password changed!" });
    } catch (err) {
      setPasswordMsg({ type: "error", text: err.response?.data?.detail || "Failed" });
    } finally { setLoading(false); }
  };

  const handleApiKeySave = async (provider) => {
    const key = keyForms[provider];
    if (!key?.trim()) return;
    setKeyLoading((p) => ({ ...p, [provider]: true }));
    setKeyMsgs((p) => ({ ...p, [provider]: { type: "", text: "" } }));
    try {
      await authApi.setApiKey(provider, key.trim());
      setKeyForms((p) => ({ ...p, [provider]: "" }));
      setKeyMsgs((p) => ({ ...p, [provider]: { type: "success", text: "API key saved!" } }));
      await loadApiKeys();
    } catch (err) {
      setKeyMsgs((p) => ({ ...p, [provider]: { type: "error", text: err.response?.data?.detail || "Failed" } }));
    } finally {
      setKeyLoading((p) => ({ ...p, [provider]: false }));
    }
  };

  const handleApiKeyRemove = async (provider) => {
    setKeyLoading((p) => ({ ...p, [provider]: true }));
    setKeyMsgs((p) => ({ ...p, [provider]: { type: "", text: "" } }));
    try {
      await authApi.removeApiKey(provider);
      setKeyMsgs((p) => ({ ...p, [provider]: { type: "success", text: "API key removed." } }));
      await loadApiKeys();
    } catch (err) {
      setKeyMsgs((p) => ({ ...p, [provider]: { type: "error", text: err.response?.data?.detail || "Failed" } }));
    } finally {
      setKeyLoading((p) => ({ ...p, [provider]: false }));
    }
  };

  const activeKeyCount = apiKeys.filter((k) => k.has_key).length;

  return (
    <Box py={3}>
      <Grid container spacing={3}>
        {/* Profile Card */}
        <Grid item xs={12} md={4}>
          <Card sx={{ pt: 6, pb: 3, px: 3, textAlign: "center", position: "relative" }}>
            <Box sx={{ position: "absolute", top: -32, left: "50%", transform: "translateX(-50%)" }}>
              <Avatar sx={{
                width: 72, height: 72, fontSize: 28, fontWeight: 700, border: "3px solid #fff",
                background: "linear-gradient(195deg, #42424a, #191919)",
                boxShadow: "0 4px 20px 0 rgba(0,0,0,.14), 0 7px 10px -5px rgba(64,64,64,.4)",
              }}>
                {user?.username?.[0]?.toUpperCase()}
              </Avatar>
            </Box>
            <Typography variant="h5" fontWeight="bold" mt={2}>{user?.full_name || user?.username}</Typography>
            <Typography variant="button" color="text.secondary" fontWeight="regular">{user?.email}</Typography>
            <Divider sx={{ my: 2 }} />
            <Typography variant="caption" color="text.secondary">
              Member since {user?.created_at ? new Date(user.created_at).toLocaleDateString("vi-VN") : "—"}
            </Typography>
            <Box mt={1}>
              <Typography variant="caption" fontWeight="bold"
                sx={{ color: user?.is_superuser ? "#1A73E8" : "text.secondary" }}>
                {user?.is_superuser ? "⭐ Admin" : "User"}
              </Typography>
            </Box>

            {/* API Keys Summary */}
            <Divider sx={{ my: 2 }} />
            <Box display="flex" alignItems="center" justifyContent="center" gap={1}>
              <KeyIcon sx={{ fontSize: 16, color: activeKeyCount > 0 ? "#4CAF50" : "#bdbdbd" }} />
              <Typography variant="caption" color={activeKeyCount > 0 ? "success.main" : "text.disabled"} fontWeight="medium">
                {activeKeyCount > 0 ? `${activeKeyCount} API key(s) configured` : "No API keys set"}
              </Typography>
            </Box>
            {activeKeyCount > 0 && (
              <Box mt={1} display="flex" flexWrap="wrap" justifyContent="center" gap={0.5}>
                {apiKeys.filter((k) => k.has_key).map((k) => (
                  <Chip
                    key={k.provider}
                    label={PROVIDER_CONFIG[k.provider]?.name || k.provider}
                    size="small"
                    sx={{
                      fontSize: 10, height: 22,
                      bgcolor: `${PROVIDER_CONFIG[k.provider]?.color || "#666"}18`,
                      color: PROVIDER_CONFIG[k.provider]?.color || "#666",
                      fontWeight: 600,
                    }}
                  />
                ))}
              </Box>
            )}
          </Card>
        </Grid>

        <Grid item xs={12} md={8}>
          {/* Edit Profile */}
          <Card sx={{ mb: 3 }}>
            <Box mx={2} mt={-4} py={4} px={2} borderRadius={3}
              sx={{
                background: "linear-gradient(195deg, #49a3f1, #1A73E8)",
                boxShadow: "0 4px 20px 0 rgba(0,0,0,.14), 0 7px 10px -5px rgba(26,115,232,.4)",
                borderRadius: 3,
              }}>
              <Typography variant="h6" color="#fff" fontWeight="medium">Edit Profile</Typography>
            </Box>
            <Box p={3}>
              {profileMsg.text && <Alert severity={profileMsg.type} sx={{ mb: 2, borderRadius: 2 }}>{profileMsg.text}</Alert>}
              <TextField label="Email" fullWidth sx={{ mb: 2 }}
                value={profileForm.email} onChange={(e) => setProfileForm({ ...profileForm, email: e.target.value })} />
              <TextField label="Full Name" fullWidth sx={{ mb: 3 }}
                value={profileForm.full_name} onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })} />
              <Button onClick={handleProfileSave} startIcon={<SaveIcon />} disabled={loading}
                sx={{
                  color: "#fff", fontWeight: 600, px: 3, borderRadius: 2,
                  background: "linear-gradient(195deg, #49a3f1, #1A73E8)",
                  boxShadow: "0 3px 3px 0 rgba(26,115,232,.15), 0 3px 1px -2px rgba(26,115,232,.2), 0 1px 5px 0 rgba(26,115,232,.15)",
                  "&:hover": { background: "linear-gradient(195deg, #1A73E8, #115293)" },
                }}>
                Save Changes
              </Button>
            </Box>
          </Card>

          {/* ── Multi-Provider API Keys ────────────────────────────────── */}
          <Card sx={{ mb: 3 }}>
            <Box mx={2} mt={-4} py={4} px={2} borderRadius={3}
              sx={{
                background: "linear-gradient(195deg, #66BB6A, #43A047)",
                boxShadow: "0 4px 20px 0 rgba(0,0,0,.14), 0 7px 10px -5px rgba(76,175,80,.4)",
                borderRadius: 3,
                display: "flex", alignItems: "center", gap: 1,
              }}>
              <KeyIcon sx={{ color: "#fff", fontSize: 20 }} />
              <Typography variant="h6" color="#fff" fontWeight="medium">API Keys</Typography>
              <Typography variant="caption" sx={{ color: "rgba(255,255,255,.7)", ml: 1 }}>
                Configure your API keys per provider
              </Typography>
            </Box>
            <Box p={3}>
              {apiKeys.map((keyInfo) => {
                const provider = keyInfo.provider;
                const cfg = PROVIDER_CONFIG[provider] || { name: provider, color: "#666", gradient: "linear-gradient(195deg, #666, #444)", placeholder: "sk-..." };
                const isExpanded = expandedProvider === provider;
                const msg = keyMsgs[provider];
                const isLoading = keyLoading[provider];

                return (
                  <Box key={provider} sx={{
                    mb: 1.5, border: "1px solid", borderRadius: 3, overflow: "hidden",
                    borderColor: keyInfo.has_key ? `${cfg.color}40` : "divider",
                    transition: "all 0.2s ease",
                  }}>
                    {/* Provider header row */}
                    <Box
                      onClick={() => setExpandedProvider(isExpanded ? null : provider)}
                      sx={{
                        px: 2.5, py: 1.5, display: "flex", alignItems: "center", gap: 1.5,
                        cursor: "pointer", "&:hover": { bgcolor: "action.hover" },
                        transition: "background 0.15s ease",
                      }}
                    >
                      <Box sx={{
                        width: 8, height: 8, borderRadius: "50%",
                        bgcolor: keyInfo.has_key ? cfg.color : "#e0e0e0",
                        boxShadow: keyInfo.has_key ? `0 0 6px ${cfg.color}60` : "none",
                        flexShrink: 0,
                      }} />
                      <Typography variant="body2" fontWeight={600} sx={{ flex: 1, color: "text.primary" }}>
                        {cfg.name}
                      </Typography>
                      {keyInfo.has_key ? (
                        <Chip
                          icon={<CheckCircleIcon sx={{ fontSize: "14px !important", color: `${cfg.color} !important` }} />}
                          label={keyInfo.masked_key || "Active"}
                          size="small"
                          sx={{
                            fontSize: 11, height: 24, fontFamily: "monospace",
                            bgcolor: `${cfg.color}12`, color: cfg.color,
                            borderColor: `${cfg.color}30`, fontWeight: 500,
                          }}
                          variant="outlined"
                        />
                      ) : (
                        <Chip
                          icon={<CancelIcon sx={{ fontSize: "14px !important" }} />}
                          label="Not set"
                          size="small"
                          sx={{ fontSize: 11, height: 24, color: "text.disabled" }}
                        />
                      )}
                      {isExpanded ? <ExpandLessIcon sx={{ fontSize: 18, color: "text.secondary" }} /> : <ExpandMoreIcon sx={{ fontSize: 18, color: "text.secondary" }} />}
                    </Box>

                    {/* Expandable form */}
                    <Collapse in={isExpanded}>
                      <Box sx={{ px: 2.5, pb: 2, pt: 0.5 }}>
                        {msg?.text && <Alert severity={msg.type} sx={{ mb: 1.5, borderRadius: 2, py: 0 }} onClose={() => setKeyMsgs((p) => ({ ...p, [provider]: { type: "", text: "" } }))}>{msg.text}</Alert>}

                        <TextField
                          label={keyInfo.has_key ? "New API Key (leave blank to keep current)" : `Enter your ${cfg.name} API key`}
                          fullWidth
                          size="small"
                          type={showKeys[provider] ? "text" : "password"}
                          value={keyForms[provider] || ""}
                          onChange={(e) => setKeyForms((p) => ({ ...p, [provider]: e.target.value }))}
                          placeholder={cfg.placeholder}
                          sx={{ mb: 1.5 }}
                          InputProps={{
                            endAdornment: (
                              <InputAdornment position="end">
                                <IconButton size="small" onClick={() => setShowKeys((p) => ({ ...p, [provider]: !p[provider] }))} edge="end">
                                  {showKeys[provider] ? <VisibilityOffIcon sx={{ fontSize: 18 }} /> : <VisibilityIcon sx={{ fontSize: 18 }} />}
                                </IconButton>
                              </InputAdornment>
                            ),
                          }}
                        />

                        <Box display="flex" gap={1}>
                          <Button
                            onClick={() => handleApiKeySave(provider)}
                            startIcon={<SaveIcon sx={{ fontSize: 16 }} />}
                            disabled={isLoading || !keyForms[provider]?.trim()}
                            size="small"
                            sx={{
                              color: "#fff", fontWeight: 600, px: 2, borderRadius: 2, fontSize: 12,
                              background: cfg.gradient,
                              "&:hover": { filter: "brightness(0.9)" },
                              "&.Mui-disabled": { background: "#e0e0e0", color: "#999" },
                            }}
                          >
                            Save Key
                          </Button>
                          {keyInfo.has_key && (
                            <Button
                              onClick={() => handleApiKeyRemove(provider)}
                              startIcon={<DeleteOutlineIcon sx={{ fontSize: 16 }} />}
                              disabled={isLoading}
                              size="small"
                              variant="outlined"
                              color="error"
                              sx={{ borderRadius: 2, fontWeight: 600, fontSize: 12 }}
                            >
                              Remove
                            </Button>
                          )}
                        </Box>
                      </Box>
                    </Collapse>
                  </Box>
                );
              })}
            </Box>
          </Card>

          {/* Change Password */}
          <Card>
            <Box mx={2} mt={-4} py={4} px={2} borderRadius={3}
              sx={{
                background: "linear-gradient(195deg, #FFA726, #FB8C00)",
                boxShadow: "0 4px 20px 0 rgba(0,0,0,.14), 0 7px 10px -5px rgba(255,152,0,.4)",
                borderRadius: 3,
              }}>
              <Typography variant="h6" color="#fff" fontWeight="medium">Change Password</Typography>
            </Box>
            <Box p={3}>
              {passwordMsg.text && <Alert severity={passwordMsg.type} sx={{ mb: 2, borderRadius: 2 }}>{passwordMsg.text}</Alert>}
              <TextField label="Current Password" type="password" fullWidth sx={{ mb: 2 }}
                value={passwordForm.old_password}
                onChange={(e) => setPasswordForm({ ...passwordForm, old_password: e.target.value })} />
              <TextField label="New Password" type="password" fullWidth sx={{ mb: 3 }}
                value={passwordForm.new_password}
                onChange={(e) => setPasswordForm({ ...passwordForm, new_password: e.target.value })} />
              <Button onClick={handlePasswordChange} startIcon={<LockIcon />} disabled={loading}
                sx={{
                  color: "#fff", fontWeight: 600, px: 3, borderRadius: 2,
                  background: "linear-gradient(195deg, #FFA726, #FB8C00)",
                  boxShadow: "0 3px 3px 0 rgba(255,152,0,.15), 0 3px 1px -2px rgba(255,152,0,.2), 0 1px 5px 0 rgba(255,152,0,.15)",
                  "&:hover": { background: "linear-gradient(195deg, #FB8C00, #EF6C00)" },
                }}>
                Change Password
              </Button>
            </Box>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}
