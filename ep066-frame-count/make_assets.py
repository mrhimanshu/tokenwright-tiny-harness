"""Frames for the video: assets/clips/<name>_p<i>.png = smooth playback (0.1 s steps), <name>_f<N>_<i>.png = the N sampled frames."""
import os, sys
sys.path.insert(0, '.')
from clips import frame, spec, sample_times
OUT = '../assets/clips'; os.makedirs(OUT, exist_ok=True)
PICK = {'spin': 3, 'bounce': 4, 'flash': 0, 'order': 0, 'race': 1}
for task, v in PICK.items():
    s = spec(task, v)
    for i in range(100):  # 10 s at 10 fps
        frame(task, v, i * 0.1 + 0.05, s).save(f'{OUT}/{task}_p{i:03d}.png')
    for n in (4, 8, 16, 32):
        for i, t in enumerate(sample_times(n)):
            frame(task, v, t, s).save(f'{OUT}/{task}_f{n}_{i:02d}.png')
    print(task, v, s['answer'])
