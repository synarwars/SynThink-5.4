#!/system/bin/sh
# SynThink read-only boot/stutter diagnostic collector for POCO F1 (Beryllium).
# Run as root after a failed/slow boot. It changes no kernel settings.
set -u
OUT="${1:-/data/local/tmp/synthink-bootdiag-$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT" || exit 1
OUT="$(cd "$OUT" 2>/dev/null && pwd)"
mkdir -p "$OUT/proc" "$OUT/sys" "$OUT/logs" "$OUT/pstore" "$OUT/display" "$OUT/gpu" "$OUT/thermal" "$OUT/root" "$OUT/wake"
have() { command -v "$1" >/dev/null 2>&1; }
copy_if() {
    src="$1"; dst="$2"
    if [ -r "$src" ]; then cat "$src" > "$dst" 2>/dev/null || true; fi
}
run_if() {
    name="$1"; shift
    if have "$1"; then "$@" > "$OUT/logs/$name.txt" 2>&1 || true; fi
}
{
    echo "=== capture ==="; date 2>&1
    echo "=== identity ==="; uname -a
    echo "=== uptime ==="; cat /proc/uptime
    echo "=== cmdline ==="; cat /proc/cmdline
    echo "=== boot id ==="; cat /proc/sys/kernel/random/boot_id 2>/dev/null
    echo "=== uid ==="; id
    echo "=== Android properties ==="
    if command -v getprop >/dev/null 2>&1; then getprop; fi
} > "$OUT/identity.txt"
for f in meminfo vmstat stat schedstat sched_debug interrupts softirqs loadavg diskstats pressure/cpu pressure/memory pressure/io buddyinfo zoneinfo modules mounts; do
    copy_if "/proc/$f" "$OUT/proc/$(echo "$f" | tr '/' '_').txt"
done
copy_if /proc/config.gz "$OUT/proc/config.gz"
# Read-only wake/input snapshot: useful when DT2W fails or suspend does not resume.
for f in /proc/interrupts /proc/bus/input/devices /proc/wakeup /sys/power/state /sys/power/wakeup_count /sys/power/mem_sleep /sys/kernel/debug/wakeup_sources; do
    [ -r "$f" ] && { n=$(echo "$f" | sed 's#^/##; s#/#_#g'); cat "$f" > "$OUT/wake/$n.txt" 2>/dev/null || true; }
done
for f in /proc/irq/*/wakeup /sys/class/input/input*/name /sys/class/input/input*/device/power/wakeup /sys/class/input/input*/device/power/control /sys/class/input/input*/device/power/runtime_status; do
    [ -r "$f" ] && { n=$(echo "$f" | sed 's#^/##; s#/#_#g'); cat "$f" > "$OUT/wake/$n.txt" 2>/dev/null || true; }
done
copy_if /proc/last_kmsg "$OUT/pstore/last_kmsg.txt"
for f in /sys/fs/pstore/*; do
    [ -f "$f" ] && cp "$f" "$OUT/pstore/" 2>/dev/null || true
done
for f in /sys/devices/system/cpu/online /sys/devices/system/cpu/present; do
    copy_if "$f" "$OUT/sys/$(basename "$f").txt"
done
for f in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor /sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq /sys/devices/system/cpu/cpu*/cpufreq/scaling_min_freq /sys/devices/system/cpu/cpu*/cpufreq/scaling_max_freq /sys/devices/system/cpu/cpu*/cpufreq/stats/time_in_state /sys/class/kgsl/kgsl-3d0/gpuclk /sys/class/kgsl/kgsl-3d0/max_gpuclk /sys/class/kgsl/kgsl-3d0/min_gpuclk /sys/class/kgsl/kgsl-3d0/devfreq/cur_freq /sys/class/thermal/thermal_zone*/type /sys/class/thermal/thermal_zone*/temp /sys/block/zram*/mm_stat /sys/block/zram*/stat; do
    [ -r "$f" ] && { n=$(echo "$f" | sed 's#^/##; s#/#_#g'); cat "$f" > "$OUT/sys/$n" 2>/dev/null || true; }
done
run_if dmesg dmesg
run_if logcat logcat -b all -d -v threadtime
run_if ps ps -A -o USER,PID,PPID,STAT,CPU,NAME
run_if top top -b -n 1
run_if surfaceflinger-latency dumpsys SurfaceFlinger --latency
run_if surfaceflinger-layers dumpsys SurfaceFlinger --list
run_if input-service dumpsys input
run_if cpu-service dumpsys cpuinfo
run_if memory-service dumpsys meminfo
run_if gfxinfo dumpsys gfxinfo
run_if surfaceflinger-full dumpsys SurfaceFlinger
run_if thermal-service dumpsys thermalservice
run_if power-service dumpsys power
run_if activity-service dumpsys activity processes
run_if package-service dumpsys package
if [ -d /sys/fs/pstore ]; then ls -la /sys/fs/pstore > "$OUT/pstore/index.txt" 2>&1; fi
# Record root framework presence without exposing keys or credential files.
{
    echo "su binary:"; command -v su 2>/dev/null || true
    echo "Magisk:"; [ -d /data/adb/magisk ] && echo present || echo absent
    echo "KernelSU:"; [ -d /data/adb/ksu ] && echo present || echo absent
    echo "APatch:"; [ -d /data/adb/ap ] && echo present || echo absent
    echo "ResuKisu/BakaSU:"; [ -d /data/adb/ksu ] && echo check manager/logs separately || true
} > "$OUT/root/root-frameworks.txt"
{
    echo "SynThink read-only diagnostic bundle"
    echo "Output: $OUT"
    echo "No settings were changed."
    echo "Logs may contain device identifiers, installed package names and personal notifications."
    echo "Review/redact before sharing publicly."
    echo "Missing files/commands are normal across ROMs."
} > "$OUT/README.txt"
ARCHIVE="${OUT}.tar.gz"
tar -czf "$ARCHIVE" -C "$(dirname "$OUT")" "$(basename "$OUT")" 2>/dev/null || exit 1
echo "Diagnostic archive: $ARCHIVE"
