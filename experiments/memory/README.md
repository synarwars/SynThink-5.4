# SynThink 5.4.302 — isolated memory experiments

This branch is the single experiment lane for memory-management work.

## Isolation guarantee

- Main build remains on `fix/hydra-stock-display-baseline` and is not changed by this branch.
- This branch is based on the known baseline commit `3c1a2b9cf56900004876ededd4ec51be9b1a73c7`.
- The experiment workflow runs only on `experiment/memory-lmk-mglru` (or manually).
- The workflow downloads the pinned `source-5.4.302` release for read-only inspection.
- It does not edit source files, defconfig, ZRAM, or publish a flashable kernel.

## Current integration gates

### Simple LMK

The upstream `linux-5.4` Kconfig currently declares dependencies on:
`!ANDROID_LOW_MEMORY_KILLER && !MEMCG && !PSI`.

The SynThink Android baseline uses MEMCG. Disabling MEMCG/PSI simply to satisfy this Kconfig is not acceptable: Android userspace memory management and cgroup behavior must remain intact. A compatible implementation or a different kernel-side LMK approach must be validated before enabling it.

### MGLRU

MGLRU is a cross-file MM implementation, not a standalone Kconfig switch. The complete patch/dependency series must be adapted to the exact SynThink 5.4.302 source, including arm64 page-table support and memcg integration where required. Only after a clean build and runtime ABI checks may `CONFIG_LRU_GEN=y` and `CONFIG_LRU_GEN_ENABLED=y` be enabled in the experiment defconfig.

### ZRAM

Keep the existing SynThink ZRAM and swap configuration unchanged in both lanes. Do not remove ZRAM, MEMCG, or MEMCG_SWAP as a shortcut for either experiment.

## Acceptance criteria

1. Main branch commit and build workflow remain unchanged.
2. Experiment source diff contains only reviewed memory-management changes.
3. Existing ZRAM configuration is unchanged.
4. `olddefconfig` confirms requested options and dependencies.
5. Kernel compiles successfully from the exact source archive.
6. Boot and runtime validation confirms the feature is active; CI success alone is not acceptance.
