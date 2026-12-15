#!/usr/bin/env bash
# Report what the benchmark host looks like and suggest a core split.
#
# Usage: bash host_check.sh
#
# The runner needs three things from you: a server core set, a k6 core set, and
# confirmation that nothing else is busy. Pick physical cores, not siblings of
# the same physical core, and keep the two sets disjoint.
set -uo pipefail

echo "== kernel / distro =="
uname -srm
. /etc/os-release 2>/dev/null && echo "$PRETTY_NAME"

echo
echo "== cpu =="
lscpu | grep -E "^(Model name|Socket|Core|Thread|CPU\(s\)|NUMA|CPU max|CPU min)" || true

echo
echo "== logical cpu -> core -> max mhz =="
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE,MAXMHZ 2>/dev/null | head -40

echo
echo "== sibling pairs (do not split a pair across server and k6) =="
for cpu in $(seq 0 $(( $(nproc) - 1 ))); do
  f="/sys/devices/system/cpu/cpu${cpu}/topology/thread_siblings_list"
  [ -r "$f" ] && printf 'cpu%-3s siblings=%s\n' "$cpu" "$(cat "$f")"
done

echo
echo "== governor =="
for f in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
  [ -r "$f" ] && printf '%s = %s\n' "$f" "$(cat "$f")"
done | head -20

echo
echo "== load =="
cat /proc/loadavg
echo
echo "== tools =="
command -v k6 && k6 version || echo "k6: NOT FOUND"
command -v taskset || echo "taskset: NOT FOUND (install util-linux)"
"${PYTHON:-python3}" -c "import fastapi, uvicorn, numpy; print('fastapi', fastapi.__version__, '| uvicorn', uvicorn.__version__, '| numpy', numpy.__version__)" 2>&1

echo
echo
echo "== memory =="
grep -E "^(MemTotal|MemAvailable)" /proc/meminfo
echo
echo "== port ${BENCH_PORT:-8801} =="
(exec 3<>/dev/tcp/127.0.0.1/${BENCH_PORT:-8801}) 2>/dev/null && echo "IN USE (stop whatever holds it)" || echo "free"

echo
echo "Suggested split: use two physical cores for the server (e.g. the two"
echo "lowest-numbered CPUs on distinct CORE ids) and one other physical core"
echo "for k6. Export them before running, for example:"
echo "  bash run_all.sh 2,4 6"
echo "and set the CPU governor to performance if you are allowed:"
echo "  sudo cpupower frequency-set -g performance"
