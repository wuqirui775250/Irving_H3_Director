#!/usr/bin/env python3
"""Convert a local Irving workflow; never publish its prompts or private assets."""
import argparse
import copy
import json
from pathlib import Path


def convert(workflow, steps=8):
    if steps not in (4, 8):
        raise ValueError('Pika Turbo supports the 4-step or 8-step HD preset here')
    w = copy.deepcopy(workflow)
    directors = [n for n in w['nodes'] if n['type'] == 'Irving_NGH3Director']
    if len(directors) != 1:
        raise ValueError('Expected exactly one Irving director')
    director = directors[0]
    named = director.get('widgets_values_named')
    if not isinstance(named, dict) or 'shots' not in named:
        raise ValueError('Save a named-values Irving workflow first; refusing to guess legacy widget order')
    before = dict(named)
    suffix = '8step_hd' if steps == 8 else '4step'
    named.update(width=1344, height=768, steps=steps, sampler_name='euler', scheduler='simple',
                 shift_video=12, shift_audio=3, turbo=True, spectrum=False,
                 turbo_lora_fl2va=f'pika_h3_flex_turbo_{suffix}_fl2va.safetensors',
                 turbo_lora_ref2va=f'pika_h3_flex_turbo_{suffix}_ref2va.safetensors')
    # Existing named maps were saved in native widget order, including seed control.
    if len(before) != len(director.get('widgets_values', [])):
        raise ValueError('Source positional/named layouts differ; inspect before conversion')
    director['widgets_values'] = [named[key] for key in before]
    director.setdefault('properties', {})['models'] = [dict(
        name=named['turbo_lora_'+mode], directory='loras',
        url='https://huggingface.co/Pika-Labs/Pika-H3-Flex-Turbo-LoRA/resolve/main/'+named['turbo_lora_'+mode])
        for mode in ('fl2va','ref2va')]
    director['title'] = f'Irving · Pika Turbo {steps} steps · 1344×768'
    renders = [n for n in w['nodes'] if n['type'] == 'Irving_NGProjectRender']
    if len(renders) != 1:
        raise ValueError('Expected one full-sequence renderer')
    renderer = renders[0]
    video_links = renderer['outputs'][0].get('links') or []
    saves = [n for n in w['nodes'] if n['type'] == 'SaveVideo' and any(
        p.get('link') in video_links for p in n.get('inputs', []))]
    if len(saves) != 1:
        raise ValueError('Expected SaveVideo directly after the full-sequence renderer')
    original = saves[0]
    original['title'] = '完整拼接原片 · 1344×768 · 保留音轨'
    original['widgets_values'][0] = 'Irving_H3/Pika_full_original'
    if 'widgets_values_named' in original:
        original['widgets_values_named']['filename_prefix'] = original['widgets_values'][0]
    next_node = max(n['id'] for n in w['nodes']) + 1
    next_link = max((l[0] for l in w['links']), default=0) + 1
    def node(kind, title, xy, values, inputs=(), outputs=()):
        nonlocal next_node
        n = dict(id=next_node, type=kind, title=title, pos=list(xy), size=[430, 380],
                 flags={}, order=len(w['nodes']), mode=0,
                 inputs=[dict(name=k, type=t, link=None) for k,t in inputs],
                 outputs=[dict(name=k, type=t, links=[]) for k,t in outputs],
                 properties={'Node name for S&R': kind}, widgets_values=list(values.values()),
                 widgets_values_named=values)
        next_node += 1
        w['nodes'].append(n)
        return n
    def connect(src, out, dst, inp, kind):
        nonlocal next_link
        w['links'].append([next_link, src['id'], out, dst['id'], inp, kind])
        src['outputs'][out]['links'] = (src['outputs'][out].get('links') or []) + [next_link]
        dst['inputs'][inp]['link'] = next_link
        next_link += 1
    loader = node('RelayVSRModelLoader', 'RelayVSR 原生 ×2 · 延迟加载', (5050, 0),
                  dict(bundle='RelayVSR_X2', dtype='bf16', offload=True, attention='sdpa', path=''),
                  outputs=[('model', 'RELAYVSR_MODEL')])
    stream = node('RelayVSRUpscaleStreaming', '全部生成并拼接后 → RelayVSR', (5540, 0),
                  dict(upscale_width=0, sr_ratio=2, chunk_len=16, seed=2026, control_after_generate='fixed',
                       chunk_overlap=4, spatial_grid_cols=1, spatial_grid_rows=1, spatial_overlap=64,
                       codec='h264', crf=18.0, preset='medium', filename_prefix='Irving_H3/Relay_full_x2'),
                  inputs=[('model','RELAYVSR_MODEL'),('video','VIDEO')], outputs=[('filename','STRING')])
    stream['size'] = [440, 570]
    delivery = node('Irving_NGRelayDelivery', '2K 交付 · 等比裁切 · 原音轨', (6050, 0),
                    dict(width=2560, height=1440, fit='crop'), inputs=[('source','STRING')], outputs=[('video','VIDEO')])
    final = node('SaveVideo', '最终 2560×1440 · 24 fps', (6540, 0),
                 dict(filename_prefix='Irving_H3/Pika_Relay_2K', format='auto', **{'format.codec':'auto'}, codec='auto'),
                 inputs=[('video','VIDEO')], outputs=[('video','VIDEO')])
    final['size'] = [720, 580]
    connect(original, 0, stream, 1, 'VIDEO')
    connect(loader, 0, stream, 0, 'RELAYVSR_MODEL')
    connect(stream, 0, delivery, 0, 'STRING')
    connect(delivery, 0, final, 0, 'VIDEO')
    node('Note', '使用说明', (5050, 650), {'text':
         f'Pika Turbo {steps} 步：匹配 Ref2VA / FL2VA LoRA，强度由导演台 Turbo 固定为 1。原版 Pika Flex 六步 adapter 不使用本预设。\n'
         '先完整生成四段并保存拼接原片，再进行 RelayVSR 流式超分；内部时间窗口只是超分内存管理。\n'
         '原生×2：1344×768 → 2688×1536；随后小幅上下裁切到2560×1440。fit=pad可保留完整画面并补边。\n'
         '保留原片、×2中间片、2K成片。原剧情、参考绑定、硬切与22帧AV继承规则保持。\n'
         '依赖：更新 Irving_H3_Director，安装 bbaudio-2025/Comfyui-Relay-VSR。\n'
         'models/relayvsr/RelayVSR_X2/：wan_x2.safetensors + flash_x2.safetensors。\n'
         '请先确认所有模型可选再运行；本工作流尚未GPU实跑。'})
    w.setdefault('groups', []).append(dict(id=max((g.get('id',0) for g in w.get('groups',[])),default=0)+1,
          title='5 · 完整拼接后统一 RelayVSR → 2K', bounding=[5000,-80,2350,1150], color='#325f55', flags={}))
    w['last_node_id'] = next_node - 1
    w['last_link_id'] = next_link - 1
    w.setdefault('extra', {})['irving_postprocess'] = dict(pika_steps=steps, relay='native_x2',
          delivery=[2560,1440], dependency='bbaudio-2025/Comfyui-Relay-VSR@624ecafd37f96ea1e765bd69cb86cc59e98048ee', gpu_verified=False)
    return w


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path); p.add_argument('destination',type=Path)
    p.add_argument('--steps',type=int,choices=[4,8],default=8)
    a=p.parse_args()
    if a.destination.exists(): raise SystemExit('Refusing to overwrite destination')
    result=convert(json.loads(a.source.read_text(encoding='utf-8-sig')),a.steps)
    a.destination.parent.mkdir(parents=True,exist_ok=True)
    a.destination.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(a.destination)
