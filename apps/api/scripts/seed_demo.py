"""Seed a demo user + workspace + welcome page + sample blocks.

    demo@example.com / demopass123  -> owner of the "Demo" workspace,
                                       which contains a "Welcome" root page
                                       with a heading, a paragraph and a todo.

Run with:

    python -m scripts.seed_demo            # from apps/api
    python scripts/seed_demo.py            # also from apps/api

Idempotent: re-running prints the existing rows without duplicating.
"""

from __future__ import annotations

import asyncio
import sys
import uuid

from sqlalchemy import select

from app.core.db import AsyncSessionLocal
from app.core.security import hash_password
from app.domains.blocks.models import Block
from app.domains.pages.models import Page
from app.domains.users.models import User
from app.domains.workspaces.models import Membership, Workspace

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "demopass123"
DEMO_WORKSPACE_NAME = "Demo"
DEMO_PAGE_TITLE = "Welcome"

# Initial content blocks for the welcome page: (type, content, position).
DEMO_BLOCKS: tuple[tuple[str, dict[str, object], float], ...] = (
    ("heading1", {"text": "Welcome to your Notion clone"}, 0.0),
    ("paragraph", {"text": "Use the editor below to write notes, plan tasks, draft ideas."}, 1.0),
    ("todo", {"text": "Try the slash command", "checked": False}, 2.0),
    ("todo", {"text": "Drag & drop a block", "checked": False}, 3.0),
)


async def main() -> int:
    async with AsyncSessionLocal() as db:
        user = await db.scalar(select(User).where(User.email == DEMO_EMAIL))
        if user is None:
            user = User(
                id=str(uuid.uuid4()),
                email=DEMO_EMAIL,
                hashed_password=hash_password(DEMO_PASSWORD),
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            print(f"Created demo user: id={user.id} email={user.email}")
        else:
            print(f"Demo user already exists: {DEMO_EMAIL}")

        # Workspace + owner membership (idempotent on workspace name + owner).
        ws = await db.scalar(
            select(Workspace).where(
                Workspace.owner_id == user.id,
                Workspace.name == DEMO_WORKSPACE_NAME,
            )
        )
        if ws is None:
            ws_id = str(uuid.uuid4())
            ws = Workspace(id=ws_id, name=DEMO_WORKSPACE_NAME, owner_id=user.id)
            db.add(ws)
            db.add(
                Membership(
                    id=str(uuid.uuid4()),
                    user_id=user.id,
                    workspace_id=ws_id,
                    role="owner",
                )
            )
            await db.commit()
            await db.refresh(ws)
            print(f"Created demo workspace: id={ws.id} name={ws.name}")
        else:
            print(f"Demo workspace already exists: {ws.name}")

        # Welcome page (idempotent on workspace + title at root).
        page = await db.scalar(
            select(Page).where(
                Page.workspace_id == ws.id,
                Page.title == DEMO_PAGE_TITLE,
                Page.parent_id.is_(None),
            )
        )
        if page is None:
            page = Page(
                id=str(uuid.uuid4()),
                workspace_id=ws.id,
                parent_id=None,
                title=DEMO_PAGE_TITLE,
                icon="👋",
            )
            db.add(page)
            await db.commit()
            await db.refresh(page)
            print(f"Created demo page: id={page.id} title={page.title}")
        else:
            print(f"Demo page already exists: {DEMO_PAGE_TITLE}")

        # Seed blocks (idempotent: only when the page has no root blocks yet).
        existing_blocks = await db.scalar(
            select(Block.id)
            .where(Block.page_id == page.id, Block.parent_block_id.is_(None))
            .limit(1)
        )
        if existing_blocks is None:
            for btype, content, position in DEMO_BLOCKS:
                db.add(
                    Block(
                        id=str(uuid.uuid4()),
                        page_id=page.id,
                        parent_block_id=None,
                        type=btype,
                        content=dict(content),
                        position=position,
                    )
                )
            await db.commit()
            print(f"Created {len(DEMO_BLOCKS)} demo blocks in page {page.title}")
        else:
            print("Demo blocks already exist")

        return 0


if __name__ == "__main__":  # pragma: no cover — script entry point
    sys.exit(asyncio.run(main()))
