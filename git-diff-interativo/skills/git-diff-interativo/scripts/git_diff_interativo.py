#!/usr/bin/env python3
"""CLI híbrida (stdlib puro) para a skill git-diff-interativo.

Subcomandos:
  extract: extrai um git diff lossless (raw.json) e um manifesto compacto (manifest.json).
  render:  mescla raw.json + semantic.json (opcional) no template HTML 100% offline
           e atualiza docs/git-diff-interativo/index.html.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPORTS_REL_DIR = "docs/git-diff-interativo"
MAX_FILE_DIFF_LINES = 3000
KEEP_HEAD_LINES = 1500
KEEP_TAIL_LINES = 200
MAX_MANIFEST_TOTAL_LINES = 2500
MAX_UNTRACKED_BYTES = 5 * 1024 * 1024  # 5 MB

NOISE_FILENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "pipfile.lock",
    "uv.lock",
    "cargo.lock",
    "composer.lock",
    "gemfile.lock",
    "go.sum",
}

NOISE_SUFFIXES = (
    ".min.js",
    ".min.css",
    ".map",
    ".snap",
    ".lock",
    ".pyc",
    ".pyo",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".ico",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
)

DOC_EXTENSIONS = {".md", ".mdx", ".rst", ".txt", ".adoc"}
CONFIG_EXTENSIONS = {
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
    ".conf",
    ".env",
    ".xml",
}

LANG_BY_EXT = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".json": "json",
    ".md": "markdown",
    ".mdx": "markdown",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "css",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "bash",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".toml": "toml",
    ".sql": "sql",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".kt": "kotlin",
    ".rb": "ruby",
    ".php": "php",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".hpp": "cpp",
    ".xml": "xml",
    ".svg": "xml",
}

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
PY_IMPORT_RE = re.compile(r"^\s*(?:from\s+([.\w]+)\s+import|import\s+([\w.,\s]+))")
JS_IMPORT_RE = re.compile(
    r"""(?:import\s+.*?from\s+|import\s+|require\s*\(\s*|export\s+.*?from\s+)['"]([^'"]+)['"]"""
)
REPO_PATH_RE = re.compile(r"""(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\.[A-Za-z0-9]+""")

META_RE = re.compile(
    r"""<meta\s+name=["']gdi-meta["']\s+content=["']([^"']*)["']\s*/?>""",
    re.IGNORECASE,
)


def run_git(repo: Path, args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or f"exit {proc.returncode}"
        raise RuntimeError(f"Erro ao executar git {' '.join(args)}: {err}")
    return proc


def sanitize_name(value: str) -> str:
    s = value.strip().replace("\\", "/")
    s = re.sub(r"[/\s]+", "--", s)
    s = re.sub(r"[^A-Za-z0-9._-]", "", s)
    s = re.sub(r"--+", "--", s).strip("-.")
    return s or "detached"


def safe_json_for_script(obj: Any) -> str:
    text = json.dumps(obj, ensure_ascii=False)
    return (
        text.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def has_head_commit(repo: Path) -> bool:
    return run_git(repo, ["rev-parse", "--verify", "HEAD"], check=False).returncode == 0


def get_short_sha(repo: Path, ref: str) -> str:
    return run_git(repo, ["rev-parse", "--short=7", ref]).stdout.strip()


def get_current_branch(repo: Path) -> str:
    proc = run_git(repo, ["symbolic-ref", "--short", "HEAD"], check=False)
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip()
    return "detached"


def is_reports_git_ignored(repo: Path) -> bool:
    proc = run_git(repo, ["check-ignore", "-q", f"{REPORTS_REL_DIR}/index.html"], check=False)
    if proc.returncode == 0:
        return True
    proc2 = run_git(repo, ["check-ignore", "-q", f"{REPORTS_REL_DIR}/"], check=False)
    return proc2.returncode == 0


def detect_base_branch(repo: Path, head_ref: str) -> str:
    candidates = ["main", "master", "origin/main", "origin/master"]
    current = get_current_branch(repo)
    for cand in candidates:
        if cand == current and head_ref == "HEAD":
            continue
        if run_git(repo, ["rev-parse", "--verify", "--quiet", cand], check=False).returncode == 0:
            return cand
    # Se estiver na própria main/master e não passou --base, tenta origin/<branch>
    for cand in candidates:
        if run_git(repo, ["rev-parse", "--verify", "--quiet", cand], check=False).returncode == 0:
            return cand
    raise RuntimeError(
        "Não foi possível detectar a branch base automaticamente. Informe --base <ref>."
    )


def classify_file(path: str, is_binary: bool) -> dict[str, Any]:
    lower = path.lower()
    name = posixpath.basename(lower)
    ext = posixpath.splitext(lower)[1]

    is_noise = (
        is_binary
        or name in NOISE_FILENAMES
        or any(lower.endswith(sfx) for sfx in NOISE_SUFFIXES)
        or "/dist/" in f"/{lower}"
        or "/build/" in f"/{lower}"
        or "/node_modules/" in f"/{lower}"
        or "/.next/" in f"/{lower}"
        or "/coverage/" in f"/{lower}"
    )
    is_doc = (
        ext in DOC_EXTENSIONS
        or name in {"readme", "license", "changelog", "contributing", "agents.md", "claude.md"}
        or lower.startswith("docs/")
    )
    is_test = bool(
        re.search(
            r"(^|/)(tests?|__tests__|specs?)(/|$)|(_test\.|\.test\.|\.spec\.|/test_[^/]+\.py$)",
            lower,
        )
    )
    is_config = ext in CONFIG_EXTENSIONS or name in {
        "dockerfile",
        "makefile",
        ".gitignore",
        ".editorconfig",
        "plugin.json",
    }

    if is_doc:
        kind = "doc"
    elif is_test:
        kind = "test"
    elif is_config:
        kind = "config"
    else:
        kind = "code"

    language = LANG_BY_EXT.get(ext, "text")
    if name == "dockerfile":
        language = "bash"

    return {
        "isDoc": is_doc,
        "isTest": is_test,
        "isNoise": is_noise,
        "isConfig": is_config,
        "kind": kind,
        "language": language,
    }


def unquote_git_path(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith('"') and raw.endswith('"'):
        inner = raw[1:-1]
        try:
            return bytes(inner, "utf-8").decode("unicode_escape").encode("latin1").decode("utf-8")
        except Exception:
            return inner
    return raw


def strip_ab_prefix(path: str) -> str:
    if path == "/dev/null":
        return ""
    if path.startswith("a/") or path.startswith("b/"):
        return path[2:]
    return path


def parse_unified_diff(diff_text: str) -> list[dict[str, Any]]:
    files: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    cur_hunk: dict[str, Any] | None = None
    old_num = 0
    new_num = 0

    def finalize_file() -> None:
        nonlocal cur, cur_hunk
        if cur is None:
            return
        if cur_hunk is not None:
            cur["hunks"].append(cur_hunk)
            cur_hunk = None

        path = cur.get("path") or cur.get("oldPath") or ""
        cur["path"] = path
        if not cur.get("oldPath"):
            cur["oldPath"] = path

        # Inferir status se não veio explícito
        if not cur.get("status"):
            if cur.get("_isNew"):
                cur["status"] = "A"
            elif cur.get("_isDel"):
                cur["status"] = "D"
            elif cur.get("oldPath") != cur.get("path"):
                cur["status"] = "R"
            else:
                cur["status"] = "M"

        # Guard contra arquivos gigantes no diff
        total_lines = sum(len(h["lines"]) for h in cur["hunks"])
        if total_lines > MAX_FILE_DIFF_LINES:
            flat: list[tuple[dict[str, Any], dict[str, Any]]] = []
            for h in cur["hunks"]:
                for ln in h["lines"]:
                    flat.append((h, ln))
            omitted = total_lines - (KEEP_HEAD_LINES + KEEP_TAIL_LINES)
            head_items = flat[:KEEP_HEAD_LINES]
            tail_items = flat[-KEEP_TAIL_LINES:]
            new_hunks: list[dict[str, Any]] = []
            cur_src = None
            bucket: dict[str, Any] | None = None
            for src_h, ln in head_items:
                if src_h is not cur_src:
                    if bucket:
                        new_hunks.append(bucket)
                    cur_src = src_h
                    bucket = {
                        "header": src_h["header"],
                        "oldStart": src_h["oldStart"],
                        "oldLines": src_h["oldLines"],
                        "newStart": src_h["newStart"],
                        "newLines": src_h["newLines"],
                        "lines": [],
                    }
                bucket["lines"].append(ln)
            if bucket:
                new_hunks.append(bucket)
            new_hunks.append(
                {
                    "header": f"@@ ... {omitted} linhas omitidas para manter o painel responsivo ... @@",
                    "oldStart": 0,
                    "oldLines": 0,
                    "newStart": 0,
                    "newLines": 0,
                    "lines": [
                        {
                            "type": "omit",
                            "oldNum": None,
                            "newNum": None,
                            "text": f"... {omitted} linhas omitidas (arquivo truncado acima de {MAX_FILE_DIFF_LINES} linhas de diff) ...",
                        }
                    ],
                }
            )
            cur_src = None
            bucket = None
            for src_h, ln in tail_items:
                if src_h is not cur_src:
                    if bucket:
                        new_hunks.append(bucket)
                    cur_src = src_h
                    bucket = {
                        "header": src_h["header"],
                        "oldStart": src_h["oldStart"],
                        "oldLines": src_h["oldLines"],
                        "newStart": src_h["newStart"],
                        "newLines": src_h["newLines"],
                        "lines": [],
                    }
                bucket["lines"].append(ln)
            if bucket:
                new_hunks.append(bucket)
            cur["hunks"] = new_hunks
            cur["truncated"] = True
            cur["omittedLines"] = omitted

        meta = classify_file(cur["path"], cur["isBinary"])
        cur.update(meta)
        cur.pop("_isNew", None)
        cur.pop("_isDel", None)
        files.append(cur)
        cur = None

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            finalize_file()
            parts = line[len("diff --git ") :].split(" ")
            a_path = strip_ab_prefix(unquote_git_path(parts[0])) if parts else ""
            b_path = strip_ab_prefix(unquote_git_path(parts[1])) if len(parts) > 1 else a_path
            cur = {
                "path": b_path,
                "oldPath": a_path,
                "status": "",
                "untracked": False,
                "isBinary": False,
                "additions": 0,
                "deletions": 0,
                "truncated": False,
                "omittedLines": 0,
                "hunks": [],
                "_isNew": False,
                "_isDel": False,
            }
            continue

        if cur is None:
            continue

        if cur_hunk is None:
            if line.startswith("new file mode "):
                cur["_isNew"] = True
                cur["status"] = "A"
                continue
            if line.startswith("deleted file mode "):
                cur["_isDel"] = True
                cur["status"] = "D"
                continue
            if line.startswith("rename from "):
                cur["oldPath"] = unquote_git_path(line[len("rename from ") :])
                cur["status"] = "R"
                continue
            if line.startswith("rename to "):
                cur["path"] = unquote_git_path(line[len("rename to ") :])
                cur["status"] = "R"
                continue
            if line.startswith("--- "):
                p = strip_ab_prefix(unquote_git_path(line[4:]))
                if p:
                    cur["oldPath"] = p
                elif not cur["status"]:
                    cur["_isNew"] = True
                continue
            if line.startswith("+++ "):
                p = strip_ab_prefix(unquote_git_path(line[4:]))
                if p:
                    cur["path"] = p
                elif not cur["status"]:
                    cur["_isDel"] = True
                continue
            if line.startswith("Binary files ") or line.startswith("GIT binary patch"):
                cur["isBinary"] = True
                continue

        hunk_match = HUNK_RE.match(line)
        if hunk_match:
            if cur_hunk is not None:
                cur["hunks"].append(cur_hunk)
            old_num = int(hunk_match.group(1))
            old_lines = int(hunk_match.group(2)) if hunk_match.group(2) is not None else 1
            new_num = int(hunk_match.group(3))
            new_lines = int(hunk_match.group(4)) if hunk_match.group(4) is not None else 1
            cur_hunk = {
                "header": line,
                "oldStart": old_num,
                "oldLines": old_lines,
                "newStart": new_num,
                "newLines": new_lines,
                "lines": [],
            }
            continue

        if cur_hunk is not None:
            if line.startswith("+"):
                cur_hunk["lines"].append(
                    {"type": "add", "oldNum": None, "newNum": new_num, "text": line[1:]}
                )
                cur["additions"] += 1
                new_num += 1
            elif line.startswith("-"):
                cur_hunk["lines"].append(
                    {"type": "del", "oldNum": old_num, "newNum": None, "text": line[1:]}
                )
                cur["deletions"] += 1
                old_num += 1
            elif line.startswith(" "):
                cur_hunk["lines"].append(
                    {"type": "ctx", "oldNum": old_num, "newNum": new_num, "text": line[1:]}
                )
                old_num += 1
                new_num += 1
            elif line.startswith("\\ No newline at end of file"):
                continue

    finalize_file()
    return files


def build_untracked_file_entry(repo: Path, rel_path: str) -> dict[str, Any] | None:
    full_path = repo / rel_path
    if not full_path.is_file():
        return None

    size = full_path.stat().st_size
    with full_path.open("rb") as fh:
        sample = fh.read(8192)
    is_binary = b"\x00" in sample

    meta = classify_file(rel_path, is_binary)
    entry: dict[str, Any] = {
        "path": rel_path,
        "oldPath": rel_path,
        "status": "A",
        "untracked": True,
        "isBinary": is_binary,
        "additions": 0,
        "deletions": 0,
        "truncated": False,
        "omittedLines": 0,
        "hunks": [],
        **meta,
    }

    if is_binary:
        return entry

    if size > MAX_UNTRACKED_BYTES:
        entry["truncated"] = True
        entry["omittedLines"] = 0
        entry["hunks"] = [
            {
                "header": f"@@ arquivo novo muito grande ({size} bytes) @@",
                "oldStart": 0,
                "oldLines": 0,
                "newStart": 1,
                "newLines": 0,
                "lines": [
                    {
                        "type": "omit",
                        "oldNum": None,
                        "newNum": None,
                        "text": f"... conteúdo omitido ({size} bytes excedem o limite de exibição) ...",
                    }
                ],
            }
        ]
        return entry

    text = full_path.read_text(encoding="utf-8", errors="replace")
    all_lines = text.splitlines()
    total = len(all_lines)
    entry["additions"] = total

    if total == 0:
        return entry

    if total > MAX_FILE_DIFF_LINES:
        omitted = total - (KEEP_HEAD_LINES + KEEP_TAIL_LINES)
        diff_lines = [
            {"type": "add", "oldNum": None, "newNum": idx + 1, "text": txt}
            for idx, txt in enumerate(all_lines[:KEEP_HEAD_LINES])
        ]
        diff_lines.append(
            {
                "type": "omit",
                "oldNum": None,
                "newNum": None,
                "text": f"... {omitted} linhas omitidas (arquivo novo com {total} linhas) ...",
            }
        )
        start_tail = total - KEEP_TAIL_LINES
        diff_lines.extend(
            {"type": "add", "oldNum": None, "newNum": start_tail + i + 1, "text": txt}
            for i, txt in enumerate(all_lines[start_tail:])
        )
        entry["truncated"] = True
        entry["omittedLines"] = omitted
    else:
        diff_lines = [
            {"type": "add", "oldNum": None, "newNum": idx + 1, "text": txt}
            for idx, txt in enumerate(all_lines)
        ]

    entry["hunks"] = [
        {
            "header": f"@@ -0,0 +1,{total} @@ (arquivo novo não rastreado)",
            "oldStart": 0,
            "oldLines": 0,
            "newStart": 1,
            "newLines": total,
            "lines": diff_lines,
        }
    ]
    return entry


def get_repo_file_index(repo: Path, extra_paths: list[str]) -> set[str]:
    proc = run_git(repo, ["ls-files"], check=False)
    known = set()
    if proc.returncode == 0:
        for line in proc.stdout.splitlines():
            p = line.strip()
            if p:
                known.add(p)
    known.update(extra_paths)
    return known


def resolve_candidate_ref(
    source_path: str, ref: str, known_files: set[str], basename_map: dict[str, list[str]]
) -> str | None:
    cleaned = ref.strip().strip("`'\"(),;:")
    if not cleaned or cleaned.startswith(("http://", "https://", "mailto:", "#")):
        return None
    cleaned = cleaned.split("#", 1)[0].split("?", 1)[0]
    if not cleaned:
        return None

    source_dir = posixpath.dirname(source_path)
    # 1. Caminho relativo direto
    joined = posixpath.normpath(posixpath.join(source_dir, cleaned)) if source_dir else posixpath.normpath(cleaned)
    if joined in known_files:
        return joined

    # 2. Caminho absoluto a partir da raiz do repo
    norm = posixpath.normpath(cleaned.lstrip("./"))
    if norm in known_files:
        return norm

    # 3. Extensões comuns para imports JS/TS
    for ext in (".ts", ".tsx", ".js", ".jsx", ".py", "/index.ts", "/index.js", "/__init__.py"):
        for base in (joined, norm):
            cand = base + ext
            if cand in known_files:
                return cand

    # 4. Módulo Python pontilhado
    if "." in cleaned and "/" not in cleaned:
        py_cand = cleaned.lstrip(".").replace(".", "/")
        for suffix in (".py", "/__init__.py"):
            if py_cand + suffix in known_files:
                return py_cand + suffix

    # 5. Match único por basename (evita falsos positivos em nomes genéricos como index.html)
    base = posixpath.basename(cleaned)
    if base in basename_map and len(basename_map[base]) == 1 and base not in {
        "index.html",
        "index.js",
        "index.ts",
        "README.md",
        "SKILL.md",
    }:
        return basename_map[base][0]

    return None


def extract_static_hints(
    files: list[dict[str, Any]], known_files: set[str]
) -> list[dict[str, str]]:
    basename_map: dict[str, list[str]] = {}
    for p in known_files:
        basename_map.setdefault(posixpath.basename(p), []).append(p)

    # Ordena caminhos conhecidos por comprimento decrescente para evitar substring fraca
    known_with_slash = sorted([p for p in known_files if "/" in p], key=len, reverse=True)
    hint_map: dict[tuple[str, str, str], set[str]] = {}

    for f in files:
        if f.get("isBinary") or f.get("isNoise"):
            continue
        src = f["path"]
        lang = f.get("language", "text")

        for h in f.get("hunks", []):
            for ln in h.get("lines", []):
                ltype = ln.get("type")
                if ltype not in ("add", "del", "ctx"):
                    continue
                txt = ln.get("text", "")
                if not txt.strip():
                    continue

                targets: list[tuple[str, str]] = []  # (target_path, kind)

                if lang == "python":
                    m = PY_IMPORT_RE.match(txt)
                    if m:
                        mod_group = m.group(1) or m.group(2) or ""
                        for token in mod_group.split(","):
                            tok = token.strip().split(" as ")[0].strip()
                            res = resolve_candidate_ref(src, tok, known_files, basename_map)
                            if res and res != src:
                                targets.append((res, "import"))

                if lang in ("javascript", "typescript", "html"):
                    for m in JS_IMPORT_RE.finditer(txt):
                        res = resolve_candidate_ref(src, m.group(1), known_files, basename_map)
                        if res and res != src:
                            targets.append((res, "import"))

                if lang == "markdown" or f.get("isDoc"):
                    for m in MD_LINK_RE.finditer(txt):
                        res = resolve_candidate_ref(src, m.group(1), known_files, basename_map)
                        if res and res != src:
                            targets.append((res, "doc_ref"))

                # Referências literais a caminhos do repo (ex.: scripts/foo.py, resources/bar.html)
                for m in REPO_PATH_RE.finditer(txt):
                    raw_ref = m.group(0)
                    res = resolve_candidate_ref(src, raw_ref, known_files, basename_map)
                    if res and res != src:
                        kind = "doc_ref" if f.get("isDoc") else "call"
                        targets.append((res, kind))
                    else:
                        # Tenta casar sufixo de caminho conhecido
                        for kp in known_with_slash:
                            if kp != src and (kp.endswith("/" + raw_ref) or kp == raw_ref):
                                kind = "doc_ref" if f.get("isDoc") else "call"
                                targets.append((kp, kind))
                                break

                for tgt, kind in targets:
                    key = (src, tgt, kind)
                    hint_map.setdefault(key, set()).add(ltype)

    hints: list[dict[str, str]] = []
    for (src, tgt, kind), types in sorted(hint_map.items()):
        if "add" in types and "del" not in types:
            status = "added"
        elif "del" in types and "add" not in types:
            status = "removed"
        elif "add" in types and "del" in types:
            status = "modified"
        else:
            status = "unchanged"
        hints.append({"from": src, "to": tgt, "kind": kind, "status": status})

    return hints[:120]


def get_commits_in_scope(repo: Path, mode: str, spec: str) -> list[dict[str, str]]:
    if mode == "wip":
        return []
    args = ["log", "--format=%h%x1f%s%x1f%an%x1f%ad", "--date=short", "-n", "30"]
    if mode == "commit":
        args.extend(["-n", "1", spec])
    else:
        args.append(spec)
    proc = run_git(repo, args, check=False)
    if proc.returncode != 0:
        return []
    commits: list[dict[str, str]] = []
    for line in proc.stdout.splitlines():
        parts = line.split("\x1f")
        if len(parts) == 4:
            commits.append(
                {"sha": parts[0], "subject": parts[1], "author": parts[2], "date": parts[3]}
            )
    return commits


def build_manifest(raw: dict[str, Any], max_hunk_lines: int) -> dict[str, Any]:
    remaining = MAX_MANIFEST_TOTAL_LINES
    manifest_files: list[dict[str, Any]] = []

    for f in raw["files"]:
        preview_lines: list[str] = []
        if not f["isBinary"] and not f["isNoise"] and remaining > 0:
            budget = min(max_hunk_lines, remaining)
            for h in f["hunks"]:
                if len(preview_lines) >= budget:
                    break
                preview_lines.append(h["header"])
                for ln in h["lines"]:
                    if len(preview_lines) >= budget:
                        break
                    prefix = {"add": "+", "del": "-", "ctx": " ", "omit": "#"}.get(ln["type"], " ")
                    preview_lines.append(f"{prefix}{ln['text']}")
            remaining = max(0, remaining - len(preview_lines))

        manifest_files.append(
            {
                "path": f["path"],
                "oldPath": f["oldPath"],
                "status": f["status"],
                "untracked": f.get("untracked", False),
                "kind": f["kind"],
                "language": f["language"],
                "isDoc": f["isDoc"],
                "isTest": f["isTest"],
                "isNoise": f["isNoise"],
                "isBinary": f["isBinary"],
                "additions": f["additions"],
                "deletions": f["deletions"],
                "truncated": f["truncated"],
                "preview": "\n".join(preview_lines),
            }
        )

    return {
        "meta": raw["meta"],
        "stats": raw["stats"],
        "commits": raw["commits"],
        "files": manifest_files,
        "staticHints": raw["staticHints"],
    }


def cmd_extract(args: argparse.Namespace) -> int:
    repo_root = Path(run_git(Path(args.repo).resolve(), ["rev-parse", "--show-toplevel"]).stdout.strip())
    branch = get_current_branch(repo_root)
    branch_sanitized = sanitize_name(branch)
    exclude_spec = [] if args.include_reports else [f":(exclude){REPORTS_REL_DIR}"]

    mode = args.mode
    base_ref = ""
    head_ref = ""
    log_spec = ""
    target_id = ""
    diff_text = ""
    untracked_files: list[str] = []

    if mode == "commit":
        ref = args.commit or "HEAD"
        short_sha = get_short_sha(repo_root, ref)
        target_id = short_sha
        head_ref = short_sha
        log_spec = ref
        proc = run_git(
            repo_root,
            ["show", "--format=", "--patch", "-M", "--no-color", "--unified=3", ref, "--", ".", *exclude_spec],
        )
        diff_text = proc.stdout

    elif mode == "branch":
        head_ref_arg = args.head or "HEAD"
        base_ref = args.base or detect_base_branch(repo_root, head_ref_arg)
        head_sha = get_short_sha(repo_root, head_ref_arg)
        base_sha = get_short_sha(repo_root, base_ref)
        head_ref = head_sha
        target_id = head_sha
        spec = f"{base_ref}...{head_ref_arg}"
        log_spec = f"{base_ref}..{head_ref_arg}"
        proc = run_git(
            repo_root,
            ["diff", "-M", "--no-color", "--unified=3", spec, "--", ".", *exclude_spec],
        )
        diff_text = proc.stdout
        if base_ref == head_ref_arg:
            base_ref = f"{base_ref} ({base_sha})"

    elif mode == "range":
        if not args.range:
            raise RuntimeError("No modo 'range', informe --range A..B.")
        if "..." in args.range:
            a, b = args.range.split("...", 1)
            sep = "..."
        elif ".." in args.range:
            a, b = args.range.split("..", 1)
            sep = ".."
        else:
            raise RuntimeError("Formato inválido para --range. Use A..B ou A...B.")
        sha_a = get_short_sha(repo_root, a)
        sha_b = get_short_sha(repo_root, b)
        base_ref = sha_a
        head_ref = sha_b
        target_id = f"{sha_a}..{sha_b}"
        log_spec = f"{a}..{b}"
        proc = run_git(
            repo_root,
            ["diff", "-M", "--no-color", "--unified=3", f"{a}{sep}{b}", "--", ".", *exclude_spec],
        )
        diff_text = proc.stdout

    elif mode == "wip":
        if has_head_commit(repo_root):
            head_sha = get_short_sha(repo_root, "HEAD")
            target_id = f"wip-{head_sha}"
            head_ref = head_sha
            base_ref = f"HEAD ({head_sha})"
            proc = run_git(
                repo_root,
                ["diff", "-M", "--no-color", "--unified=3", "HEAD", "--", ".", *exclude_spec],
            )
            diff_text = proc.stdout
        else:
            target_id = "wip-initial"
            head_ref = "sem-commit"
            base_ref = "vazio"
            proc = run_git(
                repo_root,
                ["diff", "--cached", "-M", "--no-color", "--unified=3", "--", ".", *exclude_spec],
            )
            diff_text = proc.stdout

        untracked_proc = run_git(
            repo_root, ["ls-files", "--others", "--exclude-standard"], check=False
        )
        if untracked_proc.returncode == 0:
            for line in untracked_proc.stdout.splitlines():
                rel = line.strip()
                if not rel:
                    continue
                if not args.include_reports and (
                    rel == REPORTS_REL_DIR or rel.startswith(REPORTS_REL_DIR + "/")
                ):
                    continue
                untracked_files.append(rel)

    else:
        raise RuntimeError(f"Modo inválido: {mode}")

    files = parse_unified_diff(diff_text)
    existing_paths = {f["path"] for f in files}
    for rel in sorted(untracked_files):
        if rel in existing_paths:
            continue
        entry = build_untracked_file_entry(repo_root, rel)
        if entry:
            files.append(entry)
            existing_paths.add(rel)

    if not files:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": f"Nenhuma alteração encontrada para o modo '{mode}' neste repositório.",
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 2

    # Ordena: código/testes/config/docs primeiro, ruído por último
    files.sort(key=lambda f: (f["isNoise"], f["path"]))

    known_files = get_repo_file_index(repo_root, [f["path"] for f in files])
    static_hints = extract_static_hints(files, known_files)
    commits = get_commits_in_scope(repo_root, mode, log_spec)

    stats = {
        "filesChanged": len(files),
        "additions": sum(f["additions"] for f in files),
        "deletions": sum(f["deletions"] for f in files),
        "docsChanged": sum(1 for f in files if f["isDoc"]),
        "testsChanged": sum(1 for f in files if f["isTest"]),
        "configChanged": sum(1 for f in files if f["isConfig"] and not f["isDoc"]),
        "codeChanged": sum(
            1 for f in files if not f["isDoc"] and not f["isTest"] and not f["isConfig"] and not f["isNoise"]
        ),
        "noiseFiles": sum(1 for f in files if f["isNoise"]),
        "binaryFiles": sum(1 for f in files if f["isBinary"]),
        "truncatedFiles": sum(1 for f in files if f["truncated"]),
        "untrackedFiles": sum(1 for f in files if f.get("untracked")),
    }

    now_iso = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    output_rel = f"{REPORTS_REL_DIR}/{branch_sanitized}/{target_id}.html"
    git_ignored = is_reports_git_ignored(repo_root)

    raw_payload: dict[str, Any] = {
        "meta": {
            "repoName": repo_root.name,
            "repoRoot": str(repo_root),
            "branch": branch,
            "branchSanitized": branch_sanitized,
            "mode": mode,
            "base": base_ref,
            "head": head_ref,
            "targetId": target_id,
            "generatedAt": now_iso,
            "outputRelPath": output_rel,
            "gitIgnored": git_ignored,
            "reportId": f"{repo_root.name}:{branch_sanitized}:{target_id}",
        },
        "stats": stats,
        "commits": commits,
        "files": files,
        "staticHints": static_hints,
    }

    out_raw = Path(args.out_raw)
    out_raw.parent.mkdir(parents=True, exist_ok=True)
    out_raw.write_text(json.dumps(raw_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest_payload = build_manifest(raw_payload, args.max_manifest_hunk_lines)
    out_manifest = Path(args.out_manifest)
    out_manifest.parent.mkdir(parents=True, exist_ok=True)
    out_manifest.write_text(
        json.dumps(manifest_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(
        json.dumps(
            {
                "ok": True,
                "mode": mode,
                "branch": branch,
                "branchSanitized": branch_sanitized,
                "targetId": target_id,
                "outputPathPreview": str(repo_root / output_rel),
                "gitIgnored": git_ignored,
                "stats": stats,
                "staticHintCount": len(static_hints),
                "rawPath": str(out_raw),
                "manifestPath": str(out_manifest),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def build_fallback_semantic(raw: dict[str, Any]) -> dict[str, Any]:
    meta = raw["meta"]
    stats = raw["stats"]
    files = raw["files"]

    groups: dict[str, list[str]] = {
        "codigo": [],
        "testes": [],
        "configuracao": [],
        "documentacao": [],
        "ruido": [],
    }
    for f in files:
        if f["isNoise"]:
            groups["ruido"].append(f["path"])
        elif f["isDoc"]:
            groups["documentacao"].append(f["path"])
        elif f["isTest"]:
            groups["testes"].append(f["path"])
        elif f["isConfig"]:
            groups["configuracao"].append(f["path"])
        else:
            groups["codigo"].append(f["path"])

    theme_labels = [
        ("codigo", "Código-fonte", "Alterações em arquivos de código principal."),
        ("testes", "Testes", "Arquivos de teste adicionados ou atualizados."),
        ("configuracao", "Configuração", "Manifestos e arquivos de configuração."),
        ("documentacao", "Documentação", "Guias, READMEs e documentos alterados."),
        ("ruido", "Ruído e binários", "Lockfiles, gerados ou binários colapsados por padrão."),
    ]
    themes = [
        {"id": tid, "name": name, "summary": summ, "files": groups[tid]}
        for tid, name, summ in theme_labels
        if groups[tid]
    ]

    status_label = {
        "A": "Arquivo adicionado",
        "D": "Arquivo removido",
        "R": "Arquivo renomeado",
        "M": "Arquivo modificado",
    }
    file_notes = {
        f["path"]: {
            "role": f"{f['kind'].capitalize()} ({f['language']})",
            "impact": "baixo" if f["isNoise"] else ("alto" if f["additions"] + f["deletions"] >= 150 else "medio"),
            "beforeSummary": "Não existia antes." if f["status"] == "A" else status_label.get(f["status"], "Versão anterior."),
            "afterSummary": "Removido." if f["status"] == "D" else f"+{f['additions']} / -{f['deletions']} linhas.",
        }
        for f in files
    }

    node_status_map = {"A": "added", "D": "deleted", "R": "renamed", "M": "modified"}
    file_by_path = {f["path"]: f for f in files}
    nodes = [
        {
            "id": f["path"],
            "label": posixpath.basename(f["path"]),
            "kind": f["kind"],
            "group": "documentacao" if f["isDoc"] else ("testes" if f["isTest"] else ("configuracao" if f["isConfig"] else "codigo")),
            "status": node_status_map.get(f["status"], "modified"),
        }
        for f in files
        if not f["isNoise"]
    ]
    node_ids = {n["id"] for n in nodes}

    edges = []
    for h in raw.get("staticHints", []):
        if h["from"] not in node_ids:
            continue
        if h["to"] not in node_ids:
            target_f = file_by_path.get(h["to"])
            nodes.append(
                {
                    "id": h["to"],
                    "label": posixpath.basename(h["to"]),
                    "kind": target_f["kind"] if target_f else classify_file(h["to"], False)["kind"],
                    "group": "contexto",
                    "status": "context",
                }
            )
            node_ids.add(h["to"])
        edges.append(
            {
                "from": h["from"],
                "to": h["to"],
                "status": h["status"],
                "kind": h["kind"],
                "label": h["kind"],
                "before": "Referência não presente antes." if h["status"] == "added" else "Referência existente.",
                "after": "Referência removida." if h["status"] == "removed" else "Referência detectada estaticamente.",
            }
        )

    doc_changes = [
        {
            "file": f["path"],
            "summary": f"{status_label.get(f['status'], 'Alterado')} (+{f['additions']} / -{f['deletions']} linhas).",
            "relatedFiles": [h["to"] for h in raw.get("staticHints", []) if h["from"] == f["path"]][:6],
        }
        for f in files
        if f["isDoc"]
    ]

    hotspots = [
        {
            "file": f["path"],
            "severity": "alta" if f["additions"] + f["deletions"] >= 200 else "media",
            "reason": f"Volume expressivo de mudanças (+{f['additions']} / -{f['deletions']} linhas).",
        }
        for f in sorted(
            [x for x in files if not x["isNoise"]],
            key=lambda x: x["additions"] + x["deletions"],
            reverse=True,
        )[:4]
    ]

    risk = "baixo"
    if stats["codeChanged"] >= 8 or stats["additions"] + stats["deletions"] >= 1000:
        risk = "alto"
    elif stats["codeChanged"] >= 3 or stats["additions"] + stats["deletions"] >= 300:
        risk = "medio"

    return {
        "title": f"Diff {meta['mode'].upper()} — {meta['targetId']}",
        "executiveSummary": (
            f"Relatório gerado automaticamente a partir do diff ({meta['mode']}) sem análise semântica "
            f"adicional. Foram encontrados {stats['filesChanged']} arquivo(s), "
            f"+{stats['additions']} / -{stats['deletions']} linhas e {stats['docsChanged']} documento(s) tocado(s)."
        ),
        "riskLevel": risk,
        "hotspots": hotspots,
        "themes": themes,
        "fileNotes": file_notes,
        "communications": {"nodes": nodes, "edges": edges},
        "flows": [],
        "documentation": {
            "summary": (
                f"{stats['docsChanged']} documento(s) alterado(s) neste escopo."
                if stats["docsChanged"]
                else "Nenhum arquivo de documentação foi alterado neste escopo."
            ),
            "changes": doc_changes,
            "gaps": [],
        },
    }


def merge_semantic(raw: dict[str, Any], semantic: dict[str, Any] | None) -> dict[str, Any]:
    fallback = build_fallback_semantic(raw)
    if not semantic:
        return fallback

    files = raw["files"]
    file_paths = {f["path"] for f in files}
    file_by_path = {f["path"]: f for f in files}

    merged: dict[str, Any] = {
        "title": semantic.get("title") or fallback["title"],
        "executiveSummary": semantic.get("executiveSummary") or fallback["executiveSummary"],
        "riskLevel": semantic.get("riskLevel") if semantic.get("riskLevel") in ("baixo", "medio", "alto") else fallback["riskLevel"],
        "hotspots": semantic.get("hotspots") if isinstance(semantic.get("hotspots"), list) else fallback["hotspots"],
        "themes": [],
        "fileNotes": {},
        "communications": {"nodes": [], "edges": []},
        "flows": semantic.get("flows") if isinstance(semantic.get("flows"), list) else [],
        "documentation": fallback["documentation"],
    }

    # Normaliza temas e garante cobertura de todos os arquivos
    covered: set[str] = set()
    raw_themes = semantic.get("themes") if isinstance(semantic.get("themes"), list) else []
    for idx, t in enumerate(raw_themes):
        if not isinstance(t, dict):
            continue
        t_files = [p for p in t.get("files", []) if p in file_paths]
        if not t_files:
            continue
        covered.update(t_files)
        merged["themes"].append(
            {
                "id": t.get("id") or f"tema-{idx + 1}",
                "name": t.get("name") or f"Tema {idx + 1}",
                "summary": t.get("summary") or "",
                "files": t_files,
            }
        )

    uncovered = [f["path"] for f in files if f["path"] not in covered]
    if uncovered:
        merged["themes"].append(
            {
                "id": "outros-arquivos",
                "name": "Outros arquivos",
                "summary": "Arquivos presentes no diff não agrupados nos temas principais.",
                "files": uncovered,
            }
        )

    # Normaliza fileNotes
    sem_notes = semantic.get("fileNotes") if isinstance(semantic.get("fileNotes"), dict) else {}
    for p, note in fallback["fileNotes"].items():
        custom = sem_notes.get(p) if isinstance(sem_notes.get(p), dict) else {}
        merged["fileNotes"][p] = {
            "role": custom.get("role") or note["role"],
            "impact": custom.get("impact") if custom.get("impact") in ("baixo", "medio", "alto") else note["impact"],
            "beforeSummary": custom.get("beforeSummary") or note["beforeSummary"],
            "afterSummary": custom.get("afterSummary") or note["afterSummary"],
        }

    # Normaliza nós e arestas de comunicação
    comm = semantic.get("communications") if isinstance(semantic.get("communications"), dict) else {}
    raw_nodes = comm.get("nodes") if isinstance(comm.get("nodes"), list) else fallback["communications"]["nodes"]
    raw_edges = comm.get("edges") if isinstance(comm.get("edges"), list) else fallback["communications"]["edges"]

    nodes_by_id: dict[str, dict[str, Any]] = {}
    status_map = {"A": "added", "D": "deleted", "R": "renamed", "M": "modified"}
    for n in raw_nodes:
        if not isinstance(n, dict) or not n.get("id"):
            continue
        nid = str(n["id"])
        nodes_by_id[nid] = {
            "id": nid,
            "label": n.get("label") or posixpath.basename(nid) or nid,
            "kind": n.get("kind") if n.get("kind") in ("code", "doc", "config", "test", "external") else "code",
            "group": n.get("group") or "geral",
            "status": n.get("status") if n.get("status") in ("added", "modified", "deleted", "renamed", "context") else "modified",
        }

    clean_edges: list[dict[str, Any]] = []
    for e in raw_edges:
        if not isinstance(e, dict) or not e.get("from") or not e.get("to"):
            continue
        src, dst = str(e["from"]), str(e["to"])
        if src == dst:
            continue
        for nid in (src, dst):
            if nid not in nodes_by_id:
                f_info = file_by_path.get(nid)
                if f_info:
                    nodes_by_id[nid] = {
                        "id": nid,
                        "label": posixpath.basename(nid),
                        "kind": f_info["kind"],
                        "group": "geral",
                        "status": status_map.get(f_info["status"], "modified"),
                    }
                else:
                    nodes_by_id[nid] = {
                        "id": nid,
                        "label": posixpath.basename(nid) or nid,
                        "kind": "external" if "/" not in nid and "." not in nid else classify_file(nid, False)["kind"],
                        "group": "contexto",
                        "status": "context",
                    }
        clean_edges.append(
            {
                "from": src,
                "to": dst,
                "status": e.get("status") if e.get("status") in ("added", "modified", "removed", "unchanged") else "added",
                "kind": e.get("kind") if e.get("kind") in ("import", "call", "data", "event", "config", "doc_ref") else "call",
                "label": e.get("label") or "",
                "before": e.get("before") or "",
                "after": e.get("after") or "",
            }
        )

    merged["communications"] = {
        "nodes": list(nodes_by_id.values()),
        "edges": clean_edges,
    }

    # Normaliza documentação
    doc = semantic.get("documentation") if isinstance(semantic.get("documentation"), dict) else None
    if doc:
        merged["documentation"] = {
            "summary": doc.get("summary") or fallback["documentation"]["summary"],
            "changes": doc.get("changes") if isinstance(doc.get("changes"), list) else fallback["documentation"]["changes"],
            "gaps": doc.get("gaps") if isinstance(doc.get("gaps"), list) else [],
        }

    return merged


def rebuild_index(repo_root: Path, resources_dir: Path) -> tuple[Path, int]:
    reports_dir = repo_root / REPORTS_REL_DIR
    reports_dir.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, Any]] = []

    for html_file in sorted(reports_dir.glob("*/*.html")):
        try:
            head_chunk = html_file.read_text(encoding="utf-8", errors="replace")[:16384]
        except Exception:
            continue
        m = META_RE.search(head_chunk)
        if not m:
            continue
        try:
            meta = json.loads(html.unescape(m.group(1)))
        except json.JSONDecodeError:
            continue
        rel_href = html_file.relative_to(reports_dir).as_posix()
        meta["href"] = rel_href
        items.append(meta)

    items.sort(key=lambda x: x.get("generatedAt", ""), reverse=True)

    index_template = (resources_dir / "index_template.html").read_text(encoding="utf-8")
    payload = {
        "repoName": repo_root.name,
        "updatedAt": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "reports": items,
    }
    index_html = index_template.replace("/*__INDEX_DATA__*/null", safe_json_for_script(payload))
    index_path = reports_dir / "index.html"
    index_path.write_text(index_html, encoding="utf-8")
    return index_path, len(items)


def cmd_render(args: argparse.Namespace) -> int:
    repo_root = Path(run_git(Path(args.repo).resolve(), ["rev-parse", "--show-toplevel"]).stdout.strip())
    raw_path = Path(args.raw)
    raw = json.loads(raw_path.read_text(encoding="utf-8"))

    semantic: dict[str, Any] | None = None
    if args.semantic:
        sem_path = Path(args.semantic)
        semantic = json.loads(sem_path.read_text(encoding="utf-8"))

    merged_sem = merge_semantic(raw, semantic)
    meta = raw["meta"]
    meta["gitIgnored"] = is_reports_git_ignored(repo_root)

    report_payload = {
        "meta": meta,
        "stats": raw["stats"],
        "commits": raw["commits"],
        "semantic": merged_sem,
        "files": raw["files"],
        "staticHints": raw.get("staticHints", []),
    }

    resources_dir = Path(__file__).resolve().parent.parent / "resources"
    template_path = resources_dir / "report_template.html"
    template_html = template_path.read_text(encoding="utf-8")

    index_meta = {
        "reportId": meta["reportId"],
        "title": merged_sem["title"],
        "branch": meta["branch"],
        "branchSanitized": meta["branchSanitized"],
        "mode": meta["mode"],
        "targetId": meta["targetId"],
        "base": meta["base"],
        "head": meta["head"],
        "generatedAt": meta["generatedAt"],
        "riskLevel": merged_sem["riskLevel"],
        "filesChanged": raw["stats"]["filesChanged"],
        "additions": raw["stats"]["additions"],
        "deletions": raw["stats"]["deletions"],
        "docsChanged": raw["stats"]["docsChanged"],
    }
    escaped_meta = html.escape(json.dumps(index_meta, ensure_ascii=False), quote=True)
    rendered = template_html.replace("__GDI_META__", escaped_meta)
    rendered = rendered.replace("__PAGE_TITLE__", html.escape(f"{merged_sem['title']} — Git Diff Interativo"))
    rendered = rendered.replace("/*__REPORT_DATA__*/null", safe_json_for_script(report_payload))

    out_path = Path(args.out) if args.out else (repo_root / meta["outputRelPath"])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(rendered, encoding="utf-8")

    index_path_str = ""
    report_count = 0
    if not args.no_index:
        idx_path, report_count = rebuild_index(repo_root, resources_dir)
        index_path_str = str(idx_path)

    print(
        json.dumps(
            {
                "ok": True,
                "reportPath": str(out_path),
                "indexPath": index_path_str,
                "reportCount": report_count,
                "gitIgnored": meta["gitIgnored"],
                "usedSemantic": semantic is not None,
                "stats": raw["stats"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extrai diffs Git e renderiza painel HTML interativo offline."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ext = sub.add_parser("extract", help="Extrai raw.json e manifest.json.")
    p_ext.add_argument("--repo", default=".", help="Caminho do repositório Git alvo.")
    p_ext.add_argument("--mode", required=True, choices=["wip", "commit", "branch", "range"])
    p_ext.add_argument("--commit", default="HEAD", help="Ref do commit para --mode commit.")
    p_ext.add_argument("--base", default="", help="Ref base para --mode branch.")
    p_ext.add_argument("--head", default="HEAD", help="Ref head para --mode branch.")
    p_ext.add_argument("--range", default="", help="Intervalo A..B ou A...B para --mode range.")
    p_ext.add_argument("--out-raw", required=True, help="Caminho de saída do raw.json.")
    p_ext.add_argument("--out-manifest", required=True, help="Caminho de saída do manifest.json.")
    p_ext.add_argument(
        "--include-reports",
        action="store_true",
        help="Não excluir docs/git-diff-interativo/ da extração.",
    )
    p_ext.add_argument(
        "--max-manifest-hunk-lines",
        type=int,
        default=80,
        help="Limite de linhas de preview por arquivo no manifest.json.",
    )
    p_ext.set_defaults(func=cmd_extract)

    p_ren = sub.add_parser("render", help="Renderiza o painel HTML e atualiza index.html.")
    p_ren.add_argument("--repo", default=".", help="Caminho do repositório Git alvo.")
    p_ren.add_argument("--raw", required=True, help="Caminho do raw.json gerado pelo extract.")
    p_ren.add_argument("--semantic", default="", help="Caminho opcional do semantic.json.")
    p_ren.add_argument("--out", default="", help="Caminho de saída HTML customizado.")
    p_ren.add_argument("--no-index", action="store_true", help="Não atualizar o index.html.")
    p_ren.set_defaults(func=cmd_render)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
