#!/usr/bin/env bash
# Require a reviewed pull request with green checks for every change to main.
# Needs GITEA_URL, GITEA_REPO (owner/name) and GITEA_TOKEN.
set -euo pipefail

curl -fsS -X POST "$GITEA_URL/api/v1/repos/$GITEA_REPO/branch_protections" \
  -H "Authorization: token $GITEA_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "rule_name": "main",
    "enable_push": false,
    "enable_status_check": true,
    "status_check_contexts": ["CI / lint*", "CI / test*"],
    "required_approvals": 1,
    "dismiss_stale_approvals": true,
    "block_admin_merge_override": true
  }'
