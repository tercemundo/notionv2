// Shared domain types. Mirrors the FastAPI/Pydantic schemas on the backend.
// Keep in sync when adding endpoints on the backend.

import type { BlockType, BlockContent } from "./blocks";
export type { BlockType, BlockContent, RichTextSpan } from "./blocks";
export { BLOCK_TYPES } from "./blocks";

export type UUID = string;
export type ISODateString = string;

export type Role = "owner" | "admin" | "member" | "guest";

export type User = {
  id: UUID;
  email: string;
  created_at: ISODateString;
};

export type Workspace = {
  id: UUID;
  name: string;
  owner_id: UUID;
  created_at: ISODateString;
};

export type Membership = {
  id: UUID;
  user_id: UUID;
  workspace_id: UUID;
  role: Role;
};

export type Page = {
  id: UUID;
  workspace_id: UUID;
  parent_id: UUID | null;
  title: string;
  icon: string | null;
  created_at: ISODateString;
  updated_at: ISODateString;
};

export type PageTreeNode = {
  page: Page;
  children: PageTreeNode[];
};

export type Block = {
  id: UUID;
  page_id: UUID;
  parent_block_id: UUID | null;
  type: BlockType;
  content: BlockContent;
  position: string;
  created_at: ISODateString;
  updated_at: ISODateString;
};
