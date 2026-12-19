# Galaxy A05 Mali-G52 compatibility profile

Status: investigation / implementation plan. This document does not claim that the A05 GPU is supported yet.

## Target

Samsung Galaxy A05 (SM-A055F), MediaTek MT6768 / Helio G85, ARM Mali-G52 MC2.

The current iDroid GPU runtime refuses the system Vulkan device because the reported feature set and descriptor limits are below the runtime floor. The device is detected, but no usable runtime graphics device or swapchain is created.

## Non-negotiable safety rules

- Do not advertise unsupported Vulkan features or inflate physical-device limits.
- Do not reduce the global profile for other GPUs. The A05 path must be device-capability-driven and isolated.
- Keep the existing CPU path available as a fallback.
- Do not claim hardware acceleration until an on-device render test confirms it.
- Preserve the existing signing identity for APK updates.

## Why descriptor counts alone are not enough

The pinned metal2vulkan runtime uses identity resource IDs. A texture or sampler ID is computed on the guest as `index | word << 32`; shaders use the low word directly to index descriptor arrays. Texture IDs are also carried in argument buffers and pushed slot values. The runtime currently assumes large fixed arrays and descriptor-indexing/update-after-bind semantics.

Therefore, shrinking the descriptor arrays without changing ID allocation and shader lowering would make valid guest IDs index the wrong descriptor or exceed the Vulkan layout. A safe small-device profile needs a coordinated change across:

1. Runtime resource-ID allocation/grants and descriptor-array capacities.
2. Guest-side resource-ID generation and lifetime/reuse rules.
3. Shader lowering so guest IDs resolve to bounded device slots without requiring unsupported non-uniform descriptor indexing.
4. Descriptor update timing and synchronization, since the A05 may not support update-after-bind.
5. Capability checks and feature-specific fallbacks for operations the device cannot implement.

## Implementation sequence

1. Map the exact pinned source and guest/runtime boundary used by this repository.
2. Prototype a bounded texture/sampler slot allocator with explicit guest-ID-to-device-slot mapping. Keep the current identity path unchanged for capable GPUs.
3. Add a shader path that uses only capabilities actually reported by the A05; if a safe path cannot be generated for a shader, refuse that pipeline and use the existing fallback rather than executing undefined Vulkan behavior.
4. Make descriptor writes obey the device's actual update and synchronization capabilities.
5. Add unit tests for ID reuse, stale IDs, argument-buffer IDs, slot IDs, nil resources, and in-flight resource retirement.
6. Add an A05 hardware smoke test that confirms a Vulkan physical device, device creation, swapchain creation, and rendered frames. Only then enable the profile by default for this device.

## Current blockers from the A05 logs

- Runtime descriptor arrays / partially-bound descriptors / update-after-bind descriptor features are missing.
- Sampled-image and storage-image non-uniform indexing features are missing.
- Texel-buffer descriptor indexing features are missing.
- Several required limits are below the runtime floor, including update-after-bind descriptor counts and compute workgroup limits.
- The current PanVK attempt also fails the runtime floor. The Qualcomm Turnip/Freedreno path is not suitable for this Mali GPU.

## Acceptance criteria

- Existing capable-device profile remains byte-for-byte behaviorally unchanged.
- No Vulkan feature or limit is spoofed.
- Tests cover compact-ID mapping, descriptor bounds, stale/recycled IDs, and command-buffer retirement.
- On the Galaxy A05, logs show a real Vulkan device and swapchain, followed by successful rendered frames; a loaded driver library alone is not sufficient evidence.
