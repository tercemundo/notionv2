import { Button, Container, Typography } from "@mui/material";
import { useNavigate } from "react-router-dom";

export function NotFoundPage() {
  const navigate = useNavigate();
  return (
    <Container maxWidth="sm" sx={{ py: 12, textAlign: "center" }}>
      <Typography variant="h2" gutterBottom>
        404
      </Typography>
      <Typography variant="body1" sx={{ mb: 4 }}>
        Página no encontrada.
      </Typography>
      <Button variant="contained" onClick={() => navigate("/")}>
        Volver al inicio
      </Button>
    </Container>
  );
}
