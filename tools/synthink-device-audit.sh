#!/system/bin/sh
# Read-only SynThink Beryllium runtime diagnostics.
# Run as root after boot. This script does not change kernel settings.
set -u

OUT="${1:-/data/local/tmp/synthink-audit}"
mkdir -p "$OUT" || exit 1

section() {
    name="$1"
    shift
    {
        echo "### $name"
        echo "timestamp: $(date 2>/dev/null)"
        "$@" 2>&1 || true
    } > "$OUT/$name.txt"
}

read_path() {
    p="$1"
    [ -r "$p" ] || return 0
    echo "--- $p"
    cat "$p" 2>&1 || true
}

section system sh -c '
    echo "uname:"; uname -a
    echo "kernel:"; cat /proc/version
    echo "android:"; getprop ro.build.version.release; getprop ro.build.version.sdk
    echo "device:"; getprop ro.product.device; getprop ro.product.model
    echo "selinux:"; getenforce 2>&1
'

section touchscreen sh -c '
    echo "=== input devices ==="; cat /proc/bus/input/devices 2>&1
    echo "=== getevent -pl ==="; getevent -pl 2>&1
    echo "=== touch/i2c/irq dmesg ==="; dmesg 2>&1 | grep -iE "focal|fts|novatek|nvt|touch|i2c|regulator|irq|firmware|gesture|esd"
    echo "=== interrupts ==="; cat /proc/interrupts 2>&1
    echo "=== power/wakeup policy ==="
    for f in /sys/power/state /sys/power/wakeup_count /sys/power/mem_sleep /sys/kernel/debug/wakeup_sources; do
        [ -r "$f" ] && { echo "--- $f"; cat "$f" 2>&1; }
    done
    echo "=== input device wake capability ==="
    for p in /sys/class/input/input*; do
        [ -d "$p" ] || continue
        echo "--- $p"
        for f in name device/power/wakeup device/power/control device/power/runtime_status; do
            [ -r "$p/$f" ] && { printf "%s=" "$f"; cat "$p/$f" 2>&1; }
        done
    done
    echo "=== IRQ wake flags ==="
    for f in /proc/irq/*/wakeup; do
        [ -r "$f" ] && { printf "%s=" "$f"; cat "$f" 2>&1; }
    done
    echo "=== gesture/wakeup sysfs candidates ==="
    find /sys/devices /sys/class -maxdepth 6 -type f 2>/dev/null | grep -iE "/(gesture|double.?tap|wakeup|dt2w|dt2s)" | while read f; do
        [ -r "$f" ] && { echo "--- $f"; cat "$f" 2>&1; }
    done
    echo "=== Android input/power policy ==="
    dumpsys input 2>&1
    dumpsys power 2>&1
    settings get system double_tap_to_wake 2>&1
'

section cpu sh -c '
    echo "=== online CPUs ==="; cat /sys/devices/system/cpu/online 2>&1
    echo "=== cpufreq policies ==="
    for p in /sys/devices/system/cpu/cpufreq/policy*; do
        [ -d "$p" ] || continue
        echo "--- $p"
        for f in related_cpus scaling_driver scaling_governor scaling_available_governors scaling_min_freq scaling_max_freq cpuinfo_min_freq cpuinfo_max_freq scaling_cur_freq; do
            [ -r "$p/$f" ] && { printf "%s=" "$f"; cat "$p/$f"; }
        done
    done
    echo "=== sched ==="; cat /proc/schedstat 2>&1 | head -n 80
    echo "=== cpu stat ==="; cat /proc/stat 2>&1
'

section gpu_display sh -c '
    for p in /sys/class/kgsl/kgsl-3d0 /sys/class/devfreq/* /sys/class/backlight/*; do
        [ -d "$p" ] || continue
        echo "--- $p"
        for f in gpuclk max_gpuclk min_gpuclk devfreq/cur_freq devfreq/available_frequencies cur_freq available_frequencies brightness actual_brightness max_brightness bl_power; do
            [ -r "$p/$f" ] && { printf "%s=" "$f"; cat "$p/$f"; }
        done
    done
    echo "=== display dmesg ==="; dmesg 2>&1 | grep -iE "drm|dsi|panel|kgsl|adreno|gpu|display|backlight"
'

section memory sh -c '
    cat /proc/meminfo
    echo "=== vmstat ==="; cat /proc/vmstat
    echo "=== pressure ==="
    for f in /proc/pressure/cpu /proc/pressure/memory /proc/pressure/io; do [ -r "$f" ] && { echo "--- $f"; cat "$f"; }; done
    echo "=== swaps ==="; cat /proc/swaps
    echo "=== zram ==="
    for p in /sys/block/zram*; do
        [ -d "$p" ] || continue
        echo "--- $p"
        for f in disksize comp_algorithm mm_stat io_stat backing_dev; do [ -r "$p/$f" ] && { printf "%s=" "$f"; cat "$p/$f"; }; done
    done
'

section thermal_power sh -c '
    echo "=== thermal zones ==="
    for p in /sys/class/thermal/thermal_zone*; do
        [ -d "$p" ] || continue
        echo "--- $p"
        for f in type temp mode policy; do [ -r "$p/$f" ] && { printf "%s=" "$f"; cat "$p/$f"; }; done
    done
    echo "=== power supplies ==="
    for p in /sys/class/power_supply/*; do
        [ -d "$p" ] || continue
        echo "--- $p"
        for f in type status health present online capacity voltage_now current_now temp technology; do [ -r "$p/$f" ] && { printf "%s=" "$f"; cat "$p/$f"; }; done
    done
    echo "=== thermal/battery dumpsys ==="; dumpsys thermalservice 2>&1; dumpsys battery 2>&1
'

section usb_camera sh -c '
    echo "=== USB state ==="
    for p in /sys/class/udc/* /sys/class/typec/* /sys/class/android_usb/*; do
        [ -e "$p" ] || continue
        echo "--- $p"
        for f in state current_speed; do [ -r "$p/$f" ] && { printf "%s=" "$f"; cat "$p/$f"; }; done
    done
    echo "=== video nodes ==="; ls -l /dev/video* /dev/media* 2>&1
    echo "=== camera/media dmesg ==="; dmesg 2>&1 | grep -iE "camera|camss|cci|isp|sensor|media|usb|typec|charger|battery|fuel.gauge"
'

section frame_pacing sh -c '
    echo "=== SurfaceFlinger layers ==="; dumpsys SurfaceFlinger --list 2>&1
    echo "=== SurfaceFlinger primary display latency ==="; dumpsys SurfaceFlinger --latency 2>&1
    echo "=== Android CPU usage ==="; dumpsys cpuinfo 2>&1
    echo "=== SurfaceFlinger frame/vsync summary ==="; dumpsys SurfaceFlinger 2>&1 | grep -iE "refresh|vsync|frame|present|jank|composition|display mode"
'

section logs sh -c '
    echo "=== warnings/errors since boot ==="
    dmesg 2>&1 | grep -iE "BUG:|WARNING:|Oops:|panic|Call trace:|unable to handle|I/O error|timeout|failed|failure|thermal"
    echo "=== mounts ==="; cat /proc/mounts
    echo "=== modules ==="; cat /proc/modules
'

if command -v tar >/dev/null 2>&1; then
    tar -czf "$OUT.tar.gz" -C "$OUT" . 2>/dev/null && echo "Archive: $OUT.tar.gz"
fi
echo "Diagnostics saved in: $OUT"
