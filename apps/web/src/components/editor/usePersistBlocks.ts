// `usePersistBlocks`: hook que vigila el documento Slate y encola un PATCH
// debounced (500ms) por bloque cuando su contenido cambia.
//
// La persistencia es por-bloque: cuando el contenido de un BlockElement
// cambia, reseteamos (o creamos) un timer de 500ms para ese blockId; al
// dispararse, llamamos a `updateBlock.mutate({ blockId, payload: { content } })`.
//
// El hook NO dispara persistencia al cargar (vení los datos del backend),
// sólo cuando el usuario escribe (dif dirty). Para eso mantiene un snapshot
// previo del texto por blockId.

import { useEffect, useRef } from "react";
import { Editor } from "slate";
import { blockText, isBlockElement, slateToContentPayload, type BlockElement } from "@/lib/slate";

const DEBOUNCE_MS = 500;

type UpdateFn = (args: { blockId: string; payload: { content: Record<string, unknown> } }) => void;

export function usePersistBlocks(value: BlockElement[], update: UpdateFn) {
  // snapshot blockId → texto ya persistido (o en proceso)
  const snapshot = useRef<Map<string, string>>(new Map());
  // timers pendientes por blockId
  const timers = useRef<Map<string, ReturnType<typeof setTimeout>>>(new Map());

  // Limpieza al desmontar.
  useEffect(() => {
    const t = timers.current;
    const s = snapshot.current;
    return () => {
      t.forEach((tm) => clearTimeout(tm));
      t.clear();
      s.clear();
    };
  }, []);

  // Cada vez que el documento cambia, comparamos bloque-por-bloque.
  useEffect(() => {
    for (const node of value) {
      if (!isBlockElement(node)) continue;
      const id = node.blockId;
      if (!id) continue; // aún no existe en el backend (POST pendiente)
      const text = blockText(node);
      const prev = snapshot.current.get(id);
      // Si es la primera vez que lo vemos, lo registramos como snapshot
      // limpio (sin disparar persistencia, viene del backend).
      if (prev === undefined) {
        snapshot.current.set(id, text);
        continue;
      }
      if (prev === text) continue;
      // Cambió → actualizar snapshot y (re)agendar el PATCH.
      snapshot.current.set(id, text);
      const existing = timers.current.get(id);
      if (existing) clearTimeout(existing);
      const payload = slateToContentPayload(node);
      const tm = setTimeout(() => {
        timers.current.delete(id);
        update({ blockId: id, payload: { content: payload } });
      }, DEBOUNCE_MS);
      timers.current.set(id, tm);
    }
  }, [value, update]);
}

// Evita "unused import" cuando el editor no se usa aquí:
void Editor;
