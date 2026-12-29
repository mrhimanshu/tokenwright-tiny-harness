# EP094: Claude as the teacher (distillation, tested on a CPU)

Claude Opus 5.6 / Haiku 5.5 label the 10,003 BANKING77 training messages (25 per request, Message Batches API);
tiny students (all-MiniLM-L6-v2 + logistic regression, and TF-IDF + logistic regression) learn only from those labels;
everything is scored on the human test labels (3,080). Results: DATA.md. Video: Tokenwright EP094.

Data: download banking_data/{train,test}.csv and categories.json from https://github.com/PolyAI-LDN/task-specific-datasets
(commit 57ec275, CC BY 4.0) into data/.

    python teach.py submit claude-opus-5-6 train opus_train && python teach.py collect opus_train   # same for haiku, test runs
    python students.py && python mix.py && python analyze.py

runs/*_train.jsonl / *_test_r*.jsonl hold every Claude label; students.jsonl every student score.
