// Shared domain types. Mirrors the FastAPI/Pydantic schemas on the backend.
// Keep in sync when adding endpoints on the backend.

import type { BlockType, BlockContent } from "./blocks";
export type {
  BlockType,
  BlockContent,
  RichTextSpan,
  ParagraphContent,
  HeadingContent,
  ListContent,
  QuoteContent,
  TodoContent,
  ToggleContent,
  CodeContent,
  DividerContent,
  BlockTypeMeta,
} from "./blocks";
export { BLOCK_TYPES, BLOCK_TYPE_META, defaultContentFor } from "./blocks";

export type UUID = string;
export type ISODateString = string;

export type Role = "owner" | "admin" | "member" | "guest";

// ---- Auth / users -------------------------------------------------------

/** Public representation of a user (backend `UserRead`). */
export type UserRead = {
  id: UUID;
  email: string;
  created_at: ISODateString;
  updated_at: ISODateString;
};

/** Payload to register (`UserCreate` on the backend). */
export type RegisterCredentials = {
  email: string;
  password: string;
};

/** Payload to log in (`UserLogin` on the backend). */
export type LoginCredentials = {
  email: string;
  password: string;
};

/** Response from `/api/auth/register` and `/api/auth/login` (backend `Token`). */
export type TokenResponse = {
  access_token: string;
  token_type: "bearer";
  user: UserRead;
};

// ---- Workspaces ---------------------------------------------------------

export type Workspace = {
  id: UUID;
  name: string;
  owner_id: UUID;
  created_at: ISODateString;
};

export type WorkspaceCreate = {
  name: string;
};

export type Membership = {
  id: UUID;
  user_id: UUID;
  workspace_id: UUID;
  role: Role;
};

// ---- Pages --------------------------------------------------------------

export type Page = {
  id: UUID;
  workspace_id: UUID;
  parent_id: UUID | null;
  title: string;
  icon: string | null;
  created_at: ISODateString;
  updated_at: ISODateString;
};

export type PageCreate = {
  title?: string;
  icon?: string | null;
  parent_id?: UUID | null;
};

export type PageUpdate = {
  title?: string;
  icon?: string | null;
};

export type PageMove = {
  parent_id?: UUID | null;
};

export type PageTreeNode = {
  id: UUID;
  workspace_id: UUID;
  parent_id: UUID | null;
  title: string;
  icon: string | null;
  children: PageTreeNode[];
};

// ---- Blocks -------------------------------------------------------------

export type BlockCreatePayload = {
  type: BlockType;
  content: Record<string, unknown>;
  parent_block_id?: UUID | null;
  position?: number | null;
};

export type BlockUpdatePayload = {
  type?: BlockType;
  content?: Record<string, unknown>;
};

export type BlockMovePayload = {
  parent_block_id?: UUID | null;
  before_id?: UUID | null;
  after_id?: UUID | null;
};

export type BlockRead = {
  id: UUID;
  page_id: UUID;
  parent_block_id: UUID | null;
  type: BlockType;
  content: Record<string, unknown>;
  position: number;
  created_at: ISODateString;
  updated_at: ISODateString;
};

/**
 * @deprecated kept for backward-compat; prefer `BlockRead`. Backend persists
 * `content` as a flat object keyed per block type (see `BlockContent`). The
 * frontend maps that flat shape into Slate nodes internally.
 */
export type Block = {
  id: UUID;
  page_id: UUID;
  parent_block_id: UUID | null;
  type: BlockType;
  content: BlockContent;
  position: number;
  created_at: ISODateString;
  updated_at: ISODateString;
};
