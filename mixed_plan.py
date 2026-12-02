"""One render part per shot, with independent incoming AV continuity."""
from dataclasses import replace
import re
from . import frames, limits
from .chunks import Chunk, SequencePlan, _shots_for_chunk
from .issues import Issue

MODES = ('inherit', 'none', 'video', 'video_audio')
MARKER = '[render_by_shot]'
BEAT = re.compile(r'(?m)^(\s*)(\d+(?:\.\d+)?)\s*[–—-]\s*(\d+(?:\.\d+)?)\s*s\s*:')

def _retime(text, original_frames, delivered, head):
    def stamp(value):
        return f'{value:.3f}'.rstrip('0').rstrip('.')
    def shift(match):
        a, b = (float(match.group(i)) for i in (2, 3))
        factor = delivered / original_frames
        offset = head / limits.FPS
        a = min(delivered / limits.FPS, max(0, a * factor)) + offset
        b = min(delivered / limits.FPS, max(0, b * factor)) + offset
        return f'{match.group(1)}{stamp(a)}–{stamp(b)}s:'
    text = BEAT.sub(shift, text)
    if head:
        text = (f'Continue the previous clip in the same scene without a cut or reset. '
                f'The opening {head / limits.FPS:.3f} seconds are already pinned from the previous clip. '
                'Preserve the last pose, framing, lighting and motion; start the new action only after that opening. '
                'Do not repeat previous dialogue or action.\n' + text)
    return text

def locked_plan(total, continuity, shots, maximum, transitions=None):
    transitions = transitions or {}
    shots = tuple(shots)
    if (not shots or shots[0].start_f != 0 or shots[-1].end_f != total
            or any(a.end_f != b.start_f for a,b in zip(shots, shots[1:]))):
        raise ValueError('Irving shot transitions require contiguous shots covering the project.')
    if any(v not in MODES for v in transitions.values()):
        raise ValueError('Invalid per-shot transition')
    modes = []
    for i, shot in enumerate(shots):
        mode = transitions.get(shot.id, 'inherit')
        modes.append('none' if i == 0 else continuity.mode if mode == 'inherit' else mode)
    heads = [0 if mode == 'none' else continuity.video_frames for mode in modes]
    states = {0: (0, ())}
    for i, (shot, head) in enumerate(zip(shots, heads)):
        wanted = shot.end_f - shot.start_f
        options = frames.delivered_candidates(wanted, head, max(1, limits.SAMPLED_MIN_FRAMES-head), maximum-head)
        if not options or wanted < min(options)-limits.GRID_STEP or wanted > max(options)+limits.GRID_STEP:
            raise ValueError(f'Shot {i+1} is outside the legal one-part duration. Split it or disable per-shot planning.')
        nxt = {}
        for start, (cost, path) in states.items():
            for length in options:
                if i+1 < len(shots) and length+head < heads[i+1]:
                    continue
                end = start+length
                score = cost+(end-shot.end_f)**2
                if end not in nxt or score < nxt[end][0]:
                    nxt[end] = (score, path+(length,))
        states = nxt
        if not states:
            raise ValueError('No valid H3 frame plan for these shots.')
    end = min(states, key=lambda x:(abs(x-total), states[x][0], x))
    lengths = states[end][1]
    chunks, cursor = [], 0
    for i, (shot, length, head, mode) in enumerate(zip(shots, lengths, heads, modes)):
        snapped = replace(shot, start_f=cursor, end_f=cursor+length,
                          text=_retime(shot.text, shot.end_f-shot.start_f, length, head))
        own = _shots_for_chunk((snapped,), cursor, cursor+length, head)
        chunks.append(Chunk(index=i, story_start_f=cursor, delivered_frames=length,
                            head_frames=head, shots=own, is_last=i==len(shots)-1,
                            transition=mode))
        cursor += length
    issues = []
    if cursor != total:
        issues.append(Issue('length_snapped', f'The video will be {cursor/limits.FPS:.3f}s ({cursor} frames), not {total/limits.FPS:.3f}s: H3 frame grid.'))
    issues.append(Issue('irving_shot_locked', 'One render part per shot. Incoming transitions: '+', '.join(f'{i+1}: {m} (head {h})' for i,(m,h) in enumerate(zip(modes,heads)))+'.'))
    if any(heads):
        issues.append(Issue('irving_pinned_action', 'Pinned openings preserve earlier motion; new actions can still arrive late. Avoid sudden composition changes immediately after a continuation.'))
    return SequencePlan(requested_frames=total, continuity=continuity, chunks=tuple(chunks), issues=tuple(issues))
