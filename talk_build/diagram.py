"""Compile offline D2 diagrams (.d2 blocks or files) into themed inline SVG.

Runs the local `d2` binary at build time (zero network at build or view time),
decodes D2 node/edge classes into `<g id="...">` click targets for `at=`, maps
semantic role classes (`focus`, `rival`, `good`, `worse`, `wrong`, `context`, `estimated`)
to `var(--role)` CSS variables, and compiles `steps:` into `Motion` transitions
for `to=`.
"""

from __future__ import annotations

import base64
import html
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from talk_build.motion import (
    Motion,
    MotionError,
    changes,
    plain_tag,
    reconcile,
    run as run_cmd,
    staged_windows,
)

D2_EXT = ".d2"
ROLE_CLASSES = ("focus", "rival", "good", "worse", "wrong", "context", "estimated")
SAFE_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
EDGE_KEY = re.compile(r"^\((.+?)\s*(?:->|<->|<-|--)\s*(.+?)\)\[(\d+)\]$")
FONT_FACE = re.compile(r"@font-face\s*\{[^}]*\}", re.DOTALL)
SHAPE_TAGS = {"rect", "path", "polygon", "ellipse", "circle"}
REMOTE_ICON = re.compile(r"\bicon\s*:\s*[\"']?(?:https?:)?//", re.IGNORECASE)
REMOTE_HREF = re.compile(r"^(?:https?:)?//", re.IGNORECASE)


class DiagramError(ValueError):
    """A .d2 diagram could not be compiled or post-processed."""


def find_d2() -> str | None:
    """Locate a local offline `d2` binary."""
    if found := shutil.which("d2"):
        return found
    for cand in (Path.home() / ".local/bin/d2", Path.home() / "bin/d2"):
        if cand.is_file() and cand.stat().st_mode & 0o111:
            return str(cand)
    return None


TIMEOUT = 30


def extract_steps(source: str) -> list[str]:
    """Return top-level step names declared inside `steps: { ... }` in order."""
    m = re.search(r"(?m)^\s*steps\s*:\s*\{", source)
    if not m:
        return []
    depth = 1
    pos = m.end()
    end = len(source)
    in_quote: str | None = None
    while pos < len(source) and depth > 0:
        ch = source[pos]
        if in_quote:
            if ch == "\\" and pos + 1 < len(source):
                pos += 2
                continue
            if ch == in_quote:
                in_quote = None
        elif ch == "#":
            nl = source.find("\n", pos)
            pos = len(source) if nl == -1 else nl + 1
            continue
        elif ch in ('"', "'"):
            in_quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = pos
                break
        pos += 1
    body = source[m.end() : end]
    steps: list[str] = []
    cur_depth = 0
    in_quote = None
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if cur_depth == 0:
            sm = re.match(r"^([A-Za-z0-9][A-Za-z0-9_-]*)\s*:\s*\{", stripped)
            if sm:
                steps.append(sm.group(1))
        i = 0
        while i < len(stripped):
            ch = stripped[i]
            if in_quote:
                if ch == "\\" and i + 1 < len(stripped):
                    i += 2
                    continue
                if ch == in_quote:
                    in_quote = None
            elif ch == "#":
                break
            elif ch in ('"', "'"):
                in_quote = ch
            elif ch == "{":
                cur_depth += 1
            elif ch == "}":
                cur_depth -= 1
            i += 1
    return steps


def _inject_role_classes(source: str) -> str:
    """Declare semantic role classes and legible slide font sizing in D2."""
    prefix: list[str] = []
    if not re.search(r"\bfont-size\s*:", source):
        prefix.append("*.style.font-size: 24")
        for op in ("->", "<->", "<-", "--"):
            prefix.append(f"(* {op} *)[*].style.font-size: 22")
            prefix.append(f"(* {op} *)[*].style.italic: false")
    if not re.search(r"(?m)^\s*classes\s*:\s*\{", source):
        used = [r for r in ROLE_CLASSES if re.search(rf"\b{r}\b", source)]
        if used:
            prefix.append("classes: {")
            for r in used:
                if r == "estimated":
                    prefix.append("  estimated: { style.stroke-dash: 6 }")
                else:
                    prefix.append(f"  {r}: {{ style.stroke-width: 3 }}")
            prefix.append("}")
    return ("\n".join(prefix) + "\n" + source) if prefix else source


def _decode_d2_token(token: str) -> str | None:
    """Decode a D2 base64 class token into a clean talk_build target id."""
    if len(token) < 2 or not re.fullmatch(r"[A-Za-z0-9+/]+=*", token):
        return None
    try:
        raw = base64.b64decode(token, validate=True).decode("utf-8")
    except Exception:
        return None
    text = html.unescape(raw).strip()
    if SAFE_NAME.match(text):
        return text
    if "." in text:
        joined = text.replace(".", "_")
        if SAFE_NAME.match(joined):
            return joined
    em = EDGE_KEY.match(text)
    if em:
        src = re.sub(r"[^A-Za-z0-9_-]+", "_", em.group(1).strip()).strip("_")
        dst = re.sub(r"[^A-Za-z0-9_-]+", "_", em.group(2).strip()).strip("_")
        idx = int(em.group(3))
        edge_id = f"{src}_to_{dst}" + (f"_{idx}" if idx else "")
        if SAFE_NAME.match(edge_id):
            return edge_id
    return None


def _style_role(group_el: ET.Element, role: str) -> None:
    """Apply talk_build semantic CSS variables to a role-tagged D2 node/edge."""
    is_est = role == "estimated"
    ink = "var(--muted)" if is_est else f"var(--{role})"
    fill = "#fff" if is_est else f"color-mix(in srgb, {ink} 12%, #fff)"
    dash = ";stroke-dasharray:8 6" if is_est else ""
    for child in group_el.iter():
        tag = plain_tag(child.tag)
        if tag in SHAPE_TAGS:
            cls = child.get("class", "")
            is_conn = (
                "connection" in cls or tag == "path" and child.get("fill") == "none"
            )
            if is_conn:
                child.set("style", f"fill:none;stroke:{ink};stroke-width:3{dash}")
            else:
                child.set("style", f"fill:{fill};stroke:{ink};stroke-width:3{dash}")
        elif tag == "text":
            prev = (child.get("style") or "").rstrip(";")
            extra = "fill:var(--ink);font-family:var(--font-chart, var(--sans))"
            child.set("style", f"{prev};{extra}" if prev else extra)


def postprocess(
    svg: str, seen_mk: dict[str, str] | None = None
) -> tuple[str, set[str]]:
    """Strip embedded D2 fonts, assign `<g id=...>` targets, and map role classes."""
    svg = re.sub(r"^\s*(<\?xml.*?\?>|<!DOCTYPE.*?>|\s)*", "", svg, flags=re.DOTALL)
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as error:
        raise DiagramError(f"d2 produced invalid SVG: {error}") from error
    if seen_mk is None:
        seen_mk = {}

    # Map each board's mk-* IDs by their normalized <marker> geometry so identical
    # arrowheads across steps share one mk-arrow-N ID while distinct markers stay distinct.
    # Deduplicate identical markers inside one board so no duplicate id= exists.
    local_mk: dict[str, str] = {}
    emitted_mk: set[str] = set()
    for parent in root.iter():
        for child in list(parent):
            if plain_tag(child.tag) == "marker":
                old_id = child.get("id") or ""
                if old_id.startswith("mk-"):
                    sig = re.sub(
                        r'\bid="[^"]*"', "", ET.tostring(child, encoding="unicode")
                    )
                    sig = re.sub(r"\bd2-\d+\b", "d2-board", sig)
                    new_id = seen_mk.setdefault(sig, f"mk-arrow-{len(seen_mk)}")
                    local_mk[old_id] = new_id
                    if new_id in emitted_mk:
                        parent.remove(child)
                    else:
                        emitted_mk.add(new_id)

    def norm_mk(match: re.Match) -> str:
        tok = match.group(0)
        if tok in local_mk:
            return local_mk[tok]
        return seen_mk.setdefault(tok, f"mk-arrow-{len(seen_mk)}")

    def norm_token(val: str) -> str:
        val = re.sub(r"\bd2-\d+\b", "d2-board", val)
        return re.sub(r"\bmk-[A-Za-z0-9_-]+", norm_mk, val)

    parts: set[str] = set()
    used_ids: set[str] = set()

    def walk_el(el: ET.Element) -> None:
        el.tag = plain_tag(el.tag)
        # Normalize D2 board/marker tokens only inside attributes and <style>, never <text> labels
        for attr, val in list(el.attrib.items()):
            if attr in (
                "id",
                "class",
                "mask",
                "marker-start",
                "marker-mid",
                "marker-end",
                "clip-path",
                "filter",
                "href",
            ) or attr.endswith("}href"):
                el.set(attr, norm_token(val))
        if el.tag == "image":
            for attr, val in el.attrib.items():
                if (attr == "href" or attr.endswith("}href")) and REMOTE_HREF.match(
                    val.strip()
                ):
                    raise DiagramError(
                        f"d2: compiled SVG references remote image {val!r}; zero-network mode forbids remote images"
                    )
        if el.tag == "style" and el.text:
            css_text = norm_token(el.text)
            css_text = FONT_FACE.sub("", css_text)
            css_text = re.sub(
                r"font-family\s*:[^;}\n]+",
                "font-family:var(--font-chart, var(--sans))",
                css_text,
            )
            el.text = css_text
        elif el.tag == "g":
            classes = (el.get("class") or "").split()
            role = next((c for c in classes if c in ROLE_CLASSES), None)
            existing = el.get("id")
            if existing:
                used_ids.add(existing)
            else:
                for tok in classes:
                    if tok in ROLE_CLASSES or tok in ("shape", "connection"):
                        continue
                    decoded = _decode_d2_token(tok)
                    if decoded and decoded not in used_ids:
                        el.set("id", decoded)
                        used_ids.add(decoded)
                        parts.add(decoded)
                        break
            if role:
                _style_role(el, role)
        elif el.tag == "text":
            el.set("font-family", "var(--font-chart, var(--sans))")
        for child in el:
            walk_el(child)

    walk_el(root)
    _offset_edge_labels(root)
    if "xmlns" not in root.attrib:
        root.set("xmlns", "http://www.w3.org/2000/svg")
    return ET.tostring(root, encoding="unicode"), parts


def _offset_edge_labels(root: ET.Element) -> None:
    """Keep edge lines unbroken and place top arc labels above, bottom below."""
    vb_raw = (root.get("viewBox") or "").split()
    if len(vb_raw) != 4:
        return
    vx, vy, vw, vh = map(float, vb_raw)
    y_center = vy + vh / 2.0
    min_y, max_y = vy, vy + vh

    for g in root.iter():
        if g.tag != "g":
            continue
        conns = [
            c
            for c in g
            if c.tag == "path" and "connection" in (c.get("class") or "").split()
        ]
        texts = [c for c in g if c.tag == "text"]
        if not conns or not texts:
            continue
        for c in conns:
            c.attrib.pop("mask", None)
        for t in texts:
            tspans = [c for c in t if c.tag == "tspan"]
            ys = [
                float(el.get("y"))
                for el in ([t, *tspans])
                if el.get("y") is not None
            ]
            if not ys:
                continue
            y_mid = sum(ys) / len(ys)
            style = t.get("style") or ""
            m_fs = re.search(r"font-size\s*:\s*([0-9.]+)", style)
            fs = float(m_fs.group(1)) if m_fs else 20.0
            n_lines = max(1, len(tspans))
            shift = n_lines * fs * 0.55 + 12.0
            dy = -shift if y_mid <= y_center else shift
            for el in (t, *tspans):
                if el.get("y") is not None:
                    new_y = float(el.get("y")) + dy
                    el.set("y", f"{new_y:g}")
                    min_y = min(min_y, new_y - fs)
                    max_y = max(max_y, new_y + fs * 0.45)
            extra = "paint-order:stroke;stroke:#fff;stroke-width:6px;stroke-linejoin:round;fill:var(--ink)"
            t.set("style", f"{style.rstrip(';')};{extra}" if style else extra)

    if min_y < vy or max_y > vy + vh:
        new_vy = min(vy, min_y - 4.0)
        new_vh = max(vy + vh, max_y + 4.0) - new_vy
        new_vb = f"{vx:g} {new_vy:g} {vw:g} {new_vh:g}"
        for svg_el in (
            root,
            *[
                e
                for e in root
                if e.tag == "svg" and "d2-svg" in (e.get("class") or "").split()
            ],
        ):
            svg_el.set("viewBox", new_vb)
            svg_el.set("height", f"{new_vh:g}")


def _harmonize_viewboxes(svgs: list[str]) -> list[str]:
    """Use one union viewBox across all step SVGs (outer + nested d2-svg) and merge styles."""
    if len(svgs) <= 1:
        return svgs
    roots = [ET.fromstring(s) for s in svgs]

    def target_svgs(r: ET.Element) -> list[ET.Element]:
        nested = [
            e
            for e in r
            if plain_tag(e.tag) == "svg" and "d2-svg" in (e.get("class") or "").split()
        ]
        return [r, *nested]

    boxes: list[tuple[float, float, float, float]] = []
    for r in roots:
        vb = (r.get("viewBox") or "").split()
        if len(vb) == 4:
            boxes.append(tuple(map(float, vb)))
    if len(boxes) != len(roots):
        return svgs
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[0] + b[2] for b in boxes)
    y1 = max(b[1] + b[3] for b in boxes)
    union = f"{x0:g} {y0:g} {x1 - x0:g} {y1 - y0:g}"

    # Merge unique style rules across all boards so earlier-step styles are never lost
    merged_styles: list[str] = []
    seen_css: set[str] = set()
    for r in roots:
        for el in r.iter():
            if plain_tag(el.tag) == "style" and el.text:
                chunk = el.text.strip()
                if chunk and chunk not in seen_css:
                    seen_css.add(chunk)
                    merged_styles.append(chunk)
    combined_css = "\n".join(merged_styles)

    out = []
    for r in roots:
        for s_el in target_svgs(r):
            # Size the nested svg too: a smaller step's own width would shrink the union to fit.
            s_el.set("viewBox", union)
            s_el.set("width", f"{x1 - x0:g}")
            s_el.set("height", f"{y1 - y0:g}")
        style_els = [e for e in r.iter() if plain_tag(e.tag) == "style"]
        if style_els and combined_css:
            style_els[0].text = combined_css
            for extra in style_els[1:]:
                extra.text = ""
        out.append(ET.tostring(r, encoding="unicode"))
    return out


def compile_d2(
    source: str,
    *,
    layout: str = "dagre",
    sketch: bool = False,
    cwd: Path | None = None,
    runner=None,
) -> tuple[str, Motion | None, set[str]]:
    """Compile a D2 diagram (with optional `steps:`) into inline SVG + Motion + part IDs."""
    if REMOTE_ICON.search(source):
        raise DiagramError(
            "d2: remote http(s) icons are forbidden in zero-network mode; use local files"
        )
    d2_bin = None if runner else find_d2()
    if not runner and not d2_bin:
        raise DiagramError(
            "d2 is not installed locally; install https://d2lang.com for offline .d2 diagrams"
        )
    prepared = _inject_role_classes(source)
    steps = extract_steps(prepared)
    targets = [""] + [f"steps.{s}" for s in steps]
    svgs: list[str] = []
    parts: set[str] = set()
    shared_mk: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as tmp:
        src_path = Path(tmp) / "diagram.d2"
        src_path.write_text(prepared)
        for idx, target in enumerate(targets):
            out_path = Path(tmp) / f"board_{idx}.svg"
            if runner:
                raw_svg = runner(prepared, target, layout, sketch)
            else:
                cmd = [
                    d2_bin,
                    "--pad",
                    "16",
                    "--layout",
                    layout,
                    "--target",
                    target,
                ]
                if sketch:
                    cmd.append("--sketch")
                cmd += [str(src_path), str(out_path)]
                try:
                    done = run_cmd(cmd, cwd=cwd, timeout=TIMEOUT)
                except MotionError as error:
                    raise DiagramError(f"d2 timed out after {TIMEOUT}s") from error
                if done.returncode != 0 or not out_path.is_file():
                    err = (done.stderr or done.stdout).strip()[:300]
                    raise DiagramError(f"d2 failed: {err}")
                raw_svg = out_path.read_text()
            clean, found_parts = postprocess(raw_svg, seen_mk=shared_mk)
            svgs.append(clean)
            parts |= found_parts
    svgs = _harmonize_viewboxes(svgs)
    if len(svgs) == 1:
        return svgs[0], None, parts
    try:
        aligned = reconcile(svgs)
        found = changes(aligned)
    except MotionError as error:
        raise DiagramError(f"d2 steps could not be animated: {error}") from error
    motion = Motion(
        ("start", *steps),
        tuple(range(len(aligned))),
        found,
        stages=staged_windows(found),
    )
    return aligned[-1], motion, parts
