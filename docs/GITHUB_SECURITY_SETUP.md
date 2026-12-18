# QEMWS Defense-Grade GitHub Security & Pages Setup Guide

This guide documents how to enforce branch protection, supply-chain scanning, signed commits, and automated GitHub Pages deployment for `Runtime-Slayers/quantum-radar`.

---

## 1. Automated Repository Security Controls (Committed in Repo)

| Control | File | Purpose |
| :--- | :--- | :--- |
| **Security & SAST CI** | [`.github/workflows/security.yml`](../.github/workflows/security.yml) | Runs **CodeQL** (`python` & `actions`), **Gitleaks** git secret scanning, **Bandit** Python SAST, **pip-audit** CVE checks, and **CycloneDX SBOM** export. All third-party GitHub Actions are pinned to 40-character commit SHAs. |
| **Core & Hardware CI** | [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) | Runs OpenCASCADE runtime (`libgl1` + `libglu1-mesa`), `pytest -v`, and the full `S0`–`S7` hardware verification audit with SHA-pinned Actions. |
| **Code Ownership** | [`.github/CODEOWNERS`](../.github/CODEOWNERS) | Requires explicit `@Runtime-Slayers` owner review on `hardware/`, `cad_models/`, `qemws_core/`, `.github/`, `docker/`, `scripts/`, `docs/DRDO_PDR_PACKAGE.md`, `LICENSE`, and `SECURITY.md`. |
| **Dependency Bot** | [`.github/dependabot.yml`](../.github/dependabot.yml) | Weekly security & version update PRs for `pip` and `github-actions`. |
| **Governance Policy** | [`SECURITY.md`](../SECURITY.md) | Documents responsible disclosure, mandatory commit signing on `main`, and dual-use SCOMET/Wassenaar/EAR/ITAR export controls. |

---

## 2. Applying Live GitHub Protection Rules (`gh` CLI)

Preview the exact API payloads without changing anything:

```bash
bash scripts/configure_github_protection.sh --dry-run
```

Once verified (and authenticated with `gh auth login` as repository admin), apply:

```bash
bash scripts/configure_github_protection.sh --apply
```

This enforces on `main`:
1. **Pull Request + CODEOWNER Approval** (`required_approving_review_count: 1`, `dismiss_stale_reviews_on_push: true`, `require_code_owner_review: true`, `require_last_push_approval: true`).
2. **Signed Commits Required** (`required_signatures` rule). Configure local SSH commit signing with:
   ```bash
   git config --global gpg.format ssh
   git config --global user.signingkey ~/.ssh/id_ed25519.pub
   git config --global commit.gpgsign true
   ```
3. **No Force-Push / No Deletion** (`non_fast_forward`, `deletion`).
4. **Required Status Checks**:
   - `Hardware Architecture Audit (S0-S7 + Sprint 1)`
   - `Core Simulation & CAD Suite (Python 3.12)`
   - `Analyze (python)` & `Analyze (actions)` (CodeQL)
   - `Secret Scanning Gate (gitleaks)`
   - `Python SAST & Supply-Chain (bandit / pip-audit / SBOM)`

---

## 3. Manual GitHub Web UI Equivalent (If `gh` CLI Is Not Used)

1. **Settings → Rules → Rulesets → New branch ruleset** targeting `main`:
   - Enable *Restrict deletions*, *Block force pushes*, *Require signed commits*, *Require a pull request before merging* (1 approval, dismiss stale reviews, require review from Code Owners, require approval of most recent pushable commit), and *Require status checks to pass* (select the 6 checks above).
2. **Settings → Code security**:
   - Enable *Secret scanning*, *Push protection*, *Dependabot alerts*, and *Dependabot security updates*.
3. **Settings → Pages → Build and deployment → Source**:
   - Select **GitHub Actions** so [`.github/workflows/pages.yml`](../.github/workflows/pages.yml) deploys `cad_output/` (`qemws_cad_viewer.html`) automatically on pushes to `main`.
