#!/usr/bin/env python3
"""Validate ProseGuard's cross-agent skill and plugin package manifests."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_file(path: Path) -> str:
    if not path.exists():
        raise SystemExit(f"Missing required file: {path.relative_to(ROOT)}")
    return path.read_text(encoding="utf-8")


def main() -> None:
    skill = read_file(ROOT / "SKILL.md")
    readme = read_file(ROOT / "README.md")
    changelog = read_file(ROOT / "CHANGELOG.md")
    claude_plugin = json.loads(read_file(ROOT / ".claude-plugin" / "plugin.json"))
    claude_market = json.loads(read_file(ROOT / ".claude-plugin" / "marketplace.json"))
    cursor_plugin = json.loads(read_file(ROOT / ".cursor-plugin" / "plugin.json"))
    pkg = json.loads(read_file(ROOT / "package.json"))
    openai_yaml = read_file(ROOT / "agents" / "openai.yaml")

    yaml_match = re.match(r"\A---\n(.*?)\n---\n", skill, re.DOTALL)
    if not yaml_match:
        raise SystemExit("SKILL.md must start with YAML frontmatter.")
    yaml_meta = yaml_match.group(1)

    skill_ver_m = re.search(r'(?m)^\s+version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$', yaml_meta)
    if not skill_ver_m:
        raise SystemExit("SKILL.md metadata.version missing.")
    skill_ver = skill_ver_m.group(1)

    ch_ver_m = re.search(r"(?m)^## ([0-9]+\.[0-9]+\.[0-9]+)\b", changelog)
    if not ch_ver_m:
        raise SystemExit("CHANGELOG.md version heading missing.")
    ch_ver = ch_ver_m.group(1)

    versions = {
        skill_ver,
        ch_ver,
        str(claude_plugin.get("version", "")),
        str(cursor_plugin.get("version", "")),
    }
    if len(versions) != 1:
        raise SystemExit(f"Version mismatch across manifests: {sorted(versions)}")

    if claude_plugin.get("skills") != ["./"]:
        raise SystemExit(".claude-plugin/plugin.json must set skills to ['./']")
    if "skills" in cursor_plugin:
        raise SystemExit(".cursor-plugin/plugin.json must omit 'skills' so Cursor loads root SKILL.md")
    if pkg.get("pi", {}).get("skills") != ["./"]:
        raise SystemExit("package.json pi.skills must point to ['./']")
    if "display_name:" not in openai_yaml or "default_prompt:" not in openai_yaml:
        raise SystemExit("agents/openai.yaml missing required fields.")
    if not claude_market.get("plugins"):
        raise SystemExit(".claude-plugin/marketplace.json must define plugins.")

    for ref in (
        "references/sepia-protocol.md",
        "references/humanizer-patterns.md",
        "references/humanize-loop.md",
        "references/playbooks.md",
    ):
        if not (ROOT / ref).exists():
            raise SystemExit(f"Missing reference file: {ref}")

    if "mermaid" not in readme:
        raise SystemExit("README.md should include Mermaid diagrams.")

    print(f"Package validation passed (version {skill_ver}).")


if __name__ == "__main__":
    main()
