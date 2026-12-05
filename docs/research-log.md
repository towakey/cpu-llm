# CPU向けLLMアーキテクチャ研究ログ

## 2026-12-04

### 目的

- CPUでも実用的に動く小規模LLMアーキテクチャを探す
- Transformer以外の有力候補を比較する
- 動作のたびに経験を重みやmemoryへ取り込む仕組みを試す
- 最終的にHermesAgentのOpenAI互換モデルとして使える形にする

### 初期実験: nanoGPT

まず文字レベルnanoGPTをCPUで動かした。約80万パラメータ、block size 64の小規模設定でlossは4.16から2.06まで下がり、学習自体は機能した。生成文は意味が通らないが、英語・シェイクスピア風の文字列になった。

所感: CPUでも仕組みの検証は十分可能。ただし文字レベルかつ小規模なので、実用性とは別問題。

### 非Transformer候補の比較

以下を簡易実装して比較した。

- Transformer
- Mamba風SSM
- RWKV風
- Hyena風長畳み込み

1500 iteration後のval lossは、Mamba風が1.771、RWKV風が1.810、Hyena風が1.810、単純Transformerが1.990だった。小規模実験ではMamba風が明確に強く見えた。

ただし、これらは公式実装ではなくCPUで動く簡易版である。特にMamba/RWKVはPythonの時系列ループなので、速度評価は不利。

所感: 単純Transformerをそのまま使う意味は薄い。ただし「lossが良い」と「必要な能力がある」は一致しないことが後の実験で分かった。

### 現代Transformer化とハイブリッド

RoPE/RMSNorm/SwiGLUを入れた現代Transformerを追加し、MambaとAttentionのハイブリッドも比較した。

3シード平均:

| アーキテクチャ | val loss |
|---|---:|
| Mamba風SSM | 1.752 |
| ゲート付きMamba×Attention | 1.754 |
| Mamba→Mamba→Attention | 1.762 |
| 現代Transformer | 1.833 |
| 単純Transformer | 1.990 ※1シード |

ゲート付きハイブリッドは良かったが、参数量が増えていた。参数量を抑えた版は悪化したため、アーキテクチャというより容量の効果が強そうだった。

所感: 新しい仕組みを足すときは参数量を揃えないと判断を誤る。今後も注意が必要。

### LFM2風の短畳み込み

CPU/edge向けのLFM2の思想を参考に、input-aware gated short convolutionとSwiGLU MLPを中心にしたモデルを実装した。これがかなり強かった。

3シード平均:

| アーキテクチャ | val loss | CPU速度/iter |
|---|---:|---:|
| conv×3 + Lite GQA | 1.687 | 16.1ms |
| convのみ | 1.722 | 10.3ms |
| conv×2 + Lite GQA | 1.728 | 12.4ms |
| Mamba風SSM | 1.752 | 35.2ms |
| Hyena風 | 1.793 | 9.7ms |
| 現代Transformer | 1.833 | 13.6ms |

所感: CPUでは「すべてをAttentionで解く」より、ローカルな文章構造は畳み込みに任せる方が自然。LFM2系の方向はかなり有望。

### コピー能力の診断

通常のLM lossとは別に、24トークン離れた系列をそのままコピーできるかを測った。

結果:

- conv-only: 約1.6%
- Mamba風: 約1.8%
- Hyena風: 約1.6%
- Lite GQAあり: 100%
- 現代Transformer: 100%

つまりconv-onlyや簡易SSMは、普通の文章っぽさは学べても、厳密な長距離参照ができていなかった。小さなAttentionを1層足すだけでこの問題は解決した。

所感: これは大きな発見。CPU向けでもAttentionを完全に捨てるのではなく、「小さくてよいので参照装置だけ残す」が正解っぽい。

### Titans風memoryの第一実装

ユーザーの記憶していた研究はTest-Time Training / fast weights系、特にTitansに近いと判断した。Titansでは推論時にもmemoryモジュールの重みを更新し、経験を重みへ圧縮する。

最初は論文に近い形で、現在トークンから作ったkey/valueを使う線形fast-weight memoryを実装した。

```text
memory = associative matrix
momentum = eta * momentum - theta * grad
memory = (1-alpha) * memory + momentum
```

しかし associative recall ではほぼrandomだった。

| モデル | accuracy |
|---|---:|
| modern transformer | 13.4% |
| conv-only | 1.5% |
| conv×3+Lite GQA | 7.7% |
| 初版Titans only | 1.7% |
| 初版Titans+Lite GQA | 6.5% |

失敗理由として2つ疑った。

1. key/valueが同じ現在トークン由来で、key→valueの対応を学ぶ構造になっていない
2. memory行列の出力が大きくなりすぎて残差信号を破壊している

実際にmemory normを見ると、学習前でも出力normが7〜8まで増えていた。hidden stateのスケールに対して大きすぎる。

### 改良: next-token fast-weight memory

次に、因果性を保ったまま「直前tokenのkey → 現在tokenのvalue」をmemoryへ書き込む方式に変えた。これならkey-value pairを見た後で、同じkeyがqueryとして出たときにvalueを取り出せる。

あわせて以下を修正した。

- key/queryをL2 normalize
- memory出力projectionをzero init
- memory_dimを96から32へ削減

この修正で劇的に改善した。

| モデル | associative recall accuracy | CPU速度/iter |
|---|---:|---:|
| 初版fast memory | 約1.6-1.9% | 約54-60ms |
| 修正版fast memory dim96 | 93.4% | 約59-61ms |
| 修正版fast memory dim32 | 91.5% | 約43-46ms |

所感: ここが今回いちばん大きな前進。単なる思いつきのfast weightsではなく、少なくとも合成タスクでは「その場の経験を重みへ書き込んで再利用する」機能が実際に働いた。

### Shakespeare lossとの両立

修正版fast memory dim32 + Lite GQAをShakespeareで1500 iteration学習した。

| モデル | params | val loss | CPU速度/iter |
|---|---:|---:|---:|
| conv×3 + Lite GQA | 369,504 | 1.687 | 16.1ms |
| conv×3 + fast memory + Lite GQA | 456,003 | 1.706 | 39-46ms |

val lossは少し悪いが、大差ではない。一方でassociative recallは圧倒的に強い。代わりにCPU速度は約3倍遅い。

所感: 現状は「能力は増えたがCPU向きとは言い難い」。次の改善対象は明確で、memory更新の並列化・低次元化・更新頻度削減が必要。

### HermesAgent向けOpenAI互換API

HermesAgentはOpenAI-compatible endpointを使えるため、`memory_server.py` を実装した。

機能:

- `GET /v1/models`
- `POST /v1/chat/completions`
- 入力をfast-weight memoryへ書き込む
- 生成中はmemoryを固定して参照する
- 応答後に応答もmemoryへ書き込む
- memory状態を `hermes_fast_memory.pt` に保存する
- 対話履歴を `hermes_experience.jsonl` に保存する

疎通確認では、`Hello` に対して ` devour is home, and` という文字列が返った。実用回答ではないが、OpenAI互換APIとmemory永続化は動いた。

所感: ここでやっと「アーキテクチャ実験」が「エージェントへ載せる土台」に繋がった。ただし現状はShakespeare文字レベルの約45万パラメータなので、HermesAgentの実用モデルには程遠い。

### memory_dim比較

associative recallでmemory_dimを比較した。

| memory_dim | accuracy | CPU速度/iter |
|---:|---:|---:|
| 16 | 80.4% | 36.7ms |
| 32 | 91.5% | 37.2ms |
| 64 | 93.0% | 52.5ms |

16はかなり劣化し、64は少し良いが遅い。32が現状の平衡点。

### multitask学習

これまでのassociative recallはassociative taskだけで学習したモデルだった。しかしHermesAgentでは通常の文章モデリングとmemory利用を両立する必要がある。そこでShakespeare LMとassociative recallを半々で学習する `train_multitask.py` を追加した。

`alpha_scale=0.001`, `theta_scale=0.2` の結果:

| 指標 | 値 |
|---|---:|
| Shakespeare val loss | 1.946 |
| associative recall | 90.6% |
| CPU速度/iter | 37.5ms |

Shakespeareだけ1500iteration回したモデルよりval lossは悪い。ただしmultitaskでは半分しかLMを見ていないので、同じiteration数での直接比較は注意が必要。それでもmemory能力と通常LM能力の両立にはコストがある。

### persistent memory検証

API呼び出しをまたぐ記憶を見るため、まず `Qz Rx Sc` というkey-value pairをmemoryへ書き込み、その後keyだけを別contextでqueryした。

結果:

| 状態 | valueの平均確率 |
|---|---:|
| memory未学習 | 0.34% |
| pair学習後 | 95.4% |

3ペアすべてtop-1で正しいvalueが返った。少なくとも合成タスクでは、fast-weight memoryが独立したepisodeをまたいで使える。

### forgettingと書き換え

問題はmemoryがどれくらい残り、どれくらい書き換えられるかだった。

当初のforgetting係数 `alpha_scale=0.1` では、無関係なnoise episodeを1回入れただけでmemoryがほぼ消えた。`0.01`では改善したが、16episode後にはかなり消えた。`0.001`では16episode後でも85.8%残った。

一方で、forgettingを小さくしすぎると古い記憶を書き換えにくい。現在の `alpha_scale=0.001`, `theta_scale=0.2` では、`Qz`を覚えた後に`Qa`を12回入力すると、`Q`への応答は`a`がtop-1になった。確率は10.8%と弱いが、旧value`z`は2.6%まで下がった。

one-shot memoryはまだ弱い。`Qz Rx Sc`を1回だけ見せた場合の平均確率は37.0%で、3つ中1つだけtop-1だった。2回見せると90%を超える。つまり現状は「一度見ただけで確実に覚える」というより「少数回の経験で強く覚える」レベル。

所感: forgettingと書き換えは明確なトレードオフ。固定的なalphaだけでは限界がありそう。次はsurpriseが大きいときだけ忘却や学習率を上げる、Titans本来に近いadaptiveな制御が必要。

### theta_scale比較

`theta_scale=0.4` でもmultitask学習した。学習後の associative recall は90.0%、val lossは1.924と少し良かった。しかしpersistent memoryの実用面では改善しなかった。

| theta_scale | persistent memory | 16 noise後 | one-shot | rewrite |
|---:|---:|---:|---:|---|
| 0.2 | 95.4% | 85.8% | 37.0% | top-1成功 |
| 0.4 | 95.8% | 85.5% | 30.4% | 失敗 |

注目点は、学習前にthetaを大きくすればone-shotが強くなるわけではないこと。外側の学習がゲート重みを調整してしまうため、推論時だけthetaを上げたときの効果はそのまま残らなかった。今後は固定thetaではなく、surprise依存のthetaを学習対象にする必要がある。

### 推論速度

学習iterationはfast memoryありで約38msと遅い。一方、batch1・seq64のforwardだけ測るとかなり小さい。

| モデル | batch1 forward |
|---|---:|
| modern transformer | 1.15ms |
| conv×3+Lite GQA | 1.29ms |
| fast memoryあり、更新あり | 4.76ms |
| fast memoryあり、読み取り専用 | 2.05ms |

HermesAgent向けには、経験を書き込むときだけ更新あり、生成中は読み取り専用にできる。つまり実際の生成時はbaselineの1.6倍程度で済む可能性がある。学習時の38ms/iterほど悲観しなくてよさそう。

所感: ここは予想より良い結果。Pythonループなのでさらに最適化は必要だが、「CPUで全く使えない」レベルではない。

### surprise-adaptive memory

prediction errorと既存memory応答強度に応じてtheta/alphaを上げるadaptive更新を試した。

| 指標 | 固定theta 0.2 | adaptive |
|---|---:|---:|
| associative recall | 90.6% | 90.4% |
| persistent memory | 95.4% | 90.9% |
| noise 16episode後 | 85.8% | 36.6%だが3/3はtop-1 |
| one-shot memory | 37.0% | **74.3%、3/3 top-1** |
| rewrite後の新value | 10.8% | **92.2%** |
| Shakespeare val loss | 1.946 | 1.964 |

one-shotと書き換えは大きく改善したが、noiseに対する絶対確率は下がった。ただし16episode後でもtop-1は残っているため、確率の低下がそのまま記憶喪失ではない可能性がある。現状は一番有望な方向だが、noise耐性とadaptive更新のバランスが次の課題。

### 日本語最低限実験

文字レベルの小さな日本語instruction風コーパスを生成し、adaptive memoryモデルをmultitask学習した。vocab 106、train約32k文字。1000iterでval loss 0.173、associative recall 51.2%。生成では日本語文らしい出力は出るが、挨拶の反復や質問混線があり、まだ最低限の応答制御にも届いていない。コーパスが小さく反復的すぎるため、次はEOS/停止制御と多様な日本語データが必要。

### 日本語response-only instruction

日本語コーパスをEOS付き・定型応答増量版へ更新し、通常LM lossではなく応答部分だけにlossをかける `train_japanese_instruction.py` を追加した。

最初はexact 0/5だったが、2つの問題が分かった。

1. 学習形式は `応答: ` と空白まで含むのに、評価promptが `応答:` になっていた
2. fast-weight memoryは学習時に系列内更新されていたのに、生成時は更新なしで使っていた

修正後、固定5プローブは5/5 exactになった。

| prompt | response |
|---|---|
| こんにちは | こんにちは。何を手伝いますか。 |
| おはよう | おはようございます。 |
| 名前は | 私は小さな日本語モデルです。 |
| 日本語で答えて | はい。日本語で答えます。 |
| 今日の天気は | 天気の情報はまだ持っていません。 |

重要なのはmemoryの使い方である。現在は「生成中もmemory更新ありでforwardし、その場の系列圧縮には使うが、永続memoryへcommitするのは応答完了後」としている。つまりmemoryに2つの時間尺度がある。

- series-local scratch memory: 現在の入力・生成系列を圧縮する
- persistent memory: API呼び出しをまたいで保持する

これを分けて考えないと、promptを先に永続memoryへ書き込んでしまい、生成がpromptの繰り返しに引っ張られる問題が起きる。

OpenAI互換APIでも日本語 `こんにちは` に対して `こんにちは。何を手伝いますか。` が返ることを確認した。連続4回のAPI呼び出しでも、persistent memory更新後に `こんにちは`、`今日の天気は`、`おはよう` の定型応答が維持された。

一方で、日本語multitaskでのassociative recallは35.8%または0.8%まで落ちた。日本語語彙136への増加、assoc比率低下、response-only化の影響が混ざっている。日本語性能とmemory性能の両立はまだ未解決。

所感: 5/5は定型応答レベルだが、初めて「日本語の応答らしいもの」に到達した。次は応答の一般化と、日本語でmemoryを使う評価が必要。

## 現時点の結論

1. CPU向けの本体は短畳み込みが強い
2. 厳密な参照には小さいAttentionが必要
3. fast-weight memoryは経験保持に有効だが、正規化と出力初期化がcritical
4. memory_dim=32は精度と速度の平衡点として妥当
5. persistent memory自体は機能するが、one-shot学習と書き換え制御がまだ弱い
6. 現状の最大課題は速度、adaptive forgetting、実用的なtokenizer/corpus/モデルサイズ

## 次に試したいこと

- surpriseに応じてtheta/alphaを上げるadaptive memory更新
- memory更新をチャンク単位にしてCPUコストを下げる
- memory_dim 32/48/64とtheta_scaleの精度・速度比較
- SwiGLU MLPを削ったり共有したりして参数量を下げる
- fast memoryありで24トークンコピーを測る
- 文字レベルではなくsentencepiece/BPE tokenizerへ移行
- Shakespeare以外の小規模instructionデータでHermesAgent向け挙動を確認
- HermesAgent本体にcustom endpointとして接続して挙動を観察

### 新方式: `CPUDeltaLM`（Chunkwise Gated Delta Memory + 増分キャッシュ + 日本語BPE）

既存コードの検証過程で、`test_memory_forgetting.py` がノイズ回数 `steps` を使わず毎回1回のみ適用していたバグを発見した。真の16ノイズエピソードで再計測すると、既存 `alpha0001_theta02` は4.98% (0/3)、既存 `adaptive` は0.73% (0/3) で忘却していた。

この根本原因（グローバル減衰・momentum による書き換え制約・Python逐次ループ・キャッシュなし再計算）を解消するため、以下を統合した `CPUDeltaLM` (`delta_cpu_llm.py`) を実装した。詳細は `docs/improvement-proposal.md` を参照。

- 直交射影 Gated Delta Rule (`n_mem_heads=2, head_dim=32`) + 厳密な Chunkwise WY 並列化（`chunk_size=32`、逐次との誤差 `4.8e-7`）
- LM 自己サプライズ（NLL）駆動の選択的永続化 `commit_memory(..., surprise_threshold=...)`
- Conv / Delta Memory / Lite-GQA KV キャッシュによる完全ステートフル 1トークン増分推論（Full forward との誤差 `9.5e-7`）
- 依存ゼロの日本語対応軽量 BPE (`bpe_tokenizer.py`, 平均 2.98文字/トークン) とクロスセッション記憶学習 (`train_japanese_bpe.py`)

主な結果（同マシン CPU 4スレッド）:

| 指標 | 既存 `adaptive` | 新 `CPUDeltaLM` (Surprise Gate 3.0 / 3.5) |
|---|---:|---:|
| 60トークン生成速度 | 107.6 tok/s | **338.4 tok/s (3.14x)** |
| Multitask Shakespeare val loss | 1.964 | **1.826** |
| 1-shot 記憶 (`raw` / `gate 3.0`) | 74.3% (3/3) | **90.6% (3/3)** / **75.9% (3/3)** |
| 真の16ノイズエピソード後 | 0.73% (0/3) | **89.3% (3/3)** / **92.4% (3/3)** |
| 真の64ノイズエピソード後 | 0.46% (0/3) | 60.9% (2/3) / **73.5% (3/3)** |
| 1-shot 即時書き換え (`Qa` 1回) | 15.4% (失敗) | **90.6% (成功)** / **94.1% (成功)** |

日本語 BPE（vocab 640, 88.8万パラメータ）では、基礎会話 8/8、別セッション永続想起 8/8、ノイズ後保持 8/8、別セッション 1-shot 訂正 8/8 を 255 tok/s で達成した。一方、未見語（ホールドアウト語彙）の可変長コピーは 0/16 であり、真のオープン語彙 Induction Head には Attention 2層化＋大規模事前学習が必要であることも確認した。

### イテレーション2: オープン語彙コピー 0/16 → 16/16（アーキテクチャ変更なし・データ側の修正のみ）

iter1では「未見語コピーにはAttention 2層化＋大規模事前学習が必要」と結論したが、これは**誤り**だった。原因を観測ベースで切り分けたところ、真因は3つのデータ/学習側の問題であり、888Kパラメータ・1層Attentionのまま 16/16 に到達できた。

#### 切り分けの経緯

1. 失敗出力の観測: 出力はフォーマット完璧だが値が学習頻出語(ラーメン等)に捏造されていた。コピー回路が発火せずパラメトリック事前分布で答えていた。
2. `cos` Attentionスケーリング(`attn_scale_mode="cos"`)でランダムidコピー精度は 59.4% → 99.6% に向上したが、ホールドアウト評価は依然 0/16。
3. 「未学習埋め込みが原因」仮説に基づく noise injection(入力埋め込みをガウスノイズに置換)は**逆効果で自己破壊**だった。ノイズと正解トークンidの間に情報的関連がないためコピー位置の損失が学習不能な純ノイズとなり、「値位置を無視して事前分布で答える」方へ学習が進み、訓練フォーマットでのコピーすら 0% に破壊された。そもそも全語彙idを一様サンプリングするランダムコピー学習は全埋め込み行をカバーしており「未学習埋め込み問題」は存在しなかった。
4. 真の原因: **フォーマット不一致**。訓練のコピー例は必ず教示と質問の間にフィラーターンを挟んでいたが、評価は「教示→エコー→質問」の直接形式であり、その形式では一度もオープン語彙コピーを学習していなかった。なおpiecewise連結(訓練)とwhole-stringエンコード(評価)のトークン列は完全一致することも検証済みで、トークナイズ不一致仮説は否定された。

#### 有効だった修正(すべて `train_japanese_bpe.py` のデータ側)

- noise injection を完全撤去
- フィラーなし直接形式(評価と同一形式)を50%混入(フィラーあり可変距離と半々で内容ベース検索を維持)
- 値の25%を繰り返しパターン合成スパン(ABCB/ABAB等)に: ペンギン=ペ・ン・ギ・ンのように同一トークンを含む値で1トークン誘導cueが曖昧になる失敗(ループ/早期終端)を明示的に学習
- 値の25%を訓練コーパスからの自然連続スパンに(自然語の構造・繰り返しを持つ現実的なコピー対象)
- エコーターンの値コピー位置もlossマスクに追加(1例あたりコピー教師信号2倍)

#### 最終結果(vocab 640, 888K params, CPU 4スレッド)

| 指標 | iter1 | iter2 |
|---|---:|---:|
| 基礎会話 | 8/8 | 8/8 |
| ホールドアウト未見語 in-context コピー | **0/16** | **16/16** |
| 別セッション永続想起 | 8/8 | 8/8 |
| ノイズ後保持 | 8/8 | 8/8 |
| 別セッション1-shot訂正 | 8/8 | 8/8 |
| 生成速度 | 255 tok/s | 247.4 tok/s |

教訓: 小型モデルのin-contextコピー失敗をアーキテクチャ不足と早合点してはいけない。失敗出力の観測(捏造か、検索失敗か、継続/終端失敗か)→訓練/評価分布の一致検証→データ側修正、の順が効く。noise injectionのような入力破壊型正則化は、入力と正解の情報的対応を断ち切るためコピー学習には原理的に使えない。

### イテレーション3: メモリ容量・干渉の計測(Q3)と mem_head_dim スケーリング

#### 容量カーブの計測方法

`memory_capacity.py`: N個の属性→値ペアをN個の独立エピソードとして `commit_memory` で連続書き込みし、各事実を新規コンテキストで想起させる。想起率をNと教示順位(primacy/recency)で分解。

#### 発見1: multi-fact訓練の欠如が「容量不足」の主因だった

iter2時点のモデルは強いrecencyバイアスを示した: N=4で最終教示100%・最初の教示0%。出力は複数エピソードの破片が混合した干渉ゴミ(例: `De将棋ラー`, `横浜ですです`)。ただしcross-episode学習は「1事実教示→質問」しかしておらず、複数事実の同時保持もランダム値のメモリ想起も未学習だった——iter2と同じくアーキテクチャではなく訓練分布の欠陥。

対策: `sample_multi_fact_memory_batch`(K∈{1..4}個の事実を連鎖エピソードで書き込みランダムに1つを質問、値はランダムid/自然スパン混合)+ pad位置のメモリ書き込みを `write_mask` で遮断(pad idの20+回反復書き込みは評価時に存在しない強い干渉源だった)。

#### 発見2: mem_head_dim 32→64 で容量が大幅改善(Q3への定量的回答)

| N事実 | dim32想起率 | dim64想起率 | dim64 first-taught |
|---|---:|---:|---:|
| 1 | 58% | **92%** | 92% |
| 2 | 63% | 58% | 42% |
| 4 | 63% | **71%** | **67%** |
| 6 | 25% | **51%** | 50% |
| 8 | 35% | **52%** | 25% |

dim64ではprimacy効果が回復し(N=4 first-taught 25%→67%)、recencyバッファから真の連想記憶へ移行。選択的書き換えも改善(N=2: rewrite成功67%・無関係事実の保持83%)。コストはdecode 272→199 tok/s、パラメータ888K→929K。dim64を正式採用し `cpu_delta_japanese_bpe_seed1337.pt` とした。

#### 残存課題

- N=8でfirst-taught 25%: 共有テンプレートによるキー相関が残る干渉の主因と推定。キーの短畳み込みによる文脈化や事実数増の訓練が次の候補
- rewriteフレーズの一般化: 訓練と異なる訂正表現(`に変更しました` vs `に変更します`の1拍差)でrewriteが失敗する。表現多様化が必要
- ASCII連続トークンのコピー精度(Fedora→FAtdora): 自然スパンにASCIIが稀なため

### イテレーション4: 混雑メモリ内の選択的書き換え(multi-fact rewrite学習)

#### 発見: rewrite失敗もまた訓練分布の欠陥だった

iter3時点でN=4混雑メモリ内のrewrite成功率は17%だった。原因は(a)rewrite訓練が単一事実フォーマットのみで混雑メモリ内での選択的上書きを未学習、(b)訂正表現が固定1種類で1拍違いの表現にすら失敗、の2点。iter2/3と同じパターン。

#### 対策

- `sample_multi_fact_rewrite_batch`: K∈{2,3}事実を連鎖commit→1つをrewrite→rewrite対象(60%)または無関係事実(40%)を質問。キー局所消去を直接学習
- 訂正表現を7種に多様化(ただしトークナイザで`<|unk|>`にならない文字構成を検証済み。`<|unk|>`は入力情報を破壊するため学習データでの使用不可)
- なおテンプレート多様化の過程で、コーパス非収録文字(当・っぱ等)が`<|unk|>`に潰れるトークナイザの限界を確認。byte-level fallbackは今後の課題

#### 結果(dim64)

| 指標 | iter3 | iter4 |
|---|---:|---:|
| rewrite成功 N=2 | 67% | **83%** |
| rewrite成功 N=4 | 17% | **50%** |
| bystander保持 N=2 | 83% | 83% |
| bystander保持 N=4 | 50% | 50% |
| 容量想起 N=4 | 71% | **77%** |
| 容量想起 N=6 | 51% | 50% |

標準評価: core 8/8, cross-session 8/8, after-noise 8/8, rewrite 8/8, holdout 15-16/16, 233.9 tok/s。

#### メモリ系研究ラインのまとめ(ここまでの教訓)

1. 失敗をアーキテクチャ制限と早合点するな。まず訓練分布の欠陥を疑え(iter2: コピー、iter3: 容量、iter4: rewrite)
2. パディングのメモリ書き込みは遮断せよ
3. 容量の物理限界はmem_head_dimでスケールする。dim64で実用域(4-6事実)に到達
4. 残る限界: N=8 first-taught想起と共用テンプレートのキー相関。これは次のアーキテクチャ改善(キーの畳み込み文脈化等)の正当な対象

### イテレーション5: 増分デコード速度のプロファイルと準ゼロコスト高速化

#### プロファイル発見(`profile_decode.py`)

1トークン増分forwardの内訳はmm 18%のみで、slice(79回/step)・mul(48回)・transpose(43回)等数百の微小opが支配的な**オーバーヘッド支配**だった。matmul最適化や量子化では頭打ちになり、op数自体の削減が本質。torch.compileはWindows非対応(torch 2.1)で使用不可。

#### 適用した準ゼロコスト改善(計 +27%)

- `torch.set_num_threads`: 4→8(os.cpu_count)で +15%(231→267 tok/s)。memory_serverはcpu_countデフォルト化
- `@torch.no_grad` → `@torch.inference_mode`(generate_cached/commit_memory等)でさらに +11%(263→293 tok/s)

合計: 日本語BPEモデルの実測デコード 207-234 → 270-293 tok/s。テスト内小型モデルでは409.8 tok/s(4.8x)を記録。

#### 残るボトルネック(将来の課題)

微小opのPython dispatch overhead。抜本解決には(a)op融合の手作業リライト(工数大、見込み1.3-1.5x)、(b)ONNX Runtimeへのオフロード、(c)Linux/WSLでのtorch.compile利用、のいずれかが必要。

### イテレーション6: byte-level fallbackでトークナイザの情報破壊を解消

#### 問題

コーパス非収録文字(当・櫻・薔薇・補助平面文字等)が`<|unk|>`に潰され、入力時点で情報が破壊されていた。これではオープン語彙コピーは「コピー以前に入力が既に失われている」稀な名前・固有名詞に対して無意味だった。

#### 実装(`bpe_tokenizer.py`)

- `<0xNN>`形式のbyte sentinelトークン256個を特殊トークン直後に配置
- 未知文字はUTF-8バイト列にfallback(マージ対象外・情報損失なし)
- decodeは連続byteトークンをUTF-8再構成
- 語彙640→896(byte 256を加えてもマージ数366で圧縮率2.976文字/トークンを維持)

#### 検証結果

- 全ラウンドトリップ成功: 櫻井・薔薇・𠮷野家(補助平面)等がunk無しで完全復元
- **稀な漢字のin-contextコピー 6/6**(櫻井/薔薇/𠮷野/醤油/齋藤)——ランダムidコピー学習がbyte行も自然にカバーしていたため追加学習不要だった
- クロスセッションメモリでの稀な漢字の記憶・想起も成功
- 標準評価: core 8/8, cross-session 8/8, after-noise 8/8, rewrite 8/8, holdout 15/16, 253 tok/s

これで「訓練中に一度も現れない任意の文字列を、その場で教えられてコピーし、記憶し、後日想起できる」というCPU小型モデルのエージェント記憶の中核要件が完全に成立した。


## Iteration 7: 実コーパス（日本語Wikipedia）事前学習パイロット

### パイプライン
- `fetch_wiki_corpus.py`: Wikipedia API で記事本文を取得（バッチ+バックオフ）。ランダム記事はスタブだらけで非効率と判明し、主要記事タイトル直接指定に切替。
- `prepare_wiki_pretrain.py`: テンプレートコーパス+wiki混合でBPE再学習・wiki窓データ生成。
- `bpe_tokenizer.py` 修正: 低頻度文字を字種シードから除外しbyte fallbackに任せる（語彙予算をマージに集中）。これをしないとwikiの漢字種類だけで語彙が溢れマージゼロになる重大バグだった。
- vocab 2000 / min_freq=2 → merges 368, 圧縮 1.29 chars/token（小コーパスではこれが限界）

### 結果（vocab=2000, 1.10M params, 52.6K train tokens）
| 指標 | iter6 | iter7 (wiki混合) |
|---|---|---|
| core_exact | 8/8 | 8/8 |
| cross_session_recall | 8/8 | 8/8 |
| rewrite | 8/8 | 8/8 |
| after_noise | 8/8 | 7/8 |
| holdout copying | 16/16 | 12/16 |
| decode速度 | ~253 tok/s | 188.8 tok/s (語彙増の影響) |
| **wiki train loss** | — | **0.663** |
| **wiki val loss (未知記事)** | — | **6.859** (chance=ln2000≈7.6) |

### 知見
1. **記憶能力は実テキスト混合学習に耐える**（8/8維持）——マルチタスク統合は破綻しない。
2. **暗記はできるが汎化しない**: train 0.66 vs val 6.86 の巨大なギャップ。tokens/params = 0.05 は逆転状態で、理論通り過学習。
3. holdout copying 12/16 への退行は語彙再構成の副作用と思われる（要個別検証）。
4. 次の問い: val loss はデータ量で下がるか（稀少性）、それとも1層Attention+Deltaメモリでは実テキストLMが構造的に無理なのか（アーキテクチャ欠陥）？→ iter8でコーパスを10-100倍にスケールし学習曲線で切り分ける。


## Iteration 8: コーパス25倍スケール——データ稀少性の確定と全指標パーフェクト復帰

### 実験デザイン
- コーパスを0.21MB(52K tokens) → 4.0MB(1.33M tokens, 177記事)に拡大（ハブ記事リンク収穫方式）。
- **計算量固定(2800 iter)・トークナイザ固定**でデータ量のみ変更——稀少性仮説の検証。
- val setも8記事70K tokensに安定化。iter7モデルを新val setで再評価し対照点を統一。

### 結果（同一val set比較）
| 指標 | iter7 (52K tokens) | iter8 (1.33M tokens) |
|---|---|---|
| wiki val loss | 5.14 | **4.79** |
| wiki train reference | 3.17 | 4.19（gap健全化） |
| core/recall/noise/rewrite | 8/8,8/8,7/8,8/8 | **全て8/8** |
| holdout copying | 12/16 | **16/16** |
| decode | 188.8 | 236.1 tok/s |

### 知見
1. **データ稀少性がiter7の汎化失敗の原因と確定**: 同一計算量でデータ25倍→val 5.14→4.79。1層Attention+Deltaメモリでも実テキストLMは学習可能（アーキテクチャ欠陥ではない）。
2. **多様なLMデータは正則化として機能**: iter7で退行したholdout copyingが16/16に完全復帰。テンプレート過学習を防いだと解釈。
3. 全記憶指標8/8と実テキストLM学習が**両立**——マルチタスク統合の破綻なし。
4. 残存課題: tokens/params ≈ 1.2 はまだChinchilla(20)の1/16。val 4.79はchance 7.6より良いが実用域ではない。次は計算量側のスケール効果を測定（iter9: 2800→6000 iter）。


## Iteration 9: 計算量スケーリング——学習曲線3点完成

### 結果（同一val set）
| run | データ | 計算量(iter) | wiki val loss | 記憶指標 | copying |
|---|---|---|---|---|---|
| iter7 | 52K tokens | 2800 | 5.14 | 一部7/8 | 12/16 |
| iter8 | 1.33M tokens | 2800 | 4.79 | 全て8/8 | 16/16 |
| iter9 | 1.33M tokens | 6000 | **4.58** | 全て8/8 | 16/16 |

iter9: train ref 3.51 / val 4.58 — 過学習の兆候が出始めた(6000 iterでは1.33M tokensを複数epoch消化)。

### 知見
1. **データと計算量の両方が効く**: どちらのスケールもval lossを単調改善。CPUDeltaLMの実テキストLM能力はスケーリング則に従う——アーキテクチャの構造的限界ではないことが確定的。
2. **6時間かけても記憶能力は一切犠牲にならない**: 全スケールで記憶8/8・copying 16/16を維持。マルチタスク統合は堅牢。
3. 次のボトルネックは両方: さらなる改善にはデータ拡大(10MB+)と計算量増加の両輪が必要。tokens/params比を20(Chinchilla的)に近づけるには現1.1M paramsなら22M tokens必要——またはモデルを小さくする逆方向の検討も価値あり。
4. 長期的問い: パラメトリック暗記に頼らずメモリ機構で知識を参照する設計( retrieval-augmented memory )こそこのアーキテクチャの本質では——wiki事実のメモリ経由QAという次の実験軸をissue化予定。


## Iteration 10: データ3.56M tokens化 + 自然テキスト記憶保持の初定量測定

### 学習曲線（厳密: 同一val set・同一サンプリングseed）
| run | データ | 計算量 | wiki val | train ref | 記憶4指標 | copying |
|---|---|---|---|---|---|---|
| iter9 | 1.33M | 6000 iter | 4.15 | 3.51 | 8/8 | 16/16 |
| iter10 | 3.56M | 6000 iter | **3.97** | 3.95 | 8/8 | 16/16 |

- データ2.7倍でval -0.18。改善は続くが逓減。
- **train/val gap ≈ 0**（3.95/3.97）: ついに過学習が消え、モデルはむしろunderfit気味。今後の制約は計算量/モデル容量側。
- 記憶・コピー指標は引き続き完全維持。

### 自然テキスト記憶保持実験（memory_natural_retention.py, issue #3の第一歩）
passage再読perplexity法：8連続窓(512 tokens)のwiki passageを memory update有りで読み、コンテキストをリセットしてメモリだけ保持したまま再読しloss差を測定。

| モデル | first read | second (メモリ有) | second (fresh) | mem_gain | 無関係passage干渉 |
|---|---|---|---|---|---|
| iter7 | 6.814 | 6.656 | 6.814 (=first, 統制OK) | **+0.158** | -0.04 |
| iter9 | 3.920 | 3.724 | 3.920 | **+0.197** | -0.10 |
| iter10 | 3.776 | 3.581 | 3.776 | **+0.195** | -0.09 |

### 知見
1. **自然テキストの記憶保持はzero-shotで既に存在**（+0.2 nats, 6/6トライアル全て正）——テンプレート記憶訓練とLM目的が自然文への保持に転移している。issue #3の土台成立。
2. **保持力はLMデータスケールで改善しない**（iter9→10で横ばい）——各訓練窓でメモリをリセットする現行方式では蓄積利用を教えていないため。頭打ちの構造的原因を特定。
3. 干渉コストは利益の約半分（-0.1 vs +0.2）——特異性はあるが混雑時の干渉は容量問題(issue #2)と同根。
4. iter11: 連続窓メモリキャリー学習（SEQWIKI）で蓄積を明示訓練→mem_gainの改善を検証中。


### iter10での記憶容量リグレッションチェック（意外な改善）
語彙2000化＋wiki混合学習後も容量テストを再測定（TRIALS=8）:
N=1-2: 100%, N=4: 81%, N=6: 71%, N=8: 70%（iter3 dim64比で全面大幅改善: N=8 52→70%）。
多様なLMデータはテンプレート過学習を緩和し、記憶容量にすら正則化効果を持つ。
残存課題: primacy（N=8 first-taught 50% vs last-taught 100%）。


## Iteration 11: 連続窓メモリキャリー学習（SEQWIKI）——保持+35%と、長文崩壊の構造原因の特定

### 結果
- mem_gain: iter10の0.195 → **0.264**（+35%）、干渉は-0.09のまま増えず。plain wiki val lossも悪化なし(3.96 vs 4.06)。
- 記憶指標8/8・copying 16/16維持。SEQWIKI採用確定。

### 長距離保持の測定（重大な限界発見）
| passage長 | mem_gain (iter11) |
|---|---|
| 512 tokens (8窓) | +0.296 |
| 1024 tokens (16窓) | **+0.085（崩壊）** |

### 構造原因の特定（beta/gamma実測診断）
- **現在の最良モデルにはfast headが存在しない**: `n_mem_heads=2, n_persist_heads=2`で全head persistent化していた（テンプレートタスク最適化の歴史的副産物）。
- gamma ≈ 0.99992（半減期~8500トークン）＝**実質的に忘却しない**。beta mean 0.2で全トークンが無差別書き込み。
- つまり密集した自然テキスト書き込みが単調蓄積し、~500-1000トークンでキー干渉が支配的になる。テンプレートタスクが64トークン以内で完結するため今まで露呈しなかった設計上の限界。
- 仮説: (a)fast/persist混合構成の復活、(b)書き込みスパース化、のどちらかが長文保持に必要。zero-shot decayスイープで(a)の効果を先に検証中。


### 長文崩壊のメカニズム解明（iter11モデルでの診断3部作）

1. **decay強化は逆効果**（zero-shotスイープ）: gamma半減期115-8500tokのいずれでも保持は悪化（gain@8win: 0.268→0.12-0.16）。保持期間ではなく干渉がボトルネックの証拠。
2. **head削去**: 両headがほぼ均等・加算的に寄与（head0のみ+0.134, head1のみ+0.153, 両方+0.296）。特化なし独立チャネル→チャネル/容量追加が効くはずという証拠。
3. **ランク飽和ではない**: 1024トークン後でもメモリ有効ランクは22/64。行列容量には余裕。
4. **キー衝突が真犯人**: 自然テキストの書き込みキーはランダムより有意にクラスタ化（mean cos 0.08-0.12 vs random ~0, p90 0.27-0.32 vs 0.15-0.17）、max=1.0の完全一致衝突も存在。助詞等の高頻度語の繰り返しが同一キーへの上書きを誘発し、共通トークンに紐づく記憶を破壊している。

→ iter13の方針: 書き込みスパース化（beta L1ペナルティ、実装済み）でキー衝突率を下げる。容量スケーリング（head数/head dim）はiter14候補。


## Iteration 12: 5窓seqcarry —— 逓減確認とキー衝突支配の確定

- @16w保持: iter11の0.085 → 0.114（微改善のみ）。学習手続き側の攻撃は逓減。長文崩壊はキー衝突が支配的と確定。
- 記憶8/8・copying 16/16・277 tok/s 維持。

## 多言い換えロバスト性の調査（iter13動機付け、iter11ベースライン）

製品利用を想定した自然言い換えでのメモリ動作測定（eval_phrasing_robustness.py）:

| 側面 | iter11ベースライン | 解釈 |
|---|---|---|
| 記憶書き込み成功率 | **8/8**（未学習言い換え含む） | 書き込みは入力から機械的に行われるため頑健 |
| ack応答一貫性 | 3-4/8で退化or汎用逃げ | 未学習表現でwiki語彙退化 or 'どういたしまして'に逃げる |
| クエリ言い換え | **1/3** | '教えてください''何でしたっけ'でメモリ参照自体が発火しない——最大の実用欠陥 |

重要な発見: memory_serverでの退化出力('(Enetions...')は**サーバーバグではなく学習分布カバー不足**だった（iter2と同じ教訓: アーキテクチャではなくデータ）。
iter13: 教示7種+クエリ5種の言い換えテンプレート学習（全てunk検証済み）+ beta L1スパース化（キー衝突攻撃）を同時実施。測定軸は独立なので帰属可能。


### memory_server修正と製品フロー検証（iter13準備中の並行作業）

**重大バグ発見と修正**: 生成時 `update_memory=True` はクエリプリフィル時にクエリ内容を事実メモリへ書き込み、同一キー方向を上書きして想起を破壊していた（出力がエコー化）。`memory_state is None` のときのみ True とするヒューリスティックで全テストケース正解に。
検証結果: teach→recallがサーバー経由で初めて end-to-end 成功（'あなたの好きな食べ物はカレーです。'）。

**残存する深い問題（iter14候補）**:
1. 各ターン後の commit がQA対話テキスト自体をメモリに書き込み、後続ターンでコピー回路がそれを再生する（訂正ターンでエコー発生）
2. 訓練シナリオに「QAコミット済みメモリ上での訂正」がない——またもtrain/eval(=deploy)不一致
3. 単一メモリに事実と対話スクラッチが混在——fast/persist分離（本来の設計意図）が無効化されていることの弊害が顕在化


## Iteration 13: 多言い換え学習（採用）＋ beta L1スパース化（却下）—— 明確な勝敗分離

### 多言い換え学習: 採用
教示7種・クエリ5種のテンプレート多様化（全てunk検証済み、正準形2倍重み付け）。
| 指標 | iter11 | iter13 |
|---|---|---|
| teach recall hits | 8/8（ただしack退化3-4件） | **8/8・ack退化ゼロ** |
| クエリ言い換え hits | 1/3 | **2/3**（教えてください成功、何でしたっけは残課題） |
| 記憶4指標 | 8/8 | 8/8維持 |

### beta L1スパース化(1.0): 却下 —— 重要な負の結果
- beta meanは0.2→0.014に潰れ94%がbeta<0.05（ペナルティは機械的には効いた）
- しかし retention gain@8w: 0.296→**0.116**、@16w: →**0.022**に崩壊
- 記憶容量壊滅: N=8で70%→**36%**、N=1すら50%
- サーバーフローでも'カです'のようなコピー截断が発生
- **教訓**: キー衝突問題は「書く量を減らす」では解決しない——書くべきものも書けなくなるだけ。必要なのは選択的書き込み（情報量の高いものだけ）であって一様な弱化ではない。L1 on mean betaは無差別圧力だった。
- holdout copying 14/16への微退行（Fedora→Fedor等のASCII稀トークン1文字ミス）も書き込み弱化と一致

### iter14へ: fast/persist分離（issue #4）
- 訓練のエピソード境界で `reset_fast_state` を適用するよう修正（これまで訓練・サーバーどこでも使われていなかった重大な配線欠陥——分業の学習圧力が存在しなかった）
- N_MEM_HEADS=4, N_PERSIST_HEADS=2（2 fast + 2 persist）で再学習中


## Iteration 14: fast/persistタイムスケール分離の復活 —— 分業创発に成功、commit選択性が次のボトルネック

### 成功
- **クエリ言い換え 3/3完全解決**（iter11の1/3から）。teach recall 8/8・ack退化ゼロ。
- **fast/persist分業が設計通り创発**: fast heads gamma 0.976-0.997（半減期28-207tok、実際に減衰）、persist heads gamma 0.99994（半減期~11000tok、準永久）。`reset_fast_state`をエピソード境界に配線した学習圧力が機能。
- 記憶8/8・copying 16/16復帰・264 tok/s（4head化で速度低下なし）
- betaの分散が拡大（p10 0.04 / p90 0.56）——選択的書き込みの兆候

### 中立〜微悪
- retention gain@8w 0.218（iter11比やや低下）、@16w 0.070。長文保持は改善せず。
- 容量 N=8 65.6%・N=4 68.8%（iter10比微減だが事実用persist headは同数2つのため概ね同等）

### 残課題（サーバーフロー4/7）—— 次のボトルネック特定
- noise/訂正ターン後にメモリ汚染が蓄積し出力退化（'何ですか何ですか…'繰り返し等）
- **原因特定: commit_memoryが対話アーティファクト（noise/QAテキスト）を無差別にpersistメモリへ書き込んでいる**。fast/persist分離は成功したが、何をpersistに残すかのcommit選択性が機能していない。
- surprise gateは存在するが、対話ノイズの除去には不十分

### 次（iter15候補）
- commit選択性の強化（surprise gate調整 or 内容ベースフィルタ）
- トークナイザ改善（4MB学習で圧縮1.2→2.0目標、メモリwrite事象あたりの情報量を倍増——容量問題へのゼロアーキテクチャ攻撃）
