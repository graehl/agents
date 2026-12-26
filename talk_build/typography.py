"""Declarative offline typography configuration for talk_build.

Loads a JSON or YAML typography spec (from `--typography <path>` or talk.md
frontmatter `typography:`), base64-embeds local font files as zero-network
`@font-face` rules, and emits role-scoped CSS custom properties and overrides
for `display`, `body`, `chart`, `notes`, `ui`, `mono`, and `math`.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from talk_build import pinned

FONTS_DIR = Path(__file__).resolve().parent / "fonts"
STYLES_DIR = Path(__file__).resolve().parent / "styles"
DEFAULT_STYLE = "folio-lf"
PRESET_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
SANS_ROLES = ("display", "body", "chart", "notes", "ui")
ROLES = ("display", "body", "chart", "notes", "ui", "mono", "math")
TOP_KEYS = {"name", "rationale", "fonts", "roles", *ROLES}
FONT_KEYS = {
    "family",
    "file",
    "url",
    "sha256",
    "style",
    "weight",
    "unicode_range",
    "display",
}
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
HTTP_URL = re.compile(r"^https?://", re.IGNORECASE)
ROLE_KEYS = {
    "family",
    "weight",
    "size",
    "scale",
    "line_height",
    "letter_spacing",
    "variation",
    "font_variation_settings",
    "features",
    "font_feature_settings",
    "numeric",
    "font_variant_numeric",
    "max_measure",
}
FONT_FORMATS = {
    ".woff2": ("font/woff2", "woff2"),
    ".woff": ("font/woff", "woff"),
    ".ttf": ("font/ttf", "truetype"),
    ".otf": ("font/otf", "opentype"),
}
GENERIC_FAMILIES = {
    "serif",
    "sans-serif",
    "monospace",
    "cursive",
    "fantasy",
    "system-ui",
    "ui-serif",
    "ui-sans-serif",
    "ui-monospace",
    "ui-rounded",
    "math",
    "emoji",
    "fangsong",
}
REMOTE_REF = re.compile(r"^(?:https?:|data:|//)", re.IGNORECASE)
CSS_UNSAFE = re.compile(r"[{};<>\\]|/\*|\*/|</style", re.IGNORECASE)
ROLE_DISALLOWED = {
    "chart": {"size", "scale", "max_measure"},
    "display": {"max_measure"},
    "body": {"max_measure"},
    "ui": {"max_measure"},
    "mono": {"max_measure"},
    "math": {"max_measure"},
}


class TypographyError(ValueError):
    """A typography config is malformed, missing a local font, or violates zero-network."""


@dataclass(frozen=True)
class FontFace:
    family: str
    file: Path
    style: str = "normal"
    weight: str = "100 900"
    unicode_range: str = ""
    display: str = "block"


@dataclass(frozen=True)
class RoleSpec:
    family: str | None = None
    weight: str | None = None
    size: str | None = None
    scale: float | None = None
    line_height: str | None = None
    letter_spacing: str | None = None
    variation: str | None = None
    features: str | None = None
    numeric: str | None = None
    max_measure: str | None = None


@dataclass(frozen=True)
class Typography:
    name: str = ""
    rationale: str = ""
    fonts: tuple[FontFace, ...] = ()
    roles: dict[str, RoleSpec] = field(default_factory=dict)
    source_path: Path | None = None


def _check_css_value(label: str, val: str) -> str:
    if CSS_UNSAFE.search(val):
        raise TypographyError(f"{label}: unsafe CSS characters in {val!r}")
    for q in ('"', "'"):
        if val.count(q) % 2 != 0:
            raise TypographyError(f"{label}: unbalanced quote in {val!r}")
    depth = 0
    for ch in val:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                raise TypographyError(f"{label}: unbalanced parenthesis in {val!r}")
    if depth != 0:
        raise TypographyError(f"{label}: unbalanced parenthesis in {val!r}")
    return val.strip()


def _default_weight(path: Path) -> str:
    """Detect variable font ('100 900') vs static font ('400' or '700')."""
    ext = path.suffix.lower()
    if ext in (".ttf", ".otf"):
        try:
            data = path.read_bytes()
            if len(data) >= 12:
                num_tables = int.from_bytes(data[4:6], "big")
                for i in range(min(num_tables, 64)):
                    off = 12 + i * 16
                    if off + 4 <= len(data) and data[off : off + 4] == b"fvar":
                        return "100 900"
        except OSError:
            pass
    stem = path.stem.lower()
    if "wght" in stem or "variable" in stem or "[wght]" in stem:
        return "100 900"
    if "bold" in stem:
        return "700"
    return "400"


def _format_family(raw: Any, label: str) -> str:
    if isinstance(raw, str):
        val = _check_css_value(label, raw)
        if not val:
            raise TypographyError(f"{label}: empty font family")
        return val
    if isinstance(raw, list) and raw and all(isinstance(x, str) for x in raw):
        parts: list[str] = []
        for item in raw:
            s = _check_css_value(label, item)
            if not s:
                continue
            if (
                s.lower() in GENERIC_FAMILIES
                or s.startswith(("'", '"', "var("))
                or re.fullmatch(r"[A-Za-z0-9_-]+", s)
            ):
                parts.append(s)
            else:
                parts.append(f'"{s}"')
        if not parts:
            raise TypographyError(f"{label}: empty font family list")
        return ", ".join(parts)
    raise TypographyError(f"{label}: family must be a string or list of strings")


def _resolve_font_file(raw_file: str, base_dir: Path | None) -> Path:
    if REMOTE_REF.match(raw_file.strip()):
        raise TypographyError(
            f"fonts.file: remote or data URL {raw_file!r} is forbidden in zero-network mode; use a local font file"
        )
    p = Path(raw_file).expanduser()
    candidates: list[Path] = []
    if p.is_absolute():
        candidates.append(p)
    else:
        if base_dir is not None:
            candidates.append((base_dir / p).resolve())
        candidates.append((FONTS_DIR / p).resolve())
    for cand in candidates:
        if cand.is_file():
            if cand.suffix.lower() not in FONT_FORMATS:
                raise TypographyError(
                    f"fonts.file: unsupported format {cand.suffix!r} (use {', '.join(FONT_FORMATS)})"
                )
            return cand
    raise TypographyError(f"fonts.file: local font file not found: {raw_file!r}")


def _resolve_pinned_font(raw_url: str, raw_sha256: Any, family: str) -> Path:
    url = raw_url.strip()
    if not HTTP_URL.match(url):
        raise TypographyError(
            f"fonts ({family}).url: must start with https:// or http://, got {raw_url!r}"
        )
    if not isinstance(raw_sha256, str) or not SHA256_RE.fullmatch(raw_sha256.strip()):
        raise TypographyError(
            f"fonts ({family}): pinned url requires a 64-character hex sha256"
        )
    sha256 = raw_sha256.strip().lower()
    ext = Path(urllib.parse.urlparse(url).path).suffix.lower()
    if ext not in FONT_FORMATS:
        raise TypographyError(
            f"fonts ({family}).url: unsupported format {ext!r} (use {', '.join(FONT_FORMATS)})"
        )
    saved = pinned.data_home() / "talk-build" / "fonts" / f"{sha256}{ext}"
    if saved.is_file():
        actual = hashlib.sha256(saved.read_bytes()).hexdigest()
        if actual == sha256:
            return saved
    saved.parent.mkdir(parents=True, exist_ok=True)
    part = saved.with_name(f".{saved.name}.part")
    try:
        data = pinned.download(url, sha256)
        part.write_bytes(data)
        part.replace(saved)
    except pinned.PinnedFileError as error:
        part.unlink(missing_ok=True)
        raise TypographyError(f"fonts ({family}): {error}") from error
    return saved


def _parse_font(item: Any, base_dir: Path | None) -> FontFace:
    if not isinstance(item, dict):
        raise TypographyError("fonts: each entry must be a mapping")
    unknown = set(item) - FONT_KEYS
    if unknown:
        raise TypographyError(f"fonts: unknown keys {', '.join(sorted(unknown))}")
    family = item.get("family")
    raw_file = item.get("file")
    raw_url = item.get("url")
    if not isinstance(family, str) or not family.strip():
        raise TypographyError("fonts: each entry needs a non-empty family")
    has_file = isinstance(raw_file, str) and bool(raw_file.strip())
    has_url = isinstance(raw_url, str) and bool(raw_url.strip())
    if has_file and has_url:
        raise TypographyError(f"fonts ({family}): specify either file or url, not both")
    if not has_file and not has_url:
        raise TypographyError(
            f"fonts ({family}): missing local file path or pinned url"
        )
    style = str(item.get("style", "normal")).strip()
    if style not in ("normal", "italic", "oblique"):
        raise TypographyError(
            f"fonts ({family}): style {style!r} must be normal, italic, or oblique"
        )
    if has_url:
        resolved_file = _resolve_pinned_font(raw_url, item.get("sha256"), family)
    else:
        resolved_file = _resolve_font_file(raw_file, base_dir)
    raw_weight = item.get("weight")
    weight = _check_css_value(
        f"fonts ({family}).weight",
        str(raw_weight) if raw_weight is not None else _default_weight(resolved_file),
    )
    unicode_range = (
        _check_css_value(f"fonts ({family}).unicode_range", str(item["unicode_range"]))
        if item.get("unicode_range") is not None
        else ""
    )
    display = _check_css_value(
        f"fonts ({family}).display", str(item.get("display", "block"))
    )
    return FontFace(
        family=_check_css_value("fonts.family", family).strip("\"'"),
        file=resolved_file,
        style=style,
        weight=weight,
        unicode_range=unicode_range,
        display=display,
    )


def _parse_role(name: str, raw: Any) -> RoleSpec:
    if isinstance(raw, (str, list)):
        return RoleSpec(family=_format_family(raw, f"{name}.family"))
    if not isinstance(raw, dict):
        raise TypographyError(f"{name}: role must be a mapping or font-family")
    unknown = set(raw) - ROLE_KEYS
    if unknown:
        raise TypographyError(f"{name}: unknown keys {', '.join(sorted(unknown))}")
    disallowed = set(raw) & ROLE_DISALLOWED.get(name, set())
    if disallowed:
        raise TypographyError(
            f"{name}: unsupported keys for this role: {', '.join(sorted(disallowed))}"
        )

    def opt_str(*keys: str) -> str | None:
        for k in keys:
            if k in raw and raw[k] is not None:
                return _check_css_value(f"{name}.{k}", str(raw[k]))
        return None

    scale: float | None = None
    if raw.get("scale") is not None:
        try:
            scale = float(raw["scale"])
        except (TypeError, ValueError) as error:
            raise TypographyError(
                f"{name}.scale: expected a number, got {raw['scale']!r}"
            ) from error
        if not 0.4 <= scale <= 2.5:
            raise TypographyError(f"{name}.scale: {scale} is outside 0.4..2.5")

    return RoleSpec(
        family=_format_family(raw["family"], f"{name}.family")
        if raw.get("family") is not None
        else None,
        weight=opt_str("weight"),
        size=opt_str("size"),
        scale=scale,
        line_height=opt_str("line_height"),
        letter_spacing=opt_str("letter_spacing"),
        variation=opt_str("variation", "font_variation_settings"),
        features=opt_str("features", "font_feature_settings"),
        numeric=opt_str("numeric", "font_variant_numeric"),
        max_measure=opt_str("max_measure"),
    )


def available_styles() -> list[str]:
    """Return sorted names of built-in style presets in `talk_build/styles/`."""
    if not STYLES_DIR.is_dir():
        return []
    return sorted(p.stem for p in STYLES_DIR.glob("*.json"))


def default() -> Typography:
    """Load the built-in default talk typography preset (`folio-lf`)."""
    return load(DEFAULT_STYLE)


def _resolve_style_source(source: Path | str, base_dir: Path | None) -> Path:
    raw = str(source).strip()
    if not raw:
        raise TypographyError("style: empty style name or path")
    # Bare preset name (no slash, no .json/.yaml/.yml suffix) checks talk_build/styles/
    is_bare = PRESET_NAME.match(raw) is not None and not raw.endswith(
        (".json", ".yaml", ".yml")
    )
    if is_bare:
        preset = STYLES_DIR / f"{raw}.json"
        if preset.is_file():
            return preset.resolve()
        # Allow a local file of that exact name if present
        local = ((base_dir / raw) if base_dir is not None else Path(raw)).expanduser()
        if local.is_file():
            return local.resolve()
        known = ", ".join(available_styles())
        raise TypographyError(f"unknown style {raw!r}; built-in styles: {known}")
    p = Path(raw).expanduser()
    if not p.is_absolute() and base_dir is not None:
        p = base_dir / p
    p = p.resolve()
    if not p.is_file():
        raise TypographyError(f"typography config not found: {p}")
    return p


def load(
    source: Path | str | dict[str, Any], *, base_dir: Path | None = None
) -> Typography:
    """Load and validate a typography config from a preset name, JSON/YAML file, or inline dict."""
    source_path: Path | None = None
    if isinstance(source, (Path, str)):
        p = _resolve_style_source(source, base_dir)
        source_path = p
        base_dir = p.parent
        raw_text = p.read_text()
        if p.suffix.lower() == ".json":
            try:
                data = json.loads(raw_text)
            except json.JSONDecodeError as error:
                raise TypographyError(f"{p}: invalid JSON: {error}") from error
        else:
            try:
                import yaml
            except ImportError as error:
                raise TypographyError(
                    "reading YAML typography config needs PyYAML"
                ) from error
            try:
                data = yaml.safe_load(raw_text)
            except yaml.YAMLError as error:
                raise TypographyError(f"{p}: invalid YAML: {error}") from error
    elif isinstance(source, dict):
        data = source
    else:
        raise TypographyError(
            "typography: expected a style name, file path, or mapping"
        )

    if data is None:
        return Typography(source_path=source_path)
    if not isinstance(data, dict):
        raise TypographyError("typography: top level must be a mapping")

    unknown = set(data) - TOP_KEYS
    if unknown:
        raise TypographyError(f"typography: unknown keys {', '.join(sorted(unknown))}")

    raw_fonts = data.get("fonts") or []
    if not isinstance(raw_fonts, list):
        raise TypographyError("typography.fonts: must be a list")
    parsed_fonts = tuple(_parse_font(f, base_dir) for f in raw_fonts)

    role_map: dict[str, Any] = {}
    if isinstance(data.get("roles"), dict):
        unknown_roles = set(data["roles"]) - set(ROLES)
        if unknown_roles:
            raise TypographyError(
                f"typography.roles: unknown roles {', '.join(sorted(unknown_roles))}"
            )
        role_map.update(data["roles"])
    elif data.get("roles") is not None:
        raise TypographyError("typography.roles: must be a mapping")
    for r in ROLES:
        if r in data and data[r] is not None:
            role_map[r] = data[r]

    parsed_roles = {r: _parse_role(r, spec) for r, spec in role_map.items()}
    return Typography(
        name=str(data.get("name") or ""),
        rationale=str(data.get("rationale") or ""),
        fonts=parsed_fonts,
        roles=parsed_roles,
        source_path=source_path,
    )


def _family_mentions_inter(family: str) -> bool:
    """True if CSS font-family list references exact family `Inter` or `var(--sans)`."""
    if re.search(r"\bvar\(--sans\)", family, re.IGNORECASE):
        return True
    for part in family.split(","):
        if part.strip().strip("\"'").lower() == "inter":
            return True
    return False


def uses_inter(typo: Typography | None) -> bool:
    """True when any sans role falls back to or explicitly references Inter."""
    if typo is None:
        return True
    for role in SANS_ROLES:
        spec = typo.roles.get(role)
        if spec is None or not spec.family:
            return True
    return any(
        spec.family and _family_mentions_inter(spec.family)
        for spec in typo.roles.values()
    )


ITALIC_TAG = re.compile(
    r"<em\b|<i\b(?![^>]*\bclass=[\"'][^\"']*\bbar\b)|font-style\s*[:=]\s*[\"']?italic",
    re.IGNORECASE,
)


def _face_needed(face: FontFace, typo: Typography, html: str) -> bool:
    """Skip embedding unused italic or math faces to keep built talk.html lean."""
    if not html:
        return True
    fam_re = re.compile(rf"\b{re.escape(face.family)}\b", re.IGNORECASE)
    used_roles = {
        role
        for role, spec in typo.roles.items()
        if spec.family and fam_re.search(spec.family)
    }
    if used_roles == {"math"} and "<math" not in html:
        return False
    if face.style in ("italic", "oblique"):
        if used_roles == {"display"}:
            display_chunks = re.findall(
                r"<h[12]\b[^>]*>.*?</h[12]>|<summary\b[^>]*>.*?</summary>|"
                r"<span\b[^>]*\bclass=[\"'][^\"']*\bbig\b[^\"']*[\"'][^>]*>.*?</span>",
                html,
                re.DOTALL | re.IGNORECASE,
            )
            return any(ITALIC_TAG.search(chunk) for chunk in display_chunks)
        if used_roles == {"mono"}:
            if re.search(r"\btok-cmt\b", html):
                return True
            codes = re.findall(
                r"<code\b[^>]*>(.*?)</code>", html, re.DOTALL | re.IGNORECASE
            )
            return any(ITALIC_TAG.search(c) for c in codes)
        return bool(ITALIC_TAG.search(html))
    return True


def font_faces_css(typo: Typography, *, html: str = "") -> str:
    """Base64-embedded `@font-face` rules for all needed local fonts in `typo`."""
    blocks: list[str] = []
    for face in typo.fonts:
        if not _face_needed(face, typo, html):
            continue
        mime, fmt = FONT_FORMATS[face.file.suffix.lower()]
        b64 = base64.b64encode(face.file.read_bytes()).decode("ascii")
        lines = [
            f'font-family:"{face.family}"',
            f"font-style:{face.style}",
            f"font-weight:{face.weight}",
            f"font-display:{face.display}",
            f'src:url(data:{mime};base64,{b64}) format("{fmt}")',
        ]
        if face.unicode_range:
            lines.append(f"unicode-range:{face.unicode_range}")
        blocks.append("@font-face{" + ";".join(lines) + "}")
    return "\n".join(blocks)


def _decls(spec: RoleSpec, *, include_size: bool = True) -> list[str]:
    out: list[str] = []
    if spec.weight:
        out.append(f"font-weight:{spec.weight}")
    if include_size and spec.size:
        out.append(f"font-size:{spec.size}")
    if spec.line_height:
        out.append(f"line-height:{spec.line_height}")
    if spec.letter_spacing:
        out.append(f"letter-spacing:{spec.letter_spacing}")
    if spec.variation:
        out.append(f"font-variation-settings:{spec.variation}")
    if spec.features:
        out.append(f"font-feature-settings:{spec.features}")
    if spec.numeric:
        out.append(f"font-variant-numeric:{spec.numeric}")
    return out


def css(typo: Typography | None, *, target: str = "page", html: str = "") -> str:
    """Emit CSS custom properties and role overrides for `target` ('page' or 'slide')."""
    if typo is None:
        return ""
    rules: list[str] = []
    if target == "page" and typo.fonts and (faces := font_faces_css(typo, html=html)):
        rules.append(faces)

    vars_list: list[str] = []
    for role, spec in typo.roles.items():
        if spec.family:
            vars_list.append(f"--font-{role}:{spec.family}")
    if vars_list:
        scope = ":host" if target == "slide" else ":root"
        rules.append(f"{scope}{{{';'.join(vars_list)}}}")

    def emit(selector: str, decls: list[str]) -> None:
        if decls:
            rules.append(f"{selector}{{{';'.join(decls)}}}")

    if d := typo.roles.get("display"):
        common = _decls(d, include_size=False)
        if target == "slide":
            emit(".beat h1, .opening h1", common)
            if d.size:
                emit(".beat h1", [f"font-size:{d.size}"])
            elif d.scale is not None:
                emit(".beat h1", [f"font-size:calc(60px * {d.scale:g})"])
                emit(".opening h1", [f"font-size:calc(110px * {d.scale:g})"])
            big_decls = [x for x in common if not x.startswith("line-height:")]
            if d.scale is not None:
                big_decls.append(f"font-size:calc(2.4em * {d.scale:g})")
            emit(".big", big_decls)
        else:
            emit("header h1, section.talk > h2, #ui-clicks h2", common)
            if d.scale is not None:
                rules.append(
                    f"@media (min-width:761px){{header h1{{font-size:calc(2.2rem * {d.scale:g})}}}}"
                )
                emit("section.talk > h2", [f"font-size:calc(1.5rem * {d.scale:g})"])

    if b := typo.roles.get("body"):
        if target == "slide":
            decls = _decls(b, include_size=True)
            if not b.size and b.scale is not None:
                decls.append(f"font-size:calc(40px * {b.scale:g})")
            emit(".beat, .opening", decls)
        else:
            decls = _decls(b, include_size=True)
            if not b.size and b.scale is not None:
                decls.append(f"font-size:calc(17px * {b.scale:g})")
            emit("body", decls)

    if c := typo.roles.get("chart"):
        if c.weight:
            # Apply base weight on svg.chart only so explicit font-weight="700" on <text> wins.
            emit(".picture svg.chart", [f"font-weight:{c.weight}"])
        decls = [
            d for d in _decls(c, include_size=False) if not d.startswith("font-weight:")
        ]
        emit(".picture svg.chart, .picture svg.chart text", decls)

    if (n := typo.roles.get("notes")) and target == "page":
        # Keep podium speaker-window font size (1.25rem) intact; apply explicit `size` to reading/panel/HUD only.
        shared_decls = _decls(n, include_size=False)
        emit(
            ".notes, .player .notes, .speaker .script .notes, .hud-script .notes",
            shared_decls,
        )
        if n.size:
            emit(".notes, .player .notes, .hud-script .notes", [f"font-size:{n.size}"])
        elif n.scale is not None:
            emit(
                ".notes, .player .notes, .speaker .script .notes, .hud-script .notes",
                [f"font-size:calc(1em * {n.scale:g})"],
            )
        if n.max_measure:
            emit(
                ".notes li, .player .notes li, .speaker .script .notes li",
                [f"max-width:{n.max_measure}"],
            )

    if u := typo.roles.get("ui"):
        decls = _decls(u, include_size=True)
        if not u.size and u.scale is not None:
            decls.append(f"font-size:calc(1em * {u.scale:g})")
        if target == "slide":
            emit(".beat .detour, .beat .details, .detour-chip, .detour-more", decls)
        else:
            emit("#ui-views, .detour-chip, .detour-more, .tip, .ev-pop", decls)

    if m := typo.roles.get("mono"):
        decls = _decls(m, include_size=True)
        if not m.size and m.scale is not None:
            decls.append(f"font-size:calc(0.82em * {m.scale:g})")
        emit(".mm-pre, code, .ev-target", decls)

    if ma := typo.roles.get("math"):
        decls = _decls(ma, include_size=True)
        if not ma.size and ma.scale is not None:
            decls.append(f"font-size:calc(1em * {ma.scale:g})")
        emit(".beat .picture math" if target == "slide" else "math", decls)
        if target == "slide" and not ma.size and ma.scale is not None:
            emit(
                '.beat .picture math[display="block"]',
                [f"font-size:calc(1.3em * {ma.scale:g})"],
            )

    return "\n".join(rules)
