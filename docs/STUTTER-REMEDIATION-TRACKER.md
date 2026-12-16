# SynThink stutter remediation tracker

Date: 2026-12-17
Scope: continue from Actions build #203 while preserving the user's already-fixed components.

## Immutable scope

The following are explicitly out of scope for edits:
- FTS touchscreen driver, firmware, DTS node, IRQ, suspend/resume and DT2W path.
- NVT touchscreen driver, firmware, DTS node, IRQ, suspend/resume and DT2W path.
- Existing bootanimation fix and all bootanimation assets, init services, properties and ROM-side configuration.
- Display/panel power sequencing or reset paths unless a separately demonstrated stutter cause requires a change and the user explicitly authorizes it.

Any future CI workflow must not apply patches to the FTS/NVT source or the bootanimation path. Read-only checks are allowed only if they do not rewrite those files. Preserve their hashes across every candidate build.

## Baseline and evidence

- Actions #203: run ID 49801762133; source commit b13acb2bfba06f4166d4494651bc38e3c5e12a2a. Both FTS and NVT jobs completed successfully and produced flashable ZIP artifacts. This is a CI build baseline, not proof of runtime smoothness.
- #203 job logs show the build explicitly selected CONFIG_CPU_FREQ_DEFAULT_GOV_PERFORMANCE=y. That is a high-priority configuration difference to keep in mind, but the log alone does not prove it caused the user's stutter.
- Actions #230: run ID 49830058982; source commit 04488b2646a120cb7633ce53021d18431700ed3d. Both build jobs passed. The generated config selected schedutil as default, retained CONFIG_SCHED_WALT=y, disabled CPU input boost, and retained ZRAM, KGSL and thermal support.
- Actions #237: run ID 49836718807; source commit 2ff78a7751f737e64aa0aa564e2a1a240c526465. Both build jobs passed with the same broad scheduler policy: schedutil default, WALT scheduler support, input boost disabled, ZRAM/KGSL/thermal paths enabled. The user then reported severe stutter/slow scrolling and touch response delay on the device.
- Therefore switching away from the #203 performance governor was not sufficient to eliminate the reported runtime stutter. Do not claim that governor selection alone is the root cause.
- CI success proves compilation and packaging only. It does not prove frame pacing, thermal stability, storage latency, memory pressure, or runtime behaviour on the user's ROM.

## Stutter-first investigation

Work from the #203 source/build baseline as the reference point. Keep all experiments isolated and change one non-touchscreen variable at a time.

1. Establish exact build provenance and compare only non-touchscreen/non-bootanimation changes between #203, #230 and #237.
2. Inspect scheduler and cpufreq integration for unintended runtime policy changes, including scheduler hooks, frequency QoS, CPU hotplug interactions and configuration defaults. Do not inject a new governor or enable input boost without device measurements.
3. Correlate frame-time/jank samples with CPU frequency residency, scheduler stats, PSI, memory reclaim, zRAM counters, block I/O latency, GPU frequency/busy state, thermal zones and throttling.
4. Audit KGSL/devfreq and display frame pacing without changing panel/FTS/NVT or bootanimation paths.
5. Audit UFS/block scheduler and memory pressure. Keep thermal safety paths enabled; do not bypass throttling.
6. Audit camera, USB/Type-C/charging and power supply components for regressions independently of the stutter experiment.
7. Only make a code/config change when a trace or source-level regression identifies a specific cause. Rebuild both required kernel variants and compare against the untouched reference.
8. Require on-device A/B measurements on the same ROM, workload, temperature range and installed app state before calling the stutter fix successful.

## Existing diagnostic tools

- `tools/synthink-stutter-sample.sh`: read-only periodic sampling of CPU/GPU frequency, memory, zRAM, thermal zones, PSI, SurfaceFlinger latency, scheduler stats, VM stats and IRQ/wakeup snapshots.
- `tools/synthink-device-audit.sh`: read-only system, CPU, GPU/display, memory, thermal/power, USB/camera and frame-pacing snapshot.
- `tools/synthink-boot-diagnostic.sh`: read-only boot, kernel log, memory, GPU, thermal and service snapshot.

These tools collect evidence; they do not themselves fix stuttering. Device-collected logs are required to attribute runtime stalls.

## Other component audit checklist

- Linux 5.4.302 boot/package compatibility with the already-confirmed Linux 4.9-based ROM.
- Magisk and BakaSU root installation, boot-time persistence, SELinux and module lifecycle.
- LZ4 v1.11.1 kernel ABI compatibility and actual zRAM runtime operation (userspace round-trip tests are not proof of kernel zRAM operation).
- KGSL/Adreno, devfreq and GPU frame pacing.
- Thermal sensors, CPU/GPU cooling and throttling.
- UFS/block I/O, filesystem, reclaim, PSI and zRAM.
- USB MTP/PTP/ADB/OTG, Type-C role negotiation, charging and fuel-gauge telemetry.
- Camera/media/V4L2 probe and capture paths.
- Reboot, recovery, cold boot, suspend/resume and long-run stability.

## Release gates

- Do not modify FTS, NVT or bootanimation.
- Do not promote #237 as a daily/stable build; the user reported runtime stutter.
- Do not label any candidate as boot-tested without device logs.
- Keep standalone Image.gz delivery deferred until the final stage.
- Do not merge PR #1 without explicit user approval.
- Record commit SHA, workflow run, artifact SHA-256, ROM fingerprint and device-side measurements for every candidate.
