# A05 Mali-G52 PanVK findings

## Device result

The Galaxy A05 SM-A055F has a Mali-G52 MC2 and exposes `/dev/mali0`. The iDroid v0.11.0 APK built with its pinned PanVK r11 installs and opens PanVK on the phone. The GPU is enumerated as `PanVK-G52 MC2`, but iDroid's GPU probe refuses it and reports `gpu-host: no graphics device (status 5)`.

The probe's blockers are real Vulkan capability gaps, not driver selection:

- no descriptor update-after-bind features required by the runtime;
- update-after-bind descriptor limits are zero;
- `shaderOutputLayer` is unavailable;
- `maxComputeWorkGroupInvocations` and the first two workgroup dimensions are 384, below iDroid's 512-thread small floor.

The stock Samsung Vulkan driver has additional missing features and limits.

## Direct Vulkan measurements

The APK's PanVK r11 library was queried on the A05 through a local Vulkan ICD manifest. It reports:

| Capability | PanVK r11 on A05 |
| --- | ---: |
| `maxPerStageDescriptorSampledImages` | 256 |
| `maxPerStageDescriptorStorageImages` | 32 |
| `maxPerStageDescriptorSamplers` | 128 |
| `maxComputeWorkGroupInvocations` | 384 |
| `runtimeDescriptorArray` | true |
| `descriptorBindingPartiallyBound` | true |
| `descriptorBindingUpdateUnusedWhilePending` | false |
| sampled/storage image update-after-bind | false |
| `shaderOutputLayer` | false |

The update-after-bind limits are zero. These values agree with the installed app's GPU probe.

## G52-specific community alpha

The PanVK G52 v0.0.1-alpha package was also downloaded and inspected. Its published SHA-256 matches the downloaded archive: `cc7edb35813b3bd6f8a9b540252e757398aba61931a8a4da9fac5b7658ac33e0`.

The package is an Android Vulkan HAL binary rather than an ICD library. A temporary wrapper let the A05's Termux Vulkan loader open it and enumerate `Mali-G52 r1 MC2`. The alpha reports the same 384 compute invocation limit, no update-after-bind features, zero update-after-bind limits, and `descriptorBindingPartiallyBound=false`. Its README also says it temporarily advertises some Vulkan capabilities that are not fully implemented on this GPU path. It is not a safe drop-in replacement for iDroid's pinned PanVK.

## Engineering implication

The pinned PanVK build and the G52-specific alpha both reach the GPU on this phone, but neither supplies the descriptor model and workgroup capacity iDroid currently expects. The runtime's current global layouts need 65,536 texture IDs, 4,000 sampler IDs plus 4,000 sampler variants, and update-after-bind writes. With the measured ordinary limits, the same single-layout scheme could hold at most 32 storage-image slots (`TEXTURES + LEVEL_ELEMENTS <= 32`) and 42 sampler slots per array family when all three arrays are present (`3 * (SAMPLERS + SAMPLER_VARIANTS) <= 128`). Simply lowering constants would leave most Metal resource IDs unusable.

A real port therefore needs a resource-ID-to-descriptor-slot mapping or equivalent virtualization, safe descriptor retirement/update without update-after-bind, and a path for Metal workgroups larger than the GPU's 384-thread limit. Vulkan feature bits or descriptor limits must not be spoofed. Device initialization alone does not establish usable iDroid GPU support.

## Evidence

- On-device iDroid probe: `/data/user/0/dev.idroid.panel/files/gpu-probe.log`.
- Official PanVK r11 binary extracted from the iDroid v0.11.0 APK and queried through `vulkaninfo`.
- G52 alpha project and its stated validation/limitations: <https://github.com/LukeValen/panvk-mali-g52>.
- Matching upstream G52 report with the same iDroid floor rejection: <https://github.com/tiann/iDroid/issues/28>.
