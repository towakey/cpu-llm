# cpu-llm

CPUでも実用的に動く小規模LLMアーキテクチャを作るための実験リポジトリです。Transformerだけでなく、Mamba/RWKV/Hyena風モデル、LFM2風の短畳み込み、軽量GQA、Titans風fast-weight memoryを比較しています。

最終目標は、HermesAgentなどのエージェントからOpenAI互換API経由で使えるローカルモデルです。

## 現在の最有力構成

```text
token embedding
→ gated short conv(k=4) + SwiGLU ×3
→ Titans風 next-token fast-weight memory(memory_dim=32)
→ Lite GQA attention ×1
→ output head
```

特徴:

- 通常の文章モデリングは短畳み込み中心でCPU向き
- Lite GQAはKV headを1つだけ持つ小さいAttentionで、厳密な参照を担当
- fast-weight memoryは系列中の経験を重み行列へオンライン圧縮する
- `memory_server.py` ではmemory状態をファイルへ保存し、API呼び出しをまたいで経験を保持する実験ができる

## 主な実験結果

詳細は `results/` と `docs/research-log.md` を参照。

| 実験 | 結果 |
|---|---|
| Shakespeare val loss | conv×3+Lite GQA: 1.687 / conv×3+fast memory+Lite GQA: 1.706 |
| 24トークンコピー | conv-onlyや簡易Mambaは失敗、Lite GQAありは100% |
| associative recall | 通常Transformer 13.4%、conv-only 1.5%、fast memory 91.5% |
| CPU速度 | fast memoryありは約40-46ms/iterで、conv+Lite GQAの約16ms/iterより遅い |

重要な発見は、fast-weight memoryを安定させるにはkey/queryの正規化とmemory出力projectionのzero initが必要だったことです。これを入れる前はassociative recallがほぼrandomでした。

## セットアップ

```bash
python -m venv .venv
.venv/Scripts/pip install torch numpy  # Windows
# source .venv/bin/activate && pip install torch numpy  # Unix系
```

データ準備:

```bash
cd data/shakespeare_char
python prepare.py
cd ../..
```

## 比較実験

```bash
# Shakespeare文字レベルLM
python arch_compare.py

# 特定モデルだけ実行
MODELS=lfm_conv3_lite_gqa,conv3_next_memory_lite_gqa python arch_compare.py

# 24トークン先コピー能力
python arch_copy_test.py

# key-value associative recall
python arch_assoc_test.py
```

## HermesAgent向けOpenAI互換API

チェックポイントを学習:

```bash
MODELS=conv3_next_memory_lite_gqa SAVE_CHECKPOINT=1 python arch_compare.py
```

APIサーバー起動:

```bash
python memory_server.py
```

エンドポイント:

```text
http://127.0.0.1:8000/v1
```

利用可能API:

- `GET /v1/models`
- `POST /v1/chat/completions`

例:

```bash
curl http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"tiny-titans-cpu","messages":[{"role":"user","content":"Hello"}],"max_tokens":40}'
```

HermesAgentにはOpenAI-compatible custom endpointとしてこのURLを指定します。現状のモデルはShakespeare文字レベルで約45万パラメータしかないため、実用回答はできません。これはアーキテクチャとmemory機構の検証用です。

## ファイル

- `arch_compare.py`: アーキテクチャ定義とShakespeare比較実験
- `arch_copy_test.py`: 長距離コピー診断
- `arch_assoc_test.py`: associative recall診断
- `memory_server.py`: OpenAI互換APIとfast-weight memory永続化
- `results/`: 実験JSON
- `checkpoints/`: 学習済みモデル
- `docs/research-log.md`: 試行錯誤の経緯と所感
