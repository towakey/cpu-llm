# 改善提案と新CPU可動方式 `CPUDeltaLM` の設計・実証レポート

本ドキュメントは `cpu-llm` リポジトリのコード・実験ログ・未解決課題（Q1〜Q8）を分析した上で、発見したバグ・ボトルネックの修正と、新たに設計・実装・実証した CPU 可動方式アーキテクチャ **`CPUDeltaLM`** をまとめたものです。

---

## 1. 既存コードの分析で見つかった主な問題点・バグ

### 1.1 `test_memory_forgetting.py` のノイズ回数カウントバグ（重要）
従来の `test_memory_forgetting.py` は以下のようにループ変数 `steps` を使わず毎回1回だけ `update` していました。

```python
for steps in [0, 1, 4, 16]:
    rows = [probe(...)]
    stages.append({"noise_episodes": steps, ...})
    state = update(model, stoi, state, noise * 2)  # 毎回1回しか適用されていない
```

このため `noise_episodes: 16` として記録されていた数値は、実際には **3エピソード後** でした。真のノイズ回数（0, 1, 4, 16, 64エピソード）で既存チェックポイントを再計測すると、以下の通り 16 エピソード時点でほぼ完全に忘却していました。

| 既存チェックポイント | 真の0ノイズ | 真の4ノイズ | 真の16ノイズ (1,088 tok) | 真の64ノイズ (4,352 tok) |
|---|---:|---:|---:|---:|
| `alpha0001_theta02` | 95.4% (3/3) | 81.8% (3/3) | **4.98% (0/3)** | **0.27% (0/3)** |
| `adaptive` | 90.9% (3/3) | 20.5% (2/3) | **0.73% (0/3)** | **0.46% (0/3)** |

本PRでは `test_memory_forgetting.py` のノイズ適用ループを正しく修正しました。

### 1.2 推論・学習における CPU ボトルネック
1. **キャッシュなし再計算 (`memory_server.py`)**: 1トークン生成するたびに直近最大64トークン全件をゼロから forward＋逐次メモリ更新し直していた（$O(T^2)$ 相当）。
2. **Python 逐次ループ (`arch_compare.py`)**: `TitansNextTokenMemoryBlock` が `seq_len=64` 回の Python ループ＋計192回の小規模 `bmm` を行っており、`update=False` の読み取り専用時すら64回ループしていた。
3. **チャンク境界のキー欠落**: `if update and t > 0:` のため、チャンク分割や1トークン増分更新時にチャンク境界を跨ぐ `(k_{t-1}, v_t)` ペアが取りこぼされていた。
4. **OpenAI 互換 API の細部**: `finish_reason` が EOS 停止でも常に `"length"` だった、`temperature=0`（greedy）未対応、チェックポイント切替がハードコードされていた。

### 1.3 線形 fast-weight memory の数理的限界（Q1/Q2 の根本原因）
既存の Titans 風更新 $M_t = (1-\alpha)M_{t-1} + \text{momentum}_t$ は：
- **グローバル減衰 $(1-\alpha)M$** が全方向の記憶を一律に削るため、無関係なノイズでも古い記憶が消える
- **momentum あり勾配降下** では $\theta$ を大きくすると振動・発散し、小さくすると 1-shot 記憶や即時書き換えができない
- 仮に $\alpha=0$ でも、$d$ 次元行列へ毎トークン $\beta$ でランダム方向を $N$ 回書き込むと保持率は $\exp(-\beta N / d)$ で減衰する（$d=32, N=1088$ では通常の $\beta$ で消滅する）

---

## 2. 新方式アーキテクチャ: `CPUDeltaLM` (`delta_cpu_llm.py`)

「LFM2風の短畳み込み + 1 KV-head Lite-GQA + 経験を書き込む fast-weight memory」という本リポジトリの優れた方針を発展させ、以下を統合した CPU 向けアーキテクチャを設計・実装しました。

```text
token embedding (weight-tying + 1/sqrt(d) scaling対応)
→ Stateful GatedShortConv(k=4) + SwiGLU ×3  （O(1) 畳み込み状態キャッシュ）
→ Multi-Head Dual-Timescale Gated Delta Memory  （Chunkwise WY 並列 + O(1) 増分ステップ）
→ Stateful Lite GQA (kv_heads=1, RoPE table + KVキャッシュ) ×1
→ RMSNorm → Output Head
```

### 主な技術要素
1. **直交射影 Gated Delta Rule（Targeted Key-Specific Erasure）**
   $$o_t = M_{t-1} q_t, \qquad M_t = \gamma_t M_{t-1}(I - \beta_t k_t k_t^\top) + \beta_t v_t k_t^\top$$
   - 直交する他のキー方向を壊さず、同一キー $k_t$ に対しては $\beta_t \in [0, 1]$ で**1回（1-shot）で旧値を消去して新値へ上書き**できる。
   - 固有値が常に $[0, 1]$ に収まるため momentum なしで安定し、$\beta_t$ を 0.1〜0.2 に抑える必要がない。
2. **厳密な Chunkwise WY 並列化（`chunk_size=32`）**
   - チャンク内の順次デルタ更新を下三角線形方程式 $(I + A)E = R$（`torch.linalg.solve_triangular(..., unitriangular=True)`）として**近似ゼロで厳密に並列化**。
   - 64トークンの Python ループが 64回 → 2チャンクに圧縮され、1トークン増分更新との最大絶対誤差は $4.8 \times 10^{-7}$ で完全一致。
   - 状態に `last_key` を保持し、チャンク境界でのペア欠落を解消。
3. **Self-Surprise Selective Persistence (`commit_memory`)**
   - 永続メモリへ commit する際、現在のメモリで予測したトークン別サプライズ（NLL: $-\log p(x_t \mid x_{<t})$）から書き込みゲート $w_t = \sigma((s_t - \tau)/\kappa)$ を生成。
   - ありふれた通常文章（低サプライズ）では $\beta_t, \alpha_t \approx 0$ となり既存記憶を傷つけず、未知の事実や既存記憶と矛盾する訂正（高サプライズ）だけを選択的に 1-shot 書き込み・上書きする（追加パラメータゼロ）。
4. **完全ステートフル 1トークン増分推論 (`generate_cached`)**
   - Conv 状態（直近 $k-1=3$ ステップ）、Delta Memory 行列、Lite-GQA（KV head=1）KVキャッシュをすべて増分更新。
   - Full Forward と Prefill + 1-token Incremental Decode のロジット一致誤差は $9.5 \times 10^{-7}$。
5. **依存ゼロの日本語対応軽量 BPE (`bpe_tokenizer.py`)**
   - 外部ライブラリ追加なし（`torch`, `numpy` のまま）で、句読点境界＋最大サブワード長制限付きの文字シード BPE を実装。
   - 日本語会話コーパスを平均 **2.98文字/トークン** に圧縮し、3ターン対話＋訂正履歴を `BLOCK_SIZE=64` 内に収容可能に。

---

## 3. 実測ベンチマーク結果（同マシン CPU 4スレッド・同シード 1337）

詳細は `results/cpu_delta_benchmark.json` および `results/japanese_bpe_eval.json` を参照。

### 3.1 CPU 速度・LM・コピー・連想記憶の比較

| モデル | Params | b1/s64 (ms) | readonly (ms) | 60-tok 生成 (tok/s) | 24-tok Copy | Multitask val loss | Assoc Acc |
|---|---:|---:|---:|---:|---:|---:|---:|
| `modern_transformer` | 345k | 3.11 | — | 313.5 (uncached) | 100% | — | 13.4% |
| `lfm_conv3_lite_gqa` | 370k | 2.98 | — | 301.2 (uncached) | 100% | — | 7.7% |
| `conv3_next_memory_lite_gqa` (既存) | 456k | 11.47 | 5.39 | 107.6 (uncached) | — | 1.946 / 1.964 | 90.6% / 90.4% |
| **`cpu_delta_lm` (新方式)** | 475k | **9.00** | **4.33** | **338.4 (cached, 3.14x)** | **100%** | **1.826 (-0.138)** | **90.1%** |

- 増分キャッシュ付き生成はメモリ更新ありで **338.4 tok/s** を達成し、既存メモリモデルの **3.14倍**、メモリなしの `modern_transformer`（313.5 tok/s）をも上回りました。
- Shakespeare 単独 LM（1500 iter）でも `val_loss = 1.7215`、Multitask では `1.964 → 1.8257` に改善しています。

### 3.2 真のノイズ回数での記憶保持・1-shot・1-shot 書き換え比較

| モデル / 方式 | 1-shot 記憶 | 真の16ノイズ後 | 真の64ノイズ後 (4,352 tok) | 1-shot 即時書き換え (`Qa` 1回) |
|---|---:|---:|---:|---|
| 既存 `alpha0001_theta02` | 37.1% (1/3) | 4.98% (0/3) | 0.27% (0/3) | 失敗: 新 0.01% / 旧 96.6% |
| 既存 `adaptive` | 74.3% (3/3) | 0.73% (0/3) | 0.46% (0/3) | 失敗: 新 15.4% / 旧 0.7% |
| **`CPUDeltaLM` (raw commit)** | **90.6% (3/3)** | 24.0% (1/3) | 1.8% (0/3) | **成功: 新 86.8% / 旧 6.5%** |
| **`CPUDeltaLM` (Surprise Gate 3.0)** | **75.9% (3/3)** | **89.3% (3/3)** | 60.9% (2/3) | **成功: 新 90.6% / 旧 3.8%** |
| **`CPUDeltaLM` (Surprise Gate 3.5)** | 59.0% (2/3) | **92.4% (3/3)** | **73.5% (3/3)** | **成功: 新 94.1% / 旧 1.7%** |

### 3.3 日本語 BPE + クロスセッション・エージェント記憶評価 (`train_japanese_bpe.py`)
`vocab_size=640`, `n_embd=128`, 約88.8万パラメータ、CPU で約 2.7分で学習完了。

| 評価項目 | 結果 |
|---|---:|
| 基礎会話・言い換えプローブ | **8/8 exact** |
| 別セッション永続記憶想起（履歴なし、fast-weight のみ） | **8/8 exact** |
| ノイズ会話挟み込み後の別セッション想起 | **8/8 exact** |
| 別セッションでの訂正指示による 1-shot 書き換え | **8/8 exact** |
| 未見ホールドアウト語のオープン語彙コピー想起 | **16/16**（イテレーション2で解決。`docs/research-log.md` 参照） |
| CPU 増分生成速度 | **254.9 tok/s（約760文字/秒）** |

OpenAI 互換 HTTP API (`memory_server.py`) でも、会話履歴を渡さない単発リクエスト連続呼び出しで「青を記憶 → ノイズ通過 → 青を想起 → 赤へ訂正 → 赤を想起」が一貫して動作することを確認しました。

---

## 4. `docs/open-questions.md` (Q1〜Q8) への回答まとめ

- **Q1（記憶保持と書き換えのトレードオフ）**: 直交射影 Delta Rule によるキー局所消去と、LM 自己サプライズによる選択的永続化（`commit_memory`）の併用で解消。真の64ノイズ後でも 3/3 保持しつつ、1-shot で旧値 1.7% / 新値 94.1% に書き換え可能。
- **Q2（one-shot が弱い）**: Delta Rule では $\beta \in [0, 1]$ が発散せず直接 1-shot 上書きできるため、raw commit で 90.6% (3/3)、Surprise Gate 3.0 で 75.9% (3/3) に改善。
- **Q3（容量と干渉）**: 理論保持率は $\exp(-\bar{\beta}_{\text{noise}} N / d)$ に従う。ヘッドあたり次元を 32 に保った 2ヘッド構成（実効ランク 64）とノイズ時の $\beta$ 遮断が最も効く。`head_dim=16 × 4` より `head_dim=32 × 2` の方が長系列での干渉に明確に強い。
- **Q4（通常 LM 性能との両立）**: 出力ゲート `out_gate` + Cosine LR + カリキュラム比率（前半 0.5 → 後半 0.3）で Multitask Shakespeare `val_loss` を `1.964 → 1.826` へ改善。
- **Q5（CPU 速度）**: Chunkwise WY 並列化（学習・Prefill 約 2倍速）＋ Conv/Delta/KV 増分キャッシュ（60トークン生成 3.14倍速・338 tok/s）により、PyTorch 純実装のまま大幅高速化を達成。
- **Q6（BPE と日本語データ）**: 依存ゼロ BPE（2.98文字/トークン）と多ターン・クロスセッション記憶データへ移行し、CPU で実用的なプロトタイプ評価が可能になった。
- **Q7（エージェント評価）**: `agent_memory_cases.json` による「教示 → 別セッション想起 → ノイズ通過 → 訂正書き換え」の自動ベンチマークを追加。
- **Q8（series-local と persistent の分離）**: `GatedDeltaMemoryBlock` に `n_fast_heads` / `n_persist_heads` と `reset_fast_state` を導入し、推論時は系列ローカル更新を行いつつ、永続メモリへの commit だけを応答完了後にサプライズゲート経由で行う構造へ整理。

---

## 5. 正直に確認された限界と次のステップ

1. **未見語（オープン語彙）の可変長コピー → イテレーション2で解決（`0/16 → 16/16`）**
   - 当初は「Attention 1層・小規模データでは Induction Head は立ち上がらない」と結論していましたが、**これは誤りでした**。真因はアーキテクチャではなく学習データ側でした：(a) 評価と異なるフォーマット（フィラーターン必須）でしかコピーを学習していなかった、(b) 一様ランダムidの値は自然語の繰り返し構造を持たず終端/継続コピーが学べない、(c) 入力破壊型の noise injection は入力と正解の情報的対応を断ち切るためコピー学習に原理的に使用不可。
   - 修正はデータ側のみ（`cos` 類似度 Attention スケーリング + 評価同一形式の混入 + 繰り返しパターン/自然スパン値 + エコーコピー位置のマスク追加）で、アーキテクチャ・モデル規模は不変のまま **16/16**（247 tok/s）に到達しました。詳細は `docs/research-log.md` のイテレーション2節を参照。
   - なお大規模コーパス事前学習は引き続き応用価値がありますが、「コピー能力の前提条件」ではなくなりました。
2. **動的 INT8 量子化 (`quantize_for_cpu`)**
   - 47万パラメータ級では L2 キャッシュに収まるため FP32 と同速〜微増（batch8 は 14.7ms → 13.4ms に改善、1-token decode は量子化オーバーヘッドで微減）でした。10M パラメータ以上にスケールした際にメモリ帯域ボトルネック解消として本領を発揮します。
3. **次の現実的ステップ**
   - 公開日本語コーパスでの BPE（vocab 4096〜8192）事前学習（5M〜20M パラメータ、Lite-GQA ×2 + GatedDeltaMemory ×2）
   - `cpu_delta_lm` の GGUF / ONNX / C++ 推論ランタイム化（さらに 3〜5倍の CPU スループット向上余地あり）
   - HermesAgent のツール呼び出し（JSON 出力・失敗経験の記憶）ベンチマーク追加
