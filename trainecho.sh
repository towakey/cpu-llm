#!/bin/bash
# chain training launcher for echo-resistance experiment (research-log #96)
# usage: trainecho.sh <ECHO_RATIO> <outname>
export PYTHONIOENCODING=utf-8
export TOKEN_KEY=1 MEMORY_DIM=64 QUERY_UPDATE=0 MEMORY_AFTER_ATTENTION=1 NGRAM_KEY=1 TRIGRAM_KEY=1
export SPARSE_KEY=1 REPEAT_KEY=1 LENGTH_KEY=1 COPY_CACHE=1 CACHE_GATE=1 HIDDEN_KEY=1 SPLIT_KEY_SCORE=1 MEMORY_KIND=dual
export DATA_DIR=data/japanese_greedy640
export INIT_CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt
export TRAIN_DEVICE=cuda MAX_ITERS=${MAX_ITERS:-1000}
export EPISODIC_RATIO=0.6 NEGATIVE_RATIO=0.2 VARIETY_RATIO=0.5 PREFIX_RATIO=0.5
export KANJI_RATIO=0.3 REALWORD_RATIO=0.2 NOVEL_KIND_RATIO=0.3
export ECHO_RATIO=$1
export CHECKPOINT=checkpoints/japanese_echo_$2_seed1337.pt
export RESULT=results/trainecho_$2.json
.venv/Scripts/python.exe train_japanese_instruction.py && echo "DONE $2"
