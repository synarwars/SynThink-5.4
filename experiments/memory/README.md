# SynThink 5.4.302 — experiment lane

This is the single ongoing experiment lane for memory-management work and future 5.4 experiments.

## Branch layout

- Main Build: `fix/hydra-stock-display-baseline` — preserve unchanged.
- Experiment Build: `experiment/5.4` — all experiments and iterative fixes live here.
- The previous working name was `experiment/memory-lmk-mglru`; this branch starts at the same experiment commit.

## Working method

Do not stop at a static compatibility audit. Attempt the requested upstream implementation on this experiment branch, run GitHub Actions, inspect actual compiler/config/linker/package failures, then adapt the implementation and rerun Actions. Record each failure and its fix in the workflow log/report. Repeat until the kernel build and package are produced.

For Simple LMK, test the upstream linux-5.4 implementation against SynThink's existing Android configuration. If Kconfig dependencies conflict, investigate and adapt the implementation and integration points, then compile-test; do not silently declare it impossible based only on the Kconfig line. Do not remove existing Android memory-management features as a shortcut.

For MGLRU, identify the real 5.4 implementation/patch series (including Android Common 5.4 references where available), apply the dependency-complete changes to the exact SynThink 5.4.302 source, and let compile/config failures guide the next compatibility fixes. Do not substitute a Kconfig-only change for the implementation.

## Configuration to preserve

- Keep the existing ZRAM and swap setup.
- Keep the existing MEMCG and MEMCG_SWAP configuration unless an explicit tested implementation requires a change and its Android runtime impact is documented.
- Keep the existing baseline defconfig as the starting point; experimental changes are isolated to this branch.

## Build and device validation

1. Build from the exact SynThink 5.4.302 source archive.
2. Run defconfig/olddefconfig and record the final resolved configuration.
3. Compile and package the experiment kernel.
4. Upload the flashable test artifact from Actions.
5. Verify boot, Android startup, memory pressure behavior, ZRAM/swap behavior, and MGLRU/LMK runtime activation on the POCO F1.
6. CI success is a build result, not proof of device success.

No experiment may be merged into Main Build without separate validation and user approval.


## Update ledger — 2026-12-14

### Approach used in this update
- Do not stop at the upstream Simple LMK Kconfig restriction. Attempt to apply the linux-5.4 upstream commit series, then adapt only the Kconfig dependency that excludes MEMCG/PSI while retaining the mutual exclusion with Android's legacy lowmemorykiller.
- Discover and attempt the Android Common `android12-5.4` MGLRU commit series against the exact SynThink 5.4.302 source archive.
- Run defconfig/olddefconfig with Simple LMK and MGLRU enabled, while asserting that MEMCG, MEMCG_SWAP, PSI, and ZRAM remain enabled.
- Use the project's pinned Neutron Clang toolchain for compile and AnyKernel3 packaging.
- Keep the work confined to `experiment/5.4`; Main Build remains unchanged.

### Current state
- Integration/build workflow: `.github/workflows/memory-experiment.yml`.
- The workflow is designed to publish diagnostics even if patch application or compilation fails.
- A run was started from commit `6d09129fb907cb30f70a3d91c39c61ec5becac5a`; its result must be checked before calling the integration successful.
- No device-ready ZIP is confirmed yet. Only a completed build plus a verified ZIP artifact can be offered for POCO F1 testing.
- The earlier edits to the general `build.yml` were reverted from the pre-experiment commit so this experiment does not alter the Main Build workflow.

### Required evidence before device testing
1. Both upstream patch series apply without unresolved rejects.
2. Resolved config confirms `CONFIG_ANDROID_SIMPLE_LMK=y`, `CONFIG_LRU_GEN=y`, `CONFIG_LRU_GEN_ENABLED=y`, `CONFIG_MEMCG=y`, `CONFIG_MEMCG_SWAP=y`, `CONFIG_PSI=y`, and `CONFIG_ZRAM=y`.
3. ARM64 kernel and Beryllium DTBs compile successfully.
4. AnyKernel3 ZIP passes archive validation and is present as a successful Actions artifact.
5. Device testing separately confirms Android startup, LMK response under memory pressure, MGLRU runtime activation, and preserved ZRAM/swap behavior.
