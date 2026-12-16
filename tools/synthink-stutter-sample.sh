#!/system/bin/sh
# Read-only periodic stutter telemetry for SynThink / Beryllium.
# Usage: su -c 'sh synthink-stutter-sample.sh [seconds] [output-dir]'
# Does not change governors, clocks, thermal limits, memory or display settings.
set -u
DURATION="${1:-60}"
OUT="${2:-/data/local/tmp/synthink-stutter-$(date +%Y%m%d-%H%M%S)}"
case "$DURATION" in *[!0-9]*|'') echo "duration must be an integer number of seconds" >&2; exit 2;; esac
[ "$DURATION" -gt 0 ] || { echo "duration must be > 0" >&2; exit 2; }
mkdir -p "$OUT" || exit 1
CSV="$OUT/telemetry.tsv"
{
  echo "uptime_s	cpu_policy_cur_freq	gpu_cur_freq	mem_available_kb	swap_free_kb	zram_mm_stat	thermal_max_mC	psi_cpu_some	psi_mem_some	psi_io_some"
} > "$CSV"
read_one() { [ -r "$1" ] && tr '\n\t' '  ' < "$1" || printf 'NA'; }
max_thermal() {
  max=NA
  for z in /sys/class/thermal/thermal_zone*; do
    [ -r "$z/temp" ] || continue
    v=$(cat "$z/temp" 2>/dev/null)
    case "$v" in *[!0-9]*|'') continue;; esac
    if [ "$max" = NA ] || [ "$v" -gt "$max" ]; then max="$v"; fi
  done
  printf '%s' "$max"
}
sample=0
while [ "$sample" -lt "$DURATION" ]; do
  up=$(read_one /proc/uptime)
  cpu=NA
  for p in /sys/devices/system/cpu/cpufreq/policy*; do
    [ -r "$p/scaling_cur_freq" ] || continue
    cpu="$(cat "$p/scaling_cur_freq" 2>/dev/null)"
    break
  done
  gpu=NA
  for p in /sys/class/kgsl/kgsl-3d0/devfreq/cur_freq /sys/class/kgsl/kgsl-3d0/gpuclk; do
    if [ -r "$p" ]; then gpu="$(cat "$p" 2>/dev/null)"; break; fi
  done
  mem=$(awk '/MemAvailable:/ {print $2}' /proc/meminfo 2>/dev/null)
  swap=$(awk '/SwapFree:/ {print $2}' /proc/meminfo 2>/dev/null)
  zram=NA
  for p in /sys/block/zram*/mm_stat; do [ -r "$p" ] && { zram="$(cat "$p" 2>/dev/null)"; break; }; done
  thermal=$(max_thermal)
  pc=$(awk '/^some/ {print $0}' /proc/pressure/cpu 2>/dev/null | head -n 1)
  pm=$(awk '/^some/ {print $0}' /proc/pressure/memory 2>/dev/null | head -n 1)
  pi=$(awk '/^some/ {print $0}' /proc/pressure/io 2>/dev/null | head -n 1)
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$up" "$cpu" "$gpu" "${mem:-NA}" "${swap:-NA}" "$zram" "$thermal" "${pc:-NA}" "${pm:-NA}" "${pi:-NA}" >> "$CSV"
  if [ $((sample % 5)) -eq 0 ]; then
    dumpsys SurfaceFlinger --latency > "$OUT/surfaceflinger-latency-$sample.txt" 2>&1
    cat /proc/stat > "$OUT/proc-stat-$sample.txt" 2>/dev/null
    cat /proc/schedstat > "$OUT/schedstat-$sample.txt" 2>/dev/null
    cat /proc/vmstat > "$OUT/vmstat-$sample.txt" 2>/dev/null
    cat /proc/interrupts > "$OUT/interrupts-$sample.txt" 2>/dev/null
    [ -r /sys/kernel/debug/wakeup_sources ] && cat /sys/kernel/debug/wakeup_sources > "$OUT/wakeup-sources-$sample.txt" 2>/dev/null
    [ -r /sys/power/wakeup_count ] && cat /sys/power/wakeup_count > "$OUT/wakeup-count-$sample.txt" 2>/dev/null
    for w in /proc/irq/*/wakeup; do
      [ -r "$w" ] && { printf '%s=' "$w"; cat "$w"; }
    done > "$OUT/irq-wakeup-$sample.txt" 2>/dev/null
  fi
  sample=$((sample + 1))
  sleep 1
done
{
  echo "duration_seconds=$DURATION"
  echo "kernel=$(uname -r)"
  echo "device=$(getprop ro.product.device 2>/dev/null)"
  echo "rom=$(getprop ro.build.display.id 2>/dev/null)"
  echo "governors:"
  for p in /sys/devices/system/cpu/cpufreq/policy*; do
    [ -r "$p/scaling_governor" ] && echo "$p: $(cat "$p/scaling_governor")"
  done
  echo "thermal and kernel errors:"
  dmesg 2>/dev/null | grep -iE 'BUG:|WARNING:|Oops:|panic|thermal|throttl|kgsl|gpu|timeout|I/O error' | tail -n 300
} > "$OUT/summary.txt"
tar -czf "$OUT.tar.gz" -C "$OUT" . 2>/dev/null
echo "Stutter telemetry saved: $OUT"
echo "Archive: $OUT.tar.gz"
