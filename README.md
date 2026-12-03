# Irving_H3_Director
Experimental ComfyUI director fork providing per-shot video/audio latent continuity. This repository contains only the fork modification sources and a reproducible installer, not a prebuilt offline custom node or personal production assets.
## Install (Linux)
Stop ComfyUI. Clone the source repository outside `custom_nodes`, then run:
```bash
cd /root
git clone https://github.com/wuqirui775250/Irving_H3_Director.git Irving_H3_Director-source
cd Irving_H3_Director-source
bash install.sh /root/ComfyUI
```
The installer uses the pinned upstream commit `90325669a6f447855b75a4da2a6b01e127b62e31` from the original local repository or GitHub, builds a separate plugin in staging, checks the CPU planner and copies it to `/root/ComfyUI/custom_nodes/Irving_H3_Director`. Install upstream dependencies in the ComfyUI Python environment if required. Model weights are not included. Restart ComfyUI and refresh the browser. Original plugins are not overwritten.
## Update
Stop ComfyUI. Pull the source checkout, move the existing installed plugin outside `custom_nodes` to a uniquely named backup, then rerun the installer. Never pull into the generated installed directory.
## Per-shot transition
In the shot editor choose Transition from previous shot: inherit, none (hard cut), video, or video_audio. First shot has no prior latent. Explicit modes use one render part per shot in Ref2VA; global Overlap controls pin length. Different locations should normally use hard cuts. Contiguous shots must cover the project. Extra keyframe/place/external continuation edges are not supported with this planner.
## Status
v0.1.0 experimental. The original standalone planner passed seven synthetic CPU tests. The public installer uses a generic synthetic project, rather than private project files. Actual upstream installation, simultaneous loading with the original director, browser UI, and GPU rendering have not been verified here. The installer stops before deploying if the CPU verification fails. Continuity does not guarantee absence of flicker or identity drift.
## Upstream and license
Based on [ComfyUI-MiniMaxH3-Director](https://github.com/seesee75-commits/ComfyUI-MiniMaxH3-Director), pinned revision above. GPL-3.0; upstream copyright and license retained in the generated source. No official affiliation.
## Pika Turbo + RelayVSR after full-sequence rendering
Update this source checkout with `git pull`, then rebuild using the existing `install.sh` procedure above. The generated plugin adds `Irving_NGRelayDelivery` and Pika fused-Turbo profiles; the original plugin and API namespace remain separate.

Install [bbaudio-2025/Comfyui-Relay-VSR](https://github.com/bbaudio-2025/Comfyui-Relay-VSR) (interface checked at `624ecafd37f96ea1e765bd69cb86cc59e98048ee`). Put the native x2 pair `wan_x2.safetensors` and `flash_x2.safetensors` from [LightX2V](https://huggingface.co/lightx2v/RelayVSR_X2) in `ComfyUI/models/relayvsr/RelayVSR_X2/`. Put matching `pika_h3_flex_turbo_8step_hd_ref2va.safetensors` or `pika_h3_flex_turbo_4step_ref2va.safetensors` from [Pika Turbo](https://huggingface.co/Pika-Labs/Pika-H3-Flex-Turbo-LoRA) in `models/loras`; use FL2VA files only for that mode. These are fused Turbo adapters, not the original Flex six-step adapters. FFmpeg (or imageio-ffmpeg) is needed for exact delivery resizing.

Create a new local workflow without uploading private prompts:
```bash
python3 make_pika_relay_workflow.py /path/to/source.json /path/to/new.json --steps 8
```
`--steps 4` selects the fast preset. The converter expects one named-values Irving director and a complete-sequence SaveVideo. It changes generation to 1344x768, keeps story/reference/continuity data, then wires complete SaveVideo -> RelayVSR Streaming -> delivery fit -> final SaveVideo. The original, x2 intermediate (2688x1536), and exact 2K (2560x1440) files are saved. Delivery defaults to a small center crop; `pad` preserves the full composition instead. Relay uses 16-frame internal windows and block offload; these are postprocessing windows, not new H3 render parts. Inspect hard cuts and continuation seams after enhancement.

CPU/media validation: `python3 test_pika_relay.py /path/to/source.json`, plus the existing build/planner/widget checks. No Pika/Relay GPU quality, speed or VRAM result is claimed.

## Maintenance
Future changes should be tested, documented in CHANGELOG.md, and committed to this repository. Do not include private scripts, character images, storyboards, project-specific workflows, credentials or model weights.
