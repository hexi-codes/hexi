from __future__ import annotations

import subprocess
from pathlib import Path


class PathSafetyError(ValueError):
    pass


def resolve_repo_path(repo_root: Path, requested: str) -> Path:
    if not requested:
        raise PathSafetyError("empty path")
    candidate = (repo_root / requested).resolve()
    root = repo_root.resolve()
    if candidate != root and root not in candidate.parents:
        raise PathSafetyError(f"path escapes repo root: {requested}")
    return candidate


class LocalGitWorkspace:
    def __init__(self, cwd: Path) -> None:
        self._cwd = cwd
        self._repo_root, self._is_git_repo = self._discover_repo_root(cwd)
        self._changed_files: set[str] = set()

    @staticmethod
    def _discover_repo_root(cwd: Path) -> tuple[Path, bool]:
        proc = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            return cwd.resolve(), False
        return Path(proc.stdout.strip()).resolve(), True

    def repo_root(self) -> Path:
        return self._repo_root

    def is_git_repo(self) -> bool:
        return self._is_git_repo

    def changed_files(self) -> list[str]:
        return sorted(self._changed_files)

    def read_text(self, path: str, max_chars: int) -> str:
        p = resolve_repo_path(self._repo_root, path)
        if not p.exists():
            raise FileNotFoundError(path)
        content = p.read_text(encoding="utf-8")
        return content[:max_chars]

    def write_text(self, path: str, content: str) -> None:
        p = resolve_repo_path(self._repo_root, path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        self._changed_files.add(p.resolve().relative_to(self._repo_root).as_posix())

    def list_files(self, path: str | None, glob_pattern: str | None, limit: int) -> list[str]:
        if limit < 1:
            raise ValueError("limit must be >= 1")
        base = resolve_repo_path(self._repo_root, path or ".")
        pattern = glob_pattern or "**/*"
        found: list[str] = []

        candidates: list[Path]
        if base.is_file():
            candidates = [base]
        else:
            candidates = list(base.glob(pattern))

        for p in sorted(candidates):
            if not p.is_file():
                continue
            rel = p.resolve().relative_to(self._repo_root).as_posix()
            found.append(rel)
            if len(found) >= limit:
                break
        return found

    def search_text(
        self,
        query: str,
        path: str | None,
        glob_pattern: str | None,
        limit: int,
        max_chars: int,
    ) -> list[dict[str, object]]:
        if not query:
            raise ValueError("query must be non-empty")
        if limit < 1:
            raise ValueError("limit must be >= 1")

        files = self.list_files(path=path, glob_pattern=glob_pattern, limit=1000)
        out: list[dict[str, object]] = []
        for rel in files:
            p = resolve_repo_path(self._repo_root, rel)
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for idx, line in enumerate(text.splitlines(), start=1):
                if query in line:
                    out.append(
                        {
                            "path": rel,
                            "line": idx,
                            "text": line[:max_chars],
                        }
                    )
                    if len(out) >= limit:
                        return out
        return out

    def git_status(self) -> str:
        if not self._is_git_repo:
            if not self._changed_files:
                return "[filesystem mode] no git repository; no tracked changes in current run"
            changed = ", ".join(sorted(self._changed_files))
            return f"[filesystem mode] no git repository; changed_files={changed}"
        proc = subprocess.run(
            ["git", "status", "--short"],
            cwd=self._repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.stdout.strip()

    def git_diff(self, max_chars: int) -> str:
        if not self._is_git_repo:
            if not self._changed_files:
                return "[filesystem mode] git diff unavailable (not a git repository)"
            lines = ["[filesystem mode] git diff unavailable (not a git repository)", "changed_files:"]
            lines.extend(f"- {p}" for p in sorted(self._changed_files))
            return "\n".join(lines)[:max_chars]
        proc = subprocess.run(
            ["git", "diff", "--"],
            cwd=self._repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.stdout[:max_chars]
