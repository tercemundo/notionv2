import { Box, Container, Typography } from "@mui/material";

export function HomePage() {
  return (
    <Container maxWidth="md" sx={{ py: 8 }}>
      <Box>
        <Typography variant="h1" gutterBottom>
          Notion Clone
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Scaffolding listo. Stack: React + MUI + dnd-kit + Slate / FastAPI + SQLAlchemy + Alembic +
          SQLite.
        </Typography>
      </Box>
    </Container>
  );
}
