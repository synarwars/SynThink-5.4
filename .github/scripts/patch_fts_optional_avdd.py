#!/usr/bin/env python3
"""Make the legacy Beryllium FTS driver tolerate the intentionally absent AVDD supply."""
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
path = root / "drivers/input/touchscreen/focaltech_touch_mi/focaltech_core.c"
s = path.read_text()
if "#include <linux/errno.h>" not in s:
    include_anchor = '#include "focaltech_core.h"\n'
    if s.count(include_anchor) != 1:
        raise SystemExit("FTS core header include anchor missing or ambiguous")
    s = s.replace(include_anchor, include_anchor + "#include <linux/errno.h>\n", 1)

old = """data->avdd = regulator_get(&data->client->dev, "avdd");
\tif (IS_ERR(data->avdd)) {
\t\tret = PTR_ERR(data->avdd);
\t\tFTS_ERROR("get vddio regulator failed,ret=%d", ret);
\t\treturn ret;
\t}
"""
new = """data->avdd = regulator_get_optional(&data->client->dev, "avdd");
\tif (IS_ERR(data->avdd)) {
\t\tret = PTR_ERR(data->avdd);
\t\tif (ret == -ENODEV || ret == -ENOENT) {
\t\t\tdata->avdd = NULL;
\t\t\tFTS_INFO("optional avdd supply absent; using vddio/lab/ibb rails");
\t\t} else {
\t\t\tFTS_ERROR("get optional avdd regulator failed,ret=%d", ret);
\t\t\tgoto err_set_vtg_vdd;
\t\t}
\t}
"""
if s.count(old) != 1:
    raise SystemExit("AVDD regulator acquisition anchor missing or ambiguous")
s = s.replace(old, new, 1)

old = """err_get_vsn:
\tregulator_put(data->vsp);
err_get_vsp:
err_set_vtg_vdd:
\tregulator_put(data->vddio);
"""
new = """err_get_vsn:
\tregulator_put(data->vsp);
err_get_vsp:
\tif (data->avdd)
\t\tregulator_put(data->avdd);
err_set_vtg_vdd:
\tregulator_put(data->vddio);
"""
if s.count(old) != 1:
    raise SystemExit("FTS regulator error-cleanup anchor missing or ambiguous")
s = s.replace(old, new, 1)

old = """\tregulator_put(data->vddio);

\tregulator_put(data->vsp);
"""
new = """\tif (data->avdd)
\t\tregulator_put(data->avdd);
\tregulator_put(data->vddio);

\tregulator_put(data->vsp);
"""
if s.count(old) != 1:
    raise SystemExit("FTS regulator release anchor missing or ambiguous")
s = s.replace(old, new, 1)

old = """\t\t\tret = regulator_enable(data->avdd);
\t\t\tif (ret) {
\t\t\t\tFTS_ERROR("enable avdd regulator failed,ret=%d", ret);
\t\t\t}
"""
new = """\t\t\tif (data->avdd) {
\t\t\t\tret = regulator_enable(data->avdd);
\t\t\t\tif (ret)
\t\t\t\t\tFTS_ERROR("enable avdd regulator failed,ret=%d", ret);
\t\t\t}
"""
if s.count(old) != 1:
    raise SystemExit("FTS AVDD enable anchor missing or ambiguous")
s = s.replace(old, new, 1)

old = """\t\t\tret = regulator_disable(data->avdd);
\t\t\tif (ret) {
\t\t\t\tFTS_ERROR("disable avdd regulator failed,ret=%d", ret);
\t\t\t}
"""
new = """\t\t\tif (data->avdd) {
\t\t\t\tret = regulator_disable(data->avdd);
\t\t\t\tif (ret)
\t\t\t\t\tFTS_ERROR("disable avdd regulator failed,ret=%d", ret);
\t\t\t}
"""
if s.count(old) != 1:
    raise SystemExit("FTS AVDD disable anchor missing or ambiguous")
s = s.replace(old, new, 1)

for required in (
    'regulator_get_optional(&data->client->dev, "avdd")',
    'if (data->avdd)',
    'optional avdd supply absent',
):
    if required not in s:
        raise SystemExit(f"FTS optional AVDD verification failed: {required}")
if 'data->avdd = regulator_get(&data->client->dev, "avdd")' in s:
    raise SystemExit("mandatory AVDD regulator_get call remains")
path.write_text(s)
print("FTS optional AVDD patch applied and verified.")
