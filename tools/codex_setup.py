"""Inspect Codex user rules and optionally audit a project. Writes require --apply-global."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

from audit_installation import audit, bounded, digest

ROOT = Path(__file__).resolve().parents[1]
BEGIN = "<!-- agent-rules-and-skills:global:begin"
END = "<!-- agent-rules-and-skills:global:end -->"
HEADER = re.compile(re.escape(BEGIN) + r" revision=(\d+) locale=(zh-CN|en) sha256=([0-9a-f]{64}) -->")


def codex_home():
    value = os.environ.get("CODEX_HOME")
    return Path(value).expanduser().resolve() if value else Path.home() / ".codex"


def plan(text, sources, revision, locale):
    """Return a status and optional replacement text. Leave unmanaged bytes alone."""
    start = stop = len(text)
    previous = None
    if "agent-rules-and-skills:global:" in text:
        if text.count(BEGIN) != 1 or text.count(END) != 1:
            return "invalid_markers", None
        start = text.index(BEGIN)
        end = text.index(END)
        stop = end + len(END)
        header, _, content = text[start:end].partition("\n")
        match = HEADER.fullmatch(header.rstrip("\r"))
        if not match or start >= end or "agent-rules-and-skills:global:" in text[:start] + text[stop:]:
            return "invalid_markers", None
        version, previous, expected = match.groups()
        if digest(content.encode(), "utf8-lf") != expected:
            return "locally_modified", None
        if int(version) > revision:
            return "newer_installed", None
        if int(version) == revision:
            if digest(sources[previous].encode(), "utf8-lf") != expected:
                return "revision_conflict", None
            if locale is None or locale == previous:
                return "current", None
        state = "update_available"
    else:
        state = "missing"
        # A previous manual install may have no metadata. Adopt only an exact copy.
        for lang, source in sources.items():
            if source.splitlines()[0] in text:
                if text.replace("\r\n", "\n").strip() != source.strip():
                    return "manual_copy", None
                start, previous, state = 0, lang, "unmanaged"
                break
    lang = locale or previous
    if not lang:
        return state, None
    body = sources[lang]
    sha = digest(body.encode(), "utf8-lf")
    newline = "\r\n" if "\r\n" in text else "\n"
    block = f"{BEGIN} revision={revision} locale={lang} sha256={sha} -->\n{body}{END}"
    prefix, suffix = text[:start], text[stop:]
    if state == "missing" and prefix:
        prefix += newline if prefix.endswith("\n") else newline * 2
    if state != "update_available":
        suffix = newline
    return state, prefix + block.replace("\n", newline) + suffix


def install(path, before, after, override):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        temp.write_bytes(after)
        if before is not None:
            temp.chmod(stat.S_IMODE(path.stat().st_mode))
        if override.exists() and override.read_bytes().strip():
            raise ValueError("Override appeared during installation")
        if before is None:
            # Never overwrite a file created after inspection.
            os.link(temp, path)
        else:
            if path.is_symlink() or path.read_bytes() != before:
                raise ValueError("AGENTS.md changed during installation")
            os.replace(temp, path)
        if path.read_bytes() != after:
            raise ValueError("Read-back verification failed")
    finally:
        temp.unlink(missing_ok=True)


def check(home, locale=None, apply=False, repo=ROOT):
    catalog = json.loads((repo / "catalog/modules.json").read_text(encoding="utf-8"))
    spec = catalog["global_rules"]["codex"]
    revision = spec["revision"]
    if type(revision) is not int or revision < 1:
        raise ValueError("Invalid global revision")
    sources = {}
    for key in ("zh-CN", "en"):
        source = bounded(repo, spec["locales"][key]).read_text(encoding="utf-8-sig")
        if not source.startswith("# ") or "agent-rules-and-skills:global:" in source:
            raise ValueError("Invalid global source")
        sources[key] = source.rstrip("\n") + "\n"
    path = bounded(home, "AGENTS.md")
    override = bounded(home, "AGENTS.override.md")
    report = {"path": str(path), "catalog_revision": revision, "written": False}
    if override.exists() and override.read_bytes().strip():
        return dict(report, state="override_active", override=str(override))
    before = path.read_bytes() if path.exists() else None
    raw = before or b""
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    text = raw.decode("utf-8-sig")
    state, replacement = plan(text, sources, revision, locale)
    match = HEADER.search(text)
    if match:
        report.update(installed_revision=int(match[1]), locale=match[2])
    if not apply or replacement is None:
        if apply and state == "missing" and not locale:
            raise ValueError("Specify --locale for first installation")
        return dict(report, state=state)
    if plan(replacement, sources, revision, locale)[0] != "current":
        raise ValueError("Invalid planned installation")
    install(path, before, bom + replacement.encode(), override)
    return dict(report, state="current", previous_state=state, written=True,
                installed_revision=revision, locale=HEADER.search(replacement)[2])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Optional project for read-only audit")
    parser.add_argument("--locale", choices=["zh-CN", "en"], help="Required for new installations")
    parser.add_argument("--apply-global", action="store_true",
                        help="Install/update user rules only after user authorization")
    args = parser.parse_args()
    result = {"project": {"local_state": "not_requested"}, "source_freshness": "unchecked"}
    if args.root:
        record = args.root / "agent-rules-and-skills.lock.json"
        try:
            if record.exists():
                data = json.loads(record.read_text(encoding="utf-8-sig"))
                if not isinstance(data, dict):
                    raise ValueError("Invalid project record")
                result["project"] = audit(args.root, data)
            else:
                result["project"] = {"local_state": "no_record"}
        except (ValueError, TypeError, OSError) as error:
            result["project"] = {"local_state": "error", "error": str(error)}
    try:
        result["global"] = check(codex_home(), args.locale, args.apply_global)
    except (OSError, ValueError, KeyError, TypeError) as error:
        result["global"] = {"state": "error", "error": str(error)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    states = (result["global"]["state"], result["project"]["local_state"])
    if "error" in states:
        return 2
    return int(states[0] != "current" or states[1] not in ("clean", "not_requested"))


if __name__ == "__main__":
    sys.exit(main())
