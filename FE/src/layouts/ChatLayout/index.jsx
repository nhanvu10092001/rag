import { Outlet, useNavigate } from "react-router-dom";
import { Box, IconButton, Typography, Tooltip, Avatar, useTheme } from "@mui/material";
import DashboardIcon from "@mui/icons-material/Dashboard";
import SmartToyIcon from "@mui/icons-material/SmartToy";
import { useAuth } from "../../context/AuthContext";

/**
 * ChatLayout — Full-viewport layout for the chatbot page.
 * No sidebar, no dashboard nav — maximises screen real estate for chat.
 */
export default function ChatLayout() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const theme = useTheme();

  return (
    <Box sx={{
      height: "100vh", width: "100vw",
      display: "flex", flexDirection: "column",
      bgcolor: "background.default",
      overflow: "hidden",
    }}>
      {/* ─── Top navigation bar ─── */}
      <Box sx={{
        height: 56, flexShrink: 0,
        display: "flex", alignItems: "center",
        px: 2, gap: 1.5,
        background: theme.palette.mode === "dark" ? "rgba(17, 24, 39, 0.8)" : "rgba(255, 255, 255, 0.8)",
        backdropFilter: "saturate(200%) blur(20px)",
        borderBottom: `1px solid ${theme.palette.divider}`,
        boxShadow: "0 4px 20px rgba(0,0,0,0.05)",
        zIndex: 10,
      }}>
        {/* Logo / Brand */}
        <Box display="flex" alignItems="center" gap={1}>
          <Box sx={{ width: 32, height: 32, borderRadius: "8px",
            background: "linear-gradient(135deg, #6366F1 0%, #4F46E5 100%)",
            boxShadow: "0 4px 10px rgba(79, 70, 229, 0.4)",
            display: "flex", alignItems: "center", justifyContent: "center" }}>
            <Typography sx={{ color: "#fff", fontWeight: 800, fontSize: 16 }}>F</Typography>
          </Box>
          <Typography
            variant="subtitle1"
            fontWeight={700}
            sx={{
              background: "linear-gradient(135deg, #6366F1, #8B5CF6)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
              letterSpacing: "-0.01em",
              fontSize: 18,
            }}
          >
             Chat
          </Typography>
        </Box>

        <Box flex={1} />

        {/* Back to Dashboard */}
        <Tooltip title="Back to Dashboard">
          <IconButton
            onClick={() => navigate("/dashboard")}
            size="small"
            sx={{
              color: "text.secondary",
              transition: "all 0.2s",
              "&:hover": { bgcolor: "rgba(99,102,241,0.1)", color: "primary.main", transform: "scale(1.05)" },
            }}
          >
            <DashboardIcon sx={{ fontSize: 20 }} />
          </IconButton>
        </Tooltip>

        {/* User avatar */}
        <Tooltip title={user?.full_name || user?.username || "Profile"}>
          <Avatar
            onClick={() => navigate("/profile")}
            sx={{
              width: 34, height: 34, fontSize: 13, fontWeight: 700,
              cursor: "pointer",
              background: "linear-gradient(135deg, #4F46E5, #7C3AED)",
              color: "#fff",
              transition: "box-shadow 0.2s, transform 0.2s",
              "&:hover": { boxShadow: "0 4px 12px rgba(79,70,229,0.4)", transform: "scale(1.05)" },
            }}
          >
            {user?.username?.[0]?.toUpperCase()}
          </Avatar>
        </Tooltip>
      </Box>

      {/* ─── Chat content area ─── */}
      <Box sx={{ flex: 1, display: "flex", overflow: "hidden", p: 1.5, gap: 1.5 }}>
        <Outlet />
      </Box>
    </Box>
  );
}
