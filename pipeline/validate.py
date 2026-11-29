"""Story validation: JSON Schema (jsonschema if installed, else a small built-in checker) + semantic checks."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterator, Mapping

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "story.schema.json"
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
KEY_RE = re.compile(r"^[a-z0-9_-]+$")

# (json path, kind, message); kind "unknown-key" is reported as a warning, everything else as an error
Issue = tuple[str, str, str]


def check_ids(story: Mapping) -> list[str]:
    """Hard errors that must stop every command (they become file paths): slug and scene keys."""
    errs = []
    slug = story.get("slug")
    if not isinstance(slug, str) or not SLUG_RE.match(slug):
        errs.append(f"slug {slug!r} must match {SLUG_RE.pattern}")
    scenes = story.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errs.append("scenes must be a non-empty list")
        return errs
    seen: set[str] = set()
    for i, s in enumerate(scenes):
        key = s.get("key") if isinstance(s, dict) else None
        if not isinstance(key, str) or not KEY_RE.match(key):
            errs.append(f"scenes[{i}].key {key!r} must match {KEY_RE.pattern}")
        elif key in seen:
            errs.append(f"duplicate scene key {key!r}")
        else:
            seen.add(key)
    return errs


# ---------------------------------------------------------------- schema
def _fmt_path(path: Any) -> str:
    out = ""
    for p in path:
        out += f"[{p}]" if isinstance(p, int) else f".{p}"
    return out.lstrip(".") or "<root>"


def _type_ok(v: Any, t: str) -> bool:
    return {
        "object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str),
        "boolean": isinstance(v, bool), "number": isinstance(v, (int, float)) and not isinstance(v, bool),
        "integer": isinstance(v, int) and not isinstance(v, bool),
    }.get(t, True)


def _builtin(inst: Any, sch: Mapping, path: tuple = ()) -> Iterator[Issue]:
    """Minimal validator for the keywords story.schema.json uses."""
    p = _fmt_path(path)
    if "const" in sch and inst != sch["const"]:
        yield p, "const", f"must be {sch['const']!r}"
    if "enum" in sch and inst not in sch["enum"]:
        yield p, "enum", f"{inst!r} is not one of {sch['enum']}"
    if "type" in sch and not _type_ok(inst, sch["type"]):
        yield p, "type", f"must be {sch['type']}"
        return
    if isinstance(inst, str) and "pattern" in sch and not re.search(sch["pattern"], inst):
        yield p, "pattern", f"{inst!r} does not match {sch['pattern']}"
    if isinstance(inst, (int, float)) and not isinstance(inst, bool):
        if "minimum" in sch and inst < sch["minimum"]:
            yield p, "minimum", f"must be >= {sch['minimum']}"
        if "maximum" in sch and inst > sch["maximum"]:
            yield p, "maximum", f"must be <= {sch['maximum']}"
    if isinstance(inst, list):
        if "minItems" in sch and len(inst) < sch["minItems"]:
            yield p, "minItems", f"needs at least {sch['minItems']} item(s)"
        if "items" in sch:
            for i, it in enumerate(inst):
                yield from _builtin(it, sch["items"], path + (i,))
    if isinstance(inst, dict):
        for r in sch.get("required", []):
            if r not in inst:
                yield p, "required", f"missing required field '{r}'"
        props = sch.get("properties", {})
        for k, v in inst.items():
            if k in props:
                yield from _builtin(v, props[k], path + (k,))
            elif sch.get("additionalProperties") is False:
                yield _fmt_path(path + (k,)), "unknown-key", f"unknown field '{k}'"
    if "oneOf" in sch:
        branch = _pick_branch(inst, sch["oneOf"])
        if branch is None:
            yield p, "oneOf", _no_branch_msg(inst, sch["oneOf"])
        else:
            yield from _builtin(inst, branch, path)


def _branch_type(b: Mapping) -> Any:
    return b.get("properties", {}).get("type", {}).get("const")


def _pick_branch(inst: Any, branches: list) -> Mapping | None:
    if isinstance(inst, dict):
        return next((b for b in branches if _branch_type(b) == inst.get("type")), None)
    return None


def _no_branch_msg(inst: Any, branches: list) -> str:
    kinds = [_branch_type(b) for b in branches]
    got = inst.get("type") if isinstance(inst, dict) else inst
    return f"unknown type {got!r}; expected one of {kinds}"


def schema_issues(story: Mapping) -> list[Issue]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    try:
        import jsonschema
    except ImportError:
        return list(_builtin(story, schema))
    out: list[Issue] = []

    def walk(sch: Mapping, inst: Any, prefix: tuple) -> None:
        v = jsonschema.Draft202012Validator(sch)
        for e in v.iter_errors(inst):
            path = prefix + tuple(e.absolute_path)
            if e.validator == "oneOf":
                branch = _pick_branch(e.instance, e.validator_value)
                if branch is None:
                    out.append((_fmt_path(path), "oneOf", _no_branch_msg(e.instance, e.validator_value)))
                else:
                    walk(branch, e.instance, path)
            elif e.validator == "additionalProperties":
                for k in e.instance:
                    if k not in e.schema.get("properties", {}):
                        out.append((_fmt_path(path + (k,)), "unknown-key", f"unknown field '{k}'"))
            else:
                out.append((_fmt_path(path), e.validator, e.message))

    walk(schema, story, ())
    return out


def validate_story(story: Mapping, timeline: Mapping | None = None) -> tuple[list[str], list[str]]:
    """Return (errors, warnings)."""
    from words import check_word_sync

    errors, warnings = list(check_ids(story)), []
    for path, kind, msg in schema_issues(story):
        (warnings if kind == "unknown-key" else errors).append(f"{path}: {msg}")
    # semantic checks beyond the schema
    scenes = story.get("scenes", [])
    if isinstance(scenes, list) and scenes:
        first = (scenes[0].get("overlay") or {}).get("type") if isinstance(scenes[0], dict) else None
        last = (scenes[-1].get("overlay") or {}).get("type") if isinstance(scenes[-1], dict) else None
        if first != "hook":
            warnings.append("first scene has no `hook` overlay (frame 0 is your cover/thumbnail)")
        if last != "cta":
            warnings.append("last scene has no `cta` overlay")
    if timeline is not None and not errors:
        warnings += check_word_sync(story, timeline)
    return errors, warnings
