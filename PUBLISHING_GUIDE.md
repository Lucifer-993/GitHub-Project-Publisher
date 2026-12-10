# Publishing Guide for AI Agents

## Phase 1 - discovery
Inspect the project. Detect language, test/build commands, existing Git state and remote.

## Phase 2 - requirements
Collect owner, repository name, visibility, license, description, topics, branch, release and Pages requirements.

## Phase 3 - preview
Run with `--generate` only when the user wants missing files created.
Run the tool without `--publish` to inspect missing files and secrets.

## Phase 4 - approval
Present the exact repository, visibility, license, tag and asset plan.
Do not proceed unless the user approves exact values.

## Phase 5 - publish
Require GitHub CLI authentication and least-privilege token scopes.
Do not force-push or delete existing tags/releases.
Refuse publication if potential secrets are found.

## Phase 6 - verification
Verify:
- repository URL and visibility;
- branch and commit;
- workflow files;
- tag;
- release URL;
- downloadable assets;
- unresolved Pages or deployment settings.
