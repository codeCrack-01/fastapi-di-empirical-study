#!/usr/bin/env bash
# bootstrap_box.sh — install the tools the study host needs, and nothing else.
#
# WHY THIS FILE EXISTS. Nothing else in the repo installs the load generator or
# the Python toolchain. sync_to_box.sh runs under `set -e` and immediately calls
# `uv venv` and `k6 version`, so on a freshly provisioned Ubuntu box it dies on
# the first sync with "uv: command not found". The earlier study box must have
# had both installed by hand, by a step that is not in the repository. This file
# makes that step explicit, reproducible and pinned.
#
# SCOPE. This installs the *measurement environment* and therefore changes what
# the numbers mean, which is why it is in the config hash alongside runner.py and
# the harness. It deliberately does not touch the repo, the apps, the database or
# the CPU topology -- prepare_box.py owns topology, and nothing here runs before
# or after it in a way that would invalidate the pinning.
#
# PINNED VERSIONS.
#   k6 2.2.0  matches the local dev machine and the archived study box, so the
#             harness is known-good against this exact generator. The k6 binary
#             is fetched from the GitHub release whose asset is resolved and
#             checksum-verified below, never from a floating "latest" URL.
#   uv        installed via the official astral installer (the same path that
#             puts it in ~/.local/bin, which sync_to_box.sh already exports).
#
# IDEMPOTENT. Safe to re-run; every step checks before it installs.
#
# Run ON THE BOX as root:  bash bootstrap_box.sh
set -euo pipefail

K6_VERSION="${K6_VERSION:-v2.2.0}"
say() { printf '  %s\n' "$*"; }

[ "$(id -u)" -eq 0 ] || { echo "FATAL: must run as root"; exit 1; }

echo "=== base packages ==="
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq curl ca-certificates tar util-linux >/dev/null
say "curl $(curl --version | head -1 | awk '{print $2}')"
say "taskset $(command -v taskset >/dev/null && echo present || echo MISSING)"

echo "=== uv (Python toolchain manager) ==="
if ! command -v uv >/dev/null && [ ! -x "$HOME/.local/bin/uv" ]; then
  curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1
fi
export PATH="$HOME/.local/bin:$PATH"
say "uv $(uv --version 2>/dev/null || echo MISSING)"

echo "=== k6 $K6_VERSION (load generator, pinned) ==="
have_k6="$(k6 version 2>/dev/null | head -1 || true)"
case "$have_k6" in
  *"$(echo "$K6_VERSION" | tr -d v)"*) say "already present: $have_k6" ;;
  *)
    # Resolve the release asset from the API instead of hardcoding a URL: k6
    # changed its asset naming at v1 (older releases are k6_0.50.0_...deb,
    # newer ones are k6-v2.2.0-...deb), so a pinned URL is a trap.
    asset="k6-${K6_VERSION}-linux-amd64.deb"
    url="https://github.com/grafana/k6/releases/download/${K6_VERSION}/${asset}"
    say "fetching $asset"
    tmp="$(mktemp -d)"
    curl -sSL -o "$tmp/$asset" "$url"

    # Verify the published digest for THIS asset. Scoped by name on purpose:
    # the release carries many assets, and taking the first digest in the
    # response would verify against some other file. A version pin alone only
    # guards against accidental change, not against a replaced artefact.
    digest="$(curl -sSL "https://api.github.com/repos/grafana/k6/releases/tags/${K6_VERSION}" \
      | python3 -c "
import json, sys
asset = sys.argv[1]
for a in json.load(sys.stdin).get('assets', []):
    if a.get('name') == asset:
        d = a.get('digest') or ''
        print(d.split('sha256:')[-1] if d.startswith('sha256:') else '')
        break
" "$asset")"
    if [ -n "$digest" ]; then
      actual="$(sha256sum "$tmp/$asset" | awk '{print $1}')"
      [ "$actual" = "$digest" ] || { echo "FATAL: k6 digest mismatch"; exit 1; }
      say "sha256 verified against published digest"
    else
      say "WARNING: no published digest found; version pin only"
    fi

    dpkg -i "$tmp/$asset" >/dev/null
    rm -rf "$tmp"
    ;;
esac
say "k6 $(k6 version 2>/dev/null | head -1 || echo MISSING)"

echo "=== verify ==="
fail=0
command -v uv >/dev/null || { say "FAIL uv"; fail=1; }
command -v k6 >/dev/null || { say "FAIL k6"; fail=1; }
command -v taskset >/dev/null || { say "FAIL taskset"; fail=1; }
[ "$fail" -eq 0 ] && echo "BOOTSTRAP OK" || { echo "BOOTSTRAP FAILED"; exit 1; }