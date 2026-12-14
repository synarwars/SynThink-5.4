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




## Update ledger — 2026-12-14 (Main-derived experiment correction)

- Main Build branch: `main`, commit `1ec5bf20400f6be80e439cad91631c0230624668`.
- `experiment/5.4` already descends from Main Build and is zero commits behind; do not reset it to the older `fix/hydra-stock-display-baseline` branch.
- Experiment workflow now follows Main Build source preparation, BakaSU manual hooks, verified boot references, recovered working config, pinned Neutron Clang, full Beryllium DTB build, and AnyKernel3 packaging.
- Simple LMK and Android Common MGLRU are integrated only in this experiment. Config assertions preserve MEMCG, MEMCG_SWAP, PSI, and ZRAM.
- Run `49417092735` failed because broad commit matching included unrelated lowmemorykiller staging commits; it never reached MGLRU/config/build. Commit discovery is narrowed to `simple_lmk:` feature commits.
- No ZIP is claimed until the corrected Action completes and its artifact is verified. Device boot/runtime validation remains separate from CI success.


## Update ledger — 2026-12-14 (Action #10 failure audit)

- Run #10: source archive download/hash verification passed; BakaSU manual-hook integration passed.
- Failure occurred while applying the first upstream Simple LMK commit `1e1d1cc1f8cb8142e3d69fc570cd1648658a1bd9`.
- MGLRU, toolchain, configuration, compilation, and ZIP packaging were skipped; no flashable ZIP was produced.
- The previous failure handler redirected git-am stderr to a report but did not print that report before exiting, hiding the exact cause.
- Both Simple LMK and MGLRU failure handlers now print diagnostics, working-tree status, and affected patch paths into Action logs and diagnostics. Next run gathers evidence before source changes.


### Patch application correction — 2026-12-14
- Run #10 confirmed the first Simple LMK patch conflicts in `drivers/android/Kconfig`, `drivers/android/Makefile`, and `kernel/fork.c`; upstream source patch contexts do not match the Main-derived source snapshot.
- Replaced `git am` with GNU `patch --fuzz=5` for Simple LMK and MGLRU, while rejecting any `.rej` files and running `git diff --check` after every patch. This tests context-tolerant application without silently accepting partial patches.
- New run must confirm whether the full series applies; if it fails, use the precise reject files to hand-port the affected hunks. No kernel build or ZIP is claimed yet.
