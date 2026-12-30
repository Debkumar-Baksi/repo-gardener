# repo-gardener

Looks after every public repo I own. It runs on GitHub Actions and suggests changes
through pull requests. It never pushes to a main branch and never merges.

| Job | How | When |
| --- | --- | --- |
| Format code | ruff, prettier, clang-format, rustfmt | hourly, 2 repos at a time |
| README and `docs/GUIDE.md` | Gemini free tier | same visit |
| Small bug fixes | Gemini free tier, syntax-checked | same visit |
| Library updates | Renovate | Mondays |

New repos go to the front of the line. A repo is visited again only after new commits,
and at most every 14 days.

## Setup

1. Push this folder to a **public** repo named `repo-gardener`. Actions minutes are free
   for public repos.
2. Create a Gemini key at <https://aistudio.google.com/apikey>. Leave billing off, so it
   can't cost anything.
3. Create a fine-grained token at <https://github.com/settings/personal-access-tokens/new>:
   - Repository access: **All repositories** (this is what covers future repos)
   - Read and write: Contents, Pull requests, Issues, Workflows, Commit statuses
   - Read-only: Dependabot alerts
4. In the `repo-gardener` repo, open Settings > Secrets and variables > Actions and add
   `GARDENER_TOKEN` and `GEMINI_API_KEY`.
5. Actions > Tend repos > Run workflow. Enter one repo name to try it first.

When the token expires, make a new one and replace the secret.

## Control

- Skip a repo: give it the topic `no-gardener`, or add it to `exclude` in `config.json`.
- Decline a change: close the pull request.
- Pace and limits: `config.json`.
- Stop everything: disable the workflows in the Actions tab.

## Limits

- Private repos, forks and archived repos are skipped. Google may use free-tier content to
  improve its products, so only code that is already public is sent.
- AI text and fixes can be wrong. Read them before merging.
- HTML is not auto-formatted, because that can break Flask and Django templates.
- Renovate can only update libraries listed in a file such as `requirements.txt`.

## Try it locally

```
pip install ruff clang-format
python gardener.py --repo Slot_Machine --dry-run
python -m unittest discover tests
```
