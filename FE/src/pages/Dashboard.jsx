import { useState, useEffect } from "react";
import { Box, Grid, Card, Typography, Divider, useTheme } from "@mui/material";
import PersonIcon from "@mui/icons-material/Person";
import SecurityIcon from "@mui/icons-material/Security";
import PeopleIcon from "@mui/icons-material/People";
import AccessTimeIcon from "@mui/icons-material/AccessTime";
import { useAuth } from "../context/AuthContext";
import { authApi } from "../api/authApi";

function StatCard({ color, icon, title, count, percentage }) {
  const theme = useTheme();
  
  const gradients = {
    dark: "linear-gradient(135deg, #1F2937 0%, #111827 100%)",
    info: "linear-gradient(135deg, #3B82F6 0%, #2563EB 100%)",
    success: "linear-gradient(135deg, #10B981 0%, #059669 100%)",
    primary: "linear-gradient(135deg, #6366F1 0%, #4F46E5 100%)",
    warning: "linear-gradient(135deg, #F59E0B 0%, #D97706 100%)",
  };

  const shadowColor = {
    dark: "rgba(17, 24, 39, 0.4)",
    info: "rgba(37, 99, 235, 0.4)",
    success: "rgba(5, 150, 105, 0.4)",
    primary: "rgba(79, 70, 229, 0.4)",
    warning: "rgba(217, 119, 6, 0.4)",
  };

  return (
    <Card className="animate-fade-in-up" sx={{ overflow: "visible", height: "100%", display: "flex", flexDirection: "column" }}>
      <Box display="flex" justifyContent="space-between" pt={1} px={2}>
        <Box sx={{
          background: gradients[color] || gradients.primary,
          boxShadow: `0 8px 16px -4px ${shadowColor[color] || shadowColor.primary}`,
          borderRadius: 3, display: "flex", justifyContent: "center", alignItems: "center",
          width: 64, height: 64, mt: -3,
          transition: "transform 0.3s ease",
          ".MuiCard-root:hover &": { transform: "scale(1.1) translateY(-4px)" }
        }}>
          {icon}
        </Box>
        <Box textAlign="right" lineHeight={1.25} pt={1}>
          <Typography variant="body2" fontWeight="500" color="text.secondary">
            {title}
          </Typography>
          <Typography variant="h4" fontWeight="bold" mt={0.5}>{count}</Typography>
        </Box>
      </Box>
      <Divider sx={{ mt: 2, mb: 1, mx: 2, borderColor: theme.palette.divider }} />
      <Box pb={2} px={2} mt="auto">
        <Typography component="p" variant="body2" color="text.secondary" display="flex" alignItems="center">
          <Typography component="span" variant="body2" fontWeight="600" color={percentage.color}>
            {percentage.amount}
          </Typography>
          &nbsp;{percentage.label}
        </Typography>
      </Box>
    </Card>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const theme = useTheme();
  const [totalAccounts, setTotalAccounts] = useState(0);

  useEffect(() => {
    authApi.listAccounts().then((res) => setTotalAccounts(res.data.length)).catch(() => {});
  }, []);

  return (
    <Box py={3} sx={{ animation: "fadeInUp 0.5s ease-out" }}>
      {/* Stat Cards */}
      <Grid container spacing={4} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} lg={3}>
          <StatCard color="dark"
            icon={<PersonIcon sx={{ color: "#fff", fontSize: 28 }} />}
            title="Logged in as" count={user?.username || "—"}
            percentage={{ color: "success.main", amount: "", label: `Role: ${user?.is_superuser ? "Admin" : "User"}` }} />
        </Grid>
        <Grid item xs={12} sm={6} lg={3}>
          <StatCard color="primary"
            icon={<PeopleIcon sx={{ color: "#fff", fontSize: 28 }} />}
            title="Total Accounts" count={totalAccounts}
            percentage={{ color: "primary.main", amount: "", label: "All registered accounts" }} />
        </Grid>
        <Grid item xs={12} sm={6} lg={3}>
          <StatCard color="success"
            icon={<SecurityIcon sx={{ color: "#fff", fontSize: 28 }} />}
            title="Status" count={user?.is_active ? "Active" : "Inactive"}
            percentage={{ color: "success.main", amount: "", label: "Account status" }} />
        </Grid>
        <Grid item xs={12} sm={6} lg={3}>
          <StatCard color="info"
            icon={<AccessTimeIcon sx={{ color: "#fff", fontSize: 28 }} />}
            title="Member since"
            count={user?.created_at ? new Date(user.created_at).toLocaleDateString("vi-VN") : "—"}
            percentage={{ color: "text.secondary", amount: "", label: "Join date" }} />
        </Grid>
      </Grid>

      {/* Account Info Table */}
      <Box mt={5}>
        <Card className="animate-slide-in-left" sx={{ overflow: "visible", borderRadius: 4 }}>
          <Box mx={2} mt={-3} py={3} px={3} borderRadius={3}
            sx={{
              background: "linear-gradient(135deg, #6366F1 0%, #4F46E5 100%)",
              boxShadow: "0 10px 20px -5px rgba(79, 70, 229, 0.4)",
              borderRadius: 3,
            }}>
            <Typography variant="h6" color="#fff" fontWeight="bold">
              Account Information
            </Typography>
            <Typography variant="body2" color="rgba(255,255,255,0.8)" mt={0.5}>
              Your current profile details
            </Typography>
          </Box>
          <Box pt={4} pb={3} px={3}>
            <Grid container spacing={3}>
              {[
                ["Username", user?.username],
                ["Email", user?.email],
                ["Full Name", user?.full_name || "—"],
                ["Role", user?.is_superuser ? "Superuser / Admin" : "User"],
                ["Status", user?.is_active ? "✅ Active" : "❌ Inactive"],
                ["Last updated", user?.updated_at ? new Date(user.updated_at).toLocaleString("vi-VN") : "—"],
              ].map(([label, value]) => (
                <Grid item xs={12} sm={6} md={4} key={label}>
                  <Box sx={{ 
                    p: 2, borderRadius: 2, 
                    bgcolor: theme.palette.mode === "dark" ? "rgba(255,255,255,0.03)" : "rgba(0,0,0,0.02)",
                    border: `1px solid ${theme.palette.divider}`
                  }}>
                    <Typography variant="caption" color="text.secondary" fontWeight="bold" textTransform="uppercase" letterSpacing={1}>
                      {label}
                    </Typography>
                    <Typography variant="body1" fontWeight={600} mt={0.5} sx={{ color: theme.palette.text.primary }}>
                      {value}
                    </Typography>
                  </Box>
                </Grid>
              ))}
            </Grid>
          </Box>
        </Card>
      </Box>
    </Box>
  );
}
