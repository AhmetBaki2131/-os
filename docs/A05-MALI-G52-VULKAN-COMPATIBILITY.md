# Galaxy A05 Mali-G52 Vulkan compatibility investigation

Status: investigation only. This branch does not claim hardware acceleration works and does not change the APK, signing key, runtime feature reporting, or existing buffer optimizations.

## Device and observed failure

Target: Samsung Galaxy A05 (SM-A055F/DS), MT6768 / Helio G85, Mali-G52 MC2.

The on-device `gpu-probe.log` reports:

- `reims-vgpu: Mali-G52 MC2: the device is below the runtime's floor`.
- Missing Vulkan 1.2 descriptor-indexing capabilities:
  - `runtimeDescriptorArray`
  - `descriptorBindingPartiallyBound`
  - `descriptorBindingUpdateUnusedWhilePending`
  - sampled/storage image update-after-bind
  - dynamic and non-uniform sampled/storage image array indexing
  - uniform/storage texel-buffer update-after-bind and dynamic/non-uniform indexing
- Missing `depthClamp` and `shaderOutputLayer`.
- Reported descriptor/update-after-bind limits are far below the runtime's requirements. Examples from the device log: sampled-image per-stage update-after-bind 256 vs 196608 required; storage-image per-stage 21 vs 196608; update-after-bind resources 570 vs 393225; update-after-bind descriptors in all pools 0 vs 417217.
- The host ends with `no graphics device (status 5)`; diagnostic counters show `rt-refused-no-device` and zero render-plane passes.

Android's Mali libraries being mapped in the app process, or SurfaceFlinger reporting Mali-G52, only proves the Android graphics stack is present. It does not prove iDroid's Vulkan host created a usable device or rendered frames.

## What upstream currently requires

Pinned `metal2vulkan` source (`13d88d6e636b3b8052906604d8ec29a11eb212ec`) defines the runtime floor in `crates/metal2vulkan-runtime/src/floor.rs`. The required feature list explicitly includes runtime descriptor arrays, partially-bound descriptors, update-after-bind, and dynamic/non-uniform indexing for image and texel-buffer arrays.

The descriptor implementation in `crates/metal2vulkan-runtime/src/arrays.rs` uses large global arrays indexed by Metal resource IDs: 65,536 texture slots per class, additional texture-level/feedback slots, and 8,000 sampler slots per sampler class. These are not cosmetic limits; they are tied to the resource-ID model and shader translation.

The upstream `Guard unowned texture descriptors when the device lacks native nulls` patch supplies a shader-side occupancy fallback for devices without `VK_EXT_robustness2::nullDescriptor`. It does **not** remove the runtime descriptor array, non-uniform indexing, update-after-bind, or large descriptor-capacity requirements. Applying it again is not a fix for this A05 failure.

The `A-small-floor` patch only relaxes `shaderOutputLayer` and a compute workgroup limit. It does not address the descriptor-indexing blockers. The Vulkan 1.3 adapter changes the reported API version; it cannot create missing feature support or descriptor capacity.

## Safe engineering plan

1. Preserve the device's real Vulkan feature and limit values. Never force-enable absent features or inflate descriptor limits.
2. Treat descriptor indexing as the first architectural blocker. Investigate whether a bounded per-draw/per-command resource table can replace global bindless arrays while preserving Metal resource-ID semantics.
3. Prototype the smallest path in the upstream runtime and translator, with explicit limits derived from queried device properties. The shader path must handle non-uniform resource IDs correctly; simply lowering array sizes or changing floor constants is not sufficient.
4. Keep unsupported Metal operations explicitly refused or routed to a correct fallback. Do not silently compile shaders with different semantics.
5. Add unit tests for resource-ID allocation, descriptor lifetime/update ordering, non-uniform indexing, texture/texel-buffer reads and writes, and device-floor selection before attempting an APK build.
6. Only after runtime tests pass, build an experimental APK. Keep the existing application signing key and do not replace it. The current CI signing secret has previously decoded to invalid PKCS#12 data, so signing must be fixed using the existing key material; never generate a replacement key without explicit approval.
7. Validate on the A05: successful physical-device selection, successful swapchain creation, non-zero render submissions/passes, and visible frame output. A loaded driver library or a created Vulkan instance/device alone is not success.

## Current conclusion

There is no safe one-line compatibility switch for the current Mali-G52 driver. A real fix likely requires a substantial runtime/translator redesign around bounded resource binding. The existing logs do not establish that this can be completed without changing rendering semantics or losing functionality. No APK or GPU-success claim should be made until the above tests pass.
