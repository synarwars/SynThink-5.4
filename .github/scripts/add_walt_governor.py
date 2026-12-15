#!/usr/bin/env python3
"""Add a separate optional WALT cpufreq governor to the exact Linux 5.4 source."""
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
sched = root / "kernel/sched/cpufreq_schedutil.c"
source = sched.read_text()
start = source.find("unsigned long schedutil_cpu_util(")
end = source.find("static unsigned long sugov_get_util(", start)
if start < 0 or end < 0 or source.count("unsigned long schedutil_cpu_util(") != 1:
    raise SystemExit("Cannot safely isolate shared schedutil_cpu_util() helper")
source = source[:start] + source[end:]
source = source.replace("sugov", "waltgov")
source = source.replace("schedutil_gov", "walt_gov")
name_anchor = '.name\t\t\t= "schedutil"'
if source.count(name_anchor) != 1:
    raise SystemExit("Unexpected governor name anchor in target schedutil source")
source = source.replace(name_anchor, '.name\t\t\t= "walt"')
source = source.replace("CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL", "CONFIG_CPU_FREQ_DEFAULT_GOV_WALT")
# WALT-only trace events from newer/vendor trees are not declared by this
# Linux 5.4 target. They are diagnostic-only; retain standard CPUFreq events.
for trace_call in (
    "trace_waltgov_next_freq(policy->cpu, util, max, freq);",
    """trace_waltgov_util_update(sg_cpu->cpu, sg_cpu->util,
				sg_policy->avg_cap, max, sg_cpu->walt_load.nl,
				sg_cpu->walt_load.pl,
				sg_cpu->walt_load.rtgb_active, flags);""",
    """trace_waltgov_util_update(sg_cpu->cpu, sg_cpu->util, sg_policy->avg_cap,
				sg_cpu->max, sg_cpu->walt_load.nl,
				sg_cpu->walt_load.pl,
				sg_cpu->walt_load.rtgb_active, flags);""",
):
    if source.count(trace_call) != 1:
        raise SystemExit("Unexpected WALT tracepoint call count; refusing unsafe edit")
    source = source.replace(trace_call, "/* Target 5.4 has no WALT-specific tracepoint for this diagnostic. */")
(root / "kernel/sched/cpufreq_walt.c").write_text(source)

kconfig = root / "drivers/cpufreq/Kconfig"
text = kconfig.read_text()
if "config CPU_FREQ_GOV_WALT" in text or "config CPU_FREQ_DEFAULT_GOV_WALT" in text:
    raise SystemExit("WALT governor Kconfig symbols already exist; refusing duplicate insertion")
choice_anchor = "endchoice\n\nconfig CPU_FREQ_GOV_PERFORMANCE"
choice_add = """config CPU_FREQ_DEFAULT_GOV_WALT
\tbool "walt"
\tdepends on SMP
\tselect CPU_FREQ_GOV_WALT
\tselect CPU_FREQ_GOV_PERFORMANCE
\thelp
\t  Use the optional WALT CPUFreq governor by default. The project keeps
\t  PERFORMANCE as its selected default unless this option is explicitly chosen.

"""
if text.count(choice_anchor) != 1:
    raise SystemExit("Cannot find unique CPUFreq default-governor choice anchor")
text = text.replace(choice_anchor, choice_add + choice_anchor)
gov_anchor = 'comment "CPU frequency scaling drivers"'
gov_add = """config CPU_FREQ_GOV_WALT
\tbool "'walt' cpufreq policy governor"
\tdepends on CPU_FREQ && SMP && SCHED_WALT
\tselect CPU_FREQ_GOV_ATTR_SET
\tselect IRQ_WORK
\tdefault y
\thelp
\t  Enable the optional WALT-based CPUFreq policy governor using the
\t  target Linux 5.4 WALT load, utilization-clamp and cpufreq APIs.

"""
if text.count(gov_anchor) != 1:
    raise SystemExit("Cannot find unique CPUFreq driver-section anchor")
text = text.replace(gov_anchor, gov_add + gov_anchor)
kconfig.write_text(text)

makefile = root / "kernel/sched/Makefile"
text = makefile.read_text()
line = "obj-$(CONFIG_CPU_FREQ_GOV_SCHEDUTIL) += cpufreq_schedutil.o"
if text.count(line) != 1 or "cpufreq_walt.o" in text:
    raise SystemExit("Unexpected scheduler Makefile state; refusing duplicate WALT object")
text = text.replace(line, line + "\nobj-$(CONFIG_CPU_FREQ_GOV_WALT) += cpufreq_walt.o")
makefile.write_text(text)
print("Created optional WALT governor from target 5.4 WALT-aware schedutil; shared helper remains unique.")
