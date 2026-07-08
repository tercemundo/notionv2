# Frontend — Notion Clone (React + MUI)

Vite + React 18 + TypeScript + Material UI + @dnd-kit + Slate.

Scripts:

- `npm run dev` arranca Vite en :5173 con proxy `/api` → :8000
- `npm run build` type-check + build de producción
- `npm run lint` ESLint
- `npm run typecheck` tsc sin emit
- `npm run test` Vitest (unitarios)
- `npm run test:e2e` Playwright (requiere dev server o lo levanta solo)
- `npm run format` Prettier

Stack (resumen, ver todo.md)

| Capa               | Librería                           |
| ------------------ | ---------------------------------- |
| UI                 | @mui/material v5 + Emotion         |
| Drag & drop        | @dnd-kit/core, sortable, modifiers |
| Editor por bloques | slate, slate-react, slate-history  |
| Server state       | @tanstack/react-query              |
| Client state       | zustand                            |
| Router             | react-router-dom v6                |
| HTTP               | axios + interceptores              |

## Estructura inicial

```
apps/web/src/
  components/   componentes shared
  pages/        rutas/páginas
  routes/       guards y rutas
  lib/          apiClient, utils
  store/        zustand stores
  theme/        MUI theme
  test/         setup de testing
  App.tsx       router raíz
  main.tsx      providers (React Query, Theme, Router)
```

## Próximos pasos (ver todo.md)

1. Auth (login/register)
2. Sidebar con árbol de páginas (dnd-kit)
3. Editor por bloques (Slate) + slash commands
4. Drag & drop dentro del editor
