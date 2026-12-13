"""A small user-space project workspace for Rebuild Mode."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re


MAX_FILE_BYTES = 64 * 1024
PROJECT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
ALLOWED_SUFFIXES = {
    ".css",
    ".html",
    ".js",
    ".json",
    ".md",
    ".py",
    ".toml",
    ".txt",
}


class DeveloperWorkspaceError(ValueError):
    """Raised when a local developer workspace request is unsafe or invalid."""


@dataclass(frozen=True)
class DeveloperProject:
    name: str
    path: Path


class DeveloperWorkspace:
    """Keep Rebuild projects inside one bounded, non-system directory."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = Path(root or Path.home() / ".aven" / "rebuild").expanduser()
        self.projects_root = self.root / "projects"

    def _project_name(self, value: str) -> str:
        name = value.strip()
        if not PROJECT_NAME_RE.fullmatch(name):
            raise DeveloperWorkspaceError(
                "Proje adı 1-64 karakter olmalı; harf, sayı, nokta, alt çizgi veya tire kullan."
            )
        return name

    def _project(self, value: str, *, create: bool = False) -> DeveloperProject:
        name = self._project_name(value)
        path = self.projects_root / name
        if create:
            path.mkdir(parents=True, exist_ok=True)
        elif not path.is_dir():
            raise DeveloperWorkspaceError(f"Proje bulunamadı: {name}")
        return DeveloperProject(name=name, path=path)

    def _file(self, project: str, relative: str) -> Path:
        if not relative.strip():
            raise DeveloperWorkspaceError("Dosya yolunu yazmalısın.")
        relative_path = Path(relative.strip())
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise DeveloperWorkspaceError("Dosya yalnızca proje klasörü içinde olabilir.")
        if relative_path.name.startswith("."):
            raise DeveloperWorkspaceError("Gizli dosyalar geliştirici alanında yazılamaz.")
        if relative_path.suffix.casefold() not in ALLOWED_SUFFIXES:
            raise DeveloperWorkspaceError(
                "İzin verilen dosyalar: .py, .js, .html, .css, .json, .toml, .md, .txt"
            )
        project_path = self._project(project, create=True).path.resolve()
        candidate = (project_path / relative_path).resolve()
        if candidate != project_path and project_path not in candidate.parents:
            raise DeveloperWorkspaceError("Dosya proje klasörünün dışına çıkamaz.")
        return candidate

    def status(self) -> str:
        count = len(self.list_projects())
        return (
            "REBUILD geliştirici alanı\n"
            f"Kök: {self.root}\n"
            f"Projeler: {count}\n"
            "Yetki: yalnızca Aven kullanıcısının yerel dosyaları; root/sistem alanı yok"
        )

    def list_projects(self) -> list[str]:
        if not self.projects_root.is_dir():
            return []
        return sorted(
            path.name
            for path in self.projects_root.iterdir()
            if path.is_dir() and PROJECT_NAME_RE.fullmatch(path.name)
        )

    def init_project(self, name: str) -> str:
        project = self._project(name, create=True)
        manifest_path = project.path / "project.json"
        main_path = project.path / "main.py"
        readme_path = project.path / "README.md"
        if not manifest_path.exists():
            manifest_path.write_text(
                json.dumps(
                    {
                        "name": project.name,
                        "version": "0.1.0",
                        "entry": "main.py",
                        "mode": "rebuild-local",
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
        if not main_path.exists():
            main_path.write_text(
                '"""Aven Rebuild local project."""\n\n\n'
                "def main():\n"
                '    print("Proje hazır.")\n\n\n'
                'if __name__ == "__main__":\n'
                "    main()\n",
                encoding="utf-8",
            )
        if not readme_path.exists():
            readme_path.write_text(
                f"# {project.name}\n\nAven Rebuild yerel proje alanı.\n",
                encoding="utf-8",
            )
        return f"Proje hazır: {project.path}"

    def write_file(self, project: str, relative: str, content: str) -> str:
        if "\x00" in content:
            raise DeveloperWorkspaceError("Dosya içeriği geçersiz.")
        encoded = content.encode("utf-8")
        if len(encoded) > MAX_FILE_BYTES:
            raise DeveloperWorkspaceError("Tek dosya en fazla 64 KiB olabilir.")
        target = self._file(project, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(encoded)
        return f"Dosya yazıldı: {target}"

    def read_file(self, project: str, relative: str) -> str:
        target = self._file(project, relative)
        if not target.is_file():
            raise DeveloperWorkspaceError(f"Dosya bulunamadı: {relative}")
        if target.stat().st_size > MAX_FILE_BYTES:
            raise DeveloperWorkspaceError("Dosya 64 KiB sınırını aşıyor.")
        return target.read_text(encoding="utf-8")
