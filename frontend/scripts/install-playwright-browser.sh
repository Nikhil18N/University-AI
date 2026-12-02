#!/usr/bin/env bash
# Installs Chromium for the browser tests (CI).
#
# Ubuntu's package mirrors sometimes time out (1 Dec 2026: font packages from security.ubuntu.com), which failed
# Frontend CI before a single test ran. apt now retries each download with a shorter timeout, and the whole install
# (browser + system libraries) is tried three times. If the mirrors stay down, the browser alone is installed: the
# GitHub runner image already ships Chromium's system libraries, and a missing one makes the browser tests fail
# loudly - it can never make them pass silently.
set -u

if command -v sudo >/dev/null 2>&1; then
  printf 'Acquire::Retries "5";\nAcquire::http::Timeout "30";\nAcquire::https::Timeout "30";\n' \
    | sudo tee /etc/apt/apt.conf.d/80-ci-retries >/dev/null || true
fi

for attempt in 1 2 3; do
  if npx playwright install --with-deps chromium; then
    exit 0
  fi
  echo "::warning::Playwright browser install attempt ${attempt} failed (package mirror); retrying"
  sleep $((attempt * 15))
done

echo "::warning::System packages could not be downloaded; installing the Chromium browser only"
exec npx playwright install chromium
