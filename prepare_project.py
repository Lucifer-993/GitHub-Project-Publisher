#!/usr/bin/env python3
"""Standalone GitHub readiness scanner and explicit-confirmation publisher."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path


SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build", ".pytest_cache"}
TEXT_SUFFIXES = {
    ".md", ".txt", ".json", ".yml", ".yaml", ".toml", ".ini", ".cfg",
    ".py", ".js", ".ts", ".php", ".sql", ".ps1", ".sh", ".env",
}
SECRET_PATTERNS = [
    re.compile(r"(?i)(?:api[_-]?key|client[_-]?secret|password|access[_-]?token)\s*[:=]\s*[\"'][^\"']{8,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
]

CONTRIBUTING_TEXT = """# Contributing

## Setup
Read the project-specific README before installing dependencies.

## Validation
Run the smallest relevant test or build command and document the exact environment.

## Pull requests
- Keep changes focused.
- Add focused tests.
- Do not commit secrets or private data.
- Describe verification performed.
- Do not claim unrun checks passed.
"""

SECURITY_TEXT = """# Security Policy

Report vulnerabilities privately through GitHub Security Advisories when available.
Do not publish credentials or working exploit details in public issues.

Include affected files, reproduction steps, impact and suggested mitigation.
"""

ISSUE_TEMPLATE = """name: Bug report
description: Report a reproducible bug
labels: ["bug"]
body:
  - type: textarea
    id: problem
    attributes:
      label: Problem
      description: What happened and what was expected?
    validations:
      required: true
  - type: textarea
    id: reproduction
    attributes:
      label: Reproduction
      description: Exact commands and environment.
    validations:
      required: true
"""


def which(name):
    found = shutil.which(name)
    if found:
        return found
    candidates = []
    if name == "git":
        candidates = [r"C:\Program Files\Git\cmd\git.exe", r"C:\Program Files\Git\bin\git.exe"]
    elif name == "gh":
        candidates = [r"C:\Program Files\GitHub CLI\gh.exe"]
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    return None


def run(argv, cwd=None, capture=True):
    environment = os.environ.copy()
    tool_paths = [
        r"C:\Program Files\Git\cmd",
        r"C:\Program Files\GitHub CLI",
    ]
    environment["PATH"] = ";".join(tool_paths) + ";" + environment.get("PATH", "")
    result = subprocess.run(
        argv,
        cwd=cwd,
        env=environment,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
    )
    return result.returncode, (result.stdout or "").strip()


def source_files(root):
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP for part in path.parts):
            continue
        yield path


MIT_LICENSE = """MIT License

Copyright (c) {year} {holder}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


def inspect_project(root, license_name):
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project": str(root),
        "license": license_name,
        "missing": [],
        "findings": [],
        "warnings": [],
        "git": {},
        "detected": detect_project(root),
    }
    for name, purpose in [
        ("README.md", "Project documentation"),
        ("LICENSE", "License"),
        (".gitignore", "Source-control exclusions"),
        ("CONTRIBUTING.md", "Contribution guide"),
        ("SECURITY.md", "Security policy"),
    ]:
        if not (root / name).exists():
            report["missing"].append({"path": name, "purpose": purpose})

    sensitive_name = re.compile(r"(?i)(^|\.)(?:\.env|credentials?|secrets?|.*\.pem|.*\.key)$")
    for path in source_files(root):
        rel = path.relative_to(root).as_posix()
        rel_parts = set(path.relative_to(root).parts)
        if path.name.startswith("test_") or "test" in rel_parts or "tests" in rel_parts:
            continue
        if sensitive_name.search(path.name):
            report["findings"].append({"path": rel, "reason": "Sensitive-looking filename"})
        if path.suffix.lower() in TEXT_SUFFIXES:
            text = path.read_text(encoding="utf-8", errors="replace")
            for pattern in SECRET_PATTERNS:
                if pattern.search(text):
                    report["findings"].append({"path": rel, "reason": "Potential credential or private key"})
                    break

    git = which("git")
    gh = which("gh")
    if not git:
        report["warnings"].append("Git executable is unavailable.")
    else:
        code, status = run([git, "status", "--short", "--branch"], cwd=root)
        report["git"]["status"] = status if code == 0 else "unavailable"
        code, remotes = run([git, "remote", "-v"], cwd=root)
        report["git"]["remotes"] = remotes if code == 0 else ""
        code, inside = run([git, "rev-parse", "--is-inside-work-tree"], cwd=root)
        report["git"]["initialized"] = code == 0 and inside.strip() == "true"
    if not gh:
        report["warnings"].append("GitHub CLI is unavailable.")
    else:
        code, _ = run([gh, "auth", "status"], cwd=root)
        report["github_auth"] = "authenticated" if code == 0 else "not-authenticated"
    return report


def detect_project(root):
    detected = {"languages": [], "validation": [], "release_types": []}
    if (root / "pyproject.toml").exists() or any(root.glob("*.py")):
        detected["languages"].append("Python")
        detected["validation"].append("python -m unittest discover -s tests")
        detected["release_types"].append("source archive")
    if (root / "package.json").exists():
        detected["languages"].append("JavaScript/Node")
        detected["validation"].append("npm test")
        detected["release_types"].append("npm package")
    if (root / "composer.json").exists():
        detected["languages"].append("PHP")
        detected["validation"].append("composer test")
    if (root / "Cargo.toml").exists():
        detected["languages"].append("Rust")
        detected["validation"].append("cargo test")
        detected["release_types"].append("cargo package")
    if (root / "requirements.txt").exists():
        detected["languages"].append("Python")
    if any(root.glob("*.html")) or any(root.glob("*.php")):
        detected["languages"].append("Web")
        detected["release_types"].append("source archive")
    if any(root.glob("*.exe")) or (root / "dist").is_dir():
        detected["release_types"].append("EXE/distribution artifact")
    detected["languages"] = list(dict.fromkeys(detected["languages"]))
    detected["validation"] = list(dict.fromkeys(detected["validation"]))
    detected["release_types"] = list(dict.fromkeys(detected["release_types"]))
    return detected


def create_selected_files(root, license_name, holder, year):
    if license_name == "MIT" and not (root / "LICENSE").exists():
        (root / "LICENSE").write_text(
            MIT_LICENSE.format(holder=holder or "Project contributors", year=year),
            encoding="utf-8",
        )
    if not (root / ".gitignore").exists():
        (root / ".gitignore").write_text(
            "__pycache__/\n*.py[cod]\n.venv/\nvenv/\nnode_modules/\ndist/\nbuild/\n*.log\n.env\n",
            encoding="utf-8",
        )


def create_github_files(root, project_name, description, topics, release, pages=False):
    github = root / ".github"
    templates = github / "ISSUE_TEMPLATE"
    workflows = github / "workflows"
    templates.mkdir(parents=True, exist_ok=True)
    workflows.mkdir(parents=True, exist_ok=True)
    if not (root / "CONTRIBUTING.md").exists():
        (root / "CONTRIBUTING.md").write_text(CONTRIBUTING_TEXT, encoding="utf-8")
    if not (root / "SECURITY.md").exists():
        (root / "SECURITY.md").write_text(SECURITY_TEXT, encoding="utf-8")
    if not (templates / "bug-report.yml").exists():
        (templates / "bug-report.yml").write_text(ISSUE_TEMPLATE, encoding="utf-8")
    pr_template = github / "PULL_REQUEST_TEMPLATE.md"
    if not pr_template.exists():
        pr_template.write_text(
            "# Summary\n\n# Validation\n\n- [ ] Tests pass\n- [ ] Build passes\n"
            "- [ ] Secret scan completed\n- [ ] Documentation updated\n",
            encoding="utf-8",
        )
    validation = github / "workflows" / "validate.yml"
    if not validation.exists():
        detected = detect_project(root)
        languages = detected["languages"]
        if "Python" in languages:
            validation_text = (
                "name: Validate project\n\n"
                "on:\n  push:\n  pull_request:\n  workflow_dispatch:\n\n"
                "permissions:\n  contents: read\n\n"
                "jobs:\n  validate:\n    runs-on: ubuntu-latest\n"
                "    steps:\n"
                "      - uses: actions/checkout@v4\n"
                "      - uses: actions/setup-python@v5\n"
                "        with:\n          python-version: '3.12'\n"
                "      - name: Install and validate\n"
                "        run: |\n"
                "          python -m unittest discover -s tests\n"
            )
        elif "JavaScript/Node" in languages:
            validation_text = (
                "name: Validate project\n\n"
                "on:\n  push:\n  pull_request:\n  workflow_dispatch:\n\n"
                "permissions:\n  contents: read\n\n"
                "jobs:\n  validate:\n    runs-on: ubuntu-latest\n"
                "    steps:\n"
                "      - uses: actions/checkout@v4\n"
                "      - uses: actions/setup-node@v4\n"
                "        with:\n          node-version: '20'\n"
                "      - run: npm ci\n"
                "      - run: npm test\n"
            )
        elif "Rust" in languages:
            validation_text = (
                "name: Validate project\n\n"
                "on:\n  push:\n  pull_request:\n  workflow_dispatch:\n\n"
                "permissions:\n  contents: read\n\n"
                "jobs:\n  validate:\n    runs-on: ubuntu-latest\n"
                "    steps:\n"
                "      - uses: actions/checkout@v4\n"
                "      - uses: dtolnay/rust-toolchain@stable\n"
                "      - run: cargo test --locked\n"
            )
        else:
            validation_text = (
                "name: Validate project\n\n"
                "on:\n  push:\n  pull_request:\n  workflow_dispatch:\n\n"
                "permissions:\n  contents: read\n\n"
                "jobs:\n  validate:\n    runs-on: ubuntu-latest\n"
                "    steps:\n"
                "      - uses: actions/checkout@v4\n"
                "      - name: Review project-specific validation\n"
                "        run: echo 'Add the project test/build command here.'\n"
            )
        validation.write_text(validation_text, encoding="utf-8")
    if release and not (workflows / "release.yml").exists():
        (workflows / "release.yml").write_text(
            "name: Release package\n\n"
            "on:\n  push:\n    tags:\n      - 'v*'\n  workflow_dispatch:\n\n"
            "permissions:\n  contents: write\n\n"
            "jobs:\n  release:\n    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - uses: actions/checkout@v4\n"
            "      - name: Create source archive\n"
            "        run: git archive --format=zip --output "
            + str(project_name) + "-${{ github.ref_name }}.zip HEAD\n"
            "      - name: Upload release asset\n"
            "        uses: softprops/action-gh-release@v2\n"
            "        with:\n          files: "
            + str(project_name) + "-${{ github.ref_name }}.zip\n",
            encoding="utf-8",
        )
    if pages and not (workflows / "pages.yml").exists():
        (workflows / "pages.yml").write_text(
            "name: Deploy Pages\n\n"
            "on:\n  push:\n    branches: [main]\n  workflow_dispatch:\n\n"
            "permissions:\n  contents: read\n  pages: write\n  id-token: write\n\n"
            "concurrency:\n  group: pages\n  cancel-in-progress: true\n\n"
            "jobs:\n  deploy:\n    runs-on: ubuntu-latest\n"
            "    environment:\n"
            "      name: github-pages\n"
            "      url: ${{ steps.deployment.outputs.page_url }}\n"
            "    steps:\n"
            "      - uses: actions/checkout@v4\n"
            "      - uses: actions/configure-pages@v5\n"
            "      - uses: actions/upload-pages-artifact@v3\n"
            "        with:\n          path: .\n"
            "      - id: deployment\n"
            "        uses: actions/deploy-pages@v4\n",
            encoding="utf-8",
        )
    if not (root / "README.md").exists():
        (root / "README.md").write_text(
            f"# {project_name}\n\n"
            f"{description or 'Project documentation.'}\n\n"
            "## Installation\n\nDocument the supported runtime and install command here.\n\n"
            "## Usage\n\nDocument the primary command or application workflow here.\n\n"
            "## Validation\n\nDocument the test/build command and supported environment.\n\n"
            "## License\n\nLicense information is recorded in this repository.\n",
            encoding="utf-8",
        )


def build_archive(root, tag):
    archive = root / f"{root.name}-{tag}.zip"
    if archive.exists():
        archive.unlink()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as package:
        for path in source_files(root):
            if path == archive:
                continue
            package.write(path, path.relative_to(root).as_posix())
    return archive


def publish(root, owner, repo_name, visibility, license_name, tag, holder, year,
            description="", topics=None, branch="main", include_dist=False, assets=None):
    git = which("git")
    gh = which("gh")
    if not git or not gh:
        raise RuntimeError("Git and GitHub CLI are required.")
    code, _ = run([gh, "auth", "status"], cwd=root)
    if code != 0:
        raise RuntimeError("GitHub CLI is not authenticated.")

    create_selected_files(root, license_name, holder, year)
    code, inside = run([git, "rev-parse", "--is-inside-work-tree"], cwd=root)
    if code != 0:
        code, output = run([git, "init", "-b", branch], cwd=root)
        if code != 0:
            raise RuntimeError(output or "Git repository initialization failed.")

    repo = f"{owner}/{repo_name}"
    code, remote = run([git, "remote", "get-url", "origin"], cwd=root)
    if code != 0:
        code, existing = run([gh, "repo", "view", repo, "--json", "name"], cwd=root)
        if code == 0:
            run([git, "remote", "add", "origin", f"https://github.com/{repo}.git"], cwd=root)
        else:
            visibility_flag = "--public" if visibility == "public" else "--private"
            code, output = run(
                [gh, "repo", "create", repo, visibility_flag],
                cwd=root,
                capture=False,
            )
            if code != 0:
                raise RuntimeError(output or "Repository creation failed.")
            code, output = run(
                [git, "remote", "add", "origin", f"https://github.com/{repo}.git"],
                cwd=root,
            )
            if code != 0:
                raise RuntimeError(output or "Origin remote setup failed.")

    run([git, "add", "-A"], cwd=root)
    code, staged = run([git, "diff", "--cached", "--quiet"], cwd=root)
    if code != 0:
        code, output = run([git, "commit", "-m", f"Prepare release {tag}"], cwd=root)
        if code != 0:
            raise RuntimeError(output)
    run([git, "branch", "-M", branch], cwd=root)
    run([git, "push", "-u", "origin", branch], cwd=root, capture=False)

    repo = f"{owner}/{repo_name}"
    edit_args = [gh, "repo", "edit", repo]
    if description:
        edit_args.extend(["--description", description])
    if topics:
        for topic in topics:
            edit_args.extend(["--add-topic", topic])
    if len(edit_args) > 3:
        code, output = run(edit_args, cwd=root)
        if code != 0:
            raise RuntimeError(output or "Repository metadata update failed.")

    code, existing_tag = run([git, "tag", "--list", tag], cwd=root)
    if not existing_tag:
        code, remote_tags = run([git, "ls-remote", "--tags", "origin", f"refs/tags/{tag}"], cwd=root)
        if code == 0 and remote_tags.strip():
            raise RuntimeError(f"Tag {tag} already exists remotely; refusing to overwrite it.")
        code, output = run([git, "tag", "-a", tag, "-m", f"Release {tag}"], cwd=root)
        if code != 0:
            raise RuntimeError(output)
        run([git, "push", "origin", tag], cwd=root, capture=False)

    code, existing_release = run([gh, "release", "view", tag, "--repo", repo], cwd=root)
    if code == 0:
        raise RuntimeError(f"Release {tag} already exists; refusing to overwrite it.")

    archive = build_archive(root, tag)
    release_assets = [str(archive)]
    if include_dist:
        dist = root / "dist"
        if dist.is_dir():
            release_assets.extend(str(path) for path in sorted(dist.rglob("*")) if path.is_file())
    for asset in assets or []:
        asset_path = (root / asset).resolve() if not Path(asset).is_absolute() else Path(asset).resolve()
        if not asset_path.is_file():
            raise RuntimeError(f"Release asset not found: {asset}")
        release_assets.append(str(asset_path))
    release_command = [
        gh, "release", "create", tag, *release_assets,
        "--generate-notes", "--title", f"{repo_name} {tag}",
    ]
    code, output = run(release_command, cwd=root, capture=False)
    if code != 0:
        raise RuntimeError(output or "Release creation failed.")
    return archive


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True)
    parser.add_argument("--owner")
    parser.add_argument("--repo-name")
    parser.add_argument("--visibility", choices=("public", "private"))
    parser.add_argument("--license", dest="license_name", choices=[
        "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause",
        "GPL-3.0-only", "MPL-2.0", "ISC", "Unlicense", "None",
    ], default="None")
    parser.add_argument("--copyright-holder", default="")
    parser.add_argument("--year", default=str(datetime.now().year))
    parser.add_argument("--tag")
    parser.add_argument("--branch", default="main")
    parser.add_argument("--description", default="")
    parser.add_argument("--topics", default="")
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--include-dist", action="store_true")
    parser.add_argument("--asset", action="append", default=[], help="Additional file or path to include in release")
    parser.add_argument("--pages", action="store_true")
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--confirm")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()

    root = Path(args.project).expanduser().resolve()
    if not root.is_dir():
        print(f"ERROR: project directory missing: {root}", file=sys.stderr)
        return 2

    topics = [item.strip() for item in args.topics.split(",") if item.strip()]
    if args.generate:
        create_selected_files(root, args.license_name, args.copyright_holder, args.year)
        create_github_files(
            root,
            args.repo_name or root.name,
            args.description,
            topics,
            args.release,
            args.pages,
        )

    report = inspect_project(root, args.license_name)
    if args.format == "json":
        report["requested"] = {
            "owner": args.owner,
            "repo_name": args.repo_name,
            "visibility": args.visibility,
            "branch": args.branch,
            "description": args.description,
            "topics": topics,
            "tag": args.tag,
            "release": args.release,
            "pages": args.pages,
            "include_dist": args.include_dist,
            "assets": args.asset,
        }
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(f"Project: {root}")
        print(f"License: {args.license_name}")
        print(f"Missing files: {len(report['missing'])}")
        for item in report["missing"]:
            print(f"- {item['path']}: {item['purpose']}")
        print(f"Secret/private-data findings: {len(report['findings'])}")
        for item in report["findings"]:
            print(f"- {item['path']}: {item['reason']}")
        print("Warnings:")
        for warning in report["warnings"]:
            print(f"- {warning}")

    if not args.publish:
        return 1 if report["findings"] else 0
    if not args.owner or not args.repo_name or not args.visibility or not args.tag:
        print("ERROR: owner, repo name, visibility and tag are required for publish.", file=sys.stderr)
        return 3
    expected = f"{args.owner}/{args.repo_name}@{args.visibility}@{args.tag}"
    if args.confirm != expected:
        print(f"ERROR: use --confirm {expected}", file=sys.stderr)
        return 4
    if report["findings"]:
        print("ERROR: potential secrets block publication.", file=sys.stderr)
        return 5
    if args.license_name not in {"MIT", "None"}:
        if not (root / "LICENSE").exists():
            print(
                "ERROR: add the complete official LICENSE text for "
                f"{args.license_name}, then rerun.",
                file=sys.stderr,
            )
            return 6
    try:
        archive = publish(
            root, args.owner, args.repo_name, args.visibility,
            args.license_name, args.tag, args.copyright_holder, args.year,
            args.description, topics, args.branch, args.include_dist, args.asset,
        )
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 7
    print(f"Published archive: {archive}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
