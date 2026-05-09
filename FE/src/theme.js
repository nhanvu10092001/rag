import { createTheme } from "@mui/material/styles";

const sharedTypography = {
  fontFamily: '"Inter", "Roboto", "Helvetica", "Arial", sans-serif',
  h1: { fontFamily: '"Outfit", sans-serif', fontWeight: 700, letterSpacing: "-0.02em" },
  h2: { fontFamily: '"Outfit", sans-serif', fontWeight: 700, letterSpacing: "-0.01em" },
  h3: { fontFamily: '"Outfit", sans-serif', fontWeight: 600 },
  h4: { fontFamily: '"Outfit", sans-serif', fontWeight: 600 },
  h5: { fontFamily: '"Outfit", sans-serif', fontWeight: 600 },
  h6: { fontFamily: '"Outfit", sans-serif', fontWeight: 600 },
  subtitle1: { fontWeight: 500 },
  button: { fontFamily: '"Outfit", sans-serif', textTransform: "none", fontWeight: 600 },
};

const sharedComponents = {
  MuiCard: {
    styleOverrides: {
      root: { 
        borderRadius: 20, 
        overflow: "visible",
        transition: "transform 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275), box-shadow 0.3s ease",
        "&:hover": {
          transform: "translateY(-4px)"
        }
      },
    },
  },
  MuiButton: {
    styleOverrides: {
      root: { 
        borderRadius: 12, 
        padding: "10px 28px",
        transition: "all 0.2s ease-in-out",
      },
      containedPrimary: {
        background: "linear-gradient(135deg, #4F46E5, #7C3AED)",
        boxShadow: "0 4px 14px 0 rgba(124, 58, 237, 0.39)",
        "&:hover": { 
          background: "linear-gradient(135deg, #4338CA, #6D28D9)",
          boxShadow: "0 6px 20px rgba(124, 58, 237, 0.4)",
          transform: "translateY(-1px)",
        },
      },
      outlined: {
        borderWidth: "1.5px",
        "&:hover": { borderWidth: "1.5px" }
      }
    },
  },
  MuiTextField: {
    styleOverrides: { 
      root: { 
        "& .MuiOutlinedInput-root": { 
          borderRadius: 12,
          transition: "box-shadow 0.2s ease-in-out",
          "&.Mui-focused": {
            boxShadow: "0 0 0 3px rgba(79, 70, 229, 0.2)",
          }
        } 
      } 
    },
  },
  MuiPaper: {
    styleOverrides: {
      root: {
        backgroundImage: "none",
      }
    }
  }
};

export const lightTheme = createTheme({
  palette: {
    mode: "light",
    primary: { main: "#4F46E5", light: "#818CF8", dark: "#3730A3" },
    secondary: { main: "#10B981", light: "#34D399", dark: "#059669" },
    success: { main: "#10B981" },
    warning: { main: "#F59E0B" },
    error: { main: "#EF4444" },
    info: { main: "#0EA5E9" },
    background: { default: "#F3F4F6", paper: "#FFFFFF" },
    text: { primary: "#111827", secondary: "#4B5563" },
    divider: "rgba(0, 0, 0, 0.08)",
  },
  typography: sharedTypography,
  shape: { borderRadius: 16 },
  components: {
    ...sharedComponents,
    MuiCard: {
      styleOverrides: {
        root: {
          ...sharedComponents.MuiCard.styleOverrides.root,
          boxShadow: "0 10px 30px -10px rgba(0,0,0,0.08)",
          border: "1px solid rgba(255, 255, 255, 0.8)",
        },
      },
    },
  },
});

export const darkTheme = createTheme({
  palette: {
    mode: "dark",
    primary: { main: "#818CF8", light: "#A5B4FC", dark: "#4F46E5" },
    secondary: { main: "#34D399", light: "#6EE7B7", dark: "#10B981" },
    success: { main: "#34D399" },
    warning: { main: "#FBBF24" },
    error: { main: "#F87171" },
    info: { main: "#38BDF8" },
    background: { default: "#0B0F19", paper: "#111827" },
    text: { primary: "#F9FAFB", secondary: "#9CA3AF" },
    divider: "rgba(255, 255, 255, 0.08)",
  },
  typography: sharedTypography,
  shape: { borderRadius: 16 },
  components: {
    ...sharedComponents,
    MuiCard: {
      styleOverrides: {
        root: {
          ...sharedComponents.MuiCard.styleOverrides.root,
          boxShadow: "0 10px 30px -10px rgba(0,0,0,0.5)",
          border: "1px solid rgba(255, 255, 255, 0.05)",
          background: "linear-gradient(145deg, #1A2235, #111827)",
        },
      },
    },
  },
});

export default lightTheme;
