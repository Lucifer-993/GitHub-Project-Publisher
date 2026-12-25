# GitHub Project Publisher

A standalone GitHub publishing skill and prompt. It is not coupled to the Universal Engineering Team package.

## Files
- `SKILL.md` - reusable skill definition
- `github-publish.prompt.md` - user-facing Copilot/OpenCode prompt
- `prepare_project.py` - local readiness and optional publisher tool
- `templates/` - issue and pull-request templates

## Preview

```powershell
python prepare_project.py --project C:\path\to\project --owner OWNER --repo-name REPOSITORY --visibility public --license MIT --copyright-holder "NAME" --year 2026
```

The preview does not create, push, tag or publish.

## Publish

```powershell
python prepare_project.py --project C:\path\to\project --owner OWNER --repo-name REPOSITORY --visibility public --license MIT --copyright-holder "NAME" --year 2026 --tag v1.0.0 --publish --confirm OWNER/REPOSITORY@public@v1.0.0
```

Publishing requires Git and GitHub CLI authentication:

```powershell
gh auth login
gh auth refresh -h github.com -s workflow,repo
```

## Full standalone workflow

Generate missing documentation, CI and release files:

```powershell
python prepare_project.py --project C:\path\to\project --repo-name Example-Tool --description "Example tool" --topics python,windows --license MIT --copyright-holder "NAME" --year 2026 --generate --release
```

The generator detects Python, Node, PHP, Rust and web projects and creates a project-appropriate validation workflow.
For a public release:

```powershell
python prepare_project.py --project C:\path\to\project --owner OWNER --repo-name Example-Tool --visibility public --license MIT --copyright-holder "NAME" --year 2026 --description "Example tool" --topics python,windows --tag v1.0.0 --generate --release --include-dist --publish --confirm OWNER/Example-Tool@public@v1.0.0
```

GitHub Pages can be requested with `--pages`. Add extra release files with repeated `--asset dist/app.exe`.

## For VS Code, Copilot or OpenCode agents
Place `copilot-instructions.md` and `agent.md` under the agent environment, or give the agent:

1. `SKILL.md`
2. `github-publish.prompt.md`
3. `prepare_project.py`

The agent should run preview, generate only after requirements are known, and publish only with exact explicit confirmation.


---

## 💖 Support the Developer & Keep It Free

If this toolbox saved your billable hours and improved your workflow, consider supporting development and future maintenance:

* **Developer:** Ashapura Digitals ([https://bhashya.in/ad](https://bhashya.in/ad))
* **Support the project:** [Buy me a Chai](https://sultansingh.in/support/)
* **Bug reports and ideas:** [Report a bug or suggest an improvement](https://sultansingh.in/report/)
