# Galaxy A05 Mali-G52 compatibility profile

Status: source-mapped engineering plan. No GPU support claim and no runtime patch enabled.

## Target and observed failure

Samsung Galaxy A05 SM-A055F, MediaTek MT6768 / Helio G85, ARM Mali-G52 MC2.

The Android Mali libraries load in the app process, but the iDroid Vulkan runtime refuses the physical device below its floor. The supplied A05 logs show missing descriptor-indexing and update-after-bind features, descriptor limits far below the runtime requirements, and no usable graphics device / swapchain. The Vulkan version adapter does not synthesize missing features.

## Confirmed source map

Pinned sources in upstream iDroid `gpu/sources.lock`:

- reims-vgpu: `35ae0d81e4ed4563c852cbee201f7913cca32817`
- metal2vulkan: `13d88d6e636b3b8052906604d8ec29a11eb212ec`

Relevant metal2vulkan files:

- `crates/metal2vulkan-runtime/src/floor.rs`: unconditional `REQUIRED` feature list, descriptor-count limits and the `decide` gate.
- `crates/metal2vulkan-runtime/src/arrays.rs`: fixed seven-array descriptor set, fixed capacities, descriptor writes and resource-index grants.
- `crates/metal2vulkan/src/pipeline/link.rs`: fixed identity-array layout and feature checks for runtime arrays, partially-bound and update-after-bind.
- `crates/metal2vulkan/src/device/profile.rs`: profile-derived descriptor capacities and descriptor-limit arithmetic.
- `crates/metal2vulkan/src/lower/texture` and `lower/sampler`: shader-side resource ID use and descriptor-array indexing.

Relevant reims-vgpu files:

- `crates/reims-vgpu-vulkan/src/rt_platform/texture.rs`: texture creation and ownership.
- `crates/reims-vgpu-vulkan/src/rt_platform/device.rs`: physical-device selection; it calls `physical.check()` before creating the runtime device.
- `crates/reims-vgpu-vulkan/src/seam/texture_ids.rs` and sampler ID code: platform-owned resource-index allocation and retirement.
- `guest/bundle/src/RgfxMetalDevice.mm` plus the texture/argument-buffer categories: guest Metal API and resource-ID propagation.

## What the source proves

The runtime's identity domains use guest resource IDs directly as descriptor-array indices. The runtime's fixed layout currently includes:

- 65,536 sampled-image base elements plus 65,536 feedback elements.
- 65,536 storage-image base elements plus level-view runs.
- Three sampler arrays with 4,000 guest-visible indices each plus internal variant elements.
- 65,536 uniform texel-buffer and 65,536 storage texel-buffer elements.

The runtime requires descriptor arrays, partially-bound descriptors, update-after-bind, non-uniform indexing and very large descriptor limits. Its `identity_set` currently creates the full fixed layout and applies the update-after-bind flags. `heap_sampler_capacity` already consults a device profile, but that alone does not resize the runtime arrays or rewrite texture IDs.

The platform's own texture indices are also deliberately recycled only after command buffers that may reference them have retired. Any compact mapping must preserve that lifetime rule and must rewrite every path that carries IDs: texture views, argument buffers, pushed slots, sampler variants and recorded/replayed commands.

## A05-specific design

The A05 path must be a genuinely different descriptor strategy, not a relaxed copy of the current floor:

1. Query and store the actual Vulkan feature and limit set. Never spoof features or limits.
2. Define a bounded descriptor capacity from the actual per-stage, per-set and pool limits, accounting for every descriptor class and internal view/feedback element.
3. Introduce guest-ID-to-runtime-slot translation across all resource-ID paths, including argument buffers and shader-visible slots.
4. Replace the fixed update-after-bind identity set with a strategy valid on this driver: bounded descriptor sets updated only when no in-flight command buffer can observe the changed descriptors, or another explicitly validated scheme.
5. Rewrite shader resource accesses so they do not require missing runtime descriptor arrays or non-uniform descriptor indexing. A fixed-size array alone is not sufficient if the shader still uses unsupported dynamic/non-uniform indexing.
6. Gate unsupported shader/pipeline operations individually and refuse unsupported pipelines cleanly.
7. Keep the existing full-capability path unchanged for devices that pass the current floor.

## Why a floor-only patch is unsafe

The existing small-floor patch only relaxes `shaderOutputLayer` and compute workgroup limits. The A05 is missing the core descriptor features and has descriptor limits hundreds to thousands of times below the required array layout. Simply skipping those checks would let device creation proceed into descriptor layout creation with unsupported flags and excessive counts. It would likely fail Vulkan validation/creation or behave undefined; it would not be GPU acceleration.

The existing shader-side null-descriptor guard patch is also not a complete solution: it addresses unowned/null descriptor reads, but retains the large identity arrays and descriptor-indexing model.

## Implementation order

1. Build an isolated A05 descriptor-profile model and tests for limit arithmetic, including all seven arrays and internal elements.
2. Design and test a compact allocator with stale-ID protection and deferred slot reuse.
3. Trace and adapt all guest ID and argument-buffer paths.
4. Implement a shader lowering strategy that avoids the A05's missing indexing features.
5. Implement descriptor update/synchronization without update-after-bind.
6. Add runtime tests for high guest IDs, views, sampler variants, nil/stale IDs, reuse, in-flight submissions and replay.
7. Build the runtime and host through the existing iDroid patch series.
8. On the Galaxy A05, verify physical-device selection, device creation, swapchain creation and rendered frames before enabling the profile.

## Acceptance criteria

- Existing capable-device behavior remains unchanged.
- No Vulkan feature or limit is spoofed.
- Every resource-ID path is mapped and tested.
- Descriptor writes and slot reuse are safe with in-flight work.
- A05 logs prove a real Vulkan device, swapchain and rendered frames.
- Unsupported operations fall back or refuse safely; no false GPU-success report.


## Build integration verified on 2026-12-19

The A05 repository does not vendor the upstream `gpu/` tree. Its APK workflow checks out
`tiann/iDroid` at `main`, checks out this repository as `a05-patches`, and runs
`scripts/gpu-sources.sh reims-vgpu metal2vulkan` in the upstream working tree. The
upstream script reads `gpu/patches/metal2vulkan/series` from the upstream checkout.
Therefore a new runtime patch cannot simply be added under this repository's
`gpu/patches/`: that directory does not exist here and is not copied into the
upstream checkout.

The workflow now supports an A05-owned patch series at
`patches/metal2vulkan/series`. Before invoking `scripts/gpu-sources.sh`, it copies
those listed patches into the upstream `gpu/patches/metal2vulkan/` series so the
upstream source manager applies them against the pinned base commit. The GPU source
and built-library cache keys include this A05 overlay, so changing a patch invalidates
the corresponding caches. Keep patch filenames as plain filenames (no subdirectories).

The overlay mechanism is now wired, but the A05 runtime patch series is still empty.
No GPU compatibility change or acceleration is claimed. In particular, merely removing
the floor checks is unacceptable: `arrays.rs` and `pipeline/link.rs` still create
descriptor layouts using unsupported descriptor-indexing flags. The A05 fallback must
replace that descriptor strategy and its shader indexing before the device can be
admitted safely.
