# A05 Mali-G52 PanVK findings

## Device and probe

The Galaxy A05 SM-A055F has a Mali-G52 MC2 and exposes `/dev/mali0`. iDroid
0.11.0 was installed and its GPU probe was run on the phone.

With the original bundled PanVK r11, the probe saw `PanVK-G52 MC2` but rejected
it for descriptor features, zero update-after-bind limits, and the workgroup
floor. This result was also present in the stock Samsung driver, which reported
additional missing features.

A new PanVK-kbase 26.3.1 Android binary was downloaded from its release and
verified against SHA-256
`62c2b3f98ca987d5ab50b6f01e2d2c1c5b3ee995fe93666aa5da9415f65c3348`.
Its APK payload hash is
`0c61ef0cdd5c9314715c4a0cc34a5929dbd727ce7a30545b947577e83600b900`.
The driver was temporarily substituted into the installed app's native-library
directory; the original library is saved at
`/tmp/a05-g52-panvk-v2631/libvulkan_panfrost.original.so` for restoration.

The app's own probe loaded the new driver as `Mali-G52 r1 MC2`. Its small-floor
attempt now reports only these blockers:

- `maxComputeWorkGroupInvocations`: 384, required 512;
- `maxComputeWorkGroupSize[0]`: 384, required 512;
- `maxComputeWorkGroupSize[1]`: 384, required 512.

The small floor already omits `shaderOutputLayer`. The normal floor still asks
for that feature and 1024 compute invocations. iDroid has **not** passed its GPU
probe yet, and no iOS graphics frame or boot has been verified.

## Vulkan measurements on the A05

`vulkaninfo` was pointed directly at the new Android ICD from Termux using a
local ICD manifest. It reports PanVK `Mesa 26.3.0-devel (git-795ca7ff3e,
p0175, 2026-10-31)`, GPU device ID `0x74021000`, and:

| Capability | A05 value |
| --- | ---: |
| `maxPerStageDescriptorSampledImages` | 176 |
| `maxPerStageDescriptorStorageImages` | 64 |
| `maxPerStageDescriptorSamplers` | 128 |
| `maxPerStageDescriptorUpdateAfterBindSampledImages` | 1,048,576 |
| `maxPerStageDescriptorUpdateAfterBindStorageImages` | 1,048,576 |
| `maxPerStageDescriptorUpdateAfterBindSamplers` | 1,048,576 |
| `maxDescriptorSetUpdateAfterBindSampledImages` | 1,048,576 |
| `maxDescriptorSetUpdateAfterBindStorageImages` | 1,048,576 |
| `maxDescriptorSetUpdateAfterBindSamplers` | 1,048,576 |
| `maxPerStageUpdateAfterBindResources` | 4,194,304 |
| `maxUpdateAfterBindDescriptorsInAllPools` | 4,294,967,295 |
| `maxComputeWorkGroupInvocations` | 384 |
| `runtimeDescriptorArray` / `descriptorBindingPartiallyBound` | true / true |
| `descriptorBindingUpdateUnusedWhilePending` | true |
| sampled/storage image update-after-bind | true / true |
| sampled/storage texel-buffer update-after-bind | true / true |
| `shaderOutputLayer` | false |

These update-after-bind values exceed the runtime's current descriptor-array
requirements. The earlier plan to virtualize resource IDs just to work around
small descriptor limits is no longer needed for this driver candidate. The
remaining floor mismatch is compute workgroup size, followed by real runtime
and rendering validation.

## A05 small-floor patch under evaluation

The A05 patch adds `Allow-384-thread-small-floor-GPU-for-A05-G52.patch` to
iDroid's existing `metal2vulkan` GPU patch series. It lowers the small-floor
workgroup threshold from 512 to 384 and updates the pure floor cases to accept
384 and reject 383. It does not advertise unsupported Vulkan features.

This patch has not yet been built into an APK or run on-device. Passing the
floor is only initialization: pipeline creation, resource-array updates,
swapchain presentation, iOS composition, and memory use remain to be tested.

## Previous G52 driver experiments

- iDroid's pinned PanVK r11 was measured on the A05. It enumerated the G52 but
  did not report the descriptor update-after-bind capabilities iDroid requires.
- The G52-specific v0.0.1 alpha also enumerated the G52 but had the same 384
  compute ceiling, lacked descriptor update-after-bind, and did not report
  `descriptorBindingPartiallyBound`. Its notes say some features were
  temporarily advertised without full implementation, so it is not being used.
- PanVK-kbase 26.3.1 is the first candidate tested through iDroid's own loader
  on this A05 that resolves the descriptor blockers. It remains experimental on
  Bifrost v7.

The upstream 26.3.1 release reports PanProbe 41/41 on a Galaxy A31 with a
Mali-G52. That is useful driver evidence, but does not substitute for an iDroid
rendering test on this A05.

## Evidence

- A05 iDroid probe: `/data/user/0/dev.idroid.panel/files/gpu-probe.log`.
- PanVK direct Vulkan query: `/tmp/a05-g52-panvk-v2631/vulkaninfo.txt`.
- Verified PanVK binary and package: `/tmp/a05-g52-panvk-v2631/`.
- [PanVK-kbase 26.3.1 release](https://github.com/zenithblue-oss/panvk-kbase-android/releases/tag/panvk-kbase-v26.3.1).
- [iDroid Mali GPU tracking issue](https://github.com/tiann/iDroid/issues/28).
