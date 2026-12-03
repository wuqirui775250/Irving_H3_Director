#!/usr/bin/env python3
"""Build a namespaced fork from the pinned unmodified upstream source."""
import argparse, ast, json, re, shutil, subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent
PREFIX = 'Irving_'
REV = '90325669a6f447855b75a4da2a6b01e127b62e31'

def replace_once(p, old, new):
    s = p.read_text(encoding='utf-8')
    if s.count(old) != 1:
        raise RuntimeError(f'{p.name}: expected exactly one patch anchor {old[:90]!r}, got {s.count(old)}')
    p.write_text(s.replace(old,new,1),encoding='utf-8')

def patch(root):
    core=root/'ng/core'; adapters=root/'ng/adapters'; js=root/'js/ng'
    shutil.copy2(HERE/'delivery.py', adapters/'delivery.py')
    shutil.copy2(HERE/'delivery_node.py', root/'ng/nodes/delivery_node.py')
    p = root/'ng/nodes/__init__.py'
    p.write_text(p.read_text(encoding='utf-8') + '\nfrom .delivery_node import NODES as _DELIVERY\nNODES += _DELIVERY\n', encoding='utf-8')
    # Fused Pika Turbo files use ordinary H3 sampling. Do not apply these
    # profiles to the original Flex six-step adapter, which needs its own schedule.
    p = js/'turbo_profiles.json'
    profiles = json.loads(p.read_text(encoding='utf-8'))
    for mode in ('fl2va', 'ref2va'):
        for suffix, steps in (('4step', 4), ('8step_hd', 8)):
            for lite in ('', '_lite_r32') if steps == 4 else ('',):
                profiles[f'pika_h3_flex_turbo_{suffix}_{mode}{lite}'] = dict(
                    steps=steps, sampler_name='euler', scheduler='simple',
                    source='Pika-H3-Flex-Turbo-LoRA model card; not GPU verified here')
    p.write_text(json.dumps(profiles, indent=2) + '\n', encoding='utf-8')
    replace_once(core/'shot_document.py', '        metadata(record, path)\n', '''        fields.read_choice(record, "transition", path, ("inherit", "none", "video", "video_audio"), "inherit")
        metadata(record, path)
''')
    p=core/'chunks.py'
    replace_once(p, '    continuation_id: str = ""\n    SCHEMA_VERSION = 1', '    continuation_id: str = ""\n    transition: str = ""  # per-part override; empty follows the project\n    SCHEMA_VERSION = 1')
    replace_once(p, '"continuation_id": self.continuation_id}', '"continuation_id": self.continuation_id, "transition": self.transition}')
    replace_once(p, 'continuation_id=fields.read_str(data, "continuation_id", path, ""))', 'continuation_id=fields.read_str(data, "continuation_id", path, ""),\n                   transition=fields.read_choice(data, "transition", path, ("", *CONTINUITY_MODES), ""))')
    replace_once(p, '    @property\n    def total_frames(self):', '''    def continuity_for(self, chunk):
        return replace(self.continuity, mode=chunk.transition) if chunk.transition else self.continuity

    @property
    def total_frames(self):''')
    shutil.copy2(HERE/'mixed_plan.py',core/'mixed_plan.py')
    p=core/'project.py'
    replace_once(p, '    plan = plan_chunks(total, chunk_frames, continuity, shots, cuts, joins, longest)', '''    records = read_document(context.shots_text) or []
    transitions = {r["id"]: r.get("transition", "inherit") for r in records}
    explicit = any(v != "inherit" for v in transitions.values())
    if explicit or ("[render_by_shot]" in context.idea and records):
        if cuts or joins or planned_places:
            raise ValueError("Irving per-shot transitions cannot be combined with extra first/keyframe, place or continuation edges.")
        if explicit and decide_mode(context) != "ref2va":
            raise ValueError("Irving per-shot transitions currently require Ref2VA mode.")
        from .mixed_plan import locked_plan
        plan = locked_plan(total, continuity, shots, longest, transitions)
    else:
        plan = plan_chunks(total, chunk_frames, continuity, shots, cuts, joins, longest)''')
    replace_once(p, 'compiled = tuple(compile_chunk(context, chunk, continuity) for chunk in plan.chunks)', 'compiled = tuple(compile_chunk(context, chunk, plan.continuity_for(chunk)) for chunk in plan.chunks)')
    replace_once(adapters/'chunk_builder.py','continuity: ContinuityPlan = job.project.plan.continuity', 'continuity: ContinuityPlan = job.project.plan.continuity_for(job.chunk)')
    replace_once(adapters/'resume.py','"continuity": job.project.plan.continuity.mode,','"continuity": job.project.plan.continuity_for(chunk).mode,')
    replace_once(adapters/'chunk_builder.py','    return BuiltChunk(positive, latent, trim, dropped)', '''    if job.chunk.transition:
        if trim != job.chunk.head_frames:
            raise ValueError(f"Irving Part {job.chunk.index+1}: expected pinned head {job.chunk.head_frames}, got {trim}")
        import logging
        if trim:
            logging.getLogger(__name__).info("[Irving_H3_Director] Part %d inherits Part %d: mode=%s, head=%d frames", job.chunk.index+1, job.chunk.index, continuity.mode, trim)
    return BuiltChunk(positive, latent, trim, dropped)''')
    replace_once(core/'preview.py', '"sampled_frames": chunk.sampled_frames, "head_frames": chunk.head_frames, "mode": compiled.mode, "prompt": compiled.prompt,', '"sampled_frames": chunk.sampled_frames, "head_frames": chunk.head_frames, "transition": chunk.transition, "mode": compiled.mode, "prompt": compiled.prompt,')
    replace_once(js/'ng_story_model.js', '        seen.add(shot.id);', '''        seen.add(shot.id);
        if (!["inherit", "none", "video", "video_audio"].includes(shot.transition ?? "inherit")) throw Error("Invalid shot transition.");''')
    replace_once(js/'ng_story_model.js','shot.media.length || shot.spoken.length || shot.locked_fields.length','shot.media.length || shot.spoken.length || shot.locked_fields.length || (shot.transition && shot.transition !== "inherit")')
    replace_once(js/'h3s_side.js', '    field("What happens?", h("textarea",', '''    field("Transition from previous shot", sorted(S.shots)[0]?.id === shot.id
      ? h("span", { class: "h3s-muted" }, "First shot — no previous latent")
      : select([["inherit", "Use project setting"], ["none", "Hard cut"], ["video", "Continue picture"], ["video_audio", "Continue picture and sound"]],
          shot.transition || "inherit", (value) => actions.setShot(shot.id, { transition: value }), { "aria-label": "Transition from previous shot" })),
    h("span", { class: "h3s-muted", style: {fontSize: "11px"} }, "An explicit transition enables one render part per shot in Ref2VA. Overlap is set in Settings."),
    field("What happens?", h("textarea",''')
    replace_once(js/'h3s_timeline.js', '${chunk.head_frames ? `, with ${chunk.head_frames} preceding frames for continuity` : ""}', '${chunk.head_frames ? `, with ${chunk.head_frames} preceding frames for continuity` : ""}${chunk.transition ? `; incoming: ${chunk.transition}` : ""}')
    replace_once(js/'h3s_timeline.js', '${span(chunk.start_s, chunk.end_s)}`));', '${span(chunk.start_s, chunk.end_s)}${chunk.transition && chunk.head_frames ? ` · ${chunk.transition === "video_audio" ? "AV" : "V"} ${chunk.head_frames}f` : ""}`));')

def namespace(root):
    paths = [p for p in root.rglob('*') if p.is_file() and p.suffix in ('.py','.js','.mjs','.json') and '.git' not in p.parts and 'tests' not in p.parts]
    texts={p:p.read_text(encoding='utf-8') for p in paths}
    py='\n'.join(s for p,s in texts.items() if p.suffix=='.py')
    ids=set(re.findall(r'\bnode_id\s*=\s*["\']([A-Za-z0-9_]+)["\']',py))
    ids.update(re.findall(r'^[ \t]*["\']((?:MiniMaxH3)[A-Za-z0-9_]+CS)["\']\s*:',texts[root/'__init__.py'],re.M))
    ids.update(re.findall(r'preview_schema\(\s*["\']([A-Za-z0-9_]+)["\']',py))
    types=set(re.findall(r'io\.Custom\(["\']([A-Za-z0-9_]+)["\']\)',py))
    known={'NGH3Director','NGContextConnector','NGContextImage','NGProjectRender','NGGuide','NGAIProvider','NGStoryboard'}
    if not known <= ids: raise RuntimeError('Missing upstream node ids: '+str(known-ids))
    mapping={k:PREFIX+k for k in ids|types}
    mapping['NGDirectorStudio'] = PREFIX+'NGDirectorStudio'
    pattern=re.compile(r'(?<![A-Za-z0-9_])(?:'+'|'.join(map(re.escape,sorted(mapping,key=len,reverse=True)))+r')(?![A-Za-z0-9_])')
    route_paths=set(re.findall(r'\.routes\.(?:get|post|put|delete|patch|head|options)\(\s*["\'](/[^"\']+)["\']',py))
    route_paths.update(re.findall(r'\broutes\.(?:get|post|put|delete|patch|head|options)\(\s*["\'](/[^"\']+)["\']',py))
    if '/ng/plan' not in route_paths: raise RuntimeError('Expected preview route missing')
    if any(not r.startswith(('/ng/','/minimax')) for r in route_paths):
        raise RuntimeError('Unexpected route namespace; inspect before installing: '+str(route_paths))
    # Only rewrite absolute API literals, never ./ng/ or ../ng/ module imports.
    route_pat=re.compile(r'(?<=["\x27`])/(?:ng/|minimax(?=[_/]))')
    for p,s in texts.items():
        s=pattern.sub(lambda m:mapping[m.group(0)],s)
        s=route_pat.sub(lambda m:'/irving_h3'+m.group(0),s)
        if p.suffix in ('.js','.mjs'):
            # Include optional-chain calls (ng_layout.js). A shared extension name
            # throws during module evaluation when upstream is installed too,
            # preventing dependent Studio modules and onConfigure from loading.
            s=re.sub(r'(registerExtension(?:\?\.)?\(\s*\{\s*name\s*:\s*)(["\'])([^"\']+)\2',lambda m:m[1]+m[2]+'irving.'+m[3]+m[2],s)
            s=s.replace('"NGContext"','"Irving_NGContext"').replace("'NGContext'","'Irving_NGContext'")
        s=s.replace('"minimax_h3_preview"','"irving_minimax_h3_preview"').replace("'minimax_h3_preview'","'irving_minimax_h3_preview'")
        s=s.replace('"MiniMax H3/NG"','"Irving H3 Director"')
        s=s.replace('h3-director-resume','irving-h3-director-resume')
        if p.suffix=='.py': ast.parse(s,filename=str(p))
        p.write_text(s,encoding='utf-8')
    # Restore by name even when native widget order differs from the saved array.
    editor = root/'js/ng/h3s_node.js'
    replace_once(editor, '  const widgets = node.widgets || [];', '  const widgets = (node.widgets || []).filter(w => w.name !== "h3_director" && w.serialize !== false);')
    replace_once(editor, '  const missing = Array.isArray(saved) ? widgets.length - saved.length : 0;', '''  // The old Studio saved an empty trailing DOM value; newer frontends omit it.
  // Neither representation means that a backend parameter was inserted.
  if (Array.isArray(saved) && saved.at(-1) === "") saved = saved.slice(0, -1);
  const missing = Array.isArray(saved) ? widgets.length - saved.length : 0;''')
    replace_once(editor, '    repairInsertedWidgets(node, args[0]?.widgets_values, args[0]?.widgets_values_named);\n    repairLaterWidgets(node);', '''    const named = args[0]?.widgets_values_named;
    if (named && typeof named === "object" && Object.hasOwn(named, "shots")) {
      for (const widget of node.widgets || []) {
        if (widget.name !== "h3_director" && Object.hasOwn(named, widget.name)) widget.value = named[widget.name];
      }
    } else {
      repairInsertedWidgets(node, args[0]?.widgets_values, named);
    }
    repairLaterWidgets(node);
    repairIrvingTail(node);''')
    replace_once(editor, 'function attach(node) {', '''function repairIrvingTail(node) {
  const w = Object.fromEntries((node.widgets || []).map(x => [x.name, x]));
  const validOutput = ["video", "images"].includes(w.output?.value);
  const validEnd = typeof w.control_end?.value === "number" && Number.isFinite(w.control_end.value);
  // Repair individual invalid fields only. A valid images selection or custom
  // control_end must survive even if another legacy field is invalid.
  if (!validOutput && w.output) w.output.value = "video";
  if (!validEnd && w.control_end) w.control_end.value = 1;
}

function attach(node) {''')
    replace_once(editor, '  nodeCreated(node) { if (["Irving_NGH3Director", "Irving_NGDirectorStudio"].includes(node.comfyClass)) attach(node); },', '''  nodeCreated(node) {
    if (!["Irving_NGH3Director", "Irving_NGDirectorStudio"].includes(node.comfyClass || node.type)) return;
    try { attach(node); }
    catch (error) { console.error("[Irving_H3_Director] Studio initialization failed", error); }
  },''')
    # A top-level module ensures the nested Studio entry is loaded even on frontends
    # that discover only root JS files. ES modules deduplicate the same URL.
    (root/'js/irving_studio_entry.js').write_text('import "./ng/h3s_node.js";\n', encoding='utf-8')
    # Fail before deployment on broken relative imports or invalid JS syntax.
    for module in (root/'js').rglob('*.js'):
        source = module.read_text(encoding='utf-8')
        for target in re.findall(r'(?:from\s+|import\s*)["\x27](\.[^"\x27]+)["\x27]', source):
            if target.startswith(('./ng/', '../ng/', './h3', './ng_')) and not (module.parent/target).is_file():
                raise RuntimeError(f'{module}: missing import {target}')
        if shutil.which('node'):
            subprocess.run(['node', '--input-type=module', '--check'], input=source, text=True, check=True, capture_output=True)
    for p in root.joinpath('ng/nodes').glob('*.py'):
        s=p.read_text(encoding='utf-8')
        s=re.sub(r'(display_name\s*=\s*")((?:H3|NG) [^"\n]+)(")',lambda m:m[1]+'Irving '+m[2]+m[3],s)
        ast.parse(s);p.write_text(s,encoding='utf-8')
    metadata=root/'pyproject.toml'
    if metadata.exists():
        s=metadata.read_text(encoding='utf-8').replace('name = "minimaxh3-director"','name = "irving-h3-director"').replace('DisplayName = "MiniMax H3 Director"','DisplayName = "Irving_H3_Director"')
        s=re.sub(r'^PublisherId = .*\n','',s,flags=re.M)
        metadata.write_text(s,encoding='utf-8')
    (root/'IRVING_BUILD.json').write_text(json.dumps({'name':'Irving_H3_Director','upstream':REV,'node_mapping':mapping,'routes':sorted(route_paths)},indent=2),encoding='utf-8')
    return mapping

def main():
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('destination',type=Path);a=ap.parse_args()
    root=a.source.resolve(); dst=a.destination.resolve()
    if dst.exists(): raise SystemExit('Destination already exists; refusing overwrite: '+str(dst))
    if not (root/'ng/core/project.py').is_file(): raise SystemExit('Not an upstream checkout')
    if dst==root or root in dst.parents: raise SystemExit('Destination must be outside the source')
    shutil.copytree(root,dst,ignore=shutil.ignore_patterns('.git','__pycache__','*.pyc'))
    try:
        patch(dst); mapping=namespace(dst)
        print('Patched and namespaced',len(mapping),'node/socket identifiers; output:',dst)
    except BaseException:
        shutil.rmtree(dst,ignore_errors=True)
        raise

if __name__=='__main__': main()
