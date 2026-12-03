# Changelog

## v0.1.3 — Pika Turbo and full-video RelayVSR handoff
- Add exact-step 4-step / 8-step HD profiles for fused Pika Turbo adapters. Original Flex six-step adapters are not assigned a generic schedule.
- Add a private-workflow converter that connects RelayVSR streaming after the complete sequence has been saved. Native x2 output is fitted to 2560x1440 using a separate namespaced delivery node, preserving FPS and audio.
- The converter preserves shot documents, references and incoming AV continuity. Private workflow JSON and assets remain local, outside this repository.
- Pinned-source build, existing widget/planner regressions, graph ordering and FFmpeg video/audio contract checks pass. Pika and RelayVSR GPU execution remain unverified.

## v0.1.2 — Coexisting Studio imports and widget restoration
- Namespace optional-chain registerExtension calls, including layout_growth. A duplicate upstream registration aborted dependent Studio imports before their onConfigure hooks could run.
- Exclude the nonpersistent Studio DOM widget when counting inserted backend settings; accept legacy trailing empty DOM values.
- Repair invalid output/control_end individually, preserving valid images output, custom control_end and unrelated saved settings.
- Added test_widgets.mjs: 18 legacy layouts, named restore, custom values and module registration alongside upstream. Full pinned-source build and CPU planner verification pass. Cloud first-import failure reproduced; final browser/render acceptance is tracked separately.

## v0.1.1 — Frontend and widget compatibility
- Restrict API namespace rewriting to absolute string literals, preserving relative JS imports.
- Add explicit Studio module entry and initialization error logging.
- Restore named widget values before applying legacy tail repair; recover invalid output/control_end defaults.
- Check local module paths and JS syntax (when Node.js is installed) during staged installation.
- Browser and GPU integration still require verification on a running ComfyUI instance.


## v0.1.0 — Experimental
- Per-shot incoming transition modes and one-part-per-shot frame planner.
- Separate node identifiers, route namespace, preview event and resume directory.
- Code-only build installer and synthetic CPU verification.
- No project assets or workflow included. Full upstream/GPU integration unverified.
