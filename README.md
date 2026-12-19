# iDroid A05 experimental port

This repository carries a small, reviewable patch layer for the upstream
[iDroid project](https://github.com/tiann/iDroid). CI checks out upstream at build
time and applies the patches here; upstream source is not copied or modified.

## Target device

- Samsung Galaxy A05 (SM-A055F/DS, codename a05m)
- MediaTek Helio G85 / MT6768, ARM64
- Mali-G52 MC2
- 4 GB RAM

## Low-memory firmware preparation

The Android firmware-preparation process previously used `runtime.NumCPU()`
workers. On an 8-core phone that can create eight simultaneous APFS extraction
workers, each with its own reader and 1 MiB copy buffer.

The patch changes Android's default to **one extraction worker**, allows an
explicit Android override of **one or two**, and leaves host builds unchanged.
Set `IDROID_FWPREP_WORKERS=2` only if testing shows that the device has enough
free memory. Values above two are ignored on Android.

This reduces peak extraction concurrency; it does not guarantee that iDroid
will run on a 4 GB device. Upstream documents 6 GB as its memory requirement,
8 GB as recommended, and 4 GB as experimental.

## Mali-G52 graphics work

The device exposes the Mali Vulkan HAL and its kbase node as `/dev/mali0`.
The A05 workflows build upstream iDroid **v0.11.0** with its pinned
`JimVulkan/mali-panvk` source instead of substituting an older prebuilt alpha.
That PanVK source can enumerate Mali-G52 Bifrost GPUs. Another Helio G85 / G52
report confirms detection but also shows iDroid refusing the runtime floor; the
A05 result below has the same blockers. The existing GPU selector can attempt
PanVK, but selection alone does not enable hardware rendering.

The separate `A05 Mali-G52 PanVK driver` workflow produces a driver artifact;
`A05 full iDroid APK` packages the driver with the app. The APK installs and
PanVK enumerates the phone's G52, but iDroid's GPU probe still refuses the
device: descriptor update-after-bind limits are zero and the GPU reports 384
compute invocations, below the 512-thread small floor. The A05 port is not yet
GPU-supported; there has been no successful iDroid graphics or GPU boot test.
See [the measured G52/PanVK blockers](docs/a05-g52-panvk-findings.md).

A plain Termux `vulkaninfo` uses Termux's software ICD. Pointing it at the
APK's PanVK library with a Vulkan ICD manifest can query PanVK directly, but
that capability report still does not replace iDroid's own GPU probe.

The driver workflow is manually runnable from GitHub Actions, and also runs
when its workflow or patch inputs change.

## Build and test

- `A05 low-memory fwprep`: tests the fwprep patch and builds the Android ARM64
  fwprep executable. Its artifact is **not an APK**.
- `A05 Mali-G52 PanVK driver`: builds the pinned ARM64 PanVK GPU-driver payload.
  Its artifact is **not an APK**.

The upstream project is GPL-3.0; see its
[license](https://github.com/tiann/iDroid/blob/main/LICENSE). Keep upstream
copyright and license notices intact in future patches.
