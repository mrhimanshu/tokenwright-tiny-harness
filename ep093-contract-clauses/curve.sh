for f in 0.05 0.1 0.25 0.5; do for s in 0 1 2; do
  [ -f runs/tiny_tfidf_s${s}_f${f}.summary.json ] || .venv/bin/python tiny.py --seed $s --frac $f | tail -1
done; done
echo CURVE_DONE
