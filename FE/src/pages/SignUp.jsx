import { useState } from "react";
import { useNavigate, Link as RouterLink } from "react-router-dom";
import {
  Box, Card, TextField, Typography, Alert, Checkbox, Grid, Button, useTheme
} from "@mui/material";
import { useAuth } from "../context/AuthContext";

const bgImage = "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?auto=format&fit=crop&w=1920&q=80";

export default function SignUp() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const theme = useTheme();
  const [form, setForm] = useState({ username: "", email: "", password: "", full_name: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [agreed, setAgreed] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await register(form);
      navigate("/sign-in");
    } catch (err) {
      setError(err.response?.data?.detail || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <Box sx={{
        position: "fixed", top: 0, left: 0, width: "100vw", height: "100vh", zIndex: 0,
        backgroundImage: `linear-gradient(rgba(17, 24, 39, 0.7), rgba(17, 24, 39, 0.8)), url(${bgImage})`,
        backgroundSize: "cover", backgroundPosition: "center", backgroundRepeat: "no-repeat",
      }} />

      <Box className="animate-fade-in-up" sx={{ 
        position: "relative", zIndex: 1, px: 2, width: "100%", minHeight: "100vh", mx: "auto", 
        display: "flex", alignItems: "center", justifyContent: "center" 
      }}>
        <Box sx={{ width: "100%", maxWidth: 440 }}>
          <Card 
            className={theme.palette.mode === "dark" ? "glass-effect-dark" : "glass-effect"}
            sx={{
              overflow: "visible", borderRadius: 4,
              border: "1px solid rgba(255,255,255,0.1)",
              background: theme.palette.mode === "dark" ? "rgba(17, 24, 39, 0.7)" : "rgba(255, 255, 255, 0.8)",
              backdropFilter: "blur(20px)",
              boxShadow: "0 25px 50px -12px rgba(0, 0, 0, 0.5)",
            }}>
            {/* Gradient Header */}
            <Box sx={{
              mx: 3, mt: -4, p: 3, mb: 1, textAlign: "center", borderRadius: 3,
              background: "linear-gradient(135deg, #4F46E5, #7C3AED)",
              boxShadow: "0 10px 20px -5px rgba(124, 58, 237, 0.5)",
            }}>
              <Typography variant="h4" fontWeight="bold" color="#fff">
                Join Us Today
              </Typography>
              <Typography display="block" variant="subtitle2" color="rgba(255,255,255,0.8)" mt={0.5}>
                Enter your details to register
              </Typography>
            </Box>

            {/* Form */}
            <Box component="form" onSubmit={handleSubmit} sx={{ pt: 3, pb: 4, px: 4 }}>
              {error && <Alert severity="error" sx={{ mb: 3, borderRadius: 2 }}>{error}</Alert>}
              
              <Box mb={2.5}>
                <TextField label="Full Name" variant="outlined" fullWidth
                  value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} 
                  sx={{ bgcolor: theme.palette.mode === "dark" ? "rgba(0,0,0,0.2)" : "rgba(255,255,255,0.5)", borderRadius: 3 }} />
              </Box>
              <Box mb={2.5}>
                <TextField label="Username" variant="outlined" fullWidth required
                  value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} 
                  sx={{ bgcolor: theme.palette.mode === "dark" ? "rgba(0,0,0,0.2)" : "rgba(255,255,255,0.5)", borderRadius: 3 }} />
              </Box>
              <Box mb={2.5}>
                <TextField label="Email" type="email" variant="outlined" fullWidth required
                  value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} 
                  sx={{ bgcolor: theme.palette.mode === "dark" ? "rgba(0,0,0,0.2)" : "rgba(255,255,255,0.5)", borderRadius: 3 }} />
              </Box>
              <Box mb={2.5}>
                <TextField label="Password" type="password" variant="outlined" fullWidth required
                  value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} 
                  sx={{ bgcolor: theme.palette.mode === "dark" ? "rgba(0,0,0,0.2)" : "rgba(255,255,255,0.5)", borderRadius: 3 }} />
              </Box>

              <Box display="flex" alignItems="center" ml={-1}>
                <Checkbox checked={agreed} onChange={() => setAgreed(!agreed)} color="primary" />
                <Typography variant="body2" fontWeight="500" color="text.secondary"
                  sx={{ cursor: "pointer", userSelect: "none", ml: -0.5 }}>
                  I agree to the&nbsp;
                </Typography>
                <Typography component="a" href="#" variant="body2" fontWeight="bold" color="primary.main"
                  sx={{ textDecoration: "none", "&:hover": { textDecoration: "underline" } }}>
                  Terms and Conditions
                </Typography>
              </Box>

              <Box mt={4} mb={2}>
                <Button type="submit" fullWidth disabled={loading || !agreed} variant="contained" color="primary"
                  sx={{ py: 1.5, fontSize: 15, letterSpacing: 1 }}>
                  {loading ? "Creating account..." : "Sign Up"}
                </Button>
              </Box>

              <Box mt={3} mb={1} textAlign="center">
                <Typography variant="body2" color="text.secondary" fontWeight="medium">
                  Already have an account?{" "}
                  <Typography component={RouterLink} to="/sign-in" variant="body2" color="primary.main"
                    fontWeight="bold" sx={{ textDecoration: "none", "&:hover": { textDecoration: "underline" } }}>
                    Sign In
                  </Typography>
                </Typography>
              </Box>
            </Box>
          </Card>
        </Box>
      </Box>
    </>
  );
}
