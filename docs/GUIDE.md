# Guide

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [Set it up](#set-it-up)
- [Everyday use](#everyday-use)
- [Settings](#settings)
- [Safety and privacy](#safety-and-privacy)
- [Troubleshooting](#troubleshooting)
- [Run it locally](#run-it-locally)
- [Project files](#project-files)

## What it does

| Feature | Details |
| --- | --- |
| Formats code | Python and notebooks (ruff), JavaScript, TypeScript and CSS (prettier), C, C++ and Java (clang-format), Rust (rustfmt). Layout only. |
| Writes docs | Creates or improves `README.md` and `docs/GUIDE.md` from the source code. |
| Fixes small bugs | Up to 5 AI-suggested edits per visit, in Python, JavaScript, C and C++ files. |
| Updates libraries | Renovate updates versions listed in files such as `requirements.txt` and `package.json`. |
| Finds new repos | Reads your repo list on every run. New repos go first. |

It does not add features, tests or licenses to your repos, and it never merges anything.

## How it works

**Tend repos** runs every hour:

1. It lists your public repos and drops forks, archived repos, empty repos, your profile
   repo, itself, and anything you excluded.
2. It picks up to 2. Repos it has never visited come first, newest first. After that, a
   repo is due again only if it has new commits and 14 days have passed.
3. It skips a repo that still has a gardener pull request open. If 10 or more are open in
   total, only repos created in the last 7 days are visited.
4. It clones the repo, asks Gemini for the docs, runs the formatters, then asks Gemini for
   small fixes.
5. It opens up to two pull requests: one for docs (`gardener/docs`) and one for code
   (`gardener/code`).
6. It saves the visit in `state.json`.

If the free Gemini quota runs out, nothing is published for that repo and a later run
tries again.

**Update libraries** runs every Monday. It gives Renovate the same list of repos, with at
most 2 open Renovate pull requests in each. Releases younger than 7 days are held back.

## Set it up

You need a GitHub account and a Google account.

### 1. Fork the repo

Open [repo-gardener](https://github.com/Debkumar-Baksi/repo-gardener), click **Fork**, then
**Create fork**. Keep it public: standard GitHub Actions runners are free for public repos,
while private repos use up a monthly allowance.

You don't need to enter your username anywhere. The code uses whoever owns the fork.

Optional: delete `state.json` in your fork. It is the original owner's visit log. If you
keep it, a repo of yours with the same name as one listed there may be visited late.

### 2. Get a Gemini key

1. Open <https://aistudio.google.com/apikey> and sign in.
2. Click **Create API key** and copy it.
3. Leave billing off, so the key can't cost you anything.

### 3. Get a GitHub token

Open <https://github.com/settings/personal-access-tokens/new> and fill in:

- **Token name:** `repo-gardener`
- **Resource owner:** your account
- **Expiration:** your choice. The gardener stops when the token expires.
- **Repository access:** **All repositories**. This is what covers repos you create later.
- **Repository permissions:**

| Permission | Access |
| --- | --- |
| Contents | Read and write |
| Pull requests | Read and write |
| Issues | Read and write |
| Workflows | Read and write |
| Commit statuses | Read and write |
| Dependabot alerts | Read-only |

GitHub adds Metadata (read-only) by itself. Click **Generate token** and copy it now,
because it is shown only once.

### 4. Save both as secrets

In your fork, open **Settings > Secrets and variables > Actions**. Under **Repository
secrets**, click **New repository secret** and add each one:

| Name | Value |
| --- | --- |
| `GARDENER_TOKEN` | the GitHub token |
| `GEMINI_API_KEY` | the Gemini key |

Never put either one in a file, an issue or a chat.

### 5. Turn on the workflows

GitHub switches workflows off in new forks.

1. Open the **Actions** tab and confirm that you want to enable workflows.
2. Open **Tend repos** in the sidebar. If it says it is disabled, click **Enable workflow**.
3. Do the same for **Update libraries**.

The hourly schedule is now on.

### 6. Try one repo

1. In **Actions > Tend repos**, click **Run workflow**.
2. Type the name of one small public repo, such as `my-project`, and start it.
3. Open the run to follow the log. A visit usually takes a few minutes.
4. Look at the pull requests in that repo.

Then run **Update libraries** once if you don't want to wait for Monday. It covers all your
repos at once, so expect a batch of pull requests.

## Everyday use

Find open pull requests at <https://github.com/pulls>. Before merging, check:

| Pull request | Check |
| --- | --- |
| Update README and guide | Are the commands and claims true? |
| Format code | Usually fine. Layout only. |
| Fix small issues | Read each listed fix. They pass a syntax check but have not been run. |
| Library updates | Test big version jumps, such as 1.x to 2.x. |

- **Decline a change:** close the pull request. It won't come back until you push new commits.
- **Undo a merge:** open the merged pull request and click **Revert**.
- **Skip a repo:** add the topic `no-gardener` to it.
- **Visit a repo now:** use **Run workflow** with its name. Close or merge its open gardener
  pull requests first.
- **Pause everything:** disable both workflows in the Actions tab.
- **Renew the token:** create a new one and update the `GARDENER_TOKEN` secret.

## Settings

Edit `config.json`:

| Setting | Default | Meaning |
| --- | --- | --- |
| `owner` | empty | Whose repos to tend. Empty means the owner of this copy. |
| `exclude` | `["repo-gardener"]` | Repo names to skip. Your profile repo is always skipped. |
| `opt_out_topic` | `no-gardener` | GitHub topic that opts a repo out. |
| `repos_per_run` | `2` | Most repos to visit in one run. |
| `max_open_prs` | `10` | Pause older repos once this many pull requests are open. |
| `days_between_visits` | `14` | Shortest gap between visits to one repo. |
| `models` | two Gemini models | Tried in order when one is busy or out of quota. |

Schedules are the `cron` lines in `.github/workflows/`, in UTC. Renovate's settings are in
`renovate-global.json`, and a repo's own Renovate config is respected.

## Safety and privacy

- **Your main branch:** in the repos it tends, it only pushes to its own `gardener/` branches.
- **What Gemini sees:** file names, source code and docs from public repos. Files that look
  like secrets, such as `.env` and `*.pem`, have their contents left out. A key pasted into
  ordinary code would still be sent, and it is already public, so revoke it.
- **Free-tier data:** Google may use free-tier content to improve its products.
- **AI fixes:** an edit is dropped if the text doesn't match exactly once or the file stops
  passing a syntax check. That does not prove the fix is right.
- **Old READMEs:** if a new README would lose links or images, the old one is kept.
- **The token** can change code in all your repos. Only give trusted people write access to
  your fork, because they could use its secrets. If the token leaks, delete it at
  <https://github.com/settings/personal-access-tokens>.

## Troubleshooting

| You see | Do this |
| --- | --- |
| `GARDENER_TOKEN is not set` | Add the secret with exactly that name, under Repository secrets. |
| `401` from GitHub | The token expired or was copied wrongly. Make a new one. |
| `403` from GitHub | A permission is missing. Compare with the table in step 3. |
| `free AI quota is used up` | Nothing to fix. A later run tries again. |
| `HTTP 400` or `403` from a Gemini model | Check the Gemini key. |
| `HTTP 404` from a Gemini model | The model was retired. Put a current name in `models`. |
| `is not an eligible repo` | It is private, a fork, archived, empty or excluded. |
| `a gardener pull request is still open` | Merge or close it first. |
| No hourly runs | Check that the workflow is enabled. GitHub often starts scheduled runs late. |

## Run it locally

You need Python 3.10 or newer and Git. A dry run prints the changes and pushes nothing.

```sh
pip install ruff clang-format
export GITHUB_REPOSITORY_OWNER=your-username   # PowerShell: $env:GITHUB_REPOSITORY_OWNER="your-username"
python gardener.py --list
python gardener.py --repo my-project --dry-run
python -m unittest discover tests
```

Without `GEMINI_API_KEY`, a dry run only formats. For JavaScript and Rust, install prettier
and rustfmt too.

## Project files

| File | Purpose |
| --- | --- |
| `gardener.py` | The whole agent. Python standard library only. |
| `config.json` | Settings |
| `state.json` | Visit log, updated automatically |
| `renovate-global.json` | Renovate settings |
| `.github/workflows/garden.yml` | Hourly visits |
| `.github/workflows/libraries.yml` | Monday library updates |
| `tests/` | Tests, with GitHub and Gemini faked |
| `index.html` | The project website |
