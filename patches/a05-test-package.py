#!/usr/bin/env python3
"""Give the test APK a separate Android identity without changing Java package names."""
from pathlib import Path
import re

root = Path("app")
manifest = root / "AndroidManifest.xml"
data = manifest.read_text(encoding="utf-8")
data, n = re.subn(r'package="dev\.idroid\.panel"', 'package="dev.idroid.panel.test"', data, count=1)
if n != 1:
    raise SystemExit("expected exactly one upstream manifest package")

# Keep component class names in the upstream Java namespace.
data = re.sub(r'(android:name=")\.(?=[A-Z])', r'\1dev.idroid.panel.', data)
data = data.replace('android:label="iDroid"', 'android:label="iDroid Test"')
# Provider authorities and the settings task must be unique beside the stable app.
data = re.sub(
    r'(android:(?:authorities|taskAffinity)=")dev\.idroid\.panel\.',
    r'\1dev.idroid.panel.test.',
    data,
)
manifest.write_text(data, encoding="utf-8")

# Update package-scoped Java action/provider strings, but not package declarations.
changed = 0
for path in (root / "src").rglob("*.java"):
    source = path.read_text(encoding="utf-8")
    updated, count = re.subn(r'"dev\.idroid\.panel\.', '"dev.idroid.panel.test.', source)
    if count:
        path.write_text(updated, encoding="utf-8")
        changed += count

# Fail closed if the manifest still exposes the stable package identity.
check = manifest.read_text(encoding="utf-8")
if 'package="dev.idroid.panel.test"' not in check:
    raise SystemExit("test package ID was not applied")
if 'android:label="iDroid Test"' not in check:
    raise SystemExit("test app label was not applied")
if re.search(r'android:(?:authorities|taskAffinity)="dev\.idroid\.panel\.(?!test\.)', check):
    raise SystemExit("a provider authority or task affinity still uses the stable namespace")
if re.search(r'android:name="\.[A-Z]', check):
    raise SystemExit("an app component class name was accidentally left relative")
print(f"Verified test identity: dev.idroid.panel.test; updated {changed} Java string literals")
