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
That PanVK source supports Mali-G52 Bifrost GPUs and has been tested on another
G52 phone. iDroid's existing
GPU driver selection can use PanVK when selected in Settings or as a fallback
when the system Vulkan driver does not meet the runtime feature floor.

The separate `A05 Mali-G52 PanVK driver` workflow produces a driver artifact;
`A05 full iDroid APK` packages the driver with the app. **The A05 port is still
unvalidated** until its APK passes iDroid's GPU probe and an on-device graphics
and boot test. Termux's standalone `vulkaninfo` currently reports llvmpipe, so
that command is observing Termux's software Vulkan driver rather than proving
the Android Mali HAL's capability.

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
