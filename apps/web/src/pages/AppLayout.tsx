// App layout: shell for authenticated routes.
//
// Split view: `<Sidebar />` (workspace selector + page tree with dnd-kit
// reparenting, section 9) on the left, and the main content area on the right.
// The main area today loads the active page's detail via `usePageDetail` and
// shows a title/icon editor + placeholder for the block editor (section 10).
//
// The active page id lives in the URL (`/app/:pageId?`) so it survives reloads
// and is shareable; an empty param shows an empty-state placeholder.

import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  AppBar,
  Box,
  Button,
  Container,
  IconButton,
  Stack,
  TextField,
  Toolbar,
  Typography,
} from "@mui/material";
import LogoutIcon from "@mui/icons-material/Logout";
import { useAuth } from "@/store/useAuth";
import { Sidebar } from "@/components/sidebar/Sidebar";
import { PageEditor } from "@/components/editor/PageEditor";
import { usePageDetail, useUpdatePage } from "@/hooks/usePages";
import type { UUID } from "@notion/shared";

export function AppLayout() {
  const user = useAuth((s) => s.user);
  const logout = useAuth((s) => s.logout);
  const navigate = useNavigate();
  const { pageId } = useParams<{ pageId?: UUID }>();
  const selectedPageId = pageId ?? null;

  const detail = usePageDetail(selectedPageId);
  const page = detail.data;
  const activeWsId = page?.workspace_id ?? null;
  const updatePage = useUpdatePage(activeWsId);

  const [titleDraft, setTitleDraft] = useState<string>("");
  const [iconDraft, setIconDraft] = useState<string>("");

  const onCommitTitle = () => {
    if (!page || titleDraft === page.title) return;
    updatePage.mutate({ pageId: page.id, payload: { title: titleDraft } });
  };

  const onCommitIcon = () => {
    if (!page) return;
    const next = iconDraft.trim() === "" ? null : iconDraft.trim();
    if ((page.icon ?? null) === next) return;
    updatePage.mutate({ pageId: page.id, payload: { icon: next } });
  };

  return (
    <Box sx={{ display: "flex", minHeight: "100vh", bgcolor: "background.default" }}>
      <AppBar position="sticky" elevation={0}>
        <Toolbar>
          <Typography variant="h6" sx={{ flexGrow: 1 }}>
            Notion Clone
          </Typography>
          <Stack direction="row" spacing={2} alignItems="center">
            <Typography variant="body2">{user?.email ?? ""}</Typography>
            <IconButton color="inherit" aria-label="logout" onClick={logout}>
              <LogoutIcon />
            </IconButton>
          </Stack>
        </Toolbar>
      </AppBar>

      <Sidebar
        selectedPageId={selectedPageId}
        onSelectPage={(id) => navigate(id ? `/app/${id}` : "/app")}
      />

      <Box component="main" sx={{ flexGrow: 1, minWidth: 0, height: "100vh", overflowY: "auto" }}>
        <Toolbar />
        {!selectedPageId && (
          <Container maxWidth="md" sx={{ mt: 8 }}>
            <Typography variant="h4">Welcome{user ? `, ${user.email}` : ""}</Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mt: 1 }}>
              Pick a page on the left, or create a new one. The block editor arrives in the next step.
            </Typography>
          </Container>
        )}

        {selectedPageId && detail.isLoading && (
          <Container maxWidth="md" sx={{ mt: 8 }}>
            <Typography color="text.secondary">Loading page…</Typography>
          </Container>
        )}

        {selectedPageId && detail.isError && (
          <Container maxWidth="md" sx={{ mt: 8 }}>
            <Typography color="error">
              Could not load this page. It may have been deleted.
            </Typography>
            <Button sx={{ mt: 2 }} variant="outlined" onClick={() => navigate("/app")}>
              Back
            </Button>
          </Container>
        )}

        {selectedPageId && page && (
          <Container maxWidth="md" sx={{ mt: 4 }}>
            <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 2 }}>
              <TextField
                size="small"
                value={iconDraft || page.icon || ""}
                placeholder="😀"
                sx={{ width: 80 }}
                inputProps={{ "aria-label": "page icon", maxLength: 4 }}
                onChange={(e) => setIconDraft(e.target.value)}
                onBlur={onCommitIcon}
              />
              <TextField
                fullWidth
                variant="standard"
                value={titleDraft}
                placeholder={page.title || "Untitled"}
                inputProps={{ "aria-label": "page title" }}
                onFocus={() => setTitleDraft(page.title)}
                onChange={(e) => setTitleDraft(e.target.value)}
                onBlur={onCommitTitle}
                onKeyDown={(e) => {
                  if (e.key === "Enter") (e.target as HTMLInputElement).blur();
                }}
              />
            </Stack>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 4 }}>
              Workspace: {activeWsId}
            </Typography>
            <PageEditor pageId={page.id} />
          </Container>
        )}
      </Box>
    </Box>
  );
}
