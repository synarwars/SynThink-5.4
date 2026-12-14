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
