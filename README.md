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
## Maintenance
Future changes should be tested, documented in CHANGELOG.md, and committed to this repository. Do not include private scripts, character images, storyboards, project-specific workflows, credentials or model weights.
