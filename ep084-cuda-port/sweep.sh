cd /data/projects/Tokenwright/EP084-cuda-port/lab
shuf jobs.txt | xargs -P 6 -L 1 sh -c 'TARGET=$0 /data/projects/Tokenwright/.venv/bin/python run.py $1 $2 $3 $4'
echo SWEEPDONE
