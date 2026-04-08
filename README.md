# sig-basejump

A student project intended to help provide a "Jumpstart" for people interested in deploying the OSPS Security Baseline.

by Kiran Chana, Kavoi Mutisya, & Will Sergeant

## Running BaseJump with uv

```bash
uv sync
uv run python main.py --repo google/jsonnet
```

To scan the checked-in package list instead of a single repository:

```bash
uv run python main.py --repos-file basejump/inputs/baseJump_final_package_list.yaml
```

If you want higher GitHub API limits, copy `.env.example` to `.env` and set `GITHUB_PAT_TOKEN`. Without it, BaseJump still runs against public repositories with GitHub's unauthenticated rate limits.
