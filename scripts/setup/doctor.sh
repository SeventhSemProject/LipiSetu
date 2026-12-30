#!/usr/bin/env bash
# Checks tools, GPU, Docker, GitHub login, MCP config and git identity. Prints PASS/FAIL/WARN.
# Run from inside any LipiSetu worktree: bash scripts/setup/doctor.sh
export PATH="$HOME/.local/bin:/usr/lib/wsl/lib:$PATH"
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh"
fails=0
pass() { printf 'PASS  %s\n' "$*"; }
warn() { printf 'WARN  %s\n' "$*"; }
fail() { printf 'FAIL  %s\n' "$*"; fails=$((fails + 1)); }

tool() { # name, command that prints a version
  local out rc=0
  out=$(timeout 60 bash -c "$2" 2>&1) || rc=$?
  if [ "$rc" -eq 0 ]; then
    pass "$1: $(printf '%s\n' "$out" | grep -m1 -E '[0-9]+\.[0-9]+')"
  elif [ "$rc" -eq 124 ]; then fail "$1: no answer in 60 s (busy disk? run this again)"
  else fail "$1: missing or not working"; fi
}
tool git "git --version"
tool gh "gh --version"
tool make "make --version"
tool zip "zip -v"
tool unzip "unzip -v"
tool curl "curl --version"
tool gcc "gcc --version"
tool jq "jq --version"
tool uv "uv --version"
tool "python 3.11" '"$(uv python find 3.11)" --version'
tool "node (20 or 22)" "node -v | grep -E '^v(20|22)\.'"
tool pnpm "cd / && pnpm -v"
tool pandoc "pandoc --version"
tool xelatex "xelatex --version"
tool ffmpeg "ffmpeg -version"
tool "claude" "claude --version"
tool "docker compose" "docker compose version"
if timeout 20 docker info >/dev/null 2>&1; then pass "docker engine is running"; else fail "docker engine not reachable (reopen the terminal; is the service running?)"; fi
for f in NotoSansDevanagari NotoSerifDevanagari; do
  if fc-list | grep -q "$f"; then pass "font $f"; else fail "font $f"; fi
done

if gpu=$(timeout 20 nvidia-smi --query-gpu=name,driver_version --format=csv,noheader 2>/dev/null); then pass "GPU: $gpu"
else warn "no NVIDIA GPU: use Kaggle/Colab for training; the demo runs on CPU"; fi

if user=$(timeout 20 gh api user --jq .login 2>/dev/null); then pass "GitHub login: $user"; else fail "gh is not logged in (gh auth login)"; fi

root=$(git rev-parse --show-toplevel 2>/dev/null)
if [ -z "$root" ]; then fail "not inside the LipiSetu repo"; else
  cd "$root" || exit 1
  branch=$(git branch --show-current)
  case "$branch" in agent/*) who=${branch#agent/} ;; *) who=manish ;; esac
  want=$(awk -F'|' -v w="$who" '{a=$2; gsub(/ /,"",a)} tolower(a)==w {n=$3; gsub(/^ +| +$/,"",n); e=$5; gsub(/[ `]/,"",e); print n " <" e ">"}' docs/setup/CONTRIBUTORS.md 2>/dev/null)
  have="$(git config user.name) <$(git config user.email)>"
  if [ -n "$want" ] && [ "$want" = "$have" ]; then pass "git identity for $who: $have"; else fail "git identity for $who is '$have', expected '$want'"; fi
  if [ "$(git config core.hooksPath)" = .githooks ] && [ -x .githooks/commit-msg ]; then
    tmp=$(mktemp); printf 'x\n\nCo-Authored-By: Claude <a@b.c>\n' > "$tmp"
    if .githooks/commit-msg "$tmp" 2>/dev/null; then fail "commit hook does not block attribution"; else pass "commit hook blocks attribution"; fi
    rm -f "$tmp"
  else fail "commit hook not active (git config core.hooksPath .githooks)"; fi
  if jq -e '.attribution.commit == "" and .attribution.pr == ""' .claude/settings.local.json >/dev/null 2>&1; then pass "Claude Code attribution is off"; else fail "attribution setting in .claude/settings.local.json"; fi
  if servers=$(jq -er '.mcpServers | keys | join(", ")' .mcp.json 2>/dev/null); then pass "MCP servers configured: $servers (sign-in: run /mcp in claude)"; else fail ".mcp.json missing or invalid"; fi
fi
echo
if [ "$fails" -eq 0 ]; then echo "ALL PASS"; else echo "$fails check(s) FAILED"; exit 1; fi
