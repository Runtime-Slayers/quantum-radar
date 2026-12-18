#!/usr/bin/env bash
# QEMWS Defense-Grade GitHub Repository Protection, Secret Scanning & Pages Configuration
# Safety: Runs in --dry-run preview mode by default. Pass --apply to execute API calls.

set -euo pipefail

REPO="${GITHUB_REPOSITORY:-Runtime-Slayers/quantum-radar}"
BRANCH="${PROTECTED_BRANCH:-main}"
APPLY=0

if [[ "${1:-}" == "--apply" ]]; then
  APPLY=1
elif [[ "${1:-}" != "" && "${1:-}" != "--dry-run" ]]; then
  echo "Usage: $0 [--dry-run | --apply]" >&2
  exit 2
fi

if ! command -v gh >/dev/null 2>&1; then
  echo "[ERROR] GitHub CLI (gh) is required. Install from https://cli.github.com/ and run 'gh auth login'." >&2
  exit 1
fi

RULESET_PAYLOAD=$(cat <<JSON
{
  "name": "QEMWS Main Defense-Grade Protection",
  "target": "branch",
  "enforcement": "active",
  "conditions": {
    "ref_name": {
      "include": ["refs/heads/${BRANCH}"],
      "exclude": []
    }
  },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    { "type": "required_signatures" },
    {
      "type": "pull_request",
      "parameters": {
        "required_approving_review_count": 1,
        "dismiss_stale_reviews_on_push": true,
        "require_code_owner_review": true,
        "require_last_push_approval": true,
        "required_review_thread_resolution": true
      }
    },
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": true,
        "required_status_checks": [
          { "context": "Hardware Architecture Audit (S0-S7 + Sprint 1)" },
          { "context": "Core Simulation & CAD Suite (Python 3.12)" },
          { "context": "Analyze (python)" },
          { "context": "Analyze (actions)" },
          { "context": "Secret Scanning Gate (gitleaks)" },
          { "context": "Python SAST & Supply-Chain (bandit / pip-audit / SBOM)" }
        ]
      }
    }
  ]
}
JSON
)

SEC_PAYLOAD='{"security_and_analysis":{"secret_scanning":{"status":"enabled"},"secret_scanning_push_protection":{"status":"enabled"},"dependabot_security_updates":{"status":"enabled"}}}'
PAGES_PAYLOAD='{"build_type":"workflow"}'

echo "=== QEMWS GitHub Protection Dry-Run Preview ==="
echo "Repository : ${REPO}"
echo "Branch     : ${BRANCH}"
echo "Mode       : $([[ ${APPLY} -eq 1 ]] && echo 'APPLY (LIVE)' || echo 'DRY-RUN (no mutations)')"
echo ""
echo "[1/3] Branch Ruleset Payload (POST /repos/${REPO}/rulesets):"
echo "${RULESET_PAYLOAD}"
echo ""
echo "[2/3] Security & Secret Scanning Payload (PATCH /repos/${REPO}):"
echo "${SEC_PAYLOAD}"
echo ""
echo "[3/3] GitHub Pages Workflow Source Payload (PUT /repos/${REPO}/pages):"
echo "${PAGES_PAYLOAD}"
echo ""

if [[ ${APPLY} -eq 0 ]]; then
  echo "[DRY-RUN COMPLETE] Review payloads above, then run: $0 --apply"
  exit 0
fi

echo "[APPLY] Applying branch protection ruleset..."
echo "${RULESET_PAYLOAD}" | gh api "repos/${REPO}/rulesets" --method POST --input -

echo "[APPLY] Enabling Secret Scanning, Push Protection, and Dependabot Security Updates..."
echo "${SEC_PAYLOAD}" | gh api "repos/${REPO}" --method PATCH --input -

echo "[APPLY] Setting GitHub Pages build source to GitHub Actions (.github/workflows/pages.yml)..."
echo "${PAGES_PAYLOAD}" | gh api "repos/${REPO}/pages" --method PUT --input - || \
  echo "${PAGES_PAYLOAD}" | gh api "repos/${REPO}/pages" --method POST --input -

echo "[DONE] GitHub defense-grade repository protections configured on ${REPO}."
