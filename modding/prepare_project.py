#!/usr/bin/env python3
# GPL-3.0-or-later. Prepare private Unity workspaces from OriPort's public sources.
# This is source staging only; it does not build an APK or import a game.
import argparse
import json
from pathlib import Path
import shutil
import sys

VERSION = "2022.3.62f3"
HYBRID = "https://github.com/focus-creative-games/hybridclr_unity.git#v9.1.0"


def prepare(repo, project, kind):
    repo, project = Path(repo).resolve(), Path(project).resolve()
    if project == repo or repo in project.parents:
        raise ValueError("Choose a Unity workspace OUTSIDE the Git repository.")
    if not (project / "Assets").is_dir():
        raise ValueError("Create an empty Unity project first.")
    manifest = project / "Packages/manifest.json"
    version = project / "ProjectSettings/ProjectVersion.txt"
    if not manifest.is_file() or not version.is_file():
        raise ValueError("Expected an existing Unity project with Packages and ProjectSettings.")
    if not any(line.strip() == f"m_EditorVersion: {VERSION}" for line in version.read_text().splitlines()):
        raise ValueError(f"Unity {VERSION} is required.")
    data = json.loads(manifest.read_text(encoding="utf-8-sig"))
    marker = project / ".ori-mod-workspace.json"
    if marker.exists():
        raise ValueError("This workspace was already prepared. Use a fresh project.")

    copies, generated = [], {}
    if kind == "template":
        source = repo / "converter/TemplateProject/Assets"
        for name in ("Editor", "TemplateScripts"):
            copies.append((source / name, project / "Assets" / name))
    elif kind == "runtime":
        source = repo / "converter/HybridClrSpike/Assets"
        for name in ("Boot", "Editor", "Hot"):
            copies.append((source / name, project / "Assets" / name))
        port = repo / "unity/Assets/OriPort"
        runtime = project / "Assets/OriPortRuntime"
        compat = project / "Assets/OriPortCompat"
        android = project / "Assets/Plugins/Android"
        for f in sorted((port / "Platform").glob("*.cs")):
            copies.append((f, runtime / f.name))
        for f in sorted((port / "Compat").rglob("*.cs")):
            copies.append((f, compat / f.relative_to(port / "Compat")))
        if not any(d.parent == runtime for _, d in copies):
            raise ValueError("Platform sources missing.")
        if not any(compat in d.parents for _, d in copies):
            raise ValueError("Compatibility sources missing.")
        copies.extend([
            (port / "Android/java/com", android / "com"),
            (port / "Android/AndroidManifest.xml", android / "AndroidManifest.xml"),
            (port / "Android/icon", project / "Assets/AppIcon"),
        ])
        generated[runtime / "OriPort.Runtime.asmdef"] = {
            "name": "OriPort.Runtime", "references": ["OriPort.Compat"], "autoReferenced": True
        }
        generated[compat / "OriPort.Compat.asmdef"] = {
            "name": "OriPort.Compat", "references": [], "autoReferenced": True
        }
        generated[project / "Assets/HybridCLR/Generate/HybridCLRGenerated.asmdef"] = {
            "name": "HybridCLRGenerated", "references": [], "autoReferenced": False
        }
        dependencies = data.setdefault("dependencies", {})
        existing = dependencies.get("com.code-philosophy.hybridclr")
        if existing is not None and existing != HYBRID:
            raise ValueError("A different HybridCLR version is already present.")
        dependencies["com.code-philosophy.hybridclr"] = HYBRID
    else:
        raise ValueError("Unknown workspace kind.")

    # Check every input and output before copying anything.
    for src, dst in copies:
        if not src.exists():
            raise ValueError(f"Missing source: {src}")
        if dst.exists():
            raise ValueError(f"Will not overwrite: {dst}")
    for dst in generated:
        if dst.exists():
            raise ValueError(f"Will not overwrite: {dst}")

    for src, dst in copies:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
    for dst, value in generated.items():
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    if kind == "runtime":
        manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    marker.write_text(json.dumps({"kind": kind, "unity": VERSION}, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {kind} source workspace: {project}")
    if kind == "runtime":
        print("NOT ready to build: install HybridCLR, generate kit and patched DLLs, and stage converter/glue/settings.")
        print("Do not install an APK with the upstream application ID; isolation must be checked first.")
    else:
        print("Next: open the project in Unity and run BuildTemplate.Run using the Android module.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("template", "runtime"))
    parser.add_argument("project", type=Path, help="Existing empty Unity 2022.3.62f3 project outside this repository")
    args = parser.parse_args()
    try:
        prepare(Path(__file__).resolve().parents[1], args.project, args.kind)
    except (OSError, ValueError) as exc:
        print(f"Preparation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
