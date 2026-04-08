# AI/LLM Manual Assessment: google/jsonnet

**Repo:** https://github.com/google/jsonnet
**Date:** 2026-03-17
**Assessor:** AI/LLM (GitHub Copilot)
**Purpose:** Ground truth for validating basejump automated findings

---

## Assessment Summary

| #   | Requirement ID | Expected Result | Confidence |
| --- | -------------- | --------------- | ---------- |
| 1   | OSPS-BR-03.01  | **PASS**        | High       |
| 2   | OSPS-BR-03.02  | **PASS**        | High       |
| 3   | OSPS-GV-02.01  | **PASS**        | High       |
| 4   | OSPS-LE-02.01  | **PASS**        | High       |
| 5   | OSPS-LE-02.02  | **PASS**        | High       |
| 6   | OSPS-LE-03.01  | **PASS**        | High       |
| 7   | OSPS-LE-03.02  | **PASS**        | High       |
| 8   | OSPS-QA-01.01  | **PASS**        | High       |
| 9   | OSPS-QA-01.02  | **PASS**        | High       |
| 10  | OSPS-QA-02.01  | **PASS**        | Medium     |
| 11  | OSPS-QA-05.01  | **PASS**        | High       |
| 12  | OSPS-QA-05.02  | **PASS**        | Medium     |

**Active checks: 12 PASS, 0 FAIL, 6 NA**

---

## Detailed Findings

### OSPS-BR-03.01 — Official channel URIs use encrypted transport

**Expected: PASS**

**Evidence:**

- `html_url`: https://github.com/google/jsonnet — HTTPS ✓
- `clone_url`: https://github.com/google/jsonnet.git — HTTPS ✓
- `svn_url`: https://github.com/google/jsonnet — HTTPS ✓
- `ssh_url`: git@github.com:google/jsonnet.git — SSH (encrypted) ✓
- `homepage`: https://jsonnet.org — HTTPS ✓

All official project channel URIs use encrypted transport.

**Confidence:** High — all URLs are standard GitHub HTTPS/SSH endpoints plus an HTTPS homepage.

---

### OSPS-BR-03.02 — Distribution URIs use encrypted transport

**Expected: PASS**

**Evidence:**

- Release `tarball_url` / `zipball_url` are GitHub-generated → always HTTPS ✓
- Release assets `browser_download_url` are GitHub-hosted → always HTTPS ✓
- `downloads_url`: GitHub API endpoint → HTTPS ✓
- Homepage (https://jsonnet.org) is HTTPS ✓
- 5 releases examined (v0.22.0-rc1 through v0.20.0), all use HTTPS download URLs

No insecure distribution channels found.

**Confidence:** High

---

### OSPS-GV-02.01 — Public discussion mechanisms exist

**Expected: PASS**

**Evidence:**

- `has_issues`: true (178 open issues, actively used)
- README also links to a Google Groups discussion forum: https://groups.google.com/g/jsonnet
- Even without checking `has_discussions`, `has_issues = true` is sufficient for a PASS

**Confidence:** High

---

### OSPS-LE-02.01 — Source code license is OSI-approved

**Expected: PASS**

**Evidence:**

- LICENSE file contains Apache License Version 2.0
- GitHub API `license.key` = `apache-2.0`
- Apache-2.0 is in the OSI-approved set ✓

**Confidence:** High

---

### OSPS-LE-02.02 — Released assets have OSI-approved license

**Expected: PASS**

**Evidence:**

- Releases exist (41 tags, 5+ GitHub Releases with assets)
- Source license is Apache-2.0 (OSI-approved) ✓
- GitHub auto-generated source archive tarballs include the LICENSE file

**Confidence:** High

---

### OSPS-LE-03.01 — License maintained in LICENSE file

**Expected: PASS**

**Evidence:**

- `LICENSE` file exists at repository root (11,358 bytes)
- Contains full Apache License 2.0 text
- GitHub community profile `files.license` will be populated

**Confidence:** High

---

### OSPS-LE-03.02 — License included in releases

**Expected: PASS**

**Evidence:**

- Repository has a LICENSE file → auto-included in GitHub's generated source archive tarballs/zipballs for every release
- Releases exist
- LICENSE is at root, so it's included in source archives

**Confidence:** High

---

### OSPS-QA-01.01 — Repository publicly readable at static URL

**Expected: PASS**

**Evidence:**

- Repository cloned without authentication ✓
- `private`: false, `visibility`: public
- Static URL: https://github.com/google/jsonnet

**Confidence:** High

---

### OSPS-QA-01.02 — Public commit history available

**Expected: PASS**

**Evidence:**

- Public repository → full commit history visible ✓
- `git log` shows complete history with authors and dates
- 15,890 objects in the repo

**Confidence:** High

---

### OSPS-QA-02.01 — Dependency list for direct language dependencies

**Expected: PASS**

**Evidence:**

- Primary languages: C++ (dominant), Python, Jsonnet
- C/C++ has no standard package manager — basejump's check explicitly exempts C, C++, Shell, etc. from dep-file requirements
- Python: `pyproject.toml` exists with `[build-system] requires = ["setuptools >= 72.2"]` and `setup.py` exists
- The check should see C++ as exempt and Python as covered by `pyproject.toml` / `setup.py`

**Note:** The C++ deps are vendored in `third_party/` (json, md5, rapidyaml) with no formal package manager. Basejump exempts C++ from this check.

**Confidence:** Medium — depends on how basejump calculates "significant" languages. If C++ is >95% of code and Python is <5%, Python might fall below the significance threshold, making the check N/A (still passes). If Python IS significant, pyproject.toml covers it.

---

### OSPS-QA-05.01 — No generated executables in VCS

**Expected: PASS**

**Evidence:**

- Searched for executable extensions: `.exe`, `.dll`, `.so`, `.jar`, `.class`, `.pyc`, `.whl`, `.deb`, `.rpm`, etc.
- Found: 3 `.bin` files:
    - `python/testdata/binary1230123.bin`
    - `python/testdata/binary123.bin`
    - `test_suite/lib/nonutf8.bin`
- `.bin` IS in basejump's executable extensions list
- However, these are test data files, not generated executables

**IMPORTANT NOTE:** Basejump may FAIL this check because it pattern-matches on `.bin` extension. These are legitimate test fixture files containing binary data for testing jsonnet's binary import functionality. This is a potential false positive scenario.

**My assessment:** PASS (these are test data, not generated executables)
**Basejump likely result:** FAIL (pattern match on `.bin` extension)

**Confidence:** High for my assessment, but basejump may disagree.

---

### OSPS-QA-05.02 — No unreviewable binary artifacts in VCS

**Expected: PASS**

**Evidence:**

- Searched for non-exempt binary extensions: `.zip`, `.tar`, `.gz`, `.db`, `.sqlite`, `.wasm`, `.o`, `.obj`
- Found: None
- There ARE 564 font files (`.otf`, `.eot`, `.woff`) in `doc/third_party/MathJax-2.7.2/fonts/` — but fonts are explicitly EXEMPT in basejump's check
- There are 41 image files (`.png`, `.svg`, etc.) — also exempt
- The 3 `.bin` files exist but `.bin` may or may not be in the binary artifacts list (it's primarily in the executable list for QA-05.01)

**Confidence:** Medium — depends on whether `.bin` is checked here too.

---

## Notes for Test Validation

### Key uncertainties / potential basejump disagreements:

1. **QA-05.01**: Basejump may FAIL due to `.bin` test data files being pattern-matched as executables — these are test fixtures, not generated executables
2. **QA-02.01**: Depends on language significance thresholds; C++ is exempt, Python has `pyproject.toml`

### Data the basejump tool will fetch:

- `repo_metadata`: public, has_issues=true, homepage=https://jsonnet.org, all HTTPS URLs
- `community_profile`: files.license (apache-2.0), files.readme, files.contributing (CONTRIBUTING)
- `languages`: C++ (dominant), Python, Jsonnet, C, Shell, etc.
- `repo_tree`: ~3000+ blobs including 3 `.bin` files, 564 font files (exempt)
- `releases`: 5 most recent, all with HTTPS URLs
- `root_contents`: standard top-level listing
