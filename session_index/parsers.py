"""Streaming byte-offset JSONL parsers for Claude, Codex, and Antigravity transcripts."""

from __future__ import annotations

import json
import os
import re
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from session_index.schema import canonical_utc_ts

MAX_EVENT_TEXT_CHARS = 32_768
MAX_TITLE_CHARS = 200
_DATA_URI_RE = re.compile(r"data:[a-zA-Z0-9.+/-]+;base64,[A-Za-z0-9+/=\s]{256,}")
_USER_REQUEST_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.DOTALL)
_NONZERO_EXIT_RE = re.compile(r"(?m)^Command exited with code ([1-9]\d*)\b")


@dataclass
class ParseState:
    """Mutable cursor state carried across incremental byte-offset tail reads."""

    session_id: str = ""
    harness: str = ""
    provider: str = ""
    model: str = ""
    project_path: str = ""
    title: str = ""
    started_at: str = ""
    ended_at: str = ""
    seq: int = 0
    turn_id: int = 0
    indexed_bytes: int = 0
    dev: str = ""
    ino: str = ""
    mtime_ns: int = 0
    size_bytes: int = 0
    replaced: bool = False
    events: list[dict[str, Any]] = field(default_factory=list)


def sanitize_event_text(
    text: str, *, max_chars: int = MAX_EVENT_TEXT_CHARS
) -> tuple[str, bool]:
    """Strip embedded base64 data URIs and bound text length for Parquet storage."""
    if not text:
        return "", False
    cleaned = _DATA_URI_RE.sub("[base64-omitted]", text)
    if len(cleaned) <= max_chars:
        return cleaned, False
    return cleaned[:max_chars], True


def derive_title_from_text(text: str) -> str:
    """Extract a concise single-line session title from an opening user message."""
    if not text:
        return ""
    match = _USER_REQUEST_RE.search(text)
    candidate = match.group(1) if match else text
    first_line = " ".join(candidate.strip().splitlines()[:2]).strip()
    first_line = re.sub(r"\s+", " ", first_line)
    return first_line[:MAX_TITLE_CHARS]


def _extract_content_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                t = item.get("text") or item.get("thinking") or item.get("content")
                if isinstance(t, str) and t:
                    parts.append(t)
                elif isinstance(t, list):
                    nested = _extract_content_text(t)
                    if nested:
                        parts.append(nested)
        return "\n".join(parts)
    if isinstance(content, dict):
        return _extract_content_text(
            content.get("text") or content.get("content") or content.get("output") or ""
        )
    return ""


def _record_event(
    state: ParseState,
    *,
    ts: str,
    role: str,
    kind: str,
    text: str,
    byte_offset: int,
    byte_len: int,
    parent_event_id: str | None = None,
    is_active_branch: bool = True,
    tool_name: str | None = None,
    tool_call_id: str | None = None,
    is_error: bool = False,
    model: str | None = None,
) -> None:
    cleaned, truncated = sanitize_event_text(text)
    keep_empty = kind in ("tool_use", "compaction") or (
        kind == "tool_result" and (is_error or bool(tool_call_id))
    )
    if not cleaned and not keep_empty:
        return
    state.seq += 1
    if ts:
        ts = canonical_utc_ts(ts)
        if not state.started_at or ts < state.started_at:
            state.started_at = ts
        if not state.ended_at or ts > state.ended_at:
            state.ended_at = ts
    if role == "user" and kind == "message" and not state.title and cleaned:
        state.title = derive_title_from_text(cleaned)
    state.events.append(
        {
            "session_id": state.session_id,
            "seq": state.seq,
            "turn_id": state.turn_id,
            "parent_event_id": parent_event_id,
            "is_active_branch": is_active_branch,
            "ts": ts or None,
            "harness": state.harness,
            "provider": state.provider or state.harness,
            "model": model or state.model or None,
            "role": role,
            "kind": kind,
            "tool_name": tool_name,
            "tool_call_id": tool_call_id,
            "is_error": is_error,
            "text": cleaned,
            "text_truncated": truncated,
            "source_byte_offset": byte_offset,
            "source_byte_len": byte_len,
        }
    )


def _parse_claude_line(
    obj: dict[str, Any], state: ParseState, byte_offset: int, byte_len: int
) -> None:
    rec_type = obj.get("type")
    ts = str(obj.get("timestamp") or "")
    parent_uuid = obj.get("parentUuid")
    is_sidechain = bool(obj.get("isSidechain", False))
    cwd = obj.get("cwd")
    if isinstance(cwd, str) and cwd and not state.project_path:
        state.project_path = cwd

    if rec_type == "custom-title":
        ct = obj.get("customTitle")
        if isinstance(ct, str) and ct.strip():
            state.title = ct.strip()[:MAX_TITLE_CHARS]
        return

    if rec_type == "user":
        msg = obj.get("message")
        if not isinstance(msg, dict):
            return
        content = msg.get("content")
        if isinstance(content, str):
            state.turn_id += 1
            _record_event(
                state,
                ts=ts,
                role="user",
                kind="message",
                text=content,
                byte_offset=byte_offset,
                byte_len=byte_len,
                parent_event_id=parent_uuid if isinstance(parent_uuid, str) else None,
                is_active_branch=not is_sidechain,
            )
            return
        if isinstance(content, list):
            user_texts: list[str] = []
            for block in content:
                if not isinstance(block, dict):
                    if isinstance(block, str):
                        user_texts.append(block)
                    continue
                btype = block.get("type")
                if btype == "tool_result":
                    tool_text = _extract_content_text(block.get("content"))
                    _record_event(
                        state,
                        ts=ts,
                        role="tool",
                        kind="tool_result",
                        text=tool_text,
                        byte_offset=byte_offset,
                        byte_len=byte_len,
                        parent_event_id=parent_uuid
                        if isinstance(parent_uuid, str)
                        else None,
                        is_active_branch=not is_sidechain,
                        tool_call_id=str(block.get("tool_use_id") or "") or None,
                        is_error=bool(block.get("is_error", False)),
                    )
                elif btype == "text":
                    t = block.get("text")
                    if isinstance(t, str) and t:
                        user_texts.append(t)
            if user_texts:
                state.turn_id += 1
                _record_event(
                    state,
                    ts=ts,
                    role="user",
                    kind="message",
                    text="\n".join(user_texts),
                    byte_offset=byte_offset,
                    byte_len=byte_len,
                    parent_event_id=parent_uuid
                    if isinstance(parent_uuid, str)
                    else None,
                    is_active_branch=not is_sidechain,
                )
        return

    if rec_type == "assistant":
        msg = obj.get("message")
        if not isinstance(msg, dict):
            return
        model = msg.get("model")
        if isinstance(model, str) and model:
            state.model = model
        content = msg.get("content")
        if isinstance(content, str):
            _record_event(
                state,
                ts=ts,
                role="assistant",
                kind="message",
                text=content,
                byte_offset=byte_offset,
                byte_len=byte_len,
                parent_event_id=parent_uuid if isinstance(parent_uuid, str) else None,
                is_active_branch=not is_sidechain,
            )
            return
        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type")
                if btype == "text":
                    _record_event(
                        state,
                        ts=ts,
                        role="assistant",
                        kind="message",
                        text=str(block.get("text") or ""),
                        byte_offset=byte_offset,
                        byte_len=byte_len,
                        parent_event_id=parent_uuid
                        if isinstance(parent_uuid, str)
                        else None,
                        is_active_branch=not is_sidechain,
                    )
                elif btype == "thinking":
                    _record_event(
                        state,
                        ts=ts,
                        role="assistant",
                        kind="thinking",
                        text=str(block.get("thinking") or ""),
                        byte_offset=byte_offset,
                        byte_len=byte_len,
                        parent_event_id=parent_uuid
                        if isinstance(parent_uuid, str)
                        else None,
                        is_active_branch=not is_sidechain,
                    )
                elif btype == "tool_use":
                    inp = block.get("input")
                    inp_text = (
                        json.dumps(inp, ensure_ascii=False)
                        if isinstance(inp, (dict, list))
                        else str(inp or "")
                    )
                    _record_event(
                        state,
                        ts=ts,
                        role="assistant",
                        kind="tool_use",
                        text=inp_text,
                        byte_offset=byte_offset,
                        byte_len=byte_len,
                        parent_event_id=parent_uuid
                        if isinstance(parent_uuid, str)
                        else None,
                        is_active_branch=not is_sidechain,
                        tool_name=str(block.get("name") or "") or None,
                        tool_call_id=str(block.get("id") or "") or None,
                    )
        return

    if rec_type == "system":
        subtype = str(obj.get("subtype") or "")
        if subtype == "compact_boundary":
            _record_event(
                state,
                ts=ts,
                role="system",
                kind="compaction",
                text=str(obj.get("content") or subtype),
                byte_offset=byte_offset,
                byte_len=byte_len,
                parent_event_id=parent_uuid if isinstance(parent_uuid, str) else None,
                is_active_branch=not is_sidechain,
            )


def _parse_codex_line(
    obj: dict[str, Any], state: ParseState, byte_offset: int, byte_len: int
) -> None:
    rec_type = obj.get("type")
    ts = str(obj.get("timestamp") or "")
    payload = obj.get("payload")
    if not isinstance(payload, dict):
        return

    if rec_type == "session_meta":
        sid = payload.get("id") or payload.get("session_id")
        if isinstance(sid, str) and sid:
            state.session_id = sid
        cwd = payload.get("cwd")
        if isinstance(cwd, str) and cwd and not state.project_path:
            state.project_path = cwd
        return

    if rec_type == "turn_context":
        model = payload.get("model")
        if isinstance(model, str) and model:
            state.model = model
        cwd = payload.get("cwd")
        if isinstance(cwd, str) and cwd and not state.project_path:
            state.project_path = cwd
        return

    if rec_type != "response_item":
        return

    ptype = payload.get("type")
    if ptype == "message":
        role = str(payload.get("role") or "")
        if role not in ("user", "assistant"):
            return
        text = _extract_content_text(payload.get("content"))
        if role == "user" and text:
            state.turn_id += 1
        _record_event(
            state,
            ts=ts,
            role=role,
            kind="message",
            text=text,
            byte_offset=byte_offset,
            byte_len=byte_len,
        )
    elif ptype == "reasoning":
        summary = payload.get("summary")
        text = _extract_content_text(summary) if summary else ""
        if text:
            _record_event(
                state,
                ts=ts,
                role="assistant",
                kind="thinking",
                text=text,
                byte_offset=byte_offset,
                byte_len=byte_len,
            )
    elif ptype in ("custom_tool_call", "function_call"):
        raw_arg = (
            payload.get("input")
            if ptype == "custom_tool_call"
            else payload.get("arguments")
        )
        arg_text = (
            raw_arg
            if isinstance(raw_arg, str)
            else json.dumps(raw_arg, ensure_ascii=False)
            if raw_arg is not None
            else ""
        )
        _record_event(
            state,
            ts=ts,
            role="assistant",
            kind="tool_use",
            text=arg_text,
            byte_offset=byte_offset,
            byte_len=byte_len,
            tool_name=str(payload.get("name") or "") or None,
            tool_call_id=str(payload.get("call_id") or "") or None,
        )
    elif ptype in ("custom_tool_call_output", "function_call_output"):
        out_text = _extract_content_text(payload.get("output"))
        is_err = bool(_NONZERO_EXIT_RE.search(out_text))
        _record_event(
            state,
            ts=ts,
            role="tool",
            kind="tool_result",
            text=out_text,
            byte_offset=byte_offset,
            byte_len=byte_len,
            tool_call_id=str(payload.get("call_id") or "") or None,
            is_error=is_err,
        )


def _parse_antigravity_line(
    obj: dict[str, Any], state: ParseState, byte_offset: int, byte_len: int
) -> None:
    rec_type = obj.get("type")
    ts = str(obj.get("created_at") or "")
    model = obj.get("model")
    if isinstance(model, str) and model:
        state.model = model

    if rec_type == "USER_INPUT":
        text = str(obj.get("content") or "")
        if text:
            state.turn_id += 1
            _record_event(
                state,
                ts=ts,
                role="user",
                kind="message",
                text=text,
                byte_offset=byte_offset,
                byte_len=byte_len,
            )
        return

    if rec_type == "PLANNER_RESPONSE":
        thinking = obj.get("thinking")
        if isinstance(thinking, str) and thinking.strip():
            _record_event(
                state,
                ts=ts,
                role="assistant",
                kind="thinking",
                text=thinking,
                byte_offset=byte_offset,
                byte_len=byte_len,
            )
        content = obj.get("content")
        if isinstance(content, str) and content.strip():
            _record_event(
                state,
                ts=ts,
                role="assistant",
                kind="message",
                text=content,
                byte_offset=byte_offset,
                byte_len=byte_len,
            )
        tool_calls = obj.get("tool_calls")
        if isinstance(tool_calls, list):
            for call in tool_calls:
                if not isinstance(call, dict):
                    continue
                args = call.get("args")
                args_text = (
                    json.dumps(args, ensure_ascii=False)
                    if isinstance(args, (dict, list))
                    else str(args or "")
                )
                _record_event(
                    state,
                    ts=ts,
                    role="assistant",
                    kind="tool_use",
                    text=args_text,
                    byte_offset=byte_offset,
                    byte_len=byte_len,
                    tool_name=str(call.get("name") or "") or None,
                    tool_call_id=str(call.get("id") or "") or None,
                )
        return

    if rec_type == "GENERIC":
        content = obj.get("content")
        if isinstance(content, str) and content.strip():
            is_err = bool(_NONZERO_EXIT_RE.search(content))
            _record_event(
                state,
                ts=ts,
                role="tool",
                kind="tool_result",
                text=content,
                byte_offset=byte_offset,
                byte_len=byte_len,
                is_error=is_err,
            )


def _default_session_id(harness: str, path: Path) -> str:
    if harness == "antigravity":
        return path.parents[2].name
    return path.stem


def parse_transcript_tail(
    harness: str,
    path: Path,
    *,
    start_offset: int = 0,
    expected_ino: str | None = None,
    initial_state: ParseState | None = None,
) -> ParseState:
    """Parse newline-terminated JSONL records starting at `start_offset`.

    Uses `os.fstat` on the opened file descriptor to prevent TOCTOU inode races
    and leaves any incomplete trailing line unconsumed so live transcripts are
    safe to tail mid-session. `size_bytes` and `mtime_ns` describe only what
    this read observed, so bytes a live writer adds afterwards always differ
    from the recorded stat and are picked up by the next sync.
    """
    state = initial_state or ParseState(
        session_id="",
        harness=harness,
        provider=harness,
    )
    state.harness = harness
    if not state.provider:
        state.provider = harness

    dispatch = {
        "claude": _parse_claude_line,
        "codex": _parse_codex_line,
        "antigravity": _parse_antigravity_line,
    }.get(harness)
    if dispatch is None:
        raise ValueError(f"Unsupported transcript harness: {harness!r}")

    with path.open("rb") as fh:
        st = os.fstat(fh.fileno())
        state.dev = str(st.st_dev)
        state.ino = str(st.st_ino)
        state.mtime_ns = st.st_mtime_ns
        state.size_bytes = st.st_size

        if (expected_ino and state.ino != expected_ino) or st.st_size < start_offset:
            # File was replaced or truncated between discovery and open.
            start_offset = 0
            state.seq = 0
            state.turn_id = 0
            state.session_id = ""
            state.started_at = ""
            state.ended_at = ""
            state.replaced = True

        offset = start_offset
        if start_offset > 0:
            fh.seek(start_offset)
        while True:
            raw_line = fh.readline()
            if not raw_line.endswith(b"\n"):
                state.size_bytes = offset + len(raw_line)
                break
            line_len = len(raw_line)
            line_offset = offset
            offset += line_len
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                obj = json.loads(stripped.decode("utf-8", errors="replace"))
            except ValueError:
                continue
            if not isinstance(obj, dict):
                continue
            first_new_event = len(state.events)
            dispatch(obj, state, line_offset, line_len)
            if len(state.events) > first_new_event:
                crc = zlib.crc32(raw_line)
                for ev in state.events[first_new_event:]:
                    ev["source_crc32"] = crc

    if not state.session_id:
        state.session_id = _default_session_id(harness, path)
    for ev in state.events:
        if not ev["session_id"]:
            ev["session_id"] = state.session_id

    state.indexed_bytes = offset
    return state


def read_indexed_raw_record(
    path: Path, byte_offset: int, byte_len: int, crc32: int
) -> str | None:
    """Read the verbatim JSONL record an event was indexed from.

    Returns None when the bytes now at that offset are not the indexed record
    (the transcript was replaced or rewritten since the sync).
    """
    with path.open("rb") as fh:
        fh.seek(byte_offset)
        raw = fh.read(byte_len)
    if zlib.crc32(raw) != crc32:
        return None
    return raw.decode("utf-8", errors="replace").strip()
