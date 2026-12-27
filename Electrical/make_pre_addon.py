#!/usr/bin/env python3
"""Generate electrical_plan_pre_addon.html (the plan for wiring the house before
the AddOn is built) from electrical_plan.html. The page carries both versions;
this only flips its PRE_ADDON switch, so every later edit to the full plan
carries over: re-run this after changing electrical_plan.html.
    python3 Electrical/make_pre_addon.py
"""
import os

D = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(D, "electrical_plan.html")).read()
flag = "const PRE_ADDON=false;"
assert src.count(flag) == 1, "PRE_ADDON switch not found exactly once"
out = src.replace(flag, "const PRE_ADDON=true;")
out = out.replace("<title>Electrical plan</title>", "<title>Electrical plan — before the addition</title>", 1)
open(os.path.join(D, "electrical_plan_pre_addon.html"), "w").write(out)
print("wrote electrical_plan_pre_addon.html")
