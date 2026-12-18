# iDroid A05 low-memory port

This repository carries a small, reviewable patch layer for the upstream
[iDroid project](https://github.com/tiann/iDroid). CI checks out upstream at build
time and applies the patches here; upstream source is not copied or modified.

## Target device

- Samsung Galaxy A05 (SM-A055F/DS, codename a05m)
- MediaTek Helio G85 / MT6768, ARM64
- 4 GB RAM

## Current change

The Android firmware-preparation process previously used `runtime.NumCPU()`
workers. On an 8-core phone that can create eight simultaneous APFS extraction
workers, each with its own reader and 1 MiB copy buffer. The AEA reader's
working-memory allowance also increases with the worker count.

The patch changes Android's default to **one extraction worker**, allows an
explicit Android override of **one or two**, and leaves host builds unchanged.
Set `IDROID_FWPREP_WORKERS=2` only if testing shows that the device has enough
free memory. Values above two are ignored on Android.

This reduces peak extraction concurrency; it does not guarantee that iDroid
will run on a 4 GB device. Upstream documents 6 GB as its memory requirement,
8 GB as recommended, and 4 GB as experimental. GPU/Vulkan compatibility for
the Galaxy A05's Mali-G52 also remains unverified.

## Build and test

GitHub Actions checks out `tiann/iDroid`, applies
`patches/a05-low-memory-fwprep.patch`, runs the fwprep Go tests, and builds
the Android ARM64 fwprep executable. The workflow artifact is the fwprep
binary, **not a complete APK**.

The upstream project is GPL-3.0; see its
[license](https://github.com/tiann/iDroid/blob/main/LICENSE). Keep upstream
copyright and license notices intact in future patches.
