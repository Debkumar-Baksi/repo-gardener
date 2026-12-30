# repo-gardener

Looks after every public repo you own. It formats code, writes READMEs and guides, fixes
small bugs and updates libraries. Every change arrives as a pull request, so nothing
changes until you merge it.

It runs on GitHub Actions with free services: no server, and your computer can be off.

**[Website](https://debkumar-baksi.github.io/repo-gardener/)** ·
**[Full guide and setup](docs/GUIDE.md)**

| Job | Tool | When |
| --- | --- | --- |
| Format code | ruff, prettier, clang-format, rustfmt | hourly, 2 repos per run |
| README and `docs/GUIDE.md` | Gemini free tier | same visit |
| Small bug fixes | Gemini free tier, syntax-checked | same visit |
| Library updates | Renovate | Mondays |

## Quick start

1. Fork this repo and keep the fork public.
2. Create a [Gemini API key](https://aistudio.google.com/apikey) with billing off.
3. Create a [fine-grained GitHub token](https://github.com/settings/personal-access-tokens/new)
   for all your repositories.
4. Save them in your fork as the Actions secrets `GEMINI_API_KEY` and `GARDENER_TOKEN`.
5. Turn on the workflows in the Actions tab, then run **Tend repos** on one repo.

The [guide](docs/GUIDE.md#set-it-up) has every click and the exact token permissions.

## Good to know

- Private repos, forks, archived repos and empty repos are skipped.
- Google may use free-tier content to improve its products. Only public code is sent.
- AI text and fixes can be wrong. Read them before merging.

## License

[MIT](LICENSE)
