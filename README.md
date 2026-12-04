# cpu-llm

CPUでも実用的に動く小規模LLMアーキテクチャを作るための実験リポジトリです。Transformerだけでなく、Mamba/RWKV/Hyena風モデル、LFM2風の短畳み込み、軽量GQA、Titans風fast-weight memoryを比較しています。

最終目標は、HermesAgentなどのエージェントからOpenAI互換API経由で使えるローカルモデルです。

## 研究の方向と意見募集

- 研究方向と全体像: [docs/research-direction.md](docs/research-direction.md)
- 未解決課題と意見募集中の論点: [docs/open-questions.md](docs/open-questions.md)
- 試行錯誤の経緯: [docs/research-log.md](docs/research-log.md)
- 改善提案と新方式 `CPUDeltaLM` レポート: [docs/improvement-proposal.md](docs/improvement-proposal.md)

GitHub Issuesに `Research question / architecture feedback` テンプレートを用意しています。アーキテクチャ、評価方法、関連研究、直感レベルの意見も歓迎です。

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
| Shakespeare val loss | conv×3+Lite GQA: 1.687 / fast memory単独学習: 1.706 / multitask: 1.946 |
| 24トークンコピー | conv-onlyや簡易Mambaは失敗、Lite GQAありは100% |
| associative recall | 通常Transformer 13.4%、conv-only 1.5%、fast memory 90.6% |
| persistent memory | pair学習前0.6% → 学習後90.9%、16個のnoise episode後も36.7%だが3/3はtop-1 |
| memory書き換え/one-shot | adaptive memoryでone-shot 74.3%、rewrite 92.2% |
| 日本語response-only instruction | 固定5プローブで5/5 exact。ただし定型応答レベル |
| **新方式 `CPUDeltaLM` (Chunkwise Gated Delta + 増分キャッシュ)** | 60tok CPU生成 **338.4 tok/s (3.14x)**、Multitask val loss **1.826**、1-shot **90.6%**、真の16ノイズ後 **92.4% (3/3)**、真の64ノイズ後 **73.5% (3/3)**、1-shot即時書き換え **94.1%** |
| **日本語BPE + `CPUDeltaLM` エージェント記憶** | 基礎会話 **8/8**、別セッション永続想起 **8/8**、ノイズ後 **8/8**、1-shot訂正 **8/8**（255 tok/s）。未見語オープンコピーは 0/16 |
| CPU速度 | 学習は約38ms/iterでbaselineの2-3倍。ただし推論forwardはmemory読み取り専用なら約2.1ms、baseline約1.3ms。`CPUDeltaLM`ではChunkwise並列＋増分キャッシュで生成スループットを3倍以上に改善 |

重要な発見は、fast-weight memoryを安定させるにはkey/queryの正規化とmemory出力projectionのzero initが必要だったことです。これを入れる前はassociative recallがほぼrandomでした。また、forgetting係数が大きいと経験がすぐ消え、小さすぎると書き換えに時間がかかります。現在は`alpha_scale=0.001`, `theta_scale=0.2`, adaptive surprise更新を使っています。

日本語では、通常LM学習よりresponse-only lossが有効でした。また学習形式と推論promptの空白を揃える必要があります。memoryは生成中も更新しながら参照し、その更新を永続memoryへcommitするのは応答完了後にするのが現在の正しい使い方です。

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

## 新方式 `CPUDeltaLM` & 日本語BPE実験

```bash
# 数値一致・増分キャッシュ・BPE・MemoryEngineテスト
python test_cpu_delta.py

# 既存方式 vs CPUDeltaLM 全面ベンチマーク (速度/Copy/LM/真のノイズ耐性/1-shot書き換え)
python benchmark_cpu_delta.py

# 依存ゼロ日本語BPEデータ作成 → 学習・エージェント記憶評価
python prepare_japanese_bpe.py
python train_japanese_bpe.py
```

## ファイル

- `delta_cpu_llm.py`: 新CPU可動方式 `CPUDeltaLM` (Chunkwise WY並列 Gated Delta Memory + 増分キャッシュ対応Conv/Lite-GQA + Self-Surprise選択的永続化)
- `bpe_tokenizer.py`: 依存ゼロ日本語対応軽量BPEトークナイザ
- `prepare_japanese_bpe.py` / `train_japanese_bpe.py`: 日本語BPEエージェント記憶データと学習・評価
- `benchmark_cpu_delta.py` / `test_cpu_delta.py`: 新方式ベンチマークと数値厳密性テスト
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
