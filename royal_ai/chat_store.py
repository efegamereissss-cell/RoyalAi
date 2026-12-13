"""Sohbet gecmisi: JSON dosyalarinda saklanir (data_dir/chats)."""
from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path

from .paths import chats_dir


@dataclass
class Message:
    role: str  # "user" | "assistant"
    content: str
    ts: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {"role": self.role, "content": self.content, "ts": self.ts}


@dataclass
class Chat:
    id: str
    title: str
    created_at: float
    updated_at: float
    messages: list[Message] = field(default_factory=list)

    @property
    def path(self) -> Path:
        return chats_dir() / f"{self.id}.json"

    def to_dict(self) -> dict:
        data = asdict(self)
        data["messages"] = [m.to_dict() for m in self.messages]
        return data

    def save(self) -> None:
        self.updated_at = time.time()
        self.path.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=1), encoding="utf-8"
        )

    def delete(self) -> None:
        try:
            self.path.unlink()
        except OSError:
            pass

    def rename_from_first_message(self) -> None:
        for msg in self.messages:
            if msg.role == "user" and msg.content.strip():
                text = " ".join(msg.content.split())
                self.title = (text[:44] + "...") if len(text) > 47 else text
                return


def new_chat() -> Chat:
    now = time.time()
    return Chat(id=uuid.uuid4().hex[:12], title="Yeni sohbet", created_at=now, updated_at=now)


def load_chat(path: Path) -> Chat | None:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        messages = [
            Message(role=m.get("role", "user"), content=m.get("content", ""), ts=m.get("ts", 0))
            for m in raw.get("messages", [])
        ]
        return Chat(
            id=raw.get("id", path.stem),
            title=raw.get("title", "Sohbet"),
            created_at=raw.get("created_at", time.time()),
            updated_at=raw.get("updated_at", time.time()),
            messages=messages,
        )
    except (OSError, json.JSONDecodeError, TypeError):
        return None


def list_chats() -> list[Chat]:
    chats: list[Chat] = []
    for path in chats_dir().glob("*.json"):
        chat = load_chat(path)
        if chat is not None:
            chats.append(chat)
    chats.sort(key=lambda c: c.updated_at, reverse=True)
    return chats


def human_time(ts: float) -> str:
    delta = time.time() - ts
    if delta < 60:
        return "az once"
    if delta < 3600:
        return f"{int(delta // 60)} dk once"
    if delta < 86400:
        return f"{int(delta // 3600)} sa once"
    if delta < 86400 * 7:
        return f"{int(delta // 86400)} gun once"
    return time.strftime("%d.%m.%Y", time.localtime(ts))
