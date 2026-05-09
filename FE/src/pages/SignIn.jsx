import { useState } from "react";
import { useNavigate, Link as RouterLink } from "react-router-dom";
import {
  Box, Card, TextField, Typography, Alert, Switch, Grid, Button, useTheme
} from "@mui/material";
import FacebookIcon from "@mui/icons-material/Facebook";
import GitHubIcon from "@mui/icons-material/GitHub";
import GoogleIcon from "@mui/icons-material/Google";
import { useAuth } from "../context/AuthContext";

const bgImage = "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?auto=format&fit=crop&w=1920&q=80";

export default function SignIn() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const theme = useTheme();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(form.username, form.password);
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.detail || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      {/* Full-screen background image with dark gradient overlay */}
      <Box sx={{
        position: "fixed", top: 0, left: 0, width: "100vw", height: "100vh", zIndex: 0,
        backgroundImage: `linear-gradient(rgba(17, 24, 39, 0.7), rgba(17, 24, 39, 0.8)), url(${bgImage})`,
        backgroundSize: "cover", backgroundPosition: "center", backgroundRepeat: "no-repeat",
      }} />

      {/* Centered card */}
      <Box className="animate-fade-in-up" sx={{
        position: "relative", zIndex: 1,
        width: "100%", minHeight: "100vh",
        display: "flex", alignItems: "center", justifyContent: "center",
        px: 2,
      }}>
        <Card 
          className={theme.palette.mode === "dark" ? "glass-effect-dark" : "glass-effect"}
          sx={{
            width: "100%", maxWidth: 440, overflow: "visible",
            borderRadius: 4,
            border: "1px solid rgba(255,255,255,0.1)",
            background: theme.palette.mode === "dark" ? "rgba(17, 24, 39, 0.7)" : "rgba(255, 255, 255, 0.8)",
            backdropFilter: "blur(20px)",
            boxShadow: "0 25px 50px -12px rgba(0, 0, 0, 0.5)",
          }}>
          {/* Floating gradient header */}
          <Box sx={{
            mx: 3, mt: -4, p: 3, mb: 1,
            textAlign: "center", borderRadius: 3,
            background: "linear-gradient(135deg, #4F46E5, #7C3AED)",
            boxShadow: "0 10px 20px -5px rgba(124, 58, 237, 0.5)",
          }}>
            <Typography variant="h4" fontWeight="bold" color="#fff">
              Welcome Back
            </Typography>
            <Typography variant="subtitle2" color="rgba(255,255,255,0.8)" mt={0.5}>
              Sign in to continue to 
            </Typography>
            <Grid container spacing={3} justifyContent="center" sx={{ mt: 1, mb: 0 }}>
              {[FacebookIcon, GitHubIcon, GoogleIcon].map((SocialIcon, i) => (
                <Grid item xs={2} key={i}>
                  <Box component="a" href="#" sx={{ 
                    color: "#fff", 
                    transition: "transform 0.2s", 
                    display: "inline-block",
                    "&:hover": { transform: "scale(1.2)" } 
                  }}>
                    <SocialIcon />
                  </Box>
                </Grid>
              ))}
            </Grid>
          </Box>

          {/* Form */}
          <Box component="form" onSubmit={handleSubmit} sx={{ pt: 3, pb: 4, px: 4 }}>
            {error && <Alert severity="error" sx={{ mb: 3, borderRadius: 2 }}>{error}</Alert>}

            <Box mb={3}>
              <TextField label="Username" variant="outlined" fullWidth
                value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} 
                sx={{ bgcolor: theme.palette.mode === "dark" ? "rgba(0,0,0,0.2)" : "rgba(255,255,255,0.5)", borderRadius: 3 }}
              />
            </Box>
            <Box mb={2}>
              <TextField label="Password" type="password" variant="outlined" fullWidth
                value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} 
                sx={{ bgcolor: theme.palette.mode === "dark" ? "rgba(0,0,0,0.2)" : "rgba(255,255,255,0.5)", borderRadius: 3 }}
              />
            </Box>

            <Box display="flex" alignItems="center" ml={-1}>
              <Switch checked={rememberMe} onChange={() => setRememberMe(!rememberMe)} color="primary" />
              <Typography variant="body2" fontWeight="500" color="text.secondary"
                onClick={() => setRememberMe(!rememberMe)}
                sx={{ cursor: "pointer", userSelect: "none", ml: -0.5 }}>
                Remember me
              </Typography>
            </Box>

            <Box mt={4} mb={2}>
              <Button type="submit" fullWidth disabled={loading} variant="contained" color="primary"
                sx={{ py: 1.5, fontSize: 15, letterSpacing: 1 }}>
                {loading ? "Signing in..." : "Sign In"}
              </Button>
            </Box>

            <Box mt={3} mb={1} textAlign="center">
              <Typography variant="body2" color="text.secondary" fontWeight="medium">
                Don&apos;t have an account?{" "}
                <Typography component={RouterLink} to="/sign-up" variant="body2" color="primary.main"
                  fontWeight="bold" sx={{ textDecoration: "none", cursor: "pointer", "&:hover": { textDecoration: "underline" } }}>
                  Sign up
                </Typography>
              </Typography>
            </Box>
          </Box>
        </Card>
      </Box>
    </>
  );
}
