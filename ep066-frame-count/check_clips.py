import sys; sys.path.insert(0, '.')
from clips import *
from PIL import Image
for task in NV:
    for v in range(NV[task]):
        print(task, v, spec(task, v)["answer"], {k: (round(x, 2) if isinstance(x, float) else x) for k, x in spec(task, v).items() if k not in ("hits",)})
# contact sheets at 8 frames for eyeballing
import os; os.makedirs('preview', exist_ok=True)
for task in NV:
    ts = sample_times(16); sheet = Image.new('RGB', (4 * 320, 4 * 240))
    for i, t in enumerate(ts):
        sheet.paste(frame(task, 0, t), ((i % 4) * 320, (i // 4) * 240))
    sheet.save(f'preview/{task}_v0_16.jpg')
