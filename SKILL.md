---
name: github-project-publisher
description: Make a standalone project GitHub-ready and publish it only after explicit requirements and approval.
---

# GitHub Project Publisher

## Activation
Use after an application or tool is built and the user wants it published on GitHub.

## Required inputs
Before repository creation, collect:
- repository owner;
- repository name;
- visibility: public or private;
- license: MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, GPL-3.0-only, MPL-2.0, ISC, Unlicense or no license;
- copyright holder and year, when required by the selected license;
- short description;
- topics;
- default branch;
- release version, or no release;
- whether GitHub Pages is required;
- whether npm, PyPI, Docker, executable or source release is required;
- destructive or deployment approval.

## Execution
1. Preserve existing files and Git history.
2. Inventory the project and identify its real language, framework and build commands.
3. Remove caches, builds, private paths, credentials and generated local configuration.
4. Scan for secrets, private keys and sensitive filenames.
5. Verify or create README, license, `.gitignore`, contributing, security and maintenance files.
6. Confirm documentation matches actual commands and dependencies.
7. Add CI only for commands proven to exist.
8. Configure least-privilege GitHub Actions permissions.
9. Generate a release archive or package only from reviewed source.
10. Preview repository creation, commit, push, tag and release.
11. Stop for explicit approval before public creation or any write operation.
12. Publish and verify repository, branch, workflow, release and asset.

## License decision
- MIT: simple permissive license.
- Apache-2.0: permissive license with patent terms.
- BSD-2-Clause/BSD-3-Clause: short permissive licenses.
- GPL-3.0-only: copyleft; identify redistribution obligations.
- MPL-2.0: file-level copyleft.
- ISC: short permissive license.
- Unlicense: dedicate the work to the public domain where legally applicable.
- None: no license grant; not the same as public domain.

Do not choose a license for the user. Present tradeoffs and ask for the intended license.

## Safety gates
- No public repository without explicit visibility approval.
- No token in source, logs or archive.
- No force-push.
- No history rewrite.
- No existing release/tag overwrite.
- No production deployment unless explicitly approved.
- No automatic database deletion or destructive migration.
- No secret-bearing archive.

## Expected deliverables
- GitHub publication plan;
- license and repository metadata;
- CI/release workflow;
- clean source archive;
- repository URL;
- branch and commit;
- tag and release URL;
- unresolved risks.
