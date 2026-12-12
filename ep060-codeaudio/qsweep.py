import numpy as np, codec, json, sys
qmin=int(sys.argv[1])
for i in range(1,7):
    y = codec.read_wav16k(f"clips/c{i}.wav")
    svg = codec.encode(y, qmin=qmin, lang="en"); d,_ = codec.decode(svg)
    codec.write_wav(f"/tmp/q{qmin}_c{i}.wav", d)
    print(i, len(svg.encode()))
