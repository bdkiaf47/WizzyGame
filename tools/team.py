"""Read-only Git refresh and deterministic Roblox Studio MCP source planner."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
MAIN = "refs/remotes/origin/main"
VAULT = "obsidian-vault/WizzyGame"
SERVICES = {
    ("ReplicatedStorage",), ("ServerScriptService",), ("ServerStorage",),
    ("StarterPlayer", "StarterPlayerScripts"),
    ("StarterPlayer", "StarterCharacterScripts"),
    ("StarterGui",), ("Workspace",), ("ReplicatedFirst",),
}

def git(*args, check=True, timeout=45):
    result = subprocess.run(
        ["git", "-C", str(ROOT), *args], capture_output=True,
        encoding="utf-8", errors="replace", timeout=timeout,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )
    if check and result.returncode:
        raise RuntimeError("git " + args[0] + " failed: " + result.stderr.strip())
    return result

def refresh():
    git("rev-parse", "--is-inside-work-tree")
    git("fetch", "--no-tags", "origin", "refs/heads/main:" + MAIN)
    revision = git("rev-parse", "--verify", MAIN).stdout.strip()
    head = git("rev-parse", "HEAD").stdout.strip()
    branch = git("branch", "--show-current").stdout.strip() or "(detached HEAD)"
    ahead, behind = map(int, git("rev-list", "--left-right", "--count", f"HEAD...{revision}").stdout.split())
    vault = git("cat-file", "-e", f"{revision}:{VAULT}/Home.md", check=False).returncode == 0
    return {
        "approved_revision": revision, "local_head": head, "branch": branch,
        "commits_ahead_of_main": ahead, "commits_missing_from_main": behind,
        "design_vault_exists": vault,
        "working_tree": git("status", "--porcelain=v1").stdout.splitlines(),
    }

def print_hook(state):
    rev = state["approved_revision"]
    message = (
        f"Git refresh succeeded. Approved main revision: {rev}. "
        f"Current branch: {state['branch']}; commits missing from main: "
        f"{state['commits_missing_from_main']}; commits ahead: "
        f"{state['commits_ahead_of_main']}. "
    )
    if state["design_vault_exists"]:
        message += (
            f"The game design source of truth is the Obsidian vault at {VAULT} on approved main. "
            "Before design or implementation work, read its 'How this vault works' note and the notes for "
            "the task. Only notes with status approved or implemented are authoritative. "
        )
    else:
        message += "The design vault is not on approved main yet; do not invent game mechanics. "
    if state["commits_missing_from_main"]:
        message += "Branch lacks approved main commits: protect local work and integrate safely before editing. "
    if state["working_tree"]:
        message += "Working tree has changes: inspect and preserve them. "
    message += "Follow AGENTS.md; refresh again before pushing completed task work."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                            "additionalContext": message}}))

def source_mapping(rel):
    parts = rel.parts
    if len(parts) < 2 or parts[0] != "src":
        raise ValueError(f"Not a source path: {rel}")
    dirs = parts[1:-1]
    if not any(tuple(dirs[:len(s)]) == s for s in SERVICES):
        raise ValueError(f"Unmapped Roblox service or container: {rel}")
    name = parts[-1]
    for ext, cls in ((".server.luau", "Script"), (".server.lua", "Script"),
                     (".client.luau", "LocalScript"), (".client.lua", "LocalScript"),
                     (".luau", "ModuleScript"), (".lua", "ModuleScript")):
        if name.endswith(ext):
            name = name[:-len(ext)]
            break
    else:
        raise ValueError(f"Unsupported source suffix: {rel}")
    for part in (*dirs, name):
        if not part or part.startswith(".") or "." in part or any(ord(c) < 32 for c in part):
            raise ValueError(f"Invalid Roblox path segment {part!r}: {rel}")
    return (*dirs, name), cls

def normalized_hash(data):
    text = data.decode("utf-8")
    if text.startswith("\ufeff"):
        raise ValueError("Source has UTF-8 BOM; save as UTF-8 without BOM")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def entry(rel, data):
    path, cls = source_mapping(rel)
    return {"file": rel.as_posix(), "instance_path": list(path),
            "class": cls, "sha256_lf": normalized_hash(data)}

def list_files():
    result = []
    for path in sorted((ROOT / "src").rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Symlinks not supported in src: {path}")
        if path.is_file() and path.suffix.lower() in (".lua", ".luau"):
            result.append(entry(path.relative_to(ROOT), path.read_bytes()))
    return result

def validate(entries):
    seen = set()
    parent_names = {}
    for item in entries:
        key = tuple(x.casefold() for x in item["instance_path"])
        if key in seen:
            raise ValueError("Duplicate Studio target: " + ".".join(item["instance_path"]))
        seen.add(key)
        for i in range(1, len(key)):
            prefix = key[:i]
            actual = tuple(item["instance_path"][:i])
            old = parent_names.setdefault(prefix, actual)
            if old != actual:
                raise ValueError("Ambiguous parent case: " + ".".join(actual))
    if seen.intersection(parent_names):
        raise ValueError("A script path also serves as a container; explicit migration required.")

def plan(base):
    entries = list_files()
    validate(entries)
    result = {"checkout_head": git("rev-parse", "HEAD", check=False).stdout.strip() or None,
              "scripts": entries, "removal_candidates": [],
              "note": "Read-only plan. Includes working-tree sources; verify Studio via MCP. No automatic deletes."}
    if base:
        if base.startswith("-"):
            raise ValueError("Invalid base commit")
        revision = git("rev-parse", "--verify", base + "^{commit}").stdout.strip()
        old_paths = git("ls-tree", "-r", "--name-only", "-z", revision, "--", "src").stdout.split("\0")
        old = {}
        for path in old_paths:
            if path.endswith((".lua", ".luau")):
                # Get original bytes to avoid text-mode conversion.
                raw = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{revision}:{path}"], timeout=45)
                item = entry(Path(path), raw)
                old[tuple(item["instance_path"])] = item
        validate(list(old.values()))
        current = {tuple(item["instance_path"]): item for item in entries}
        for path, item in current.items():
            before = old.get(path)
            item["change"] = ("added" if before is None else
                              "class_changed" if before["class"] != item["class"] else
                              "modified" if before["sha256_lf"] != item["sha256_lf"] else
                              "unchanged")
            if before:
                item["previous_sha256_lf"] = before["sha256_lf"]
        result["base_revision"] = revision
        result["removal_candidates"] = [item for path, item in old.items() if path not in current]
    print(json.dumps(result, indent=2, ensure_ascii=True))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="Fetch approved main and show status; no merge")
    sub.add_parser("hook", help="Claude UserPromptSubmit hook")
    plan_parser = sub.add_parser("plan", help="Generate read-only Studio source plan")
    plan_parser.add_argument("--base", help="Previous verified deployment commit")
    args = parser.parse_args()
    try:
        if args.command == "plan":
            plan(args.base)
        else:
            state = refresh()
            if args.command == "hook":
                print_hook(state)
            else:
                print(json.dumps(state, indent=2))
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Team sync/plan failed: {exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
