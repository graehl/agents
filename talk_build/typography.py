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
SEMANTIC_TONES = ("focus", "rival", "good", "worse", "wrong", "context")
TONES = (*SEMANTIC_TONES, "sub", "quiet", "unit", "big")
TOP_KEYS = {"name", "rationale", "extends", "fonts", "roles", "tones", *ROLES}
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
WEIGHT_DELTA_RE = re.compile(r"^([+-])(\d+)$")
LENGTH_DELTA_RE = re.compile(r"^([+-])(\d+(?:\.\d+)?)(px|em|rem|ch|%)$")
NUM_UNIT_RE = re.compile(r"^([+-]?\d+(?:\.\d+)?)([a-z%]*)$")
ROLE_DEFAULT_WEIGHT = {
    "display": 700,
    "body": 400,
    "chart": 400,
    "notes": 400,
    "ui": 400,
    "mono": 400,
    "math": 400,
}
TONE_DEFAULT_WEIGHT = {
    "focus": 600,
    "rival": 600,
    "good": 600,
    "worse": 600,
    "wrong": 600,
    "context": 400,
    "sub": 400,
    "quiet": 400,
    "unit": 500,
    "big": 700,
}
TONE_KEYS = {
    "color",
    "bar",
    "bg",
    "background",
    "family",
    "weight",
    "style",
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
    "decoration",
    "text_decoration",
    "opacity",
}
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
class ToneSpec:
    color: str | None = None
    bar: str | None = None
    bg: str | None = None
    family: str | None = None
    weight: str | None = None
    style: str | None = None
    size: str | None = None
    scale: float | None = None
    line_height: str | None = None
    letter_spacing: str | None = None
    variation: str | None = None
    features: str | None = None
    numeric: str | None = None
    decoration: str | None = None
    opacity: float | None = None


@dataclass(frozen=True)
class Typography:
    name: str = ""
    rationale: str = ""
    fonts: tuple[FontFace, ...] = ()
    roles: dict[str, RoleSpec] = field(default_factory=dict)
    tones: dict[str, ToneSpec] = field(default_factory=dict)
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


def _apply_weight(raw: str | None, base: str | None, default_base: int) -> str | None:
    """Resolve an absolute weight or signed relative delta ('+100', '-100') against base."""
    if raw is None:
        return base
    m = WEIGHT_DELTA_RE.fullmatch(raw.strip())
    if not m:
        return raw
    sign, amount = m.group(1), int(m.group(2))
    base_val = default_base
    if base is not None:
        try:
            base_val = int(float(base.strip()))
        except ValueError:
            base_val = default_base
    val = base_val + (amount if sign == "+" else -amount)
    return str(max(100, min(900, val)))


def _apply_size(raw: str | None, base: str | None) -> str | None:
    """Resolve an absolute CSS size or signed delta ('+2px', '-0.05em', '-4%') against base."""
    if raw is None:
        return base
    m = LENGTH_DELTA_RE.fullmatch(raw.strip())
    if not m:
        return raw
    sign, num_s, unit = m.group(1), m.group(2), m.group(3)
    num = float(num_s)
    anchor = base or "1em"
    if unit == "%":
        factor = 1.0 + (num / 100.0 if sign == "+" else -num / 100.0)
        return f"calc({anchor} * {factor:g})"
    return f"calc({anchor} {sign} {num:g}{unit})"


def _apply_delta_length(raw: str | None, base: str | None) -> str | None:
    """Resolve an absolute CSS length/unitless value or signed delta against base."""
    if raw is None:
        return base
    s = raw.strip()
    m = NUM_UNIT_RE.fullmatch(s)
    if not m or not s.startswith(("+", "-")):
        return raw
    delta = float(m.group(1))
    unit = m.group(2)
    if base is not None:
        bm = NUM_UNIT_RE.fullmatch(base.strip())
        if bm and bm.group(2) == unit:
            total = float(bm.group(1)) + delta
            return f"{total:g}{unit}"
        if unit:
            op = "+" if delta >= 0 else "-"
            return f"calc({base} {op} {abs(delta):g}{unit})"
    return f"{delta:g}{unit}"


def _parse_tone(name: str, raw: Any) -> ToneSpec:
    if isinstance(raw, str):
        return ToneSpec(color=_check_css_value(f"tones.{name}.color", raw))
    if not isinstance(raw, dict):
        raise TypographyError(f"tones.{name}: tone must be a mapping or CSS color")
    unknown = set(raw) - TONE_KEYS
    if unknown:
        raise TypographyError(
            f"tones.{name}: unknown keys {', '.join(sorted(unknown))}"
        )

    def opt_str(*keys: str) -> str | None:
        for k in keys:
            if k in raw and raw[k] is not None:
                return _check_css_value(f"tones.{name}.{k}", str(raw[k]))
        return None

    scale: float | None = None
    if raw.get("scale") is not None:
        try:
            scale = float(raw["scale"])
        except (TypeError, ValueError) as error:
            raise TypographyError(
                f"tones.{name}.scale: expected a number, got {raw['scale']!r}"
            ) from error
        if not 0.4 <= scale <= 2.5:
            raise TypographyError(f"tones.{name}.scale: {scale} is outside 0.4..2.5")

    opacity: float | None = None
    if raw.get("opacity") is not None:
        try:
            opacity = float(raw["opacity"])
        except (TypeError, ValueError) as error:
            raise TypographyError(
                f"tones.{name}.opacity: expected a number, got {raw['opacity']!r}"
            ) from error
        if not 0.1 <= opacity <= 1.0:
            raise TypographyError(
                f"tones.{name}.opacity: {opacity} is outside 0.1..1.0"
            )

    return ToneSpec(
        color=opt_str("color"),
        bar=opt_str("bar"),
        bg=opt_str("bg", "background"),
        family=_format_family(raw["family"], f"tones.{name}.family")
        if raw.get("family") is not None
        else None,
        weight=opt_str("weight"),
        style=opt_str("style"),
        size=opt_str("size"),
        scale=scale,
        line_height=opt_str("line_height"),
        letter_spacing=opt_str("letter_spacing"),
        variation=opt_str("variation", "font_variation_settings"),
        features=opt_str("features", "font_feature_settings"),
        numeric=opt_str("numeric", "font_variant_numeric"),
        decoration=opt_str("decoration", "text_decoration"),
        opacity=opacity,
    )


def _merge_role(name: str, base: RoleSpec | None, over: RoleSpec) -> RoleSpec:
    default_w = ROLE_DEFAULT_WEIGHT.get(name, 400)
    b = base or RoleSpec()
    if over.scale is not None and b.scale is not None:
        scale = over.scale * b.scale
    else:
        scale = over.scale if over.scale is not None else b.scale
    return RoleSpec(
        family=over.family if over.family is not None else b.family,
        weight=_apply_weight(over.weight, b.weight, default_w),
        size=_apply_size(over.size, b.size),
        scale=scale,
        line_height=_apply_delta_length(over.line_height, b.line_height),
        letter_spacing=_apply_delta_length(over.letter_spacing, b.letter_spacing),
        variation=over.variation if over.variation is not None else b.variation,
        features=over.features if over.features is not None else b.features,
        numeric=over.numeric if over.numeric is not None else b.numeric,
        max_measure=over.max_measure if over.max_measure is not None else b.max_measure,
    )


def _merge_tone(name: str, base: ToneSpec | None, over: ToneSpec) -> ToneSpec:
    default_w = TONE_DEFAULT_WEIGHT.get(name, 400)
    b = base or ToneSpec()
    if over.scale is not None and b.scale is not None:
        scale = over.scale * b.scale
    else:
        scale = over.scale if over.scale is not None else b.scale
    return ToneSpec(
        color=over.color if over.color is not None else b.color,
        bar=over.bar if over.bar is not None else b.bar,
        bg=over.bg if over.bg is not None else b.bg,
        family=over.family if over.family is not None else b.family,
        weight=_apply_weight(over.weight, b.weight, default_w),
        style=over.style if over.style is not None else b.style,
        size=_apply_size(over.size, b.size),
        scale=scale,
        line_height=_apply_delta_length(over.line_height, b.line_height),
        letter_spacing=_apply_delta_length(over.letter_spacing, b.letter_spacing),
        variation=over.variation if over.variation is not None else b.variation,
        features=over.features if over.features is not None else b.features,
        numeric=over.numeric if over.numeric is not None else b.numeric,
        decoration=over.decoration if over.decoration is not None else b.decoration,
        opacity=over.opacity if over.opacity is not None else b.opacity,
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
    source: Path | str | dict[str, Any],
    *,
    base_dir: Path | None = None,
    _seen: frozenset[Path] = frozenset(),
) -> Typography:
    """Load and validate a typography config from a preset name, JSON/YAML file, or inline dict."""
    source_path: Path | None = None
    if isinstance(source, (Path, str)):
        p = _resolve_style_source(source, base_dir)
        if p in _seen:
            raise TypographyError(f"typography.extends: cycle detected at {p}")
        _seen = _seen | {p}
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

    parent: Typography | None = None
    if data.get("extends") is not None:
        if not isinstance(data["extends"], str) or not data["extends"].strip():
            raise TypographyError(
                "typography.extends: expected a style name or config path"
            )
        parent = load(data["extends"], base_dir=base_dir, _seen=_seen)

    raw_fonts = data.get("fonts") or []
    if not isinstance(raw_fonts, list):
        raise TypographyError("typography.fonts: must be a list")
    own_fonts = tuple(_parse_font(f, base_dir) for f in raw_fonts)
    if parent is not None:
        by_key = {(f.family, f.style, f.weight): f for f in parent.fonts}
        for f in own_fonts:
            by_key[(f.family, f.style, f.weight)] = f
        parsed_fonts = tuple(by_key.values())
    else:
        parsed_fonts = own_fonts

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

    parsed_roles: dict[str, RoleSpec] = dict(parent.roles) if parent else {}
    for r, spec in role_map.items():
        parsed_roles[r] = _merge_role(r, parsed_roles.get(r), _parse_role(r, spec))

    raw_tones = data.get("tones")
    parsed_tones: dict[str, ToneSpec] = dict(parent.tones) if parent else {}
    if isinstance(raw_tones, dict):
        unknown_tones = set(raw_tones) - set(TONES)
        if unknown_tones:
            raise TypographyError(
                f"typography.tones: unknown tones {', '.join(sorted(unknown_tones))}"
            )
        for t, spec in raw_tones.items():
            if spec is None:
                continue
            parsed_tones[t] = _merge_tone(t, parsed_tones.get(t), _parse_tone(t, spec))
    elif raw_tones is not None:
        raise TypographyError("typography.tones: must be a mapping")

    return Typography(
        name=str(data.get("name") or (parent.name if parent else "")),
        rationale=str(data.get("rationale") or (parent.rationale if parent else "")),
        fonts=parsed_fonts,
        roles=parsed_roles,
        tones=parsed_tones,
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
    if any(spec.family and fam_re.search(spec.family) for spec in typo.tones.values()):
        used_roles.add("tone")
    if used_roles == {"math"} and "<math" not in html:
        return False
    if face.style in ("italic", "oblique"):
        if any(
            spec.style in ("italic", "oblique") and re.search(rf"\b{t}\b", html)
            for t, spec in typo.tones.items()
        ):
            return True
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
    for tone, tspec in typo.tones.items():
        if tone in SEMANTIC_TONES:
            if tspec.color:
                vars_list.append(f"--{tone}:{tspec.color}")
            if tspec.bar:
                vars_list.append(f"--{tone}-bar:{tspec.bar}")
            if tspec.weight:
                vars_list.append(f"--{tone}-weight:{tspec.weight}")
            if tspec.style:
                vars_list.append(f"--{tone}-style:{tspec.style}")
            if tspec.family:
                vars_list.append(f"--{tone}-font:{tspec.family}")
            if tspec.opacity is not None:
                vars_list.append(f"--{tone}-opacity:{tspec.opacity:g}")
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

    for tone, tspec in typo.tones.items():
        tdecls: list[str] = []
        if tone not in SEMANTIC_TONES:
            if tspec.color:
                tdecls.append(f"color:{tspec.color}")
            if tspec.family:
                tdecls.append(f"font-family:{tspec.family}")
            if tspec.weight:
                tdecls.append(f"font-weight:{tspec.weight}")
            if tspec.style:
                tdecls.append(f"font-style:{tspec.style}")
        if tspec.size:
            tdecls.append(f"font-size:{tspec.size}")
        elif tspec.scale is not None:
            tdecls.append(f"font-size:calc(1em * {tspec.scale:g})")
        if tspec.line_height:
            tdecls.append(f"line-height:{tspec.line_height}")
        if tspec.letter_spacing:
            tdecls.append(f"letter-spacing:{tspec.letter_spacing}")
        if tspec.variation:
            tdecls.append(f"font-variation-settings:{tspec.variation}")
        if tspec.features:
            tdecls.append(f"font-feature-settings:{tspec.features}")
        if tspec.numeric:
            tdecls.append(f"font-variant-numeric:{tspec.numeric}")
        if tspec.decoration:
            tdecls.append(f"text-decoration:{tspec.decoration}")
        if tspec.bg:
            tdecls.append(f"background:{tspec.bg}")
        if tspec.opacity is not None and tone not in SEMANTIC_TONES:
            tdecls.append(f"opacity:{tspec.opacity:g}")
        if tdecls:
            sel = (
                f":is(span, mark).{tone}, .tone-{tone}"
                if tone in SEMANTIC_TONES
                else f".{tone}"
            )
            emit(sel, tdecls)

    return "\n".join(rules)
