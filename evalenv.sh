# source this before running eval/benchmark scripts: `source evalenv.sh`
# server既定の推論configをevalにも適用する。未設定だとwiki80が38/80まで落ちる等の虚偽退行を踏む(research-log #93)
export PYTHONIOENCODING=utf-8
export CHECKPOINT="${CHECKPOINT:-checkpoints/japanese_greedy640_mem64_v7_seed1337.pt}"
export COPY_CHAIN_BOOST=2
export COPY_DIRECT_BOOST=16
export COPY_DIRECT_THRESHOLD=0.5
export COPY_DIRECT_HIDDEN_MIN=0.18
export COPY_EPISODE_PROMPT_BOOST=4
export COPY_WRITE_MODE="${COPY_WRITE_MODE:-full}"
export INCREMENTAL_DECODE="${INCREMENTAL_DECODE:-1}"
export COPY_CHAIN_DIRECT_BYPASS="${COPY_CHAIN_DIRECT_BYPASS:-1}"
export COPY_EPISODE_EXACT_LOCK="${COPY_EPISODE_EXACT_LOCK:-1}"
export SEMANTIC_WRITE="${SEMANTIC_WRITE:-0}"
