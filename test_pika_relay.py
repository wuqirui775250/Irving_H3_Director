import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from make_pika_relay_workflow import convert
from delivery import fit_video


def check(source):
    snapshot=json.dumps(source,sort_keys=True)
    for steps in (4,8):
        result=convert(source,steps)
        nodes={n['id']:n for n in result['nodes']}
        links={l[0]:l for l in result['links']}
        assert len(nodes)==len(result['nodes']) and len(links)==len(result['links'])
        for ident, a, out, b, inp, kind in links.values():
            assert ident in nodes[a]['outputs'][out]['links']
            assert nodes[b]['inputs'][inp]['link']==ident
            assert nodes[a]['outputs'][out]['type']==nodes[b]['inputs'][inp]['type']==kind
        old=next(n for n in source['nodes'] if n['type']=='Irving_NGH3Director')
        new=nodes[old['id']]
        for key in ('idea','shots','soundscape','music','project_seconds','pin_frames','continuity','mode','resume','output','control_end'):
            assert old['widgets_values_named'][key]==new['widgets_values_named'][key], key
        assert list(new['widgets_values_named'].values())==new['widgets_values']
        stream=next(n for n in result['nodes'] if n['type']=='RelayVSRUpscaleStreaming')
        parent=nodes[links[stream['inputs'][1]['link']][1]]
        assert parent['type']=='SaveVideo'
        parent=nodes[links[parent['inputs'][0]['link']][1]]
        assert parent['type']=='Irving_NGProjectRender', 'Relay must run after complete collection'
        assert stream['widgets_values_named']['sr_ratio']==2
        assert stream['widgets_values_named']['chunk_overlap']<stream['widgets_values_named']['chunk_len']
        assert stream['widgets_values_named']['control_after_generate']=='fixed'
        assert new['widgets_values_named']['steps']==steps
    assert snapshot==json.dumps(source,sort_keys=True), 'Converter must not mutate source'


def check_delivery():
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        raise RuntimeError('ffmpeg/ffprobe required for media contract test')
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/'source.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=112x64:r=24:d=1',
                        '-f','lavfi','-i','sine=frequency=440:sample_rate=32000:duration=1',
                        '-c:v','libx264','-c:a','aac',str(src)],check=True)
        def probe(p):
            return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(p)]))['streams']
        def sound(p):
            return subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-c:a','copy','-f','adts','-'])
        for mode in ('crop','pad'):
            dst=Path(tmp)/(mode+'.mp4')
            fit_video(src,dst,256,144,mode)
            streams=probe(dst)
            video=next(s for s in streams if s['codec_type']=='video')
            assert (video['width'],video['height'],video['r_frame_rate'],video['nb_frames'])==(256,144,'24/1','24')
            assert sound(src)==sound(dst), 'Delivery must preserve AAC packets'
        try:
            fit_video(src,src,256,144)
            raise AssertionError('Must reject overwrite')
        except ValueError:
            pass


if __name__=='__main__':
    check(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')))
    check_delivery()
    print('PASS: reciprocal links, full-video ordering, 4/8-step presets, preserved story/continuity, exact delivery, FPS/frame count and audio packets')
