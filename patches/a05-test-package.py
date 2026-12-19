#!/usr/bin/env python3
"""Give the test APK a separate Android identity without changing Java package names."""
from pathlib import Path
import re

root = Path("app")
manifest = root / "AndroidManifest.xml"
data = manifest.read_text(encoding="utf-8")
data, n = re.subn(r'package="dev\\.idroid\\.panel"', 'package="dev.idroid.panel.test"', data, count=1)
if n != 1:
    raise SystemExit("expected exactly one upstream manifest package")
# Relative component names must keep resolving to the existing Java package.
data = re.sub(r'(android:name=")\\.(?=[A-Z])', r'\\1dev.idroid.panel.', data)
data = data.replace('android:label="iDroid"', 'android:label="iDroid Test"')
data = data.replace('dev.idroid.panel.', 'dev.idroid.panel.test.')
manifest.write_text(data, encoding="utf-8")

# Authorities and action strings are package-scoped; update only Java string literals,
# never Java package declarations or class names.
changed = 0
for path in (root / "src").rglob("*.java"):
    source = path.read_text(encoding="utf-8")
    updated, count = re.subn(r'"dev\\.idroid\\.panel\\.', '"dev.idroid.panel.test.', source)
    if count:
        path.write_text(updated, encoding="utf-8")
        changed += count

print(f"Test identity applied: dev.idroid.panel.test; updated {changed} Java string literals")
