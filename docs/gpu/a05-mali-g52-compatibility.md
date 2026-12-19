# Galaxy A05 Mali-G52 compatibility profile

Status: source-mapped design; no hardware support claim and no runtime patch enabled yet.

## Target

Samsung Galaxy A05 (SM-A055F), MediaTek MT6768 / Helio G85, ARM Mali-G52 MC2.

The A05's Android Mali driver is detected, but the current iDroid Vulkan runtime refuses it below its capability floor. The supplied logs show missing descriptor-indexing/update-after-bind features and limits, and the runtime reports no graphics device / no swapchain.

## Non-negotiable rules

- Never advertise unsupported Vulkan features or inflate physical-device limits.
- Never weaken the default profile for other GPUs.
- Keep the existing CPU fallback.
- Preserve the existing APK signing identity.
- Do not call GPU acceleration successful until an A05 device test confirms a Vulkan device, swapchain and rendered frames.

## Confirmed source architecture

The current pinned metal2vulkan runtime uses a fixed descriptor-array layout. Its arrays are not just a tunable texture count:

- Sampled images: 65,536 base elements plus 65,536 feedback elements.
- Storage images: 65,536 base elements plus level-view runs.
- Three sampler arrays: 4,000 guest-visible indices each plus internal LOD-variant elements.
- Uniform and storage texel-buffer arrays: 65,536 elements each.
- The arrays assume partially-bound and update-after-bind behavior; descriptor writes are synchronized under the grants lock.

The runtime's `ResourceId` is `index | word << 32`. Shader-side indexing consumes the low-word index directly. The runtime grants index ranges; the guest's Metal layer chooses resource indices. This is an identity mapping, not an internal compact-slot indirection.

The reims-vgpu platform adds another allocation layer:

- Guest-reserved resource indices are honored for textures/views and sampler states.
- Textures without a guest-reserved index can receive a platform-owned index.
- Platform-owned indices are selected from the highest available index and are only recycled after command buffers that could still reference them have completed.
- Resource IDs are copied into argument buffers and are consumed by shader slots; they are not confined to one simple texture-binding call.

This means a small descriptor array cannot safely be introduced by changing only `TEXTURES`, `SAMPLERS`, or the device's grant range. A guest-visible index may be larger than the compact descriptor capacity, and argument-buffer IDs / pushed IDs would still refer to the original index.

## A05 profile architecture

The safe design is a separate, capability-derived small-device profile with these stages:

1. **Profile selection:** derive the profile from actual Vulkan feature and limit queries, not spoofed model strings or a device-name allowlist. Keep the existing full profile for capable GPUs.
2. **Compact resource handles:** introduce a guest-ID-to-runtime-slot mapping. The mapping must cover normal texture IDs, texture views, sampler IDs, argument-buffer contents, pushed texture slots, and resource replacement/retarget operations.
3. **Lifetime correctness:** do not recycle a compact slot until every command buffer that may reference it has retired. Preserve nil/stale-ID behavior without out-of-bounds descriptor reads.
4. **Shader lowering:** rewrite all resource-ID consumers to resolve through the compact mapping, or use a bounded binding strategy that avoids the missing non-uniform descriptor-indexing features. This must be validated for both compute and render shaders.
5. **Descriptor synchronization:** avoid update-after-bind and partially-bound assumptions on the A05 path. Use descriptor sets/pools or per-submission snapshots whose updates happen only when no in-flight work can observe them.
6. **Feature fallbacks:** individually gate unsupported shader and pipeline operations. Refuse an unsupported pipeline cleanly rather than pretending the feature exists.
7. **Tests:** exercise guest-reserved high indices, platform-owned indices, views, argument buffers, sampler variants, nil IDs, stale IDs, ID reuse, in-flight command buffers, and concurrent descriptor writes.

## Current blockers from A05 logs

- Missing runtime descriptor arrays and partially-bound descriptor support.
- Missing update-after-bind descriptor features for sampled/storage images and texel buffers.
- Missing sampled/storage image and texel-buffer non-uniform indexing features.
- Required descriptor update-after-bind limits are far above the Mali-G52 reported limits.
- Compute workgroup limits are also below the runtime floor.
- The attempted PanVK path still fails the same runtime floor. Qualcomm Turnip/Freedreno is not the appropriate driver for this Mali GPU.

## Why the next code change is not a one-line index cap

The guest-facing resource reservation API and the runtime's fixed arrays currently share the same identity index. The platform also intentionally delays index reuse until GPU work retires. A compact map must therefore be threaded through guest allocation, runtime ownership, argument-buffer encoding, shader lowering and resource retirement together. Changing only the array lengths would introduce incorrect resource selection or out-of-bounds descriptor access.

## Implementation order

1. Add a profile object carrying actual per-device descriptor capacities and feature routes.
2. Make descriptor layout creation and grant validation consume that profile, while retaining the full-size defaults.
3. Prototype a compact allocator and tests in isolation; do not connect it to production rendering yet.
4. Trace every guest-ID path and implement the mapping end-to-end.
5. Add a shader route that does not rely on missing descriptor-indexing features.
6. Add a descriptor update strategy valid without update-after-bind.
7. Run unit/conformance tests and build the A05 runtime.
8. Test on the Galaxy A05. Enable the profile only after device, swapchain and frame-render checks pass.

## Acceptance criteria

- Existing capable-device behavior remains unchanged.
- No Vulkan feature or limit is spoofed.
- All resource-ID paths are covered by tests.
- Descriptor writes and slot reuse are safe with in-flight work.
- A05 logs confirm a real Vulkan device, swapchain and rendered frames.
- Failure to meet a capability results in a safe fallback/refusal, not a crash or false GPU-success report.
