# Repo Ranker - Repository Risk Scorer - Will Sergeant with AI Assistance

Mini-project for scoring and ranking GitHub repositories based on various risk factors.
Inspired by the methodology from Census 1.
Initial YAML file contains the top starred debian mirrors of github repos on salsa
the output of this tool using that initial dataset was used to determine the priority of packages that we would investigate
Those packages were then sent to basejump for analysis

This tool can be utilized to assess the census 1 risk rank of any publicly facing github project.
the downloaded cve database includes only debian packages.

Note that this repo-ranker is a bonus tool that was developed to assist with the basejump project.
We are providing it here for transparency and potential future use, but it is not a core component of the basejump project itself.

The documentation, code, and supporting data are provided as-is. Apache 2.0 license applies.

## Structure

```
repo-ranker/
├── repo_scorer.py           # Main scoring engine
├── validate_package_list.py # Data validation tool
├── data/
│   ├── baseJump_beta_package_list.yaml  # Package list input
│   ├── baseJump_beta_package_list.md    # Human-readable version
│   └── debian-security-tracker.json     # CVE database (gitignored)
└── outputs/
    └── scoring_results.json     # Scoring results

utilities/                    # Shared utilities (in repo root)
└── github_auth.py           # GitHub API authentication
```

## Scoring Criteria

- **No website URL**: +1 point
- **CVEs**: Medium +1, High +2, Critical +3 points each
- **12-month contributors**:
    - 0 contributors: +5 points
    - 1-3 contributors: +4 points
    - Unknown: +1 point
    - 4+ contributors: +0 points
- **Main language C/C++**: +2 points
- **Network code detected**: +2 points (not yet implemented)
- **Data code detected**: +1 point (not yet implemented)

## Setup

1. Create `.env` file in repository root with `GITHUB_PAT_TOKEN=your_token`
2. Download Debian security tracker data:
    ```bash
    curl -o repo-ranker/data/debian-security-tracker.json \
      https://security-tracker.debian.org/tracker/data/json
    ```

## Usage

### Score a single repository:

```bash
cd repo-ranker
python repo_scorer.py https://github.com/owner/repo
```

### Score multiple repositories from YAML:

```bash
cd repo-ranker
python repo_scorer.py data/baseJump_beta_package_list.yaml -o outputs/results.json
```

### Validate package list data:

```bash
cd repo-ranker
python validate_package_list.py
```

### Test GitHub authentication:

```bash
python -m utilities.github_auth
```
