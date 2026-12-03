#!/usr/bin/env python3
"""Validate the installed planner with a synthetic four-shot project."""
import sys, types, pathlib, json
root=pathlib.Path(sys.argv[1]).resolve()
pkg=types.ModuleType('irving_verify');pkg.__path__=[str(root)];sys.modules[pkg.__name__]=pkg
from irving_verify.ng.core import frames, limits, pin
from irving_verify.ng.core.chunks import SequencePlan, ContinuityPlan
from irving_verify.ng.core.mixed_plan import locked_plan
from irving_verify.ng.core.shots import parse_shots
records=[dict(id=f'shot-{i+1}',start=a,end=b,text='A quiet scene.',media=[],spoken=[],locked_fields=[],draft=None,transition=m) for i,(a,b,m) in enumerate([(0,7,'none'),(7,14,'none'),(14,21,'none'),(21,29,'video_audio')])]
doc=json.dumps(dict(format='h3-director-shots',schema_version=1,shots=records,audio=[],audio_lanes=[],look=''))
shots,_=parse_shots(doc,696)
expected=['none','none','none','video_audio']
plan=locked_plan(696,ContinuityPlan(mode='none'),shots,limits.max_frames(864,480),{s.id:m for s,m in zip(shots,expected)})
plan=SequencePlan.from_dict(plan.to_dict())
assert len(plan.chunks)==4
assert [c.head_frames for c in plan.chunks]==[0,0,0,22]
assert [plan.continuity_for(c).mode for c in plan.chunks]==expected
assert all(frames.on_grid(c.sampled_frames) for c in plan.chunks)
assert pin.video_pin(22,pin.steps_for_frames(plan.chunks[2].sampled_frames)).span==22
for c in plan.chunks:
    print(f'Part {c.index+1}: sampled={c.sampled_frames}, head={c.head_frames}, transition={c.transition}')
print('Upstream CPU planner, serialization and pin-grid checks: PASS')
from irving_verify.ng.core.turbo_profiles import part_settings
for mode in ('fl2va', 'ref2va'):
    for suffix, steps in (('4step',4), ('8step_hd',8)):
        selected=part_settings(mode,dict(turbo=True,steps=20,sampler_name='res_multistep',scheduler='beta',
            **{'turbo_lora_'+mode:f'pika_h3_flex_turbo_{suffix}_{mode}.safetensors'}))
        assert (selected['steps'],selected['sampler_name'],selected['scheduler'])==(steps,'euler','simple')
assert (root/'ng/nodes/delivery_node.py').is_file()
assert 'Irving_NGRelayDelivery' in (root/'ng/nodes/delivery_node.py').read_text(encoding='utf-8')
print('Pika Turbo profiles and namespaced delivery source: PASS')
