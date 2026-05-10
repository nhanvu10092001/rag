import { useState, useRef, useCallback } from "react";
import { Outlet, useNavigate, useLocation, NavLink } from "react-router-dom";
import {
  Box, Drawer, List, ListItem, ListItemButton, ListItemIcon, ListItemText,
  AppBar, Toolbar, Typography, IconButton, Avatar, Menu, MenuItem,
  Divider, useMediaQuery, useTheme, Breadcrumbs, InputBase, Badge, Tooltip,
} from "@mui/material";
import DashboardIcon from "@mui/icons-material/Dashboard";
import PeopleIcon from "@mui/icons-material/People";
import PersonIcon from "@mui/icons-material/Person";
import SmartToyIcon from "@mui/icons-material/SmartToy";
import ImageIcon from "@mui/icons-material/Image";
import AdminPanelSettingsIcon from "@mui/icons-material/AdminPanelSettings";
import MenuIcon from "@mui/icons-material/Menu";
import LogoutIcon from "@mui/icons-material/Logout";
import SearchIcon from "@mui/icons-material/Search";
import NotificationsIcon from "@mui/icons-material/Notifications";
import SettingsIcon from "@mui/icons-material/Settings";
import HomeIcon from "@mui/icons-material/Home";
import { useAuth } from "../../context/AuthContext";

const DRAWER_WIDTH = 274;
const HOVER_EDGE = 16; // px from the left edge to trigger sidebar open

const menuItems = [
  { text: "Dashboard", icon: <DashboardIcon />, path: "/dashboard", key: "dashboard" },
  { text: "Accounts", icon: <PeopleIcon />, path: "/accounts", key: "accounts" },
  { text: "Profile", icon: <PersonIcon />, path: "/profile", key: "profile" },
  { type: "divider" },
  { text: "Chatbot App", icon: <SmartToyIcon />, path: "/chatbot", key: "chatbot" },
  { text: "Image App", icon: <ImageIcon />, path: "/image", key: "image" },
  { type: "divider", adminOnly: true },
  { text: "Admin Panel", icon: <AdminPanelSettingsIcon />, path: "/admin", key: "admin", adminOnly: true },
];

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down("xl"));
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [anchorEl, setAnchorEl] = useState(null);
  const closeTimerRef = useRef(null);

  const currentPage = menuItems.find((i) => location.pathname.startsWith(i.path))?.text || "Dashboard";
  const isChatbot = location.pathname.startsWith("/chatbot");

  // Clear any pending close timer
  const cancelClose = useCallback(() => {
    if (closeTimerRef.current) {
      clearTimeout(closeTimerRef.current);
      closeTimerRef.current = null;
    }
  }, []);

  // Schedule closing the sidebar with a small delay
  const scheduleClose = useCallback(() => {
    cancelClose();
    closeTimerRef.current = setTimeout(() => {
      setSidebarOpen(false);
    }, 300);
  }, [cancelClose]);

  const handleDrawerMouseEnter = () => {
    cancelClose();
    setSidebarOpen(true);
  };

  const handleDrawerMouseLeave = () => {
    scheduleClose();
  };

  const drawerContent = (
    <Box
      sx={{
        height: "100%", display: "flex", flexDirection: "column",
        background: "linear-gradient(145deg, #111827 0%, #0B0F19 100%)",
        color: "#fff",
      }}
      onMouseEnter={handleDrawerMouseEnter}
      onMouseLeave={handleDrawerMouseLeave}
    >
      {/* Brand */}
      <Box sx={{ pt: 3, pb: 1, px: 4, textAlign: "center" }}>
        <Box component={NavLink} to="/" sx={{ display: "flex", alignItems: "center", textDecoration: "none", gap: 1.5 }}>
          <Box sx={{ width: 34, height: 34, borderRadius: "8px",
            background: "linear-gradient(135deg, #6366F1 0%, #4F46E5 100%)",
            boxShadow: "0 4px 10px rgba(79, 70, 229, 0.4)",
            display: "flex", alignItems: "center", justifyContent: "center" }}>
            <Typography sx={{ color: "#fff", fontWeight: 800, fontSize: 16 }}>F</Typography>
          </Box>
          <Typography variant="h6" fontWeight="700" color="#fff" sx={{ letterSpacing: 0.5 }}>
            
          </Typography>
        </Box>
      </Box>

      <Divider light sx={{ background: "rgba(255,255,255,.08)", mx: 2, my: 1.5 }} />

      {/* Nav Items */}
      <List sx={{ flex: 1, px: 2, py: 1 }}>
        {menuItems.map((item, idx) => {
          // If this item is specifically for admin, hide if user is not admin
          if (item.adminOnly && !user?.is_superuser && user?.role !== "admin" && user?.role !== "superadmin") {
            return null;
          }

          if (item.type === "divider") {
            return <Divider key={`divider-${idx}`} light sx={{ background: "rgba(255,255,255,.08)", my: 1.5, mx: 1 }} />;
          }
          const isActive = location.pathname.startsWith(item.path);
          return (
            <ListItem key={item.key} disablePadding sx={{ mb: 0.8 }}>
              <ListItemButton
                component={NavLink} to={item.path}
                onClick={() => setSidebarOpen(false)}
                sx={{
                  borderRadius: 2.5, py: 1.2, px: 2,
                  transition: "all 0.2s ease-in-out",
                  ...(isActive
                    ? {
                        background: "linear-gradient(135deg, #4F46E5, #7C3AED)",
                        boxShadow: "0 4px 14px 0 rgba(124, 58, 237, 0.39)",
                        "&:hover": { background: "linear-gradient(135deg, #4338CA, #6D28D9)" },
                      }
                    : {
                        "&:hover": { background: "rgba(255,255,255,.05)", transform: "translateX(4px)" },
                      }),
                }}
              >
                <ListItemIcon sx={{ minWidth: 36, color: isActive ? "#fff" : "rgba(255,255,255,0.7)" }}>{item.icon}</ListItemIcon>
                <ListItemText primary={item.text}
                  primaryTypographyProps={{ fontSize: 14, fontWeight: isActive ? 600 : 500, color: isActive ? "#fff" : "rgba(255,255,255,0.7)" }} />
              </ListItemButton>
            </ListItem>
          );
        })}
      </List>
    </Box>
  );

  return (
    <Box sx={{ display: "flex", height: "100vh", bgcolor: "background.default", overflow: "hidden" }}>
      {/* Invisible hover trigger zone at the left edge */}
      {!sidebarOpen && (
        <Box
          onMouseEnter={handleDrawerMouseEnter}
          sx={{
            position: "fixed", left: 0, top: 0, width: HOVER_EDGE, height: "100vh",
            zIndex: 1300, cursor: "pointer",
          }}
        />
      )}

      {/* Sidebar - overlay drawer */}
      <Drawer
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        variant="temporary"
        ModalProps={{
          keepMounted: true,
          slotProps: { backdrop: { sx: { backgroundColor: "transparent" } } },
        }}
        sx={{
          "& .MuiDrawer-paper": {
            width: DRAWER_WIDTH,
            border: "none",
            bgcolor: "transparent",
            ...(isMobile ? {
              bgcolor: "#111827",
            } : {
              m: 2,
              borderRadius: 4,
              height: "calc(100vh - 32px)",
              boxShadow: "0 20px 40px -10px rgba(0,0,0,.5)",
              border: "1px solid rgba(255,255,255,0.05)",
            }),
          },
        }}
      >
        {drawerContent}
      </Drawer>

      {/* Main content */}
      <Box sx={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0, minHeight: 0, transition: "margin 0.3s ease" }}>
        {/* Navbar */}
        <AppBar position="sticky" elevation={0}
          sx={{
            background: theme.palette.mode === "dark" ? "rgba(17, 24, 39, 0.7)" : "rgba(255, 255, 255, 0.7)", 
            backdropFilter: "saturate(200%) blur(20px)",
            border: `1px solid ${theme.palette.mode === "dark" ? "rgba(255,255,255,0.05)" : "rgba(255,255,255,0.4)"}`,
            boxShadow: theme.palette.mode === "dark" ? "0 4px 20px rgba(0,0,0,0.3)" : "0 4px 20px rgba(0,0,0,0.05)", 
            borderRadius: 4, mx: isMobile ? 1 : 3, mt: 2, px: 2,
            position: "relative",
          }}>
          <Toolbar sx={{ justifyContent: "space-between", minHeight: "64px !important" }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <Tooltip title="Menu">
                <IconButton onClick={() => setSidebarOpen(true)} size="small" sx={{ mr: 1, color: "text.primary" }}>
                  <MenuIcon />
                </IconButton>
              </Tooltip>
              <Box>
                <Breadcrumbs sx={{ "& .MuiBreadcrumbs-separator": { mx: 0.5, color: "text.secondary" } }}>
                  <Typography component={NavLink} to="/dashboard"
                    sx={{ display: "flex", alignItems: "center", color: "text.secondary", textDecoration: "none", fontSize: 13, transition: "color 0.2s", "&:hover": { color: "primary.main" } }}>
                    <HomeIcon sx={{ fontSize: 16, mr: 0.5 }} />
                  </Typography>
                  <Typography variant="body2" color="text.primary" fontWeight={600} sx={{ fontSize: 13 }}>
                    {currentPage}
                  </Typography>
                </Breadcrumbs>
                <Typography variant="h6" color="text.primary" fontWeight="bold" sx={{ fontSize: 18, mt: 0.2 }}>
                  {currentPage}
                </Typography>
              </Box>
            </Box>

            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <Box sx={{
                display: "flex", alignItems: "center", 
                border: `1px solid ${theme.palette.divider}`,
                bgcolor: theme.palette.mode === "dark" ? "rgba(0,0,0,0.2)" : "rgba(255,255,255,0.5)",
                borderRadius: 3, px: 2, py: 0.5, mr: 1,
                transition: "all 0.2s",
                "&:focus-within": { borderColor: "primary.main", boxShadow: "0 0 0 2px rgba(79,70,229,0.2)" }
              }}>
                <SearchIcon sx={{ fontSize: 18, color: "text.secondary", mr: 1 }} />
                <InputBase placeholder="Search here" sx={{ fontSize: 14, color: "text.primary", width: 160 }} />
              </Box>
              <IconButton size="small" onClick={(e) => setAnchorEl(e.currentTarget)} sx={{ color: "text.secondary" }}>
                <Avatar sx={{ width: 32, height: 32, bgcolor: theme.palette.mode === "dark" ? "#1F2937" : "#F3F4F6", color: "text.primary" }}>
                  <PersonIcon sx={{ fontSize: 18 }} />
                </Avatar>
              </IconButton>
              <IconButton size="small" sx={{ color: "text.secondary" }}>
                <SettingsIcon sx={{ fontSize: 20 }} />
              </IconButton>
              <IconButton size="small" sx={{ color: "text.secondary" }}>
                <Badge badgeContent={1} color="error" sx={{ "& .MuiBadge-badge": { fontSize: 9, height: 16, minWidth: 16 } }}>
                  <NotificationsIcon sx={{ fontSize: 20 }} />
                </Badge>
              </IconButton>
            </Box>

            <Menu anchorEl={anchorEl} open={Boolean(anchorEl)} onClose={() => setAnchorEl(null)}
              transformOrigin={{ vertical: "top", horizontal: "right" }}
              anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
              PaperProps={{ sx: { borderRadius: 3, minWidth: 200, mt: 1, boxShadow: "0 10px 40px rgba(0,0,0,0.2)" } }}>
              <Box px={2} py={1.5}>
                <Typography variant="body2" fontWeight={600}>{user?.username}</Typography>
                <Typography variant="caption" color="text.secondary">{user?.email}</Typography>
              </Box>
              <Divider />
              <MenuItem onClick={() => { setAnchorEl(null); navigate("/profile"); }} sx={{ py: 1.2 }}>
                <PersonIcon sx={{ mr: 1.5, fontSize: 18, color: "text.secondary" }} /> Profile
              </MenuItem>
              <MenuItem onClick={() => { setAnchorEl(null); logout(); navigate("/sign-in"); }} sx={{ py: 1.2 }}>
                <LogoutIcon sx={{ mr: 1.5, fontSize: 18, color: "text.secondary" }} /> Logout
              </MenuItem>
            </Menu>
          </Toolbar>
        </AppBar>

        {/* Page Content */}
        <Box sx={{ flex: 1, p: isChatbot ? 1 : 3, pt: isChatbot ? 1 : 3, display: "flex", flexDirection: "column", minHeight: 0, overflow: "hidden" }}>
          <Outlet />
        </Box>

        {/* Footer */}
        {!isChatbot && (
          <Box sx={{ py: 2, px: 3, textAlign: "center" }}>
            <Typography variant="caption" color="text.secondary" fontWeight={500}>
              © {new Date().getFullYear()}  — Made with ❤️
            </Typography>
          </Box>
        )}
      </Box>
    </Box>
  );
}
