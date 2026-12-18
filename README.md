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

## Experimental Mali-G52 graphics work

The A05's Mali-G52 MC2 vendor Vulkan driver is below the feature floor required
by iDroid's Metal-to-Vulkan runtime. The repository now has a separate
`A05 Mali-G52 PanVK driver` workflow. It downloads the G52-targeted PanVK
alpha, verifies its published SHA-256, then uses upstream iDroid's own
`scripts/build-gpu.sh driver` packaging path to build the adapter and collect
driver notices. The resulting ARM64 driver files are uploaded as a CI artifact.

**This is not yet a complete APK or a validated A05 GPU port.** The G52 driver
is an experimental alpha tested on a Redmi 13C, not a Galaxy A05. Its own
documentation warns that it force-advertises some Vulkan capabilities which
are not fully implemented. That can make applications crash or render
incorrectly. Do not treat the runtime's refusal as solved until the driver
passes iDroid's GPU probe and an on-device graphics/boot test on the A05.

The driver workflow is manually runnable from GitHub Actions, and also runs
when its workflow or patch inputs change.

## Build and test

- `A05 low-memory fwprep`: tests the fwprep patch and builds the Android ARM64
  fwprep executable. Its artifact is **not an APK**.
- `A05 Mali-G52 PanVK driver`: builds an experimental ARM64 GPU-driver payload.
  Its artifact is **not an APK**.

The upstream project is GPL-3.0; see its
[license](https://github.com/tiann/iDroid/blob/main/LICENSE). Keep upstream
copyright and license notices intact in future patches.
