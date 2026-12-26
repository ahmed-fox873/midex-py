#!/usr/bin/env python3
"""Mirror publish/ into the repository clone, refusing to delete tracked files.

Why this exists: `rsync --delete publish/ repo/` has twice removed files that
live only in the repository. `be0726b` deleted `workers/` and it took a day to
notice; on 24 December it wiped tracked files again and was caught only because
`git status` was read before the commit. Remembering is not a guard.

The rule: every tracked file must exist in the source, or be on the explicit
keep list. If a tracked file would be deleted, print it and exit 2 without
touching anything. Then run rsync with the same keep list excluded.

  python3 tools/mirror.py            # repo and source default below
  python3 tools/mirror.py REPO SRC
  python3 tools/mirror.py --check    # compare only, never rsync
"""
import os
import subprocess
import sys

DEFAULT_REPO = "/workspace/midex-repo3"
DEFAULT_SRC = "/workspace/publish"

# Tracked paths allowed to exist only in the repository, with the reason.
KEEP = {
    "workers/": "the Worker source and its test; it is deployed by hand, not published",
    ".git/": "repository metadata",
    ".gitignore": "repository metadata",
}


def keep_reason(path):
    for prefix, why in KEEP.items():
        if path == prefix.rstrip("/") or path.startswith(prefix):
            return why
    return None


def tracked(repo):
    out = subprocess.run(["git", "-C", repo, "ls-files"], check=True,
                         capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if line.strip()]


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    check_only = "--check" in argv
    repo = args[0] if args else DEFAULT_REPO
    src = args[1] if len(args) > 1 else DEFAULT_SRC

    if not os.path.isdir(os.path.join(repo, ".git")):
        print("refusing: %s is not a git clone" % repo, file=sys.stderr)
        return 3
    if not os.path.isdir(src):
        print("refusing: source %s does not exist" % src, file=sys.stderr)
        return 3

    missing = []
    kept = []
    for path in tracked(repo):
        why = keep_reason(path)
        if why:
            kept.append((path, why))
            continue
        if not os.path.isfile(os.path.join(src, path)):
            missing.append(path)

    if missing:
        print("refusing: the mirror would delete %d tracked file(s) that %s does not have:"
              % (len(missing), src), file=sys.stderr)
        for path in missing[:40]:
            print("  - " + path, file=sys.stderr)
        if len(missing) > 40:
            print("  ... and %d more" % (len(missing) - 40), file=sys.stderr)
        print("\nNothing was copied or deleted. If those files belong in the repository only, "
              "add their prefix to KEEP in tools/mirror.py with the reason.", file=sys.stderr)
        return 2

    print("guard: %d tracked file(s), %d kept in the repository only, 0 would be deleted"
          % (len(tracked(repo)), len(kept)))
    if check_only:
        return 0

    cmd = ["rsync", "-a", "--delete", "--exclude", ".git"]
    for prefix in KEEP:
        if prefix != ".git":
            cmd += ["--exclude", prefix.rstrip("/")]
    cmd += ["--exclude", "_test", src.rstrip("/") + "/", repo.rstrip("/") + "/"]
    subprocess.run(cmd, check=True)
    print("mirrored: %s -> %s" % (src, repo))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
