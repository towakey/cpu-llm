# cpu-llm

CPUでも実用的に動く小規模LLMアーキテクチャを作るための実験リポジトリです。Transformerだけでなく、Mamba/RWKV/Hyena風モデル、LFM2風の短畳み込み、軽量GQA、Titans風fast-weight memoryを比較しています。

最終目標は、HermesAgentなどのエージェントからOpenAI互換API経由で使えるローカルモデルです。

## 研究の方向と意見募集

- 研究方向と全体像: [docs/research-direction.md](docs/research-direction.md)
- 未解決課題と意見募集中の論点: [docs/open-questions.md](docs/open-questions.md)
- 試行錯誤の経緯: [docs/research-log.md](docs/research-log.md)

GitHub Issuesに `Research question / architecture feedback` テンプレートを用意しています。アーキテクチャ、評価方法、関連研究、直感レベルの意見も歓迎です。

## 現在の最有力構成

```text
token embedding
→ gated short conv(k=4) + SwiGLU ×3
→ Lite GQA attention ×1
→ Titans風 next-token fast-weight memory(memory_dim=64, semantic fast memory + learned split-key confidence-gated sparse copy cache, greedy tokenizer)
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
| Shakespeare val loss | conv×3+Lite GQA: 1.687 / fast memory単独学習: 1.706 / multitask: 1.946 |
| 24トークンコピー | conv-onlyや簡易Mambaは失敗、Lite GQAありは100% |
| associative recall | 通常Transformer 13.4%、conv-only 1.5%、fast memory 90.6% |
| persistent memory | pair学習前0.6% → 学習後90.9%、16個のnoise episode後も36.7%だが3/3はtop-1 |
| memory書き換え/one-shot | adaptive memoryでone-shot 74.3%、rewrite 92.2% |
| 日本語response-only instruction | 固定5プローブで5/5 exact。ただし定型応答レベル |
| 日本語episodic memory | greedy256 tokenizer + semantic fast memory + learned split-key confidence-gated sparse copy cacheでscaling 49/49、capacity 21/21、episodic 47/47、multi 10/10、noise 5/5、fixed応答5/5、memoryあり通常応答20/20、ack 8/8、memory recall 10/10。delimiter入りvalueを含む7カテゴリcapacityも全通過 |
| CPU速度 | hidden-key copy cache版は`すしです。`生成で約1.42ms/char。未知kind名のmemoryもcanonical writeで20件20/20、canonical writeで100件93/100・200件193/200級。write/query表現変種へ完全一般化し、rewrite 10/10・標準capacity 21/21・noise耐性を両立。crowd-adaptive retrievalで小cacheのcopy精度と大cacheのfact識別を両立する |

重要な発見は、fast-weight memoryを安定させるにはkey/queryの正規化とmemory出力projectionのzero initが必要だったことです。これを入れる前はassociative recallがほぼrandomでした。また、forgetting係数が大きいと経験がすぐ消え、小さすぎると書き換えに時間がかかります。現在は`alpha_scale=0.001`, `theta_scale=0.2`, adaptive surprise更新を使っています。

日本語では、通常LM学習よりresponse-only lossが有効でした。また学習形式と推論promptの空白を揃える必要があります。最新モデルではmemoryをLite GQAの後ろへ置き、query生成はread-only、応答後のwrite passだけで永続memoryへcommitします。また可変長batchではloss maskだけでなくmemory更新にもpadding maskが必要でした。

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
ALPHA_SCALE=0.001 THETA_SCALE=0.2 python train_multitask.py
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
- `train_multitask.py`: Shakespeare LMとassociative recallのmultitask学習
- `test_persistent_memory.py`: episodeをまたいだmemory保持の検証
- `test_memory_forgetting.py`: noise忘却と書き換えの検証
- `results/`: 実験JSON
- `checkpoints/`: 学習済みモデル
- `docs/research-log.md`: 試行錯誤の経緯と所感
