# SynThink 5.4 — stuttering and Linux 4.9 ROM validation

Last updated: 2026-12-16 (UTC+7)

User-confirmed baseline note: an earlier SynThink build has booted on the target Linux 4.9-based ROM. Preserve that exact build as rollback; do not infer that later CI candidates have the same runtime result.
Target: POCO F1 / Beryllium / SDM845
Candidate: Linux 5.4.302-SynThink, FTS and NVT builds kept separate.

## 1. Stuttering-first baseline

The latest CI build uses:
- In-tree schedutil as the default CPUFreq governor.
- WALT support retained.
- CPU Input Boost compiled as optional but explicitly disabled in the generated config.
- Existing thermal controls retained; no thermal bypass or limit increase.
- No simultaneous GPU overclock, refresh-rate forcing, touch-driver rewrite or ZRAM algorithm change.

This configuration is selected to make a controlled latency/stutter experiment possible. It is not yet evidence of a performance improvement. Input-triggered minimum-frequency QoS boosts can change heat and frequency residency; leave them disabled until policy hotplug lifecycle, thermal behaviour and frame-time data are reviewed.

NTSYNC is included for NT synchronization compatibility (e.g. Wine/Proton workloads). It is not a generic Android stutter fix and its ioctl self-test must be run on-device.

## 2. Required A/B method

1. Preserve the last known-good kernel/boot image and record its SHA-256.
2. Use the same ROM build, panel, refresh mode, app/game, graphics settings, workload duration, starting battery level and starting device temperature.
3. Capture a baseline on the known-good kernel, then capture the candidate with no other settings changed.
4. Repeat each workload enough times to separate repeatable regressions from one-off noise.
5. Collect logs immediately after a stutter and after a sustained load period using `sh tools/synthink-device-audit.sh` as root.
6. Compare SurfaceFlinger latency/frame history, CPUFreq policy/current/min/max/governor, scheduler stats, KGSL/devfreq, PSI/vmstat, ZRAM, thermal zones and kernel warnings.
7. Change one variable per later experiment. Keep the previous passing configuration available for rollback.

## 3. Pass/fail gates

- No boot loop, kernel panic, watchdog reset, spontaneous reboot or unrecoverable suspend/resume failure.
- No new repeated BUG/Oops/WARNING, driver probe failure, I/O timeout or regulator/IRQ error.
- No worse repeatable frame-time/jank distribution under the same workload.
- No sustained thermal throttling or unsafe temperature rise attributable to the candidate.
- No memory-pressure regression, ZRAM corruption, OOM storm or swap failure.
- Touch, display, camera, USB and charging remain functional.
- Root manager and module service tests pass independently for each supported root implementation.

A build is not a pass until these device-side gates are recorded.

## 4. Linux 4.9 ROM compatibility checklist

A Linux 5.4 kernel cannot simply be assumed to boot a ROM built around a 4.9 vendor kernel. Before claiming compatibility, compare the exact ROM/vendor contract:
- boot image format, header/version, page size, cmdline, ramdisk and boot/recovery partition layout;
- DTB/DTBO selection, board ID, panel variant and required reserved-memory nodes;
- vendor module set, module paths, dependencies, vermagic, symbol versions and exported symbols;
- vendor userspace expectations for sysfs/procfs nodes, power/thermal interfaces, devfreq, KGSL, display, USB and charging;
- SELinux policy and init scripts that load modules or write kernel interfaces;
- filesystem, encryption, dm-verity and early-mount requirements.

Android's module guidance notes that `CONFIG_MODVERSIONS` does not by itself repair an ABI break: changed exported prototypes/config-dependent structure layouts can still require rebuilding vendor modules. Therefore a successful kernel/DTB build and ZIP validation are not proof that an existing 4.9 vendor module set will load on 5.4.

## 5. Touchscreen preservation

- Keep FTS and NVT as isolated build variants because the panel/controller wiring and shared IRQ/reset resources are board-specific.
- Do not replace the currently working FTS or NVT source merely to chase a newer upstream revision.
- Confirm the physical controller ID and selected DTS/project firmware before flashing. The e10/FT8719 mapping is the known configured Beryllium path; the e5/FT3518-named blob must not be presumed valid for every FT5452 board.
- DT2W requires a verified gesture IRQ/wake path through suspend and successful wake.
- DT2S is commonly implemented by the ROM/launcher to turn the display off; kernel gesture sysfs nodes alone do not prove DT2S. Verify screen-off, wake and repeated suspend cycles on the actual ROM.

## 6. Current status

CI compile/package: PASS for FTS and NVT on run #225.
Workflow syntax validation: PASS.
LZ4 v1.11.1 integration and CI checks: PASS.
BakaSU compile/manual-hook checks: PASS.
User confirms an earlier baseline build booted on the target Linux 4.9 ROM. Candidate #225 boot on that same ROM: NOT YET VERIFIED.
Stutter A/B: NOT YET RUN.
Touch DT2W/DT2S physical tests: NOT YET RUN.
Camera/USB/charging/root/ZRAM/thermal runtime tests: NOT YET RUN.

Do not publish a final boot image until the device gates above are recorded. Standalone Image.gz remains deferred.


## Reproducibility framework update — 2026-12-16

Every FTS/NVT build now generates `REPRODUCIBILITY-MANIFEST.txt` in its diagnostics artifact. It records the source archive SHA-256, repository commit, Actions run, selected panel variant, kernel config hash, Image.gz-dtb hash and hashes for selected touchscreen, display, LZ4, NTSYNC and scheduler files. This is a provenance aid for comparing stutter-test candidates and preserving the confirmed boot baseline; it is not a performance result.

The ROM Linux 4.9 boot baseline is accepted per user confirmation. Do not repeat generic compatibility auditing as the next task. Continue forward with controlled stutter telemetry and one-variable-at-a-time tuning, preserving the existing FTS/NVT implementations. Keep CPU Input Boost disabled until repeatable frame-time measurements show a benefit without thermal or battery regression.


## Periodic read-only telemetry sampler

Added `tools/synthink-stutter-sample.sh` for controlled on-device A/B runs. Example (as root):

```sh
su -c 'sh tools/synthink-stutter-sample.sh 120 /data/local/tmp/synthink-candidate-run1'
```

It samples CPUFreq, KGSL frequency, MemAvailable/SwapFree, ZRAM stats, maximum thermal-zone reading and PSI once per second; every five seconds it snapshots SurfaceFlinger latency, `/proc/stat`, `/proc/schedstat` and `/proc/vmstat`. It records kernel/ROM identity and relevant kernel warnings in a summary, then creates a tar.gz archive. The sampler is read-only: it does not change governor, clocks, thermal limits, ZRAM, display mode or touch settings.

For a meaningful comparison, run the same duration/workload/graphics mode and starting temperature on the known-good baseline and candidate, then compare frame timestamps and CPU/GPU/memory/thermal traces. The script collects telemetry; it does not automatically declare a kernel smooth or stutter-free.


## CI candidate update — run #229

Both FTS and NVT variants compiled and packaged successfully in Actions run #229 (commit `8fafd079ab2fcfa4d71a0ba238e76da80cb6ad0d`). Five Beryllium DTBs, NTSYNC module and AnyKernel3 ZIP validations passed in both jobs. This is not evidence of device boot or smooth frame pacing. The development branch has since advanced to `2be5d215afeea90ca59f1de65e18a31b9db65239`, which still needs its own build.

The workflow review also found temporary CI edits to FTS/NVT driver source and DT2W panel-hold code. Per the latest preservation requirement, do not flash #229 as the untouched-driver candidate. First make the workflow audit-only for FTS/NVT source, add source-hash guards, rebuild, and compare telemetry on-device against the user's confirmed Linux 4.9 ROM boot baseline.

## Stuttering investigation reference update

Use Android's frame-pipeline and jitter methodology rather than speculative governor/clock changes: capture UI-thread/RenderThread/SurfaceFlinger/display events, scheduler runnable delays and blocked reasons, KGSL/MDSS tracepoints, IRQ/workqueue latency, memory/page-cache pressure, and thermal/frequency state under a repeatable workload. Android's documentation emphasizes identifying the delayed stage in the frame pipeline and notes that workqueue latency, preemption-disabled regions, page-cache thrashing and scheduler placement can cause jank. References: https://source.android.com/docs/core/tests/debug/eval_perf and https://source.android.com/docs/core/tests/debug/jank_jitter.


## Touchscreen-preserving build revision

Commit `04488b2646a120cb7633ce53021d18431700ed3d` removes CI-only edits to FTS/NVT driver source and DT2W panel-hold insertion. The workflow now snapshots all files under `drivers/input/touchscreen` from the pinned source archive and verifies their SHA-256 hashes before compilation. A read-only NVT source audit is also included. DTS node selection remains isolated per FTS/NVT build to avoid enabling both controllers that share GPIO resources.

Workflow syntax validation #52 passed. Build #230 and FTS source audit #39 were still running at the time this note was added; wait for completion before treating this revision as a validated candidate.


## Runtime regression reported by user — 2026-12-16

The latest flashed kernel reportedly reaches the ROM splash screen, then hangs there after about five minutes; scroll stutter is worse than the prior baseline. The exact ZIP/commit is not yet known, so no single subsystem is identified as root cause. Treat that candidate as failed for daily use/game workloads.

A new read-only collector is available at `tools/synthink-boot-diagnostic.sh`. Run from a rooted shell after the failure/reboot:

```sh
su -c 'sh tools/synthink-boot-diagnostic.sh /data/local/tmp/synthink-failure'
```

Share the resulting tar.gz only after reviewing/redacting private log contents. Priority files are pstore/ramoops or last_kmsg, dmesg, all logcat buffers, identity/boot manifest, SurfaceFlinger latency, CPU/GPU frequencies, scheduler/IRQ stats, memory/ZRAM and thermal state.

Do not flash the #229 candidate as a baseline: its CI pipeline made temporary touchscreen/panel-hold source edits. #230 has passed the new touchscreen source hash guard in both FTS and NVT jobs, but at the time of this update kernel/DTB compilation was still running and it has no device boot evidence. Keep schedutil as default, CPU Input Boost disabled and thermal limits unchanged. Tune one variable only after the exact artifact and failure logs are identified.


## New CI false-negative and runtime symptoms — 2026-12-16

Build #231 and #232 both stopped before compilation because the scheduler audit incorrectly required a standalone `kernel/sched/cpufreq_walt.c` file absent from the pinned source archive. The stock schedutil and scheduler files exist; this was an audit assumption, not a compiler failure. Commit `9dd12c3fd7776eb884c3ce2552f18d10ad33402f` fixes the audit to record the missing standalone WALT file without failing and leaves stock governor/input-boost configuration unchanged. Build #233 and workflow validation #55 are queued.

Separately, the user reports a device-side regression: splash hang after about five minutes, much worse scroll stutter, and delayed touch/app launches. Exact flashed ZIP/build identity is not yet known. Reject that candidate for daily use. Collect pstore/ramoops or `/proc/last_kmsg`, `dmesg`, all logcat buffers, boot identity, SurfaceFlinger latency, CPU/GPU frequency, thermal, scheduler/IRQ and memory/ZRAM telemetry. Avoid speculative overclock, governor or thermal changes until the exact build and logs are available.


## Build #230 and updated latency diagnostics

Build #230 completed both FTS and NVT compile/package jobs, including the touchscreen source immutability gate. This does not establish runtime stability: the user reports a splash hang after roughly five minutes plus severe scroll and touch/app-launch delay. Do not recommend this build for daily use until the failing artifact is identified and tested.

The read-only collector now records Android input service, CPU and memory service, gfxinfo, full SurfaceFlinger state, scheduler debug, diskstats and cpufreq time-in-state in addition to pstore, logcat, dmesg, thermal, GPU and ZRAM. Workflow validation #56 is queued to syntax-check the collector. Build #233 and #234 are being used to verify the corrected scheduler audit and current workflow; their outcomes are pending.


## 2026-12-16 — #225 regression investigation

- Actions #225 (run ID 49813685427) completed successfully for FTS and NVT in CI. The user reports that the resulting kernel hangs at splash after roughly five minutes and has severe scroll and touch-to-launch latency. Treat this as a runtime regression report; successful CI compilation/package checks do not disprove it.
- Later build #236 did not reach compilation: its platform-config audit failed on two incorrect assertions. CONFIG_CPU_FREQ_GOV_WALT is not a standalone governor in this source (CONFIG_SCHED_WALT is enabled), and CONFIG_CPU_INPUT_BOOST is absent, which means disabled rather than an error.
- The audit script has been corrected without changing runtime kernel code. Re-run CI before considering any artifact. No speculative CPU/GPU overclock, governor switch, thermal bypass, or touchscreen edits are authorized by this diagnosis.
- Required device evidence for the splash hang and latency: pstore/ramoops or last_kmsg after the hang; logcat plus SurfaceFlinger/FrameTimeline and input/cpufreq/devfreq/thermal/memory snapshots during a repeatable slow-scroll and app-launch sample. Keep all user-identifying log content redacted.


## Tester confirmation — both touchscreen variants affected (2026-12-16)

- User confirms the regression was reproduced on both variants: NVT on the user's device and FTS by a tester. Both report the same class of problems (post-boot splash/system hang and severe scroll/touch-to-launch latency).
- This makes a shared kernel path the first investigation target; it does not prove which shared component is responsible. Keep FTS/NVT source and panel-specific fixes untouched.
- Prioritize common code/configuration and correlate: LZ4 1.11.1 workspace ABI + crypto/zram callers; zram compression/writeback and memory reclaim; CPUFreq/WALT/idle transitions; KGSL/devfreq and bandwidth voting; DRM/SDE/DSI frame scheduling; thermal and power supply events.
- Avoid performance tuning by guesswork. Collect pstore/ramoops/last_kmsg after hang and time-correlated input, SurfaceFlinger/FrameTimeline, CPU frequency, GPU frequency/busy, memory PSI, zram statistics, thermal and power-supply snapshots on both variants. Compare against a known-good older kernel on the same ROM/device configuration where possible.
- CI build #237 currently has NVT in kernel+DTB compilation while FTS is still preparing dependencies; neither result is final yet.


## Build #227 — CI failure and device regression report (2026-12-16)

- Actions run #227 (run ID 49821604829, commit `c3f587db7a62aac3420316888210fa3decb4f1bc`) failed in both FTS and NVT matrix jobs. This was not a successful kernel candidate.
- The job logs show tooling/diagnostic failures: the validation step failed, and the manifest step could not open `.github/scripts/write_build_manifest.py` because that file was absent at that commit. The later diagnostics artifact was only 395 bytes in each matrix job; it is not a kernel ZIP and must not be treated as a usable build.
- User's device report for #227: DT2W stopped working on both FTS and NVT variants; scroll remained very slow/stuttery and touch-to-launch / OS-feature response remained severely delayed. Mark DT2W as a regression and #227 as rejected for daily use.
- Do not "fix" this by editing FTS/NVT driver source. Preserve both source trees byte-for-byte. Audit the common wake path read-only: selected DTS node, GPIO/IRQ mapping, IRQ wake enablement, suspend/resume callbacks, wakeup-source registration, gesture sysfs state and Android power/input policy. Validate repeated suspend/wake cycles on the physical phone for each panel variant.
- Performance investigation remains shared-path first: correlate input event timestamps and scheduler runnable delay with CPUFreq residency, IRQ/workqueue latency, KGSL/devfreq/bandwidth, SurfaceFlinger frame timing, memory PSI/reclaim and ZRAM stats, thermal and power-supply events. Do not enable CPU input boost, OC, refresh forcing or thermal bypass without measured evidence.
- Build #237 status at this update: NVT job completed compile, DTB, packaging and artifact upload successfully; FTS job remains in progress. This is CI-only evidence and does not clear #227's DT2W/performance regressions or certify ROM runtime stability.


## Build #237 — device regression confirmed and wake diagnostics expanded (2026-12-16)

- Actions run #237 (ID `49836718807`, source commit `2ff78a7751f737e64aa0aa564e2a1a240c526465`) completed successfully for both FTS and NVT. Both jobs passed the 29-step CI job, including compile, five Beryllium DTBs, AnyKernel3 ZIP integrity, panel audit, platform config audit, and touchscreen-source SHA-256 immutability.
- Flashable artifacts: FTS ZIP SHA-256 `b960a533163c2649a5ddd25cd0bf2e0e5aaa3f355542796ef91c0751113f0b76`; NVT ZIP SHA-256 `b941622ad8820e232f3e904581e22858fe7ce48b2293149f17fc8da06d408bb0`. These are separate variant packages, not a combined release.
- User reports that #237 still has DT2W failure on both variants, severe scroll stutter, and very delayed touch-to-launch / OS response. Reject both ZIPs for daily use. CI success is not runtime success.
- #237 config evidence: schedutil default, WALT enabled, CPU Input Boost disabled; ZRAM/LZ4, KGSL/Adreno, DRM/DSI, thermal, USB/Type-C, UFS, charging and camera media core config assertions pass. No performance benefit is established by these config checks.
- LZ4 1.11.1's 36 userspace round-trip tests pass, but the report explicitly does not validate the in-kernel ZRAM execution path. Keep runtime compression and memory-pressure testing open.
- FTS static audit: FT8719 is the configured chip type for this build; FT5452 and FT8719 updater handlers/registrations are present. The e5 firmware payload is named `fw_ft3518_e5.i`, not a verified FT5452 image. Do not flash or remap firmware based on names alone; physical chip ID and vendor/project provenance are required.
- NVT static audit reports driver OF compatible `novatek,NVT-ts_mi845` while the selected DTS node advertises `novatek,NVT-ts`; it also does not find a literal `disable_irq_wake` call. These are review findings, not proof of the runtime failure: inspect the actual driver binding fallback and IRQ wake reference lifecycle, but do not edit the user-confirmed NVT driver.
- Reproducibility manifests list NTSYNC source/module paths as missing in both #237 artifacts. Correct the older audit claim: NTSYNC is **not** present in #237's built outputs and is not part of the current validated feature set.
- Expanded read-only device collectors now capture input power/wakeup attributes, IRQ wake flags, `/sys/power/wakeup_count`, debugfs wakeup sources, Android Input/Power dumps, and periodic IRQ/wakeup snapshots. New lightweight workflow `.github/workflows/diagnostic-tools.yml` validates shell syntax independently of a full kernel build.
- Next diagnosis requires paired before/after wake snapshots and a repeatable scroll/app-launch sample on the same ROM and temperature. Compare `dumpsys input`, input device registration, IRQ counters/wakeup flags, wakeup_sources, SurfaceFlinger frame timestamps, CPUFreq, KGSL, PSI/ZRAM, and thermal state. No speculative governor, OC, refresh, ZRAM, or thermal changes.

Standalone `Image.gz` remains deferred. The copies inside the CI diagnostics archives are build evidence only and are not being released as a standalone image.
