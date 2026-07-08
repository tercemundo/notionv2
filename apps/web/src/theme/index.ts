import { createTheme } from "@mui/material/styles";
import type { ThemeOptions } from "@mui/material/styles";

const designTokens: ThemeOptions = {
  palette: {
    mode: "light",
    primary: { main: "#1976d2" },
    background: { default: "#ffffff" },
  },
  typography: {
    fontFamily:
      '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif',
    h1: { fontSize: "2rem", fontWeight: 700 },
    h2: { fontSize: "1.5rem", fontWeight: 700 },
    h3: { fontSize: "1.25rem", fontWeight: 700 },
  },
  shape: { borderRadius: 6 },
  components: {
    MuiButton: { defaultProps: { disableElevation: true } },
  },
};

export const theme = createTheme(designTokens);
