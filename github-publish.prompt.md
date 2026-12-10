---
description: Prepare a project for GitHub according to user-selected visibility, license and release requirements.
---

# Prompt: GitHub Project Publisher

First collect:
1. Project root
2. GitHub owner
3. Repository name
4. Public or private
5. License choice
6. Copyright holder and year
7. Description and topics
8. Release version or no release
9. Deployment, package or Pages requirements
10. Explicit approval

Use `--generate --release` after requirements are confirmed. The tool may generate README,
license, `.gitignore`, community files and project-appropriate GitHub Actions workflows.

For immutable release assets, use `--include-dist` or repeat `--asset <path>`.

Run a local readiness preview before changing GitHub.

```powershell
python prepare_project.py --project <project> --owner <owner> --repo-name <name> --visibility <public|private> --license <license> --copyright-holder "<holder>" --year <year> --tag <tag>
```

Return:
- missing or unsafe files;
- secret/private-data findings;
- license implications;
- CI and release requirements;
- exact preview commands;
- unresolved approval requirements.

Do not create the repository, push, tag or publish until the user approves the exact owner, name, visibility and license.
