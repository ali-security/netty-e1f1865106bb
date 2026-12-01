#!/usr/bin/env python3
"""Print a surefire test summary plus one line per skipped test (with reason).

Surefire 2.10 prints per-class lines but no per-test skip reasons; this makes the
end of the Travis log state the totals and why each skipped test was skipped.
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

REPORTS = "target/surefire-reports"
TEST_SRC = "src/test/java"


def ignore_reason(classname, method):
    path = os.path.join(TEST_SRC, *classname.split(".")) + ".java"
    if not os.path.exists(path):
        return "@Ignore (source not found)"
    with open(path, encoding="utf-8", errors="replace") as f:
        src = f.read()
    m = re.search(r"@Ignore(?:\(\s*\"([^\"]*)\"\s*\))?[^;{]*?\b" + re.escape(method) + r"\s*\(", src, re.S)
    if m:
        return "@Ignore" + (": " + m.group(1) if m.group(1) else " (no reason given upstream)")
    m = re.search(r"@Ignore(?:\(\s*\"([^\"]*)\"\s*\))?\s*(?:public\s+)?(?:abstract\s+)?class", src)
    if m:
        return "class-level @Ignore" + (": " + m.group(1) if m.group(1) else " (no reason given upstream)")
    return "skipped by JUnit (assumption/ignore)"


def main():
    files = sorted(glob.glob(os.path.join(REPORTS, "TEST-*.xml")))
    total = failures = errors = skipped = 0
    skips = []
    for path in files:
        root = ET.parse(path).getroot()
        total += int(root.get("tests", 0))
        failures += int(root.get("failures", 0))
        errors += int(root.get("errors", 0))
        skipped += int(root.get("skipped", 0))
        for tc in root.iter("testcase"):
            if tc.find("skipped") is not None:
                cls, name = tc.get("classname", ""), tc.get("name", "")
                skips.append((cls, name, ignore_reason(cls, name)))
    passed = total - failures - errors - skipped
    print("=" * 72)
    print("SEAL TEST REPORT (%d surefire report files)" % len(files))
    print("Tests run: %d, Passed: %d, Failures: %d, Errors: %d, Skipped: %d"
          % (total, passed, failures, errors, skipped))
    for cls, name, reason in skips:
        print("SKIPPED %s.%s -- %s" % (cls, name, reason))
    print("=" * 72)
    if not files or failures or errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
