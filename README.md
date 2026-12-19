# iDroid A05 experimental port

This repository carries a reviewable patch layer for the upstream
[iDroid project](https://github.com/tiann/iDroid). CI checks out upstream at build
time and applies the patches here; upstream source is not copied or modified.

## Target device

- Samsung Galaxy A05 (SM-A055F/DS, codename a05m)
- MediaTek Helio G85 / MT6768, ARM64
- Mali-G52 MC2
- 4 GB RAM

## Low-memory firmware preparation

Android firmware preparation previously used `runtime.NumCPU()` workers. On this
8-core phone that can create eight simultaneous APFS extraction workers, each
with its own reader and 1 MiB copy buffer.

The patch changes Android's default to **one extraction worker**, allows an
explicit Android override of **one or two**, and leaves host builds unchanged.
Set `IDROID_FWPREP_WORKERS=2` only if testing shows enough free memory. Values
above two are ignored on Android.

This reduces extraction concurrency; it does not guarantee that iDroid will run
on a 4 GB device. Upstream documents 6 GB as its memory requirement, 8 GB as
recommended, and 4 GB as experimental.

## Mali-G52 graphics work

The earlier iDroid-bundled PanVK r11 and the first G52 alpha both failed the A05
probe on descriptor features and descriptor limits. A newer candidate,
PanVK-kbase 26.3.1, exposes the required descriptor-indexing and update-after-bind
features on this phone. The direct Vulkan query reports 1,048,576 update-after-bind
sampled-image, storage-image and sampler descriptors, and all-pool capacity of
4,294,967,295.

I temporarily swapped the installed app's PanVK library (keeping a backup), then
ran iDroid 0.11.0's own GPU probe. It loads PanVK as `Mali-G52 r1 MC2`; all the
previous descriptor blockers disappear. The small-floor attempt now stops only
at the 384 workgroup limit versus iDroid's 512 minimum. The A05 patch lowers the
small-floor threshold to the GPU's measured 384 limit and updates the floor unit
cases. That patch and the 26.3.1 APK build have not yet been validated together.

PanVK-kbase marks Bifrost v7 support experimental. The 26.3.1 release reports
PanProbe 41/41 on a Galaxy A31 with G52, but this is not an iDroid rendering test
on the A05. There is still no verified iDroid GPU probe pass, iOS boot, or
hardware-rendered frame on this phone. See
[measured G52/PanVK findings](docs/a05-g52-panvk-findings.md).

The `A05 Mali-G52 PanVK driver` workflow packages the checksum-pinned external
driver with its source metadata and license notices. The `A05 full iDroid APK`
workflow builds the app with the A05 floor patch and that PanVK binary.

## Build workflows

- `A05 low-memory fwprep` builds and checks the Android ARM64 fwprep executable;
  it is not an APK.
- `A05 Mali-G52 PanVK driver` packages the verified PanVK-kbase 26.3.1 binary;
  it is not an APK.
- `A05 full iDroid APK` builds the app and GPU libraries for the A05 candidate.

The upstream project is GPL-3.0; see its
[license](https://github.com/tiann/iDroid/blob/main/LICENSE). Preserve upstream
copyright and license notices in derived builds.
