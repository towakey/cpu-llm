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

### 日本語episodic memory meta-training

「好きな食べ物はXです」→「好きな食べ物は？」という2ターンepisodeを追加し、通常のinstruction lossに加えて、write passでmemoryへ書き込み、query passではそのmemoryだけを使って回答するmeta-trainingを試した。これはAttentionが同じ系列内を直接参照できない形にしたので、fast-weight memoryを使うことが勾配上も必須になる。

結果:

| 条件 | 結果 |
|---|---|
| meta-training前 | 固定episode 15/23 |
| meta-training後 | 固定episode+multi/noise/rewrite 23/23、固定5応答も5/5 |
| 学習済み語ではない固定novel value | 追加学習前0/4、追加学習後4/4 |
| ランダムnovel value 20件 | 14/20 exact |
| 全47ケース | 40/47 exact |

重要な実装差分はpadding部分のmemory更新を止めたことだった。batch内で可変長episodeをpaddingすると、EOS後のnewlineがmemoryへ書き込まれ、特に未学習valueのコピーを壊していた。`update_mask`をmemory blockまで通し、padding間のassociationではtheta/eta/alphaを0にした。

OpenAI互換APIでも次を確認した。

1. `こんにちは` → 定型挨拶
2. `好きな食べ物は寿司です。` → `はい。`
3. `おはよう` → 定型挨拶
4. `好きな食べ物は？` → `寿司です。`
5. `好きな食べ物はすしです。` → やや不正確なackだがmemoryへは書き込まれる
6. `好きな食べ物は？` → `すしです。`

つまり、API呼び出しをまたいだpersistent memory、noise後の保持、新しいvalueへのrewriteを小さい範囲で確認できた。

一方、ランダムnovel valueは70%程度で、失敗は主に2-3文字valueの後半コピーである。fast-weight memoryは最初の1文字は取り出せても、生成中の1文字目と書き込み時の1文字目でhidden keyがずれ、2文字目以降の連鎖copyが不安定になる。次の建築的課題は、文脈依存keyだけでなくtoken identityに強く依存するkey、または明示的なn-gram/episodic slot memoryである。

所感: これはかなり大きな前進だった。特に「write passとquery passを分けるmeta-training」は、memoryを使わせる上で本質的だった。一方でpaddingの副作用は思ったより大きく、memory系実験では損失maskだけでなく状態更新maskも必要だと分かった。

### token-key memory

random novel valueの連鎖copy不足を受け、memory key/queryへraw token embeddingを足す`token_key` variantを試した。初期projectionがrandomなままでは学習が不安定で800iter時点では47ケース中25、random novelも2/20だったが、追加1000iter後は47/47 exact、random novel 20/20になった。固定応答は5件中4件で、天気応答は退行した。

これは「文脈依存keyだけでは生成時と書き込み時でkeyがずれる」という仮説を支持する。token identityをkey/queryへ混ぜるだけで、未学習の1-3文字valueでもpersistent memoryから正確にcopyできるようになった。CPUコスト増はprojection2個分だけで小さい。

300iterの追加fine-tuneではfixed応答は改善せず、memoryも46/47・random19/20へ少し下がったため、現時点では`japanese_tokenkey2_seed1337.pt`を採用する。次の課題は、固定instruction応答とmemory copy能力を両立させるデータ比率と、より長いvalue・多fact容量である。

### attention後置memoryとread-only query

token-key memoryの後続実験として、value長・multi-fact・noise・memory配置・query時更新を系統立てて試した。

まず`test_japanese_responses.py`が`token_key`をmodelへ渡しておらず、fixed応答4/5は評価バグだったことが分かった。修正後はtoken-keyモデルでも5/5だった。

次にrandom novel valueの長さを1-3から1-8へ増やして学習すると、length4は0/5から5/5、length6/8も3/5まで改善した。つまり長さ4以降の失敗はアーキテクチャだけでなく、単なる学習分布外だった。

multi-factとnoiseを強化するため、multiでは最大4種類のfactを入れ全factにlossをかけ、noiseは0/1/2/4/8件に random化した。memory_dim=64、query read-onlyで、fixed 5/5、noise 5/5、scaling 42/49、median約1.7ms/charまで来た。ただしmultiは5/10にとどまり、新しいfactばかりを返す混線が残った。

そこでmemory blockをLite GQAの後ろへ移した。以前はmemory keyがconvだけのローカル文脈から作られ、kind語を十分に見られなかった。Attentionで系列全体を見てからmemory key/queryを作るようにした結果、大きく改善した。

最終`japanese_attmem64_seed1337.pt`:

| 指標 | 結果 |
|---|---|
| fixed日本語応答 | 5/5 exact |
| episodic memory 47cases | 47/47 exact |
| scaling 49cases | 45/49 exact |
| multi-fact | 9/10 |
| noise耐性 | 5/5 |
| schema generalization | 4/4 |
| random value長 | len1-4ほぼexact、len6 5/5、len8 3/5 |
| CPU生成速度 | median約1.64ms/char(query read-only) |

OpenAI互換APIで3factを順に書き込み、noiseを挟んで3件とも正しくrecallできることを確認した。ただし、通常の挨拶やackがmemoryに引っ張られ、`こんにちは`へ`あおです。`と返すなど、無関係なpersistent memoryが通常応答へ干渉する問題が明確になった。

所感: memory配置はかなり本質的だった。fast-weight memoryは「どこからkeyを作るか」で能力が大きく変わる。次の主課題はmemory容量というより、**今の質問に関係するmemoryだけを使う relevance gating**である。

### negative memory trainingによるrelevance制御

attention後置memoryではfact recallは強いが、persistent memoryがある状態で通常の挨拶をするとfactが混入し、interference testではmemory 9/10に対し通常応答は3/20だった。

そこで明示的なgateを追加する前に、negative例を入れたmeta-trainingを試した。方法は、randomな無関係factを1-3件persistent memoryへ書き込んだ状態で、通常の挨拶・定型応答を正しく返すようlossをかける。positiveなepisodic memory trainingとnegativeなdistractor instruction trainingを混ぜた。

結果、無関係memoryがある状態での通常応答は20/20 exactになり、memory recallも9/10を維持した。さらにscalingは46/49、episodic memory 47/47、fixed応答5/5だった。APIでも3件のfactを書き込み、挨拶2件を挟んで、食べ物・色・動物をほぼ正しくrecallできた。通常挨拶はmemory汚染しなかった。

残ったずれは小さい。例えばAPIでは`好きな食べ物は？`に`すしだけです。`と返り、exactな`すしです。`ではない。またscalingでlen8は3/5、multi-factは9/10である。

重要な知見は、relevance制御は必ずしも専用gateから始めなくても、negative memory trainingでかなり学べることだった。次の課題は、長いvalueのcopy、多fact混線1件、memory量がさらに増えた場合のrelevance維持である。

### bigram key・容量拡張・cache memoryの比較

negative trainingの後、7種類のcategory、最大7件のmulti-fact、1-7件のdistractor memory、長さ最大12のrandom valueを入れて容量実験を進めた。まずtoken keyに直前tokenも足すbigram keyを試した。パラメータは493kから506kへ増えたが、CPU速度は約2.1ms/charから約2.2ms/charと大きく変わらなかった。

bigram keyではscalingが48/49、multi-fact 10/10、memoryあり通常応答20/20、memory recall 10/10になった。現時点の最良モデルである。一方、`test_memory_capacity.py`のrandom 3文字valueを使う7カテゴリ容量評価では14/21にとどまり、容量が増えると3文字目のcopyや語尾が崩れる。`なです`のようにvalue自体へ`です`を含む場合は境界を誤りやすい。

memory_dimを64から128へ増やす実験は逆に悪かった。scaling 41/49、capacity 8/21、memory recall 7/10で、少なくとも同じ学習量では容量不足は単純な行列サイズでは解決しなかった。ボトルネックはmemoryの物理容量というより、key衝突・write選択・連鎖copyにあると考えられる。

次に、経験を行列へ圧縮せず、key-value episodic cacheへ追加し、learned null slotで無関係 queryを拒否するcache memoryを試した。アーキテクチャとしては魅力的だが、token+ngram key、hidden-only key、user-only write、fast-memory重み転移のどれでもmemory recallは0/49または0/10で、null slotまたは言語priorへ逃げた。診断ではqueryがfactの意味ではなく`ユーザー`や`応答`などの表層的なkeyへ強く一致していた。cacheはexact copyには向く一方、宣言文と質問文のように表現が変わるsemantic retrievalが難しいことが分かった。

また、memoryへ書き込む範囲を`ユーザー: ...`だけに限定するuser-only writeを試した。fast-weight memoryではscaling 48/49、interference memory 10/10、通常応答20/20を維持し、性能低下はなかった。応答文をmemoryへ入れない分だけnoiseは減るはずなので、server側もlatest user messageだけをpersistent memoryへ書く方針へ変更した。ただしassistant応答やsystem文脈をmemoryへ残さないため、長期的な経験学習としては不完全である。

現時点では`japanese_attmem64_userwrite_seed1337.pt`を実用側の最有力checkpointとする。残る中心課題は、semantic retrievalとexact copyを分離しつつ両立させることである。cache単独は失敗したが、fast-weight matrixがsemantic retrievalを担当し、cacheやbigram系がcopy連鎖を担当するhybridはまだ有望である。

### semantic/copy分離dual memoryとdelimiter補強

cache単独の失敗を受け、fast-weight memoryをcontext-key semantic memoryとtoken-bigram copy memoryの2系統へ分けるdual memoryを試した。random初期化ではmemoryへ逃げず学習できなかったが、bigram fast memoryからprojectionを転写した版ではscaling 46/49、multi 10/10、memory recall 10/10、通常応答20/20まで戻った。しかしcapacityは8/21、速度は約2.57ms/charで、bigram単体のcapacity 13-14/21・約2.2ms/charより悪かった。分離アーキテクチャは動くが、現時点では単一bigram memoryを超えない。

また、valueが`です`を含む境界問題へ3%だけdelimiter入りvalueを混ぜると、`なです`の1件は解決した。ただし通常valueでも語尾へ余計な`です`を足す副作用が出て、capacityは11/21に下がった。つまりこの問題はデータ追加だけでは不十分で、copy連鎖と応答終了の競合をアーキテクチャ側で抑える必要がある。

現行の実用checkpointは引き続き`japanese_attmem64_userwrite_seed1337.pt`で、user-only write評価でもepisodic memory 47/47 exactを確認した。dual memoryは負けたが、「random初期化の新memoryは curriculum か重み転写が必要」という重要な最適化知見を得た。

### greedy tokenizer実験

文字レベルのままでは生成1stepが1文字で遅いため、頻出n-gramを語彙へ追加するgreedy longest-match tokenizerを試した。語彙384でコーパスは2.81倍圧縮された。学習側はpromptとresponseを別々にtokenizeして loss maskをtoken index基準へ修正した。これは推論時のprompt encodingと生成token追加にも一致する。

1回目1500iterではfixed 5/5だがscaling 42/49、interference memory 9/10だった。さらに1500iter進めるとfixed 5/5、scaling 46/49、multi 10/10、noise 5/5、memoryあり通常応答20/20、memory recall 10/10まで改善した。char-level最良の48/49にはまだ届かないが、tokenizerありでもmemory能力はかなり保てる。

速度はbenchmark上約2.08ms/tokenでchar-level約2.1ms/charと大きく変わらなかった。promptは2.8倍圧縮される一方、語彙が134から384へ増えてoutput headのコストが増えたためと考えられる。次は語彙192-256での速度・精度平衡、および生成token数ベースではなく実文字数ベースの速度評価が必要である。

### greedy256 + acknowledgment trainingの現行最良モデル

語彙256のgreedy tokenizerへ追加学習し、さらにepisodic episodeの宣言部分を単発acknowledgment例として`single_examples`へ混ぜた。これはserverでfact宣言へ`はい。`と返せない問題を直すためである。

結果は現行最良になった。`japanese_greedy256_mem64_ack_seed1337.pt`でfixed 5/5、episodic memory 47/47、scaling 48/49、multi 10/10、noise 5/5、memoryあり通常応答20/20、ack 8/8、memory recall 10/10、capacity 14/21だった。char-level bestと同じscalingまで戻りつつ、生成は`すしです。`を3token/5文字で返せる。

速度はmedian約2.46ms/tokenだが、実文字数では約1.48ms/charで、char-levelの約2.19ms/charより約33%速い。OpenAI互換APIでもfact宣言へのack、挨拶、2件のmemory recallがすべて期待通りだった。

容量自体はまだ14/21で、`なです`のようなdelimiter込みvalueと、7件保持時の3文字copyが残課題である。ただしsemantic retrieval・relevance・ack・noise耐性は実用実験の最低ラインにかなり近づいた。

### trigram key、token-value、sparse copy memoryの比較

token+bigram keyにtrigram keyを追加した。追加projectionはzero initし、greedy256 acknowledgmentモデルから継続学習した。通常評価はfixed 5/5、episodic 47/47、scaling 48/49、memoryあり通常応答20/20、ack 8/8、memory recall 10/10を維持し、capacityは15/21となった。単独factのrandom value copyではlen8が15/20→19/20、len12が13/20→16/20まで改善したため、長いvalue copyには効果がある。速度は約1.53ms/charで、ack版1.48ms/charより少し遅いがchar-levelより速い。server smoke testでもack・挨拶・2件memory recallが成功したので現行server checkpointに採用した。

token-value projectionも試したが、v_proj出力norm約19-26に対しtoken-value寄与は約0.15-0.21しかなく、1000iterではほぼ使われなかった。評価もtrigramと同じかlen12で悪く、現時点では効果なしと判断した。

さらにone-hot sparse trigram/bigram copy memoryを分離channelとして試した。狙いはrandom value同士のdense key干渉を避けることだったが、学習lossが2.35程度に悪化し、scaling 24/49、len3以上0/5と失敗した。原因候補は、(1)最初の2-3tokenではwrite時とgeneration時のtrigram contextが一致しない、(2)sparse memoryがwrite時context付きhidden valueをそのまま返すためresponse時の表現とずれる、(3)dense semantic memoryとsparse copy memoryが同じerrorを共有して学習が不安定になることである。token-chain copyにはsparse keyだけでなく、context-independentなtoken valueとchannel別outputが必要そうだ。

### memory_dim96拡張

trigram memoryをzero-copy expansionで64→96次元へ拡張して継続学習した。scaling 48/49、episodic 47/47、memoryあり通常応答20/20、ack 8/8、memory recall 10/10、capacity 15/21とtrigram64と同じだった。単独len3 copyは19/20→20/20に改善したが、random 7件multiは16/21のままで、速度も約1.49ms/charと大きく変わらなかった。パラメータは約541k→573kに増えるため、現時点ではserver採用しない。容量不足というより、複数fact保持時のlinear memory干渉かcopy value表現が主ボトルネックと考えられる。

### dual sparse copy memory

semantic fast memoryとsparse bigram copy memoryを分け、copy valueをtoken embedding由来にしたdual sparse版を試した。単一channel sparse版よりは大幅に改善し、scaling 44/49、capacity 13/21だったが、trigram fast memoryの48/49・15/21には届かなかった。copyキーを直交化しても、semantic first-token retrievalとcopy channelの出力統合が別ボトルネックになっている。現時点ではtrigram fast memoryを最良のまま維持する。

### multi比率を上げた継続学習

episodic meta-training内でmulti modeの比率を25%→50%へ上げてtrigramモデルを継続学習した。公式評価はscaling 48/49、capacity 15/21、memoryあり通常応答20/20、ack 8/8、memory recall 10/10で変わらなかった。random 7件multiは16/21→17/21と小幅改善したが、残る失敗は3文字valueの中終端copyであり、学習比率だけではlinear memory干渉を解消できていない。

### random Fourier feature key

線形fast-weight memoryのcross-talkを減らすため、normalized dense keyを192次元random Fourier featureへ写像する実験をした。学習loss自体は0.13まで下がったが、scaling 0/49、capacity 4/21でmemory recallがほぼ全滅した。通常応答だけは残ったため、kernel化したkeyがwrite時とquery/generation時で一致せず、memoryを使わない方向へcollapseしたと考えられる。非線形keyだけでは解決できず、少なくとも同じtoken chainが厳密に一致する構造が必要である。

### dual sparse copy memoryの追加学習で容量改善

dual sparse copy memoryをさらに2段階継続学習した。1段階目ではscaling 46/49・capacity 17/21、2段階目の`japanese_greedy256_mem64_dualsparse3_seed1337.pt`でscaling 48/49・capacity 17/21となり、trigram fast memoryの精度を保ったまま7カテゴリ容量を15/21から改善した。fixed 5/5、episodic 47/47、memoryあり通常応答20/20、ack 8/8、memory recall 10/10も維持し、server smoke testでもfact宣言ack・挨拶・2件recallが成功した。

速度は測定ばらつきがあるが、再測定では約2.58ms/token・1.55ms/charで、trigram fast memoryと同程度、char-levelより速い。残るscaling失敗は`ああ`のような反復bigramの潰れで、sparse bigramだけでは繰り返し列を区別できないことが明確になった。次はbigramとtrigramを併用するmulti-scale sparse copy keyを試す。

### repeat augmentationとdelimiter再試行

反復valueを増やしたmeta-trainingでは、scaling 48/49・capacity 17/21・fixed 5/5・episodic 47/47・memoryあり通常応答20/20・ack 8/8・memory recall 10/10を維持した。重要なのは、capacity評価で`なです`を除く17件がすべて通り、失敗がdelimiterをvalueに含む同一ケースだけに集約されたことである。server smoke testも成功したので、`japanese_greedy256_mem64_repeat_seed1337.pt`を現行server checkpointにした。

bigram+trigramのmulti-scale sparse keyはscaling 47/49・capacity 17/21で、反復copyの主失敗を解決できなかった。これはtrigram不足だけでなく、write時とgeneration時で最初数tokenのcontextが一致しないboundary問題が主因と分かる。

delimiter込みvalueを20%で再学習すると、単独factの`なです`は解決した。しかしmulti後では残り、len8 copyが1件悪化してscaling 47/49となったため現行採用はしない。残課題は、(1) delimiter tokenを含むvalueのmulti干渉、(2) `ああ`のような即時反復のboundary copyである。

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

## 2025-12-04 repeat-key sparse memory breakthrough

### 背景
`ああ` のような即時反復では、exact-token bigram/unigram keyだけではwrite時とgeneration時の境界tokenが変わり、first/second `あ` を安定して区別できなかった。copy outputを増幅しても誤った次tokenが優位なままだった。

### 新アイデア
copy keyへ「現在tokenと1つ前が同じか」「現在tokenと2つ前が同じか」というrelational equality one-hot featureを追加した。exact token identityではなく、繰り返しという関係そのものをkeyに含める。relational featureの強さは `repeat_key_scale=0.5` に下げ、exact n-gram keyの容量を潰しすぎないようにした。

### 結果（`japanese_greedy256_mem64_repeatkey2_seed1337.pt`）
- scaling: **49/49 exact**
- length-1/2/3/4/6/8: 全て5/5
- multi: **10/10**
- noise: 5/5
- episodic: **47/47**
- fixed responses: **5/5**
- memoryあり通常応答: **20/20**
- acknowledgment: **8/8**
- memory recall: **10/10**
- capacity: 17/21
- CPU speed: 約1.667ms/char

容量はrepeat-augmented baselineと同じ17/21だが、random-copy scalingは48/49から49/49へ改善し、即時反復・長さ8・multiを全て同時に通した。残るcapacity失敗はdelimiter入りvalue `なです`だけ。

### 途中の負け筋
- unigram sparse key: scaling 43/49、capacity 13/21
- hybrid dense+sparse key: scaling 48/49、capacity 17/21だがrepeat/delimiterは改善せず
- copy output増幅1.5〜5: `ああど`を修正できず
- repeat key scale 1.0: repeat改善したがcapacityへ微小な副作用、scale 0.5で容量17/21へ復帰

### 所感
copy memoryでは「tokenそのもの」をkeyにするより、「token列の関係」をkeyにする方がwrite/generation境界で安定する。特に即時反復はrelational featureと相性が良い。次はrelational keyを保ったままdelimiter入りvalueだけを改善できるかを試す。

## 2025-12-04 confidence-gated sparse copy cacheでcapacity 21/21

### 背景
relational repeat keyでscaling 49/49になり、delimiter学習でcapacity 19/21まで改善したが、7カテゴリ同時保持では `なです` だけが残った。原因分析では、copy keyのexact token一致だけではwrite/generation境界と他fact内部の同じtokenを区別できないことが分かった。特に固定テストでは `ごなを` と `だなー` の内部 `な` が、food value先頭 `な` と衝突していた。

### 試した負け筋
- delimiter augment 0.35/0.6: 17/21→19/21まで改善したが、multi容量は残る
- copy_dim 32→48 / memory_dim 80: scaling 49/49だがcapacity 19/21のまま。値次元不足ではない
- dense hybrid context key: repeatが退行し、capacityも改善せず
- cumulative context embedding key: かえってprompt内 `な` への類似度を高め、改善せず
- token length key: boundaryと内部tokenを少し分けたが、fast-weight readoutの混合は残った

### 新アーキテクチャ
semantic retrievalは従来のfast-weight memoryに残し、exact copyだけをsparse key付きcacheへ分離した。

- key: sparse bigram + relational repeat feature + token-length feature
- value: token embedding由来のcopy vector
- retrieval: cache keyとのsoftmax attention。線形fast-weight readoutのように全entryを混合しない
- selective write: copy側theta gateが低いscaffold遷移をcacheへ入れない。`write_gate > 0.5` でvalid化
- recency replacement: 似たkeyの古いvalueを弱める
- confidence gate: copy cache attentionのconfidenceが高い間はsemantic memory出力を抑える

最後のconfidence gateが重要だった。cache自体でcopy干渉が減っても、semantic fast memory側の混合noiseがcopy開始後の次tokenを壊していた。copy confidenceが高い時だけsemanticを抑えると、first token retrievalはsemantic、continuation copyはcacheという分業ができた。

### 結果（`japanese_greedy256_mem64_copycachegate2_seed1337.pt`）
- scaling: **49/49**
- capacity: **21/21**
- episodic: **47/47**
- multi: **10/10**
- noise: **5/5**
- fixed responses: **5/5**
- memoryあり通常応答: **20/20**
- acknowledgment: **8/8**
- memory recall: **10/10**
- CPU速度: 約2.669ms/char

OpenAI互換serverでも `なです`,`ごなを`,`ハちり`,`だなー`,`ムモを` を順に書いた後、挨拶を挟んでfood/hobby両方を正確にrecallできた。

### 所感
これはfast-weight memoryの代替ではなく、**semantic fast weight + symbolic copy cacheの分業**という方向になった。厳密な文字列copyを1つの線形associative memoryへ押し込むより、cacheで少数entryをsharpに参照する方がCPU小規模モデルでは確実だった。一方、cacheは逐次参照コストがあり、現状はfast-weight版約1.67ms/charより遅い約2.67ms/char。次の課題はcache参照・逐token Python loop・全prefix再計算を減らして速度を戻すこと。

### 注意
capacity 21/21はfixed seedの合成7カテゴリ評価であり、長期persistent memory・多数fact・自然文では未検証。特にcache replacement、rewrite、忘却、HermesAgentの長い会話では別の干渉が出る可能性がある。

### speed追記（read-only memory retrieval vector化）
copy cacheを実装した直後はcache参照が逐次loop内で行われ、生成速度は約2.67ms/charまで低下した。ただしquery/generation時は`update=False`でmemory stateが固定なので、memory参照だけなら時系列loopは不要だった。semantic memory・copy cacheともに全位置を一度の`torch.bmm`/softmaxで計算するfast pathを追加し、cache key/valueの無駄な連結も除いた。

結果、scaling 49/49・capacity 21/21を維持したまま、5回中央値で約1.77ms/char（2.95ms/token）まで改善した。初回のfast-weight only約1.67ms/charとほぼ同じ水準に戻った。

## 2025-12-04 random-kind memory stressとattention-conditioned copy key

固定カテゴリだけでなく、ランダムな2〜4文字の未知kind名を使うmemory stress testを追加した。従来のcopycachegate2は自然文writeで76件中1件、canonical QA形式writeでも13件だけで、固定schema benchmarkの21/21が未知kindへそのまま一般化しないことが分かった。5件まではcanonical writeで全通過するため、write時とquery/generation時のkey分布ずれが1つ目の原因。10件以上で急落するため、局所bigram keyの衝突とcache上限256件が2つ目の原因。

そこでcopy cache keyへ、Lite GQA後のhidden stateを投影したcontext成分をzero-initで追加し、未知kindを70%混ぜてmeta-trainingしたhidden-key版を試した。結果、自然文writeのrandom-kind memoryは13/76→29/76へ改善。canonical write + max_copy_entries=1024では40/76、特に1/5/10件では全通過、20件では10/20まで改善した。標準benchmarkもscaling 48/49、capacity 20/21、episodic 47/47を維持し、速度は約1.42ms/charだった。

一方、fixed responsesは5/5→3/5へ退行し、通常応答が一文目で止まる例が出た。hidden context keyは未知kind memoryを大きく改善するが、通常応答時のfalse positive copy retrievalを抑えるtraining/designがまだ必要。現行server checkpointは安定したcopycachegate2のままとする。

### hidden-key instruction再調整とcanonical memory write

hidden-key版はfixed応答3/5へ退行したが、episodic比率を0.5→0.3へ下げて通常instructionを増やした`hiddenkeyinst`でfixed 5/5へ復帰した。同時にscaling 49/49、capacity 21/21を維持し、自然文writeのrandom-kind memoryは33/76、canonical write + cache上限1024では49/76まで改善した。特に1/5/10件は全通過、20件は14/20、40件は19/40。

server側では「好きなXはYです。」というユーザー発言を、memoryへ書く前に「好きなXは？→Yです。」というcanonical QA形式へ正規化するようにした。OpenAI互換server smokeでは、通常の食べ物memory、noise後recall、未知kind `あいう`→`メモ`のrecallが全て成功した。現行server checkpointは`japanese_greedy256_mem64_hiddenkeyinst_seed1337.pt`へ更新した。

### cache上限・write選択性の追加確認

cache上限を1024へ増やすとcanonical random-kind memoryは49/76まで改善したが、40件では19/40に留まる。write gate thresholdを0.7/0.9へ上げても結果は変わらず、現行checkpointではgateがほぼ飽和している可能性が高い。canonical writeの応答部分だけを`update_mask`で書き込むselective writeは48/76でほぼ同等だった。つまり現状の40件級失敗は単なるentry数ではなく、未知kind間のcopy-key衝突とretrieval混線が主因と考えられる。

長期memoryを440 entriesまで増やした探索的server計測では生成速度が約4ms/charまで低下した。容量だけでなく、cache参照を疎index化するか、無関係entryを書かないconsolidation policyが必要。

### hidden-key長期学習でrandom-kind memory改善

`hiddenkeyinst`から未知kind比率0.8・2000iterで追加学習した`hiddenkeylong`では、fixed 5/5、scaling 49/49、capacity 21/21を維持しつつ、自然文writeのrandom-kind memoryが33/76→42/76、canonical write+e1024が49/76→53/76へ改善した。20件まではcanonicalで18/20まで届いたが、40件では19/40に留まる。

server checkpointを`hiddenkeylong`へ更新し、通常fact・noise後recall・未知kind `あいう`→`メモ`のrecallをOpenAI互換APIで再確認した。残る中心課題は40件級のcopy-key衝突と、entry増加時のcache参照コスト。

### canonical write自体のmeta-trainingは逆効果

serverのcanonical writeに合わせ、episodic write自体を70%canonical QA形式へ変えて1500iter学習した。fixed応答は5/5を維持したが、canonical random-kind memoryは53/76→46/76、自然文writeは42/76→16/76へ悪化した。canonical形式をwrite時に使うことは有効でも、その形式へ過剰適合すると自然文との橋渡しや未知kind一般化が弱まる。現行bestは`hiddenkeylong`のまま。

## 2025-12-04 replacement suppression緩和でrandom-kind capacity 74/76

copy cacheの類似entry suppression `0.9 * similarity^8`が、独立したfact同士の局所key衝突まで古いvalueを消していた主因だった。強度を0.2へ下げると、canonical random-kind memoryは53/76→**74/76**、40件でも**38/40**まで大幅改善した。0.0では75/76だがrewriteが5/10へ悪化し、0.2ではrewrite 9/10を維持できた。0.9はrewrite 10/10だがcapacityを大きく損なう。

このため既定`copy_replace_strength`を0.2へ変更した。hiddenkeylong + strength0.2でscaling 49/49、capacity 21/21、episodic 47/47を維持。OpenAI互換serverでも寿司→想起→ラーメンへrewrite→想起、noise応答を確認した。残りの40件級2件失敗とentry増加時の参照コストが次課題。

### exact-duplicate cache compaction

40件canonical facts後のcacheを調べると、有効406 entries中73件が類似度0.999超の重複keyだった。そこでbatch size 1のwrite終了時に、無効entryと「後ろに同じkeyがある古いentry」を物理削除するcompactionを追加した。最新entryを残すためrewriteでは新しいvalueが残る。

結果、canonical random-kind memoryは74/76・40件38/40を維持し、rewrite stressは9/10→10/10へ改善。scaling 49/49、capacity 21/21、episodic 47/47も維持した。40件後のentriesは440→345へ減り、長期memory生成速度は探索計測で約4.0ms/char→約2.98ms/charまで改善した。compaction自体はwrite時O(entries^2)なので、さらに長期化するならhash/index化が必要。

### value-only writeは失敗

cache entriesを減らすため、canonical writeの応答suffix `です。◆`を省き、value部分だけを書く selective writeを試した。しかしcanonical random-kind memoryは1/76へ崩壊した。suffix遷移は単なる重複ではなく、value終端と応答終了を制御する役割を持つ。削れるのはexact duplicateに限られる。

### replacement緩和を含めた再学習で自然文memoryも改善

`copy_replace_strength=0.2`を有効にしたまま、`hiddenkeylong`から未知kind比率0.8で1500iter再学習した`rs02train`が現行bestになった。canonical random-kind memoryは74/76・40件38/40を維持しつつ、自然文writeのrandom-kind memoryも42/76→61/76へ大きく改善した。fixed 5/5、scaling 49/49、capacity 21/21、episodic 47/47も維持。

server checkpointを`rs02train`へ更新し、寿司→ラーメンrewriteと未知kind `あいう`→`メモ`のrecallをOpenAI互換APIで確認した。評価時のcache compactionとも整合している。残る40件級2件と自然文40件14件の失敗は、first-token contextとcontinuation keyの混線をさらに分ける必要がある。

### 100件スケール診断

`rs02train` + compaction + replacement0.2でcanonical random-kindを100件まで拡張すると59/100だった。同じrunでは20件18/20、40件39/40なので、40件まではほぼ保持できるが100件ではhidden context keyの識別容量・衝突が限界になる。entry上限1024には未到達のため、単なる cache size ではなくkey設計が bottleneck。

## 2025-12-04 learned split-key scoringで scaling 49/49と100件70%級を両立

hidden key 64次元への追加学習は100件45/100へ悪化し、token長によるhand-craftedなfirst/continuation分離も100件39/100と失敗した。そこで、copy cache scoreをsparse scoreとhidden context scoreへ分離し、hidden側だけをhidden stateから学習するsigmoid gate `context_beta`で重み付けするsplit-key scoringを試した。write側predictionではkey位置`t-1`のgateを使う。

`splitkey`はfixed 5/5、scaling **49/49**、capacity **21/21**、episodic **47/47**を維持しつつ、canonical random-kindで20/20、39/40、100件69/100、自然文writeでも62/76になった。速度は約1.46ms/char。OpenAI互換serverでも寿司→ラーメンrewriteと未知kind `あいう`→`メモ` recallを確認した。現行best/server checkpointは`japanese_greedy256_mem64_splitkey_seed1337.pt`。

### replacement suppression撤廃で100件95/100

100件の失敗位置を見ると後半factほど成功し、前半factほど失敗していた。entry上限1024未満なのでevictionではなく、類似keyへのreplacement suppressionが古いvalueを徐々に削っていた可能性が高い。そこでexact-duplicate compactionがrewriteを処理する前提で`copy_replace_strength`を0にした。

結果、canonical random-kind 100件は69/100→**95/100**、rewrite stressは**10/10**、自然文writeも62/76→65/76へ改善した。scaling 49/49、capacity 21/21、episodic 47/47も維持。つまり「重複keyは最新へcompactし、非同一keyは消さない」が正しい分離だった。既定値を0へ変更した。

### hidden key 96次元は逆効果

replacement撤廃後のdefaultでhidden context keyを64→96次元へ増やして1500iter追加学習した。結果、canonical 100件は77/100、scaling 48/49、episodic 45/47へ悪化。natural64/76は維持したが、splitkey(64次元)+rs0のcanonical95/100・scaling49/49・episodic47/47を下回るため不採用。hidden keyの次元増加はkey collisionを減らす一方で学習済み表現を乱すと考えられる。

server側も`copy_replace_strength` default 0で寿司→ラーメンrewrite、未知kind `あいう`→`メモ` recallを再確認済み。

### hidden betaスケール2.0でcanonical 100件99/100・natural 40件40/40

100件stateを1回構築し、query時の`hidden_beta_scale`だけを変えてsweepしたところ、sparse-only(β0)は12/100、β1で95/100、β2で99/100、β4で100/100。hidden context keyがfact選択の主信号で、学習時のβは過小評価されていたことが分かった。

全評価で比較:

| 指標 | β1 | β2 | β4 |
|---|---|---|---|
| canonical 100件 | 95 | 99 | 100 |
| natural 76件 | 65 | 74 | 75 |
| scaling 49 | 49 | 49 | 48 |
| capacity 21 | 21 | 21 | 21 |
| episodic 47 | 47 | 47 | 46 |

β4は大規模fact retrievalで最高だが、sparse key依存のexact copyとepisodicを1件ずつ落とす。β2はcanonical99/100・natural74/76(40件では40/40)かつscaling 49/49・capacity 21/21・episodic 47/47・fixed 5/5・rewrite 10/10・memory存在下の通常応答20/20を全て維持したため、defaultを**2.0**に採用した。serverでも寿司→ラーメンrewrite、未知kind `あいう`→`メモ` recall、挨拶の無汚染を確認。

注目点: これは推論時のretrieval重み付けだけの変更で、再学習なしに自然文writeが65→74/76まで改善した。naturalとcanonicalのgapはほぼ解消したと言える。

### 表現多様化: 表面形式一般化は完全解決するが容量とトレードオフ

Issue #3で特定した「write/queryの表面形式にretrievalが結合している」問題に対し、episodic学習にwrite変種(`私の好きなXはYです。`/`XはYが好きです。`)とquery変種(`Xは何が好きですか？`/`好きなXを教えて`)をVARIETY_RATIO=0.5で混ぜて1500iter追加学習した。

結果、passage QAの全12 write×query組合せが**10/10**になり表面形式一般化は完全に解決。control(memoryなし)は0/10のままなのでparametric暗記ではなくmemory参照の一般化である。in-context提示も0/10のまま。

しかしcanonical 100件capacityが99/100→**33/100**へ大幅退行(β4でも53/100止まり)。scaling 48/49(-1)、capacity 21/21・episodic 47/47は維持。表面形式への不変性を獲得する過程でhidden keyの個別fact識別精度が犠牲になったと解釈し、3000iterの長期追加学習で両立できるか検証中。

教訓: 一般化と容量は同じhidden key容量を奪い合う。両立にはkey次元の拡大か、invarianceとdiscriminationを分離する機構が必要かもしれない。

### 表現多様化3000iterとβ tradeoffの frontier

VARIETY_RATIO=0.5で3000iter学習したvarietylongは、canonical 100件が33→62/100まで回復し、passage QA表面形式一般化は12組合せ中11が満点を維持した。さらにβを上げるとcanonicalは2.0で62、4.0で88、**8.0で99/100**まで回復する。

しかしβ8では副作用が出る: scaling 47/49(-2)、episodic 46/47(-1)、ack応答4/8(-4)。hidden keyを強くしすぎるとsparse key依存のexact copy系が壊れる。splitkey@β2はscaling 49/49とcanonical 99/100を両立できたのに対し、varietylongのhidden keyは表面不変性と引き換えに識別精度が落ち、βを上げてもcopy系との両立ができない。

** frontier の整理**:

| モデル | canonical100 | 表面一般化 | scaling | 備考 |
|---|---|---|---|---|
| splitkey@β2 | 99/100 | ほぼなし | 49/49 | server現行 |
| varietylong@β2 | 62/100 | ほぼ完全 | 48/49 | バランス型 |
| varietylong@β8 | 99/100 | ほぼ完全 | 47/49 | copy系とackが劣化 |

表面不変性と個別識別性が同じhidden key空間を奪い合っている。現在hidden key次元96+variety学習で両立できるか検証中。両立しない場合は、fact選択用keyとcopy用keyを明示的に分離するarchitecture changeが次の候補。

### crowd-adaptive βでfrontierを突破しvarietylongをserver採用

splitgen probe(first-tokenだけβ8)は74/100で失敗し、continuation copyもcrowded cacheではhidden keyに依存していることが判明。ならばと逆転の発想で、**cache混雑度に応じてβを動的化**(entries≦64でβ2、≧256でβ8へ線形補間)したところfrontierを突破した:

varietylong+crowd-β: canonical 100件 **99/100**、scaling **49/49**、capacity 21/21、episodic **47/47**、rewrite 10/10、natural 72/76。小さいcacheではsparse key優位・大きいcacheではhidden key優位という適応的retrievalになり、uniform βのtradeoffが消えた。hidden key次元96は効果なし(60/75/94@β2/4/8)だったため不採用。

server実用確認(canonical write経路): trained query・`食べ物は何が好きですか？`等のfreeform queryともnoise後も`寿司です。`と正答。splitkeyではfreeform queryは全滅だったため、server checkpointをvarietylongへ切替え。寿司→ラーメンrewrite・未知kind `あいう`→`メモ`・挨拶無汚染も確認。

残課題: ack応答がmemory混雑時に4/8へ低下(事実陈述をqueryと混同しfactを返してしまう)、`好きなXを教えて`系では回答形が時々崩れる、natural write直書きでは応答フォーマットが乱れることがある。いずれも実用(server canonicalize経路)では回避可能だが素の汎用性としては未解決。

### negative強化finetuneでack混線を解消しvarnegを最終採用

varietylongのack混線(4/8)は、crowd-βではなくvariety学習でcanonical write+ackの頻度が薄まったことが原因だった(splitkey+crowd-βはack 8/8を維持していた対照実験で確認)。NEGATIVE_RATIO 0.3→0.6で1500iter追加学習したvarnegは:

- interference: normal **20/20**・ack **8/8**・memory 10/10(混線解消)
- passage QA: 全12 write×query組合せ **6/6**(一般化維持)
- scaling 49/49・capacity 21/21・episodic 47/47
- canonical 100件: 93/100(99から微減)

server smokeでも寿司recall・freeform query・ラーメンrewrite・未知kind・挨拶無汚染を全て確認し、server checkpointをvarnegへ切替えた。現時点の最終bestモデル。

### 200件スケールではnegative強化のコストが残る

varnegのcanonical 200件は156/200で、splitkey@β2の193/200を下回った。β sweep(crowd off)では4.0で83、8.0で134、16.0で148——固定βではcrowd-adaptiveの156を超えられず、β校正の問題ではなくnegative強化finetune自体が大規模retrievalの鋭さを削っている。ack応答品質と超大規模memoryのtradeoffは残った。ただし実用のHermesAgent会話で100件を超えるfact保持が必要になるのはかなり先なので、server はvarnegのままとする。

なお副次発見として、crowd-adaptive(156)は固定βのどれ(83/134/148)よりも良く、混雑適応が独立に有効であることが確認できた。

### key凍結は逆効果——tradeoffはartifactでなく因果

Q16の仮説「negative学習がretrieval keyを鈍らせるなら、key射影(cz_key_proj/context_beta_proj)を凍結すれば両立できるはず」を検証。varietylongからvarnegと同じrecipeでFREEZE_KEY=1学習したvarnegfzは、ack **1/8**・canonical100 83/100・200件106/200と全面悪化。

解釈: ack混線の解消は「retrievalを抑制する学習」そのものがkey几何を変えることで達成されていた。つまりnegative耐性と識別鋭さのtradeoffは学習の副作用ではなく、**共有key上での抑制学習の因果的コスト**。凍結では抑制そのものが学べない。Q15の「fact選択keyとcopy/抑制系を分離するアーキテクチャ」が正しい方向である裏付けになった。

200件の因果ラダー: splitkey 193 → varietylong 172(varietyのコスト) → varneg 156(negativeのコスト) → varnegfz 106(凍結で抑制不可)。

### crowd-β rampを1024・天井16へ拡張して検証中

固定β sweepで200件はβ16(148)>β8(134)>β4(83)と単調だったため、crowd-βの天井をβ8→β16・rampを256→1024 entriesへ拡張。小cache(≦64 entries)はβ2のままなのでcopy系への副作用はないはず。

### crowd-β天井16でvarnegが全指標を制覇——Q16はほぼ解決

crowd-βをramp 1024 entries・天井β16へ拡張したところ、varnegが劇的に改善:

- canonical **200件 194/200**(156から+38、splitkeyの193も突破し過去最高)
- canonical **100件 98/100**
- interference: normal 20/20・ack 8/8・memory 10/10(維持)
- scaling 49/49・episodic 47/47・passage QA全12セル満点(維持)

つまりnegative強化の「コスト」は大規模cacheでのβ不足だったということ。混雑度に応じた適応的重み付けさえ正しければ、ack耐性・表面一般化・大規模retrieval鋭さは両立できる。Q16のtradeoffはほぼ解消したと言える。

興味深い残る謎: 固定β16では200件148止まりなのにcrowd-adaptiveでは194。query時だけでなくwrite時のretrieval状態も効いている可能性があり、メカニズムの解明は今後の課題。

### HermesAgent実地HTTPテストで対話context問題を発見・修正

実際にOpenAI互換APIをHTTPで multi-turn 会話したところ、module直結smokeでは全て成功していたrecallが壊滅した。原因を分離したところ2つ:

1. **multi-turn会話contextがretrievalを破壊する**。bare promptでは`寿司です。`と正答するmemory stateで、同じ質問でも会話履歴付きpromptだと`ばんです。`に劣化。このサイズのモデルは長い対話contextを処理できず、hidden key/attentionが訓練分布外に引っ張られる。そもそもこのアーキテクチャの思想は「経験はcontextではなくmemoryに置く」なので、server側でpromptを最新user発言のみにcompact化した。これはshortcutであり、本来は会話context付きで学習すべき。
2. **temperature 0.8 multinomial samplingがcopyを破壊**していた。temp≦0.01ではargmaxを使うよう修正。

修正後のHTTP会話テスト: 寿司recall・ラーメンrewrite後recall・未知kind `あいう`→`メモ`・挨拶無汚染が全てmulti-turn会話経由で成功。HermesAgent経路が初めて実際に通った。

残課題: fact陳述へのack応答が`パンです。`等のfact混線になる(実用のmemory動作には影響しないが見た目が悪い)、freeform queryが会話内では時々空応答になる、未学習の雑談には退化応答しか返せない。

## 2026-12-05: conversational prefix training — multi-turn robustness達成

### 目的
serverのsingle-turn shortcut(messages_to_promptが最新発言のみ使用)を本来解消するため、
会話履歴prefix付きでepisodic memory学習を行う。

### 実装
- PREFIX_RATIO=0.5: クエリ先頭にwrite-dialogueまたは無関係noise turn(0-3個)を前置
- 訓練prefixはデプロイ形式(◆なし)に統一。長すぎる場合は前方truncation(BLOCK_SIZE+1超過分を落とす)
- varnegから1500iter継続学習 → prefix checkpoint

### 結果(prefix model)
- noise前置きmulti-turn retrieval: 0/1/2/4/8全レベル10/10(random kind)
- write-turn-in-history(元の失敗シナリオ): 食べ物/寿司・あいう/メモは全noise levelで成功
  → 元の再現ケース(食べ物)は完全に修正された
- 標準スイートに退行なし: scaling 49/49, capacity 21/21, fixed 5/5, interference 20/20+8/8+10/10, passage QA全12セル満点
- server messages_to_promptを全履歴復元に変更。実HTTP会話で寿司recall/ラーメンrewrite/メモrecall成功

### 残課題
- 飲み物/お茶→おらです、動物/ねこ→ばこです: prefix無関係のcontinuation-copy失敗(varnegでもbareで同じ失敗)。
  trained categoryのhidden key混線で、variety学習のkey sharpness低下コストの一部。
- 長い履歴での応答surface品質(ack・未学習入力への応答)が劣化 → normal exampleにもprefix学習を適用(prefix2で検証中)

## 2026-12-05(2): prefix2 — normal exampleにも会話prefix学習

- write ack等のsingle exampleにもnoise prefixを前置学習(prefix ckptから1000iter)
- ベンチマーク退行なし: scaling 49/49, interference 20/20+8/8+10/10, multiturn全level 10/10
- 実HTTP全履歴会話: 記憶recall(寿司/メモ)成功、会話noise応答(元気/おはよう/ありがとう)は長い履歴でも正答に改善
- server checkpointをprefix2に更新

### 残課題(正直な評価)
- write ack生成は不安定: 推論時はfactをmemoryへ書いてからack生成するため、memory内のfactがack生成に干渉する
  学習時のwrite-ack exampleはmemory空の状態なので分布不一致。memory-aware ack学習が次の候補
- 長い履歴での continuation copy が時々1文字化ける(ラーメン→たーメン): small sample noiseか履歴長の影響かは未定量
- 飲み物/お茶・動物/ねこ等のtrained category continuation失敗はvarnegからの既存課題(prefix無関係)
- rewrite-recall自体は動く(ラーメン/メモ recall成功例あり)が、長履歴での安定性に改善余地

## 2026-12-05(3): write ack頑健性 — prefix3/4/5

### 経緯
- prefix2で全履歴会話のmemory recallは成功したがwrite ackが不安定だった
- prefix3: prefix turnにfact statementwrite turnを追加学習 → noise応答は改善するがackは依然失敗
- 根本原因特定: (1)句点なし`です`入力は学習分布外(訓練は全て`です。`) (2)さらに重要なのは、
  single_examplesのwrite-ack例はコーパスから静的に構築されるためvariety拡張が一切適用されていなかった
- prefix4: write varietyに句点なし形式追加(prefix4自体はack example非拡張のまま)
- prefix5: batch_examplesでwrite-ack exampleを動的にvariety拡張(augment_write_ack)

### 結果(prefix5)
- 句点なし`好きなXはYです`でもbareで`はい。`と正しくack(サーバcanonicalize不要に)
- multiturn全level 10/10維持、scaling 49/49、interference 20/20+8/8+10/10、passage QA全12セル満点
- 実HTTP全履歴会話9ターン**全て正解**: greeting/write ackはい/noise/recall寿司/rewrite ackはい/rewrite recallラーメン/novel write ackはい/novel recallメモ/closing
- serverにもcanonicalize保険を残置(無害)。server checkpoint=prefix5

### 学び
分布不一致のデバッグは「推論時入力のうち学習データに存在する形式か」をまず疑うべきだった。
句点1つで完全に分布外になる文字/短文モデルの脆さは本質課題として残る。

## 2026-12-05(4): prefix学習の200件スケールコスト

prefix5でcanonical random-kind: 100件98/100(維持)だが**200件152/200**(varnegは194/200)。
multi-turn頑健性と200件級retrieval鋭さに新たなfrontier。100件級では両立するが200件では
prefix学習によるkey sharpness低下が効く。variety frontier(Q15)と同族の問題と推測。
次の候補: prefix学習の比率低減・crowd beta ceiling再校正(200件時βをさらに上げる)・key分離の強化。
実用上100件以内ならprefix5は現行最良のまま。

## 2026-12-05(5): 200件frontierの分析 — β校正は無効、失敗は全てselection

prefix5の200件失敗48件を分析: **全てfirst-char誤りのselection失敗**(continuation copyは無関係)。
間違い応答は全て他entryの有効そうなcopy — 典型なkey衝突。
HIDDEN_BETA_SCALE=3/4・CROWD_FACTOR=16で200件を再測定したが**全て151-152/200で不変**。
retrieval重みの校正問題ではなく、hidden key自体の識別力がprefix学習で失われたと結論。

### 因果仮説(Q18)
prefix学習は「前置きcontextに不変な応答」を教える。しかしhidden keyはhidden stateから作られるため、
hidden stateをcontext不変にする学習はfact選択に必要なkey識別力を直接破壊する。
multi-turn頑健性(context不変性)とfact識別(context依存のkey)は隠れ状態表現レベルで競合する可能性。
もし本当なら、これは容量問題ではなく表現の競合で、key経路の分離設計が必要。

### 検証中
prefix6: varnegから単段階で全修正(prefix+write variety+ack拡張)をPREFIX_RATIO=0.35で2000iter。
連鎖学習(prefix2→3→4→5)は浸食を累積させた可能性があるため、新鮮な単段階でfrontier点を測る。

## 2026-12-05(6): wide multi学習 — 100件で初の100/100

### 経緯
- 200件frontier分析で、失敗は全てhidden keyのselection失敗と判明。β校正(β3/β4/crowd16)は無効(151-152で不変)、
  HIDDEN_BETA_SCALE=0では0/200 → selectionは100%hidden key依存。sparse keyはcopy専用
- 因果仮説: 学習時のmulti-factは2-7件までで、200件は純粋な外挿だった
- WIDE_MULTI実装: multi学習のconcurrent kindsを2-20へ拡張(novel kind名も動的生成)、query lossは8件cap
- prefix5から1000iter継続学習(wide checkpoint)

### 結果(wide)
- canonical random-kind **100件 100/100(初の満点)**、200件 154/200(prefix5の152から微増だがvarnegの194には遠い)
- multiturn全level 10/10、interference 20/20+8/8+10/10、scaling 49/49 — 退行なし
- 実HTTP全履歴会話8ターン全正解(ack/recall/rewrite/novel全て)
- server checkpointをwideに更新

### 考察
wide学習は100件級の識別を完全にしたが、200件の壁はほぼ不動。20件並列学習で154まで→
hidden key 64次元の表現容量自体が次のボトルネックと推測。key次元拡張か、
sparse key側にselectionを担わせる再設計(IDF的な重み付け)が必要と思われる。
なお単段階prefix学習(prefix6: varnegから直接)は88/141と連鎖学習より悪く、
小刻みな継続学習の方がkey構造を保つことが分かった。

## 2026-12-05(7): 200件frontierの真相 — key容量ではなくFIFO evictionだった【 breakthrough 】

### 検証の連鎖(全てnegative)
1. β再校正(HIDDEN_BETA_SCALE 3/4, CROWD_FACTOR 16): 151-152で完全に不変
2. softmax鋭鋭化(LOGIT_SCALE 24/48): 153で不変
3. wide40学習(40件並列): 155で不変、かつnormal応答14/20へ退行(不採用)
4. hidden key次元拡張32→96(重みtransplant対応): 154で不変

### 決定的発見
失敗46件が**全てwrite-order最初の46件**に集中し、後半154件は全て成功。
これはkey識別失敗ではなくentry喪失の pattern。原因は`max_copy_entries=1024`のFIFO eviction:
200件のfact writeは各複数positionのentryを生成し1024を超過すると最古entryから順に消える。
**MAX_COPY_ENTRIES=4096にするだけでwide modelはcanonical 200件で200/200満点**(hk96でも197/200)。
hidden keyは200件の識別に十分な能力を元々持っていた。Q18のfrontierは神経容量の問題ではなく
cache管理の問題だった。

### 採用
- arch_compareのデフォルトmax_copy_entriesを1024→4096へ変更
- 退行なし確認: multiturn全level 10/10、interference 20/20+8/8+10/10、scaling 49/49、passage QA全12セル満点
- 実HTTP全履歴会話8ターン全正解(recall/rewrite/novel全て)
- compactionが重複keyを積極的にdedupするため実運用のentry数は少なく、速度影響は軽微(32 entriesで10-11ms/query)

### 残る課題
- 真の長期運用ではentry数は増え続けるため、重要度ベースevictionの設計が将来課題
- wide40で観測されたnormal応答退行は混雑cacheでのnegative学習バランス問題として残る

## 2026-12-05(8): realword episodic学習 — 失敗、continuation copyは残課題

### 動機
お茶/ねこ/おにぎり等のreal word valueでcopy化け(おにぎり→おにばり等)。
teacher-forcing probeで判明: 失敗は位置3以降のcontinuation位置で局所的に発生し、
誤ったtokenはmemory内に存在すらしない(parametric priorがcopyを上回る)。
仮説「学習valueは全てrandom文字列で、real wordにはcopy抑制が効かない」を検証。

### 実験(rw)
REAL_WORDS(寿司/お茶/おにぎり等30語)をvalueに30%で混ぜてwideから1000iter継続学習。
結果: 200件200/200・interference満点は維持したがreal word copyは**改善せず**、
むしろvalue中に改行tokenを挟む新たな劣化(おにぎり→おに
り)が出現。不採用。

### 考察
continuation copy失敗は分布問題ではなく、copy機構自体の位置3以降の弱さ+parametric priorとの競合が本質らしい。
scaling test(random値len8まで)は通るのにreal wordで失敗するのは、real wordでのみ
parametric priorが強くcopy信号を上回るためと推測。copy出力の信頼度を増幅するdecode側の工夫か、
copy chainの architectual 強化が必要。server sideでmemory内容からvalueを検証/強制する応用側の回避策もあり得る。

### 実運用計測(hermes server、20 facts連続write)
- write latency平均0.04s、entry数はfactあたり約9で線形増加(20 facts→180 entries)
- fact 0/1/5は完璧にrecall(早期factも生きている)、速度劣化なし
- cap4096は約450 facts相当 — 実用では当分十分だが長期ではQ19の重要度evictionが必要

## 2026-12-05(9): 速度計測とcopy解析の追加negative

- copy_output_scale増幅(2/4/8x)でもrealword copyは改善せず。null keyが勝つ=copyが不着であり増幅では解決しないと判明
- canonical writeではcache entry数はfact数に依らず約32に安定(compactionが強力にdedup)、
  400 factsでもquery応答約10msと速度はスケールに無関係 — CPU実用性はentry増加面でも問題なし
- ただしserver実運用(自然文write混在)では20facts→180entriesと増え方が異なる。write形式でentry生成が大きく変わる
- eviction仮説の詳細なwrite path機構(なぜcap1024で早期factが消えるかの正確な連鎖)は未解明のまま。
  結果(200/200達成)は再現しているが機構理解は今後の課題

## 2026-12-05(10): continuation copy「失敗」の真因 — vocab Coverage問題【最重要発見】

### 発見
おにぎりのtokenize結果: `お`,`に`,`
`,`り` — **ぎが改行tokenに化けていた**。
encodeのfallbackは未収録charを`
`に写像する。vocab(256)を調べると**ね・ぎ・も・茶・ひ・ふ・み・や等の基本的なひらがなですら欠損**。
原因はtokenizerではなく corpus:input.txtの合成instructionデータ自体がunique char 134種しか持たず、
ね/ぎ/も/茶の出現数はゼロ。episodic学習のvalueも`ch in stoi`でfilterされるため、
欠損charは学習にも入力にも一度も現れない。

### これで説明がつく全ての過去の謎
- 「お茶→おば」「ねこ→きこ」「おにぎり→おにばり」: 茶/ね/ぎが表現不能なだけ。位置3仮説は偶然の相関だった
- scaling testがlen8でも通る理由: test value charsが`ch in stoi`でfilter済み(語彙内のみで評価していた)
- realword episodic学習(rw)が改行artifactを出した理由: real word中の欠損charが文字通り改行tokenとして学習された
- 寿司/ラーメン/メモが動く理由: それらはたまたまvocabに収録されていた
- copy増幅・realword学習・位置解析など全ての失敗したcopy仮説

### 対応方針
corpusを全かな+主要漢字を含むよう拡張し、tokenizerを再構築、モデル lineageを再学習する必要がある。
単一charは必ずvocabに入る保証をつける。評価の`ch in stoi`filterはcoverage問題を隠蔽していたため、
今後はfilterに頼らない評価も併記すべき。

## 11. greedy384語彙修正とchained transplant学習(2025-12-05夜)

語彙欠損(ね/ぎ/も等が改行トークン化)の修正として、かな全網羅コーパス+greedy384語彙で再構築。

**重要な negative result**: 384語彙でゼロから3000iter学習したv2は、scaling 47/49・interference満点なのに canonical manyfacts 10/76・multiturn 0/10に壊滅。copy-cacheのkey構造は単段階学習では形成されない( prefix6で見た連鎖学習の法則の再確認)。

**解決**: INIT_CHECKPOINT transplant(256→384語彙へ embedding/head/copy_null_keyを引き継ぎ)で連鎖学習したv3(2000iter)は全指標を回復:
- canonical random-kind **100件100/100・200件200/200**(greedy256最良モデルと完全互角)
- multiturn全level 10/10・scaling **49/49**・capacity 21/21・interference 19/20+8/8+10/10
- server採用済み。XAMPP CGI経由で「好きな食べ物はおにぎりです。」→noise→「おにぎりです。」を確認(旧モデルではおにぎりは表現不可能だった)

**実語コピーの現状(test_realword_copy.py)**: 2/10 exactだが内訳が重要——おにぎり・さくらは完璧にコピーでき、失敗はほぼ全て「2文字目以降は正しくコピーできるが1文字目の選択を間違える」パターン(ねこ→よこ、ゆき→まき)。旧来の「3文字目以降のcopy不着」とは質が逆転した。原因仮説: 新かな(ね/ぎ/も等)は語彙にはあるがコーパス拡張分でしか出現せずembedding/keyがundertrainedで、first-token selectionの識別が弱い。対策候補: 拡張エピソードの増量か追加学習。

**XAMPP CGI環境**: cgi-bin/memory_chat.py(自動バックエンド起動+中継)とdocs/xampp-setup.mdを追加。XAMPP Apache経由のOpenAI互換APIとして実動作確認済み。

## 12. v4: 実語コピー完全達成(2025-12-05深夜)

v3の残課題「1文字目選択ミス」の原因は、episodic学習のVALUE_CHARSがね/ぎ/ひ/ふ/み/ゆ/も等を含んでいなかったことだった(語彙にはあってもvalue分布に出ない=copy学習信号ゼロ)。VALUE_CHARS_FULL=1で全かな・カナをvalue分布に入れ、v3から1500iter連鎖fine-tuneしたv4の結果:

- **test_realword_copy 10/10 PERFECT**(ねこ・おにぎり・ひつじ・ゆき・かめ等すべて正確コピー)
- canonical random-kind **100件100/100・200件198/200**
- scaling **49/49**・multiturn全level 10/10・capacity 21/21(別実施)・interference **20/20+8/8+10/10 全満点**
- server採用。XAMPP CGI経由で ねこ+おにぎりの2件保持・noise後両方正確recall・write ack全て正解

語彙欠損問題(Q20)はこれで実質解決。教訓の連鎖: newline artifact → 語彙欠損発見 → かな網羅コーパス → 語彙再構築 → 単段階学習失敗 → transplant連鎖学習で復帰 → value分布の偏り修正で完全化。**「文字が語彙にある」だけでは不十分で、学習信号の分布に載っている必要がある**。

残課題: 漢字は依然語彙外(寿司等はたまたま入っているのみ)。byte-level fallbackか漢字対応は長期課題。

## 13. byte-level fallbackで漢字を開放(2025-12-06)

**設計**: 語彙未収録の文字はUTF-8バイト列へ分解(latin-1文字として128トークン追加、語彙384→512)。byte tokensは語彙末尾に配置しfirst-384のindex整列を維持——transplant連鎖学習がそのまま使えた。kanji episodesはコーパスに入れず学習時生成(vocab singles化を防ぐため)。KANJI_RATIO=0.3でランダムCJK漢字を episodic valueに混ぜ、byte列のcopyを学習。

**v5結果**:
- test_kanji_copy **7/10**——富士山・葡萄・蜜柑・桜・鍋・苺・龍など語彙外漢字を正確コピー
- 既存指標は完全無退行: realword 10/10・scaling 49/49・multiturn全level 10/10・interference全満点・canonical 100件99/100
- server実動作: 「好きな果物は葡萄です。」→noise→「葡萄です。」をcgi経由で確認。**開語彙の日本語memoryが成立**

**残課題**: 失敗3件はいずれも語彙入り漢字single(犬・東京・猫)のfirst-token選択ミス——byte列copyは学習されたがin-vocab漢字はepisodic valueに出ないため選択が弱い。混合表現(語彙内/外の漢字が同一語に混在)もcopy continuationを困難にする。対策候補: in-vocab漢字もepisodic value分布に混ぜる、あるいは漢字は常にbyte化する一貫表現。

## 14. v6: 漢字コピー満点(2025-12-06)

v5の残課題(語彙入り漢字singleの選択ミス)は、KANJI episodesにin-vocab漢字を50%混ぜた連鎖学習で解消:
- **test_kanji_copy 10/10 PERFECT**(熊猫・犬・東京・富士山・葡萄等すべて正確——混合表現の熊猫も通過)
- realword 10/10・scaling 49/49・multiturn全level 10/10・interference全満点を維持
- canonical 100件93/100(v5の99から微減。漢字学習に容量を譲った形。実用上は許容範囲)
- server実動作: 富士山+熊猫の2件をnoise挟んで両方正確recall、write ack全て正解

これで「最低限の日本語性能」の核心——**任意のかな・カナ・漢字を経験から覚えて想起できる**——が成立した。byte-level fallbackにより語彙は事実上開放されている。

## 15. wiki事前学習の統合実験——trade-off確認(2025-12-06)

random日本語Wikipedia記事intro 86KBを収集(fetch_wiki_corpus.py)し、WIKI_RATIO=0.3のLM loss分岐を追加してv6から連鎖学習(v7)。

**結果はtrade-off**:
- fluency: 「猫について教えて」で初めて非定型のwiki的テキスト(朝鮮語〜等)が出たが反復・破綻が多く実用ではない。首都・天気質問は依然定型エコー
- **コスト**: kanji copy 10→6、realword 10→8に退行(scaling/multiturn/interferenceは無退行)
- 原因仮説: byte-level wiki LM学習が「バイトをparametricに予測する」回路を強化し、copy機構によるverbatimコピーと競合した。parametric memory vs episodic memoryの古典的干渉

**判断**: v7は不採用(serverはv6のまま)。573k paramsにparametric知識を詰め込む路線は容量上限が本質的に低く、このアーキテクチャの thesis(知識はmemoryに置く)とも逸脱する。wiki規模を増やしても根本解決にならない可能性が高い。

**次の更有力な方向**: wikiテキストをparametric学習するのでなくmemoryコンテンツとして扱う(RAG的運用)——コアアーキテクチャの実用テストにもなる。Q20に記録。

## 16. generic schema学習(v8)—— retrievalは一般化するが干渉(2025-12-06)

「好きなXはYです」以外の自然な陳述「XはYです。」→「Xとは？」で想起できるか、GENERIC_RATIO=0.3で連鎖学習(v8)。

**重要な発見**: retrievalは既にschemaを超えて一般化している。学習前のv6でさえ「東京は何ですか？」に対しvalue「日本の首都」のcopyが部分的に出ていた。v8ではほぼ全例でvalueが正確にretrievalされるようになった。

**しかし不採用**:
- copy continuation/terminationが崩れる(valueの後にゴミやrepetitionが続きexactにならない)
- realword 10→5、canonical 100件93→75に退行。schema競合と学習容量の contention
- scaling/multiturn/interference/漢字copy(9/10)は維持

**示唆**: retrieval keyはschema-generalだが、copy fidelityはschema毎の容量を食う。方向は正しいが、現行容量・学習予算では両立しない。大きめモデルか、schema統一(server側canonicalizeを拡張してgeneric文を好きなschemaに変換する方が安いかもしれない)。serverはv6のまま。Q21に追記。

## 17. generic知識recallをゼロ学習で実現(2025-12-06)

Q22の選択肢(b)——server側canonicalize——が完全に成功。v8の学習実験は不採用だったが、retrievalがschema-generalというv8の発見を活かし、server側で「XはYです。」を学習済みschema「好きなXはYです」へ変換してmemoryへ書き、query「Xとは？」「Xは何ですか？」を「好きなXは？」へ変換するだけで:

- **「東京は日本の首都です。」→noise→「東京とは？」→「日本の首都です。」** をcgi経由で確認。variant「東京は何ですか？」も正解
- 学習不要・v6モデルそのまま。**任意のkey-value的知識を自然な日本語で書き込み・想起できる**ようになった
- memory機構はsemanticsを持たないので「好きな」schemaへの変換は机械的なkey構造の利用に過ぎない——研究方針「知識はparametricでなくmemoryに置く」の実用的証明

制限: Xは15文字以内の単語的な名前に限る、一文一factの単純な陳述のみ。長文passageのmemory化は別途設計が必要。

## 18. 数字対応と複合文memory(2025-12-06)

「人口は約1400万人です」が化けた原因は数字が語彙になかったこと。ASCII printableを語彙3層目に追加(640語彙、BASE_META pinningでfirst-512整列を保証——merge数変化でsort順が崩れる問題の根本対策)し、VALUE_CHARSに数字を混ぜて連鎖学習(v7digit)。

- 全既存指標無退行: kanji 10/10・realword 10/10・scaling 49/49・multiturn満点・interference満点・canonical 91/100
- **複合文memory実証**: 「東京は日本の首都で、人口は約1400万人です。」の1文から2factが抽出・記憶され、「東京とは？」→「日本の首都です。」「人口は何ですか？」→「約1400万人です。」両方正解(数字も正確)
- server採用。ユーザーの自然な複合文からのfact抽出が動く

## 19. 実用ストレスと経験蓄積の劣化観測(2025-12-06)

30turn混合会話(5fact+noise交互)のserver統合テストで9/10。失敗した東京recallは短いcontextでは成功するため、**長い履歴がcopy continuationを劣化させる**ことを確認。さらに1日分のテスト書き込みが蓄積したmemoryでは、noise zeroでも寿司recallが失敗——**経験蓄積そのものがmemoryを劣化させる**兆候。これは「動作させるたびに経験を学習する」ビジョンの核心課題としてQ23に記録。次の最優先研究対象。

## 20. write-echo干渉の特定とserver側解消(2025-12-06)

Q23の再現条件を特定: **fact write turnが会話contextに残っていると1文字目選択が失敗する**(fresh queryのみなら正解、write echoありだと寿司→リ司)。eval suiteがpassしていたのはevalがwrite文をcontextに含めないためだった。server側で「後続のuser発言がある過去のfact write turn(+そのack)をpromptから除去」する修正で解消——factはmemoryにあるのだからcontextに要らない、というthesisにも一致。修正後はwrite echo条件でも寿司recall成功。

残課題: 30turn stressで東京→日本の首都のみ失敗。出力に両方のvalueの断片(日本語/い山)が混ざるため、**値が類似する複数fact(日本の首都/日本一高い山)間のcopy干渉**と見られる。Q23に記録。

## 21. selective writeで干渉を部分改善(2025-12-06)

noise write仮説の検証: fact形以外(query・挨拶等)をmemoryに書かないSELECTIVE_WRITEで、stress 8/10だが**失敗がgarbageからnear-missに改善**(日本語首都です。——value日本の首都の1字置換)。noise writeは確かに干渉源だった。残る混線は日本の首都/日本一高い山のような接頭共有value対のbyte-level copy干渉で、これはアーキテクチャレベルの課題(Q23の核心)。SELECTIVE_WRITE=1を既定で採用。

## 22. value copy混線の構造的原因を特定(2025-12-06)

β4でも出力が完全に不変 → fact選択(first-token)は正しく、**copy continuationが混線**していると確定。メカニズム: 日本の首都と日本一高い山は接頭「日本」を共有する。位置3のトークンをcopyする際、keyは先行トークン列(日本)から作られるが**両factで同一**——n-gram keyは構造的に区別不可能。fact識別情報を持てるのはhidden keyのみだが、continuation位置でのhidden keyの識別力が不足。

結論: **shared-prefix valueに対するcopy continuation混線は、keyが局所n-gramのみに依存するアーキテクチャの本質的限界**。解決方向:
1. hard-negative episodic学習(接頭共有value対を学習データに混入し、hidden keyに識別を強制する)——次期学習runの第一候補
2. continuation keyにepisode起点からの相対位置やfact識別子を埋め込むアーキテクチャ改修——bigger work

これはQ23の最終的な核心であり、continual memory研究として最も面白い残課題。

## 23. hard-negative episodic学習——negative result(2025-12-06)

接頭共有value対をmulti episode内に混入するHARD_NEG学習を実装・検証。結果は不採用:

- HARD_NEG_RATIO=0.4 + 早期returnでvalue分布を置換した初版: scaling 49→44に大幅退行(hard-negが他のvalue分布(kanji/realword/長さvariety)を枯渇させた設計ミス)
- 修正版(cascadeに統合、ratio 0.1): kanji 10/10・realword 10/10を維持、scaling 46/49(-3)。かなhard-neg pair(さくらんぼ/さくらもち)は改善したが、**肝心の漢字pair(日本の首都/日本一高い山)は両方とも失敗に転落**——baseline(5/6)より悪い4/6
- 考察: かなのみのhard-neg学習はhidden key識別を「かなvalue同士」に特化させ、byte-level漢字valueの識別をむしろ悪化させた可能性。また識別強化自体がrandom string copy fidelityを削るtrade-offも観測(scaling -3)
- 教訓: hard-neg転移はvalue表現の粒度(かなトークン vs byte列)をまたがない。次に試すならbyte-level漢字prefix共有pairを直接学習データに入れることだが、trade-offの構造(scaling -3)を見ると根治にはkey設計の変更(continuation keyへのfact binding)が要る可能性が高い

server checkpointはv7digitに維持。

## 24. byte-level漢字hard-neg学習——機構は学習可能だが干渉が移動(2025-12-06)

かな+漢字両方の接頭共有pairを混入したhardneg3: **漢字pair(日本の首都/日本一高い山)は修正成功**——byte-level hard-neg学習は直接効く。しかしかなpairがretrieval混線に転落(かきく→さくらんぼ=完全に別factのvalue)。net 4/6で不採用。

重要な示唆: (1)copy continuation識別メカニズムは学習可能(2)しかし573k paramsの容量内ではconfusionが消えるのでなく**移動する**。hard-negative追加学習ではなく容量またはkey設計の変更が必要とほぼ確定。scaling 45(-4)・realword 9(-1)のコストもあり、serverはv7digitに維持。

残る方向: fact binding付きcontinuation key(アーキテクチャ改修)が本命。hidden key次元拡張は過去に200件問題で無効だったが、あれはeviction artifactだったため、continuation識別には再評価の余地あり。

## 25. copy-chain boost(推論時adjacency chaining)——inconclusive negative(2025-12-06)

学習不要の推論時hack: copy continuationで直前位置のargmax cache entryの直後entryにboostを与える(COPY_CHAIN_BOOST env、arch_compareの推論loopに実装、default 0=off)。仮説: n-gram keyが衝突してもcache位置の連続性で正しいfactを辿れるはず。

結果: 漢字pairは通るがbaselineでも通るので効果不明。かなpair(さくらんぼ/さくらもち)はboost 3/8両方で 'さくらですです。' — **3文字目までは正しくcopyできるが分岐点(4文字目)で打ち切られる**。boostを上げても変わらず、単純なadjacency+1仮説では不十分。cache entryのindex対応(key位置t-1→value位置tのオフセット)や、分岐点でのconfidence低下でchainが切れる設計(threshold 0.25)の問題など、要計装解析。コードはenv-gatedで残置、次回positionsの実観測から再開すべし。

観測された重要な事実: 失敗が「混線」でなく「分岐点での早期打ち切り」であること。copy cacheはnull key(EOS相当)との競合でもあり、分岐点で正しいcontinuation entryのスコアがnullに負けている可能性。chain boostが効かないなら、boost対象indexがずれている可能性が高い。

## 26. 干渉の切り分け完了——分岐点scoring問題と確定(2025-12-06)

系統的排除の結果:
- **compaction(exact-duplicate dedupe)は原因ではない**: COPY_DEDUPE=0(無効化するenv追加済み)でも同じ失敗
- **chain boost+dedupe offの組合せでも不変**(boost 8)
- **決定的観測: かきく→さくらもちは単独writeなら完璧にコピーできる**。copy能力は存在し、純粋に類似fact同居時の干渉
- 失敗形は「分岐点での早期打ち切り」(さくらですです。)。さくらまでは正確、その先でnull keyに負ける

残る仮説(次ターンの開始点): 分岐点で正解entryのスコアがnull/他factのentryに負ける。keys観測の計装(各生成stepでargmax entry indexとscore上位を出力)が次の一手。chainが効かない理由の解明( indexずれか、confidence threshold切断か)も同じ計装で分かる。

## 27. fluency/memory trade-offの定量と容量実験開始(2026-12-05)

方向転換: ユーザー要望で「会話能力の追加」に着手。wiki混合比の検証:
- WIKI_RATIO=0.3(v7digitからchain): memory完全無退行(kanji/realword 10/10・scaling 49/49)だがfluencyほぼ出ず
- WIKI_RATIO=0.5 + 大規模コーパス(HF wikimedia/wikipedia ja 16.9M chars/2106記事+QA対781件合成): fluencyにwiki的文構造が出るが、**kanji 10→5・realword 10→4に退行。scaling 49/49は維持**——損傷はbyte-level漢字copyに集中し、かなcopyは無傷。byte列予測回路とcopy回路の競合仮説と一致
- コーパス: HF streamingで全記事本文取得に切替え(APIランダムfetchの429と記事長不足を解消)。gen_wiki_qa.pyで「Xとは何ですか→応答」対を合成追加

本命実験: N_EMBD=160(96から、params約1.6M)でfrom-scratch全レシピ+WIKI 0.5学習中。容量不足が干渉の根本原因なら両立するはず。transplant不可(shape不一致)なのでスクラッチ——copy-cache構造が単段階で形成されるか自体が検証対象(v2の失敗再来リスクあり)。

## 28. from-scratchでのbyte-copy形成不能を再確認——カリキュラムでも失敗(2026-12-05)

fluency両立の検証(N_EMBD=160、容量2.8倍):
- 単段階混合: kanji 0/10・realword 1/10(scaling 45/49は動く)
- **カリキュラム(前半1500iter memory-only→後半wiki混合)でも同じく kanji 0/10** — 順序の問題ではない。memory-only期間があってもbyte-level copy回路はfrom-scratchでは形成されない
- 対照的にchain training(v5でbyte fallback追加時)では形成された。決定的な差は**初期重みに既存のcopy-cache構造があるか**——key構造・ゲートが既存なら新しいcopy対象(byte列)を学べるが、ゼロからだと構造自体が形成されない
- fluency自体はwiki混合で芽生えるが意味レベルは壊れている(反復・無意味列)。容量を上げてもfluency品質は劇的に改善せず——16.9M charsのコーパスでも1.6M paramsでは表現力不足か

### 次の本命: padded width transplant
N_EMBD 96→160のshape mismatchを「既存96次元をそのまま初期96次元にコピー+残りを小乱数初期化」で回避するwidth拡張transplant。chainの利点(copy構造の継承)と容量拡大を両立できる唯一の経路。embedding/attention/mlp/memory block全てのN_EMBD依存重みに適用が必要で実装は慎重さが要るが、原理は明快。

## 29. width transplant成功——fluency/memory両立の突破口(2026-12-05)

padded width transplant(N_EMBD 96→160、既存重みをcornerコピー+55テンソル移植)でv7digitからchainしWIKI_RATIO=0.5で学習:
- **kanji 10/10・realword 10/10完全維持**(従来のwiki混合では5/4に壊滅していた)——copy構造継承+容量拡大の両立に成功
- scaling 46/49(-3)
- fluencyに質的変化:「今日の天気はどうですか」→「元気を元気です。あなたはどうですか。」——**wiki説明文調でない対話形式の応答が初めて出現**。意味は不安定だが形式として会話
- width transplantはchain学習の利点を保ったまま容量を拡大できる汎用手法として確立。今後のモデル拡張の標準経路になりうる

## 30. fluency上限の構造判明(2026-12-05)

width160で更なる検証:
- WIKI_RATIO=0.8 round2: kanji 10→4・realword 10→2に再退行。**容量を上げてもratio耐性は0.5程度が天井**——干渉は容量的でなく回路競合的
- fluency probeにsamplingモード追加(TEMPERATURE env): greedy loopは減るが意味レベルのcoherenceは出ない。1.46M params/640語彙では局所統語は拾えても意味的 fluencyは原理的に限界
- 結論: **parametric fluency路線はこのサイズでは天井が低い**。チャット品質を上げる本命はparametricでなくthesisに沿った retrieval-grounded応答(wiki文やfactをmemoryに蓄え、応答をmemory retrievalで構成)と判断

## 31. retrieval-grounded会話MVP成立(2026-12-06)

parametric fluencyの天井を受けてthesis回帰: 知識をmemoryに蓄えretrievalで答える方向で**会話的知識応答が実際に成立**した。

実装(server側のみ、学習なし):
- topic毎のfact蓄積index(hermes_knowledge.json): 同じtopicの複数factを上書きでなく**複合valueとして蓄積**しcanonical writeし直す
- query rewriteに「Xについて教えて」「Xを教えて」を追加
- 接続詞は「と」——重要な発見: **copy continuationは学習時のvalue分布に含まれるトークン種をまたげない**(「、」で切断されるが「と」は通る)。VALUE_CHARS分布がcopy可能な文字種を事実上決定している

実測(全てnoise挟み・multi-turn):
- 「猫は小型の哺乳類です」「猫は魚を好む動物です」「猫は夜行性です」と3件書くと→「猫について教えて」に「**小型の哺乳類と魚を好む動物と夜行性です。**」と正確に統合応答
- 「猫を教えて」「東京とは？」も正解。topic間で干渉なし

これはHermesAgent構想の中核機能: エージェントが経験から知識を蓄積し、質問に統合的に答えられる。残課題: 未知queryへのfallback応答(現状garbage)、value長40+でのcopy精度、側面(aspect)の順序意味論。

## 32. false knowledge修正とinverted fallback(2026-12-06)

ユーザー報告「回答がおかしい・定型的」を受けた実測で最悪の失敗を特定: 未知topic質問(犬について教えて)に**猫の知識を答える** false knowledge attribution——hidden key retrievalが類似queryに最強memoryで応答してしまう。修正はserver側ground-truth fallback:
- knowledge_indexが「何を知っているか」の正確な truth なので、indexにないtopicの知識質問はモデルを介さず「まだ知りません。教えてもらえれば覚えます」と返す
- inverted fallback: fact write・preference query・既知noise・index済み知識質問のいずれにも該当しない入力は全て正直なfallback(「すみません、それにはまだ上手く答えられません」)——garbageを返すより正直な方がはるかに良いUX
- 結果: 誤帰属・garbage応答が消え、教えれば覚えるというmemory modelの性質がUXと一致した

## 33. wiki知識ingest実装とスケール限界の実測(2026-12-06)

ingest_wiki_facts.py: wiki記事の冒頭文をheuristic parsingし、topic毎の複合factとしてmemory+knowledge indexに直接書込むpipeline。80topicを6秒でingest可能。

実測の正直な結果: 一部topic(ヨーロッパ/イタリア語/特撮/形式言語)では正確な知識応答が成立するが、**漢字topicが混雑するとcontinuation干渉で中途半端に正解して途中で別factにdriftする**(ソクラテス→アテナイ出身までは正しく、その後別topicの内容に混入)。20topicでも発生——Q23のcopy continuation干渉がそのまま出ている。byte-level漢字keyの混雑耐性が知識スケールの実効天井を決めている。

結論: retrieval-grounded知識応答は**原理的には動作する**が、実用品質にはcontinuation干渉のアーキテクチャ的解決(Q23 frontier)が必要。知識量を増やすほどこの問題が顕在化するため、実はこの方向はQ23解決の最も強い動機づけでもある。

## 34. Q23突破——batched読み出しpathへのcontinuation chaining(2026-12-06)

**決定的な計装観測**: shared-prefix valueの分岐点で、正解entryと他fact entryの重みが0.526 vs 0.474の僅差になり、**soft-weighted averageが両方のcontinuationを混ぜたベクトル**を产出——headはそれを「です」とdecodeする。混線でなく「混合」だった。

** chain boostが効かなかった真因**: 実装が逐語write pathにのみあり、generationが実際に使うbatched読み出しpathには存在しなかった。batched pathに実装し直したところ:
- かきく→さくらもち・あいう→さくらんぼ・**東京→日本の首都・富士山→日本一高い山全て正解**(最難関のkanji pair含む)
- boost 2.0でscaling 49/49・kanji 10/10・realword 10/10完全無退行(boost 8だとrepeat patternで-5退行——repeatは線形連鎖しないため)
- **推論時のみ・学習不要**の修正としてserver既定ON(COPY_CHAIN_BOOST=2.0)

残る限界(正直な評価): wiki 80topic環境では一部topic(ソクラテス/社会/日本語)が依然drift。first-token選択ミスへのchain増幅、episode境界をまたぐchain+1、byte-level長valueの途中driftが残課題。知識応答は半数強が正確・残りが部分的という水準。次の一手: episode境界認識(write時のentryにepisode idを埋め込むか、chainを同key群内に限定)。

## 35. drift残課題の切り分け——retrievalは解決、長いbyte列decodeが残る(2026-12-06)

ソクラテス failure の計装: entry chainは276→281とconfidence 0.999-1.0で完璧に線形追跡されている。**retrievalはもう正しい**。knowledge_indexの書込み内容も正しい。なのに出力は「アテナイ出身の�ど�司彼とゲと�りと」——つまり残る失敗はretrievalでなく、**長い漢字混じりvalue(17字)のbyte token decode精度**。copyされた正しいベクトルをheadがbyte tokenに写像する際の劣化で、短い漢字(2-3字)では出ないが長いbyte連鎖で顕在化する。

残課題の整理:
1. 長byte列のdecode精度——copy vector→byte tokenの写像を学習強化するか、copy解読の仕組み自体の改善が必要
2. episode境界またぎchain(未修正だが影響は限定的)
3. first-token選択ミスはchainと独立に残る

## 36. 長漢字value学習(klen)はnegative result(2026-12-06)

仮説「長byte列decode劣化は学習valueの漢字が1-3字と短いため」を検証: KANJI_LENS=2-6・KANJI_RATIO=0.4でchain学習。
- kanji copy 10/10維持するも realword 10→8・scaling 49→44に退行
- 肝心のwiki知識recallは大幅悪化: v7digitで正確だった自然言語処理も「人間の�です。」に truncation、ソクラテスは全くの別内容
- 結論: 長漢字valueの学習増量はcopy fidelity全般を損なう。byte decode問題は学習量の問題でなく、アーキテクチャ上のcopy vector→byte token写像の解像度問題と見るべき。serverはv7digit維持。

この時点の知識応答の実力(正直な現状): retrieval chain自体は正確(計装済み)だが、17字級の漢字混じり長valueのbyte decodeが崩れる。短いvalue(10字以内・かな中心)なら実用精度。

## 37. direct copy decode——copy vector最近傍読み出しで長漢字valueを修正(2026-12-06)

Q23残課題1に対する推論時アーキテクチャ修正。17字value `アテナイ出身の古代ギリシアの哲学者` で再現計装したところ、cache entryのvalue列を `cv_tok_proj(tok_emb)` 空間で最近傍decodeすると **`アテナイ出身の古代ギリシアの哲学者です。◆` と完全に正しい**のに、head経由の出力だけが `古` の3 byte目 `¤` を `ど` に誤decodeしていた。retrieval entryも正しく、gapは0.263 logitしかない。つまり「copy vector→token head」の写像失敗が直接確認できた。

実装: cache retrievalのwinner confidenceが高いとき、winner valueの最近傍token idを求め、最終logitへ `COPY_DIRECT_BOOST * confidence` を加える。さらに無関係会話へのcopy漏洩を防ぐため、split keyのhidden成分スコアが `COPY_DIRECT_HIDDEN_MIN` 以上のときだけ有効化した。noiseではhiddenスコア0.10-0.17程度、canonical copyでは0.20程度と分離できた。token bankはeval時cacheするので overhead は小さい。

結果(COPY_CHAIN_BOOST=2, COPY_DIRECT_BOOST=8, threshold 0.5, hidden_min 0.18):
- 長漢字value diagnostic `test_longkanji_copy.py`: **5/8→8/8**(directなし/あり)
- canonical random-kind manyfacts: **71/76→76/76**
- scaling **49/49**・multiturn全level **10/10**・interference **20/20+8/8+10/10**・kanji/realword **10/10** すべて無退行
- randomかなlongvalue: len12-32全て5/5、len40も3/5→4/5
- passage QAはtrained/natural/variant全組合せで10/10維持。generic「XはYです。」recallだけはdirectなし/ありとも0/10で未解決のまま(退行ではなく既存限界)

negative/制約も正直に記録: hidden gateなしのboost8はmanyfacts 76/76になる代わりにinterference normal 20→14へ大退行。thresholdだけでは0.98が境界で、0.95でもnormal 17/20に退行した。hidden成分ゲートが実用上の安全弁である。また `光合成を行う緑色の植物` はbyte fallbackでなく語彙token `色` を `です。` に潰す型で、boost2/4では残りboost8で初めて修正された——byte decode以外のtermination競合にもdirect copyは効くが、strong boostにはhidden gateが必須。

server既定を COPY_DIRECT_BOOST=8/threshold 0.5/hidden_min 0.18 に変更。学習不要・推論時のみ。残るfrontierはepisode境界またぎchain、first-token選択ミス、Q19 entry管理。

## 38. continuation chainのgeneration跨ぎ持ち越しを修正(2026-12-06)

direct copy採用後の計装で、factを最後まで正しくcopyし `◆` で停止した直後でも `chain_prev_batched=22` が残り、長寿命server processでは次の独立なquery開始時に「前回fact末尾+1」entryへ +2.0 boostがかかることを確認した。これはepisode境界またぎchainの少なくとも一因。テスト用generatorとmemory_serverでgeneration開始時に `chain_prev_batched=None` へresetするようにした。

効果測定: canonical manyfacts direct offはreset後も71/76で、controlled benchmarkではvisibleな改善なし(残5件はbyte decode/terminationで、direct copy側の問題)。ただし持ち越し自体は確実に存在するため、correctness fixとして採用。direct8+hidden gate併用で manyfacts 76/76・interference 20/20+8/8+10/10・scaling 49/49・multiturn全level 10/10・長漢字8/8 を維持。episode内でterminatorを逃した場合のchain暴走と、write側episode idの問題は未解決。

## 39. exact token id付きcopy cacheとdirect boost 16(2026-12-06)

copy cache entryに `(keys, values, valid)` へ加えて `cache_token_ids` を保持するようにした。旧3要素stateは読み込み時にtoken id -1扱いで後方互換。direct copy decodeはcacheに保存された正確なtoken idを優先し、旧entryのみ従来のcopy-value最近傍decodeへfallbackする。最近傍decodeとexact id decodeはwiki20/longkanjiで同スコアだったため、exact id自体は現時点では性能向上ではなく、decode近似除去とepisode/境界解析用metadataとしての採用である。

direct boostを8から16へ強化した場合のvalid v7測定:
- wiki20: baseline 13/20、direct8 16/20、direct16 18/20、direct32 19/20
- wiki80: direct8 31/80、direct16 37/80
- direct16はscaling 49/49、multiturn全level 10/10、passage QA全組合せ10/10、interference 20/20+8/8+10/10、manyfacts 76/76、longkanji 8/8、kanji/realword 10/10、longvalue len12-40全て5/5で無退行
- direct32はmanyfacts 76/76だがinterference memoryが10/10→9/10へ退行。token boundaryを使ったchain停止実験でも改善せず不採用

wiki80失敗43件の内訳を見ると、byte decodeではなくfirst-token/episode選択が主問題。特に県topic群では `岩手県/秋田県/石川県…` が全て `日本の近畿地方に位置する県です。` に収束する。probeではinitial retrievalのweightが0.11程度しかなく、shared prefix `日本の` のうちにchainがwrong episodeへlock-inする。hidden/sparse scoreもtop candidates間でほぼ同じで、topicを弁別できていない。次のfrontierは「shared-prefix確定前にchainをかける危険性」と「episode単位の選択/制約」である。

## 40. exact prompt episode bias + byte-aware direct copyでwiki80 61/80(2026-12-06)

copy cacheの `cache_token_ids` を使い、generation promptと完全一致する過去promptをcache内に探し、その直後から `◆` までのepisode entriesへ推論時biasをかける実験をした。重要なのは、biasはchain開始前だけ適用する点である。episode全体へ常時positive bias/maskをかけると、episode内backtracking loop(ミニマル・ミュージックで同一フレーズ反復)が起きたため不採用。初手episode選択だけを決め、continuationは通常のchainに任せるのが安定だった。

同時に重大な構造問題を確認: 既存copy dedupeは「後続のどこかに類似keyがある古いentry」を消すため、shared scaffoldを持つ複数episodeで古いprompt/continuationが失われ、episode列そのものが壊れていた。実測でもentry削減は数%程度しかなく、壊す害のほうが大きい。`COPY_DEDUPE` defaultをoffにした。no-dedupe単体ではwiki80 37→38程度だが、県topicの近畿地方収束は消え、問題がfirst-token semantic collapseからepisode内continuation精度へ移った。

さらにdirect copyをbyte tokenだけ2倍(effective boost32)にした。通常tokenはboost16のままなので、legacy fact schemaでnewline側へovercopyするinterference退行は起きない。byte tokenはparametric headとの競合が強く、uniform boost32で起きた退行を避けつつtruncationを減らす狙い。

結果(v7, chain2, direct16, byte_ratio2, episode_prompt_boost4):
- wiki20: **20/20**
- wiki80: baseline direct8 31/80 → direct16 37/80 → no-dedupe 38/80 → episode initial bias 58/80 → byte-aware direct **61/80**
- controlled: scaling 49/49、multiturn全level 10/10、interference 20/20+8/8+10/10、manyfacts 76/76、passage QA全組合せ10/10、longkanji 8/8
- negative: episode全体への常時positive bias/maskはwiki20でミニマル・ミュージックloopを起こし19/20または18/20。採用しない

残るwiki80失敗19件の主因は、wrong fact retrievalではなくepisode内byte continuation/termination。県topicでは正しいepisodeに入っても `東北/四国/近畿` などのbyte列が壊れる。次はepisode内の位置連続性を壊さないchain強化(例: episode内だけnext-position chainを強める)、またはbyte continuation専用keyの検証が有力。

## 41. episode-aware chain direct copyとchunk overlapでwiki80 80/80(2026-12-06)

Q23追記6の次候補である「episode内だけnext-position chainを強める」を検証した。exact prompt episode内ではchain boostを4倍(`COPY_EPISODE_CHAIN_RATIO=4`、chain2ならeffective 8)にするだけで、wiki80は61/80→**79/80**に改善した。controlled benchmarks(manyfacts/interference/scaling/multiturn/longkanji)は無退行だった。

唯一の失敗は `ミニマル・ミュージック`。調査するとこのfactは67tokenで、token64の `です。` がちょうど `BLOCK_SIZE=64` chunk境界の先頭だった。memory update loopは causal association「直前token→現在token」を書くため `if update and t > 0` であり、**各chunk先頭tokenは前chunkのtokenをkeyにして書けない**。80 facts総token数3256に対しcache slot3174で、差82は80件の系列先頭+2件のchunk境界先頭と一致した。長factは80件中2件だけなので、この2件でchunk境界tokenが失われていた。

修正は学習不要で、memory update時のchunkを1token overlapさせるだけである。strideを `BLOCK_SIZE` から `BLOCK_SIZE-1` にすると、overlapした先頭token自体は `t=0` で書かれず、次tokenがそのtokenをcausal keyとして正しく書ける。重複writeも起きない。修正後cache slotは3176になり、失われていた2つの境界tokenが回復した。ただしoverlap単体+chain ratio4でもwiki80は79/80のままで、失敗形は `音楽` で止まるtruncationから `音楽しだけ話です。` という末尾誤copyへ変わった。

さらに計装すると、正解entry `です。` にはchain強化後もscore 32.077が乗る一方、copy cache logit scaleが大きく、無関係entry側の類似度scoreがそれを上回ってsoftmax weightはほぼ0だった。ratio8(effective 16)でも同じ失敗で、**chainをいくら加算してもretrieval競合を逆転できない**ことが分かった。そこで、chainがexact prompt episode内にある場合に限り、chain+1 entryの `cache_token_ids` に保存されたexact token idへconfidence 1.0でdirect copy boostをかけるようにした。これはretrievalスコアで次tokenを選び直すのではなく、一度正しいepisodeにlock-inしたらcache内の連続episodeをそのまま再生する設計である。byte tokenには従来通りbyte ratio2を適用する。

結果(final code, chain2, episode chain ratio4, episode prompt boost4, direct16, byte ratio2):
- wiki20: **20/20**
- wiki80: **80/80**(61/80→80/80)
- scaling **49/49**、multiturn全level **10/10**、interference **20/20+8/8+10/10**、manyfacts **76/76**、passage QA全組合せ **10/10**、longkanji **8/8**
- realword **10/10**、kanji **10/10**、longvalue len12-40全て **5/5**
- generic recall **8/10**(既存の自由問い合わせ一般化の限界は残る)
- hardnegative server testはserver未起動のため今回未測定

採用: `COPY_EPISODE_CHAIN_RATIO` defaultを4へ変更。1token overlap chunkingはserver/test共通のwrite pathへ採用。残riskは、wrong episodeへ初手lock-inした場合にchain directがwrong factを強く再生しうる点。exact prompt episode biasが初手を強く制約するため現行benchmarkでは退行していないが、自由なparaphrase queryや類似prompt混在環境では引き続き検証が必要。Q19の長期entry管理は未着手のまま。

## 42. paraphrase queryへのspan episode biasは部分有効(2026-12-06)

wiki80 canonicalが満点でも、同じtopicを聞くparaphrase queryではexact prompt一致が効かない。`test_wiki_copy.py`に `QUERY_MODE` を追加し、wiki20でraw modelを測定した。baseline(span biasなし)は `Xは何？` 9/20、`Xについて教えて` 1/20、`Xとは？` 1/20。

fallbackとして `prompt_span_episode_bias` を実験実装した。queryとcache内promptの最長 contiguous token spanを探し、稀有なmatchを選んで該当episodeのanswer spanへbiasをかける。最初はcache全体を探したため、`について教えて` のbyte/助詞列が `形式的に与えられている言語` answer本文へ偶然matchし、多くのqueryが形式言語episodeへ収束した。そこでcanonical write prompt終端token `は？\n応答: ` より前だけをmatch対象にし、answer開始位置以降だけへbiasするよう修正した。1token matchは助詞やscaffoldで誤爆するため最低2tokenに制限した。

結果(boost4):
- `Xは何？`: 9/20→**19/20**
- `Xについて教えて`: 1/20→2/20
- `Xとは？`: 1/20→2/20
- controlled: passage QA全組合せ10/10、scaling 49/49で無退行

boost16にすると `教えて` 10/20、`とは` 9/20まで上がるが、それでも実用精度ではない。失敗はepisode span特定ではなく、paraphrase query末尾hidden/keyがcanonical writeのanswer-start keyと大きくずれている問題と見られる。特に `Xは何？` はquery末尾token `？\n応答: ` がcanonical merged token `は？\n応答: ` に近く効くが、`教えて` では `\n応答: ` 単独tokenになり、`とは` では直前に `と` が入るためhidden状態がずれる。

判断: span episode biasはexact match失敗時のfallbackとして限定的に残すが、paraphrase問題の本質解ではない。server側canonicalizeは既に有効なので実運用ではそちらを使う。研究上の次候補は、(a)query末尾hiddenをcanonical schemaへ寄せる学習、(b)topic span matchが一意ならretrievalを待たずepisode answer startへ直接lock-inする、(c)write時にcanonicalだけでなくvariant queryもepisode keyとして学習/記録する、のどれか。

## 43. unique span direct lock-inでwiki80 paraphrase 78-79/80(2026-12-06)

Q23追記8の候補(b)を検証した。`prompt_span_episode_bias` にmatch metadataを返す接口を追加し、cache内promptとの最長span matchが一意(`matches==1`)の場合だけ、generation開始時に `chain_prev_batched` をanswer start entryへ初期化する。つまりretrievalが初手tokenを選ぶのを待たず、一意に特定できたepisodeのanswer列へ直接lock-inする。危険なのでmatchが複数ある場合はlock-inしない。

あわせてchain direct copyを2点修正した。1つ目は、chain directがexact tokenを選んだ後に通常のsoftmax winnerへchain参照が戻らないよう、`chain_prev_batched = chain_direct_entry + 1` でepisode内位置をself-sustainingに進める。2つ目は、episode内chain direct boostを `COPY_DIRECT_BOOST * COPY_EPISODE_CHAIN_RATIO` にする。chain2/direct16/ratio4なら通常tokenへeffective boost64、byte tokenへbyte ratio2込みで128。boost16では `ア` など正しいfirst tokenがbyte/legacy token競合に負ける例があったが、64でほぼ安定した。

結果(wiki80, chain2, episode prompt boost4, direct16, byte ratio2, span lock on):
- canonical: **80/80**(既存結果を維持)
- `Xは何？`: **79/80**
- `Xについて教えて`: **79/80**
- `Xとは？`: **78/80**
- controlled: scaling **49/49**、canonical manyfacts **76/76**、interference **20/20+8/8+10/10**、multiturn全level **10/10**、passage QA全組合せ **10/10**、longkanji **8/8**

残失敗の多くはcopy機構ではなく入力データ/episode選択の問題。`また` はwiki抽出器が作った異常なtopicで、期待値が `生体の構造や機能と疾病について研究しです。` という生物学らしき本文なのに出力は別topicへ行く。全query modeで失敗するため、span lock以前にingestion品質の問題。`日本語とは？` だけはwiki80で `北方などに住む人々の呼称です。` というwrong episode再生になり、単体probeでは正しいepisode(`かつての日本領だった国です。`)へlock-inできる再現条件の差が残っている。これはwrong lock-in耐性の具体例として未解決。

negative resultも記録する。episode内ではinvalid entryもexact token replay対象に含める変更を試したが、wiki20/80では顕著な改善がなく、natural-write manyfactsで40件組が38/40に見えるなどリスクだけが確認できたため不採用とし、valid entry条件へ戻した。なおこのnatural 38/40は過去のcanonical manyfacts 76/76とwrite modeが違うだけで、今回の退行証拠ではない。最終codeのcanonical manyfactsは76/76を維持した。

採用: unique span direct lock-inを `COPY_EPISODE_SPAN_LOCK` default onでmemory_server/test generatorへ統合。offにすると従来fallback動作へ戻せる。paraphrase frontierは「ほぼ解決」に近づいたが、wrong lock-in検出/解除とingestion異常topicの除外が次の主課題になった。

## 44. ingestion異常topic除外と初回generation lock bug修正でwiki80全query mode 80/80(2026-12-06)

wiki80の `また` 失敗を調べると、corpus fragment `またはとは…` / `プラモデルとは…` / `ラマダーンまたは…` をheuristic parserが誤分割し、`また`・`プラモデルと`・`ラマダーンまた` をtopic化していた。`topic.endswith("と")`、`また` を含むtopic、`body.startswith("とは")` をingestion段階で除外すると、これらの異常episodeは消え、代わりに後続の正常topicが80件に入った。

残った `日本語とは？` 失敗はwrong episode lock-inではなく、より単純な初期化bugだった。`chain_prev_batched` はconstructorで初期化されず、最初のgeneration開始時点では `hasattr(block, "chain_prev_batched")` がFalseなので、span lock代入ループが一度も実行されていなかった。2件目以降のqueryでは前回forwardが動的属性を作るためlockが効き、1件目だけwrong retrievalへ落ちていた。constructorで `self.chain_prev_batched = None` を初期化すると、debug上も `chain 5 -> direct token か` と正しくlock-inし、wiki80先頭queryが修正された。

clean topics + first-lock bug fix後の結果(chain2, episode prompt boost4, direct16, byte ratio2, span lock on):
- canonical **80/80**
- `Xは何？` **80/80**
- `Xについて教えて` **80/80**
- `Xとは？` **80/80**

これでwiki80ベンチマーク上はcanonical/主要paraphraseすべて満点。controlledもscaling **49/49**、canonical manyfacts **76/76**、interference **20/20+8/8+10/10**、passage QA全組合せ **10/10** で無退行。残frontierはwrong episodeへの誤lock-inを実運用でどう検出/解除するか、および長期entry管理(Q19)に移る。

## 45. partial topic matchによるwrong lock-inをboundary guardで防止(2026-12-06)

wiki80満点後の adversarial probeで、未学習topic `日本語教育とは？` が既存topic `日本語` のprefix spanに一意matchし、`かつての日本領だった国です。` をそのままwrong replayすることを確認した。これはchain directの主リスクをそのまま示す。

対策として、span matchの直後が疑問 scaffold(`は/と/に/応答token`)にある場合だけ「topic全体がmatchした」と認めるboundary guardを入れた。`日本語教育` ではmatch後に `教育` のbyte tokenが続くためspan fallback自体を無効化する。結果、未学習 `日本語教育とは？` は `日本語` factをexact replayしなくなった。一方でcanonical/`は何`/`教えて`/`とは` のwiki80は全て **80/80** を維持した。

制限: guardはpartial topicへの誤lock-inだけを防ぐ。完全に同じtopic名の古いepisode、記述済みfactの誤り、普通のretrieval hallucinationは防げない。次はepisode一致の信頼度検証とQ19長期entry管理。

## 46. Q19 capacity wallの計測とepisode-aware evictionの第一実験(2026-12-06)

まずFIFO capacity wallを計測した。wiki160ではdefault cap4096でcanonical/`とは`とも **107/160** に留まり、50件時点では0件のまま、60件で7件、以降ほぼ線形に失敗が増えた。これは古いepisodeがFIFOで捨てられる典型的なcapacity wallである。

brute-forceにcapを8192へ倍増するとwiki160はcanonical/`とは`とも **160/160** になり、速度も10 query平均でcap4096時0.116s/query、cap8192時0.116s/queryと有意差は出なかった(entry数4096 vs 6254)。しかしcontrolled scalingではcap8192が **24/49**、cap4096が **49/49** だった。copy cacheは単に大きくするとretrieval混雑で劣化するため、cap8192へのdefault変更は不採用。wiki160の満点はspan lock/chain directがepisode再生を強く補助する条件でのみ成立する結果であり、capacity問題の一般解ではない。

次にepisode-aware evictionの第一実装を入れた。copy cacheへaccess countを第5要素として追加し、旧3/4要素形式は読み込み時にzerosへ変換する後方互換とした。chain directでepisodeを再生した時だけ、そのepisode全体のaccess countを1回増やす。evict時はentry単位FIFOではなく、complete episode単位で「access countが最小、同数なら古い episode」から外す。まだ書き込み途中のincomplete episodeは保護する。この機能は `COPY_EPISODE_EVICTION=1` と `copy_episode_eos_token_id` が必要で、現時点ではdefault offの実験機構。

新規 `test_episode_eviction.py` では、最初に4件のfactをwriteして各1回recallさせ、その後10件のone-shot factでcap240を超過させる。結果はFIFO **0/4**、episode-aware eviction **4/4**。FIFO側の出力は単なる空欠損ではなく、後発factをwrong replayしていた。controlledはscaling **49/49**、interference **20/20+8/8+10/10**、passage QA全組合せ **10/10**、wiki80 canonical **80/80** で退行なし。

判断: 「重要な経験は残し、one-shot noise-like episodeから捨てる」というQ19の最小機構は成立した。ただし採用はまだ早い。現状はrecall成功自体がimportanceを上げるため、wrong lock-inを再生すると誤ったepisodeまで強化する循環がある。recency decay、surprise、write/importanceの初期値、rewriteされた重複episodeの扱いもない。次は実server風のinterleaved write/queryでFIFOとの差を測り、importance decayかepisode compaction/consolidationを検証する。

## 47. rewrite duplicate compactionでcapacity浪費を防止(2026-12-06)

Q19の rewritten duplicate 問題を先に潰した。memory_serverは同じtopicへaspectが追加されるたびにcompound valueを持つ新しいcanonical episodeを書くため、旧episodeがcache内に残り、capacityを食うだけでなくwrong/stale recallの母材になっていた。

実装はepisode-aware evictionと同じepisode segmentationを使い、complete episodeのprompt部(`は？\n応答: `まで)が同一なら新しいepisodeだけを残して古いepisodeをcacheから外す。 compactionは新しいduplicate episodeのEOSが書き込まれた瞬間に走るため、更新途中に旧版だけになる窓はない。access countは旧episodeのmaxを新episodeへ引き継ぐので、rewrite前に何度かrecallされていたtopicの重要度がrewriteでリセットされない。architecture側は `COPY_EPISODE_COMPACTION=1` + eos/prompt-end token設定で有効になる実験機構だが、memory_serverではcanonical rewriteを常に行うためdefault onにした。

新規 `test_episode_compaction.py` では、重要fact1件を書いた後、別topicをcompound rewrite5回してcap180を超えさせる。compactionなしではentries180まで埋まり、重要factはwrong/corrupt replayで失敗。compactionありではentries65まで減り、重要factを正確再生できた。compaction後のcanonical prompt数は2(重要fact+最新rewrite episode)で、rewrite前recallによるaccess count1.0も最新episodeへ維持されていた。controlled scalingは **49/49** で退行なし。

判断: これはevictionより先に有効なcapacity対策で、特にserver実運用のcompound rewriteと相性が良い。ただしexact same promptのrewriteしか消せない。paraphrase write、topic表記ゆれ、自然文の重複は残る。次はcompaction済みcache上でepisode-aware evictionを有効化したinterleaved長期運用testと、frequency/recency decayの設計。

## 48. interleaved長期運用testでepisode evictionをserver採用(2026-12-06)

実serverに近い混合ワークロード `test_longterm_interleaved.py` を追加した。3件のimportant factと1件のrewrite対象を最初にwrite/recallし、その後12件のone-shot factを3件ずつinterleaveしながら、rewriteを3回、importantをround-robinで再recallする。cap240で最後にimportant3件・最新rewrite・直近one-shot2件を測る。

結果:
- FIFO: important **0/3**、rewrite latest 1/1、recent one-shot **2/2**、entries240
- compaction+FIFO: important **0/3**、rewrite latest 1/1、recent **2/2**、entries240
- compaction+episode-aware frequency eviction: important **3/3**、rewrite latest 1/1、recent **1/2**、entries199

つまりFIFOは「新しいone-shotは残るが、繰り返し使う重要factを全滅させる」。episode-aware evictionは逆に重要factと最新rewriteを守るが、capacity不足時には直近one-shotの一部を捨てる。このtradeoffは明示的な設計通りで、memory serverの目的(知識をmemoryへ蓄える)ではfrequency側が妥当と判断した。compactionだけではimportant retentionを救えないことも確認できた。

この結果を受けてmemory_serverでは `COPY_EPISODE_EVICTION=1` もdefault onにした。architecture自体のdefaultはoffのまま。ただしwrong episodeをchain direct replayするとaccess countが上がる循環は残っており、compactionでstale duplicateを消すことでリスクを下げているにすぎない。recency decayは小実験では短期horizonで差が出ず不採用とした。frequency/recency/surpriseの重み付け、user correctionをimportanceへ反映する方法は引き続きQ19のopen question。

## 49. knowledge_indexをlong-term storeとするrecall-driven reconsolidation(2026-12-06)

episode evictionを入れるとcopy cacheはworking memory化するが、memory_serverには既にpersistentな `hermes_knowledge.json` があるにもかかわらず、回答経路はcopy cacheだけを見ていた。このままでは「persistent indexにはfactがあるのにcopy cacheからevictされたため hallucinationする」という階層memoryとして不自然な状態になる。

そこでserver側にrecall-driven reconsolidationを追加した。query topicをparseし、そのtopicが `knowledge_index` に存在し、canonical prompt episodeがcopy cacheに無ければ、回答生成前にpersistent indexからcanonical episodeを再構成してcopy cacheへ書き戻す。既にpromptがcache内にある場合は二重writeしない。copy cacheは「最近/頻繁に使うepisodeのworking memory」、JSON indexは「long-term store」という最小の階層memoryになる。write/readともCPUで完結し、copy機構自体は変えない。

併せて2つの不整合を修正した。`好きなXはYです` のcanonical writeが `knowledge_index` へ登録されず、compound updateやunknown fallbackから漏れていた問題を修正。またcanonical質問 `好きなXは？` が未知topicのときだけground-truth unknown fallbackが効かず hallucinationしていた問題を修正した。

`test_server_reconsolidation.py` では、copy cache空の状態で `reconsolidate_topic` を呼ぶとcanonical promptがcacheへ再構成され、2回目は重複writeせず、queryが期待回答 `かつての日本領だった国です。` をexact再生することを確認した。`好きな食べ物はすしです` からindex登録されることも確認。さらに実HTTP経路で `映画は家族で見るものです。` をwrite後、copy cacheを空にしても `映画とは？` がindexからreconsolidateされて `家族で見るものです。` を返し、未知語ではhallucinationせずunknown応答になることを確認した。

判断: これは eviction のdeleteを致命的な知識喪失ではなくcache missへ変える実用上重要な修正。一方で研究上の注意点として、server実用系はsymbolic persistent storeに強く依存するため、純粋なcopy-cache長期記憶能力を測る実験とは分けて解釈すべき。open questionは、evict前のepisodeをindexへ自動consolidateするwrite-back、自然文/paraphrase factのcanonical化、indexとcopy cache内容が矛盾したときの correction 優先順位。

## 50. explicit correctionをpersistent memoryへ優先反映(2026-12-06)

従来 `いや、音楽は騒がしいものです。` のような訂正文も通常のaspect追加として扱われ、旧fact `静かなもの` と新fact `騒がしいもの` がcompound `静かなものと騒がしいもの` へ混ざる設計だった。これではwrong memoryをuser correctionで消せず、stale episode強化の実害が大きい。

server側で文頭の `いや` / `違う` / `違います` / `訂正` / `本当は` をexplicit correction markerとみなし、該当topicのpersistent `knowledge_index` を追加ではなく置換するようにした。canonical copy cache側は従来どおり新しいepisodeを書くが、exact prompt重複compactionが旧episodeを消すため、cache/index双方で訂正後factだけが残る。

実HTTP testでは `音楽は静かなものです。` → `いや、音楽は騒がしいものです。` とした後、`音楽とは？` がcache eviction前後とも `騒がしいものです。` を返し、`knowledge_index` も `["騒がしいもの"]` のみになることを確認した。

制限: correction markerは文頭明示形だけ。`やっぱり`、否定形での部分訂正、複数aspectのうち1件だけ消す操作、話者ごとの意図推定は未対応。ただし「間違いをユーザーが明示訂正したら古い知識を残さない」という長期memoryの最小安全性は確保できた。

## 51. 自然な定義文 `XとはYだ` のcanonical化(2026-12-06)

serverのgeneric fact parserは `XはYです` だけを前提としており、自然な定義文 `本とは知識を得るものだ。` はtopicを `本と` と誤分割し、しかも終止形 `だ` をfactとして扱えなかった。この場合 `本とは？` と聞いてもindex keyが `本` ではないためunknown fallbackへ落ち、書いた知識を使えない。

parserを修正し、`とは` をdefinition markerとしてtopicから除外するようname captureをlazy化した。併せて終止形 `です` だけでなく `だ` / `である` もfact writeとして受け付ける。memoryへの書き込み自体は従来どおりcanonical `好きな{topic}は？` schemaへ変換するため、model/copy側の学習は不要。

実HTTP testでは `本とは知識を得るものだ。` をwrite後、copy cacheを空にして `本とは？` を聞くと、index key `本` からreconsolidateされて `知識を得るものです。` を返した。既存の `映画は家族で見るものです。`、correction、unknown fallbackのtestも全て維持。

これはQ22の選択肢(b)「server側canonicalize」を自然文の範囲へ少し広げたもの。残る制限は形容詞終止(`寒い`)、体言止め、複合文の意味分割、長いvalue(30字制限)、話者の数量/時間修飾の扱い。自然文理解をregexで無限に増やすのは限界があるため、次は「書き込み意味を保つ最小canonical化」と「過剰canonicalizeで嘘を覚えない」境界のtestが必要。

## 52. 長い noisy history とin-context decoyへの耐性を実HTTP regression化(2026-12-06)

Q23で懸念していた長context劣化を現行serverで再計測した。`映画は家族で見るものです。` をwriteした後、0/5/10/20/30組のnoise会話を挟み、最後に `映画とは？` を聞く実HTTP testを追加した。noiseは4種類:
- repeated: 同一挨拶
- varied: 過去形の雑談
- partial topic: 直前noiseを `映画は見ました` にする
- decoy statement: 直前noiseを `映画は一人で見るものだった` というparser非対象のdecoyにする

結果は全20条件で **20/20 exact** (`家族で見るものです。`)。latencyはnoiseなし約0.04-0.06s、30組で0.10-0.22s。CPU実用上はまだ十分速い。

重要な解釈上の注意: generationは各stepで `context[-BLOCK_SIZE:]` だけを見るため、遠い履歴はそもそもtransformer contextへ入らない。このtestは「数百tokenの履歴をモデルが全部使える」ことの証明ではない。一方でdecoy/partial topicは末尾64token window内に残る位置へ配置しており、少なくとも近傍のin-context distractorよりpersistent memory/canonical prompt retrievalが強いことを示す。Q23の長context劣化報告は、現行のspan lock/chain direct/canonicalize/reconsolidation導入後には少なくとも単純noiseでは再現しなかった。

残る問いは、memoryへ書かれていない情報を参照する本来のlong-context能力、同じtopicの矛盾する時系列発言の解釈、fact skip規則を回避する自然な否定/過去形の影響。ただしserver実用上は「長い履歴を覚えるtransformer」ではなく「persistent memoryを引く retrieval system」として設計を進めるのが筋が良さそう。

## 53. 階層memoryがcopy-cache capacity wallを実HTTPで回避(2026-12-06)

recall-driven reconsolidationの効果をcapacity境界で直接測るため、`MAX_COPY_ENTRIES=160` の小さいcacheで10件のfactをwriteし、同じmemory snapshotからreconsolidation off/onを比較する実HTTP testを追加した。

結果:
- write後base entries157/160
- reconsolidation off: **9/10 exact**。最初に書いた `映画` episodeはevictされ、`家族で見るものです。` ではなく `駅に停まる乗り物です。` をwrong replay
- reconsolidation on: **10/10 exact**。`映画` だけでなく全topicを正確再生
- mean latency: off約0.047s/query、on約0.078s/query。cache miss時の再構成writeを含めてもCPU実用圏

このtest中にcontrol bugも見つかった。`RECONSOLIDATION=0` のときquery topic処理がfallthroughし、既知topicまでgeneric unknown fallbackへ落ちていた。分支を修正し、offではcopy cacheだけの素の挙動を測れるようにした。

判断: 階層memoryは「capacity超過で古いepisodeが消える」問題を実用上かなり強く緩和する。特に重要なのは、off側の失敗が空回答ではなくwrong replayだったことで、cache missを放置するとhallucination化する一方、indexから再構成すれば正しいepisodeへ戻せること。copy cache単体の長期記憶能力とは分けて評価する必要があるが、HermesAgent実用系ではこの階層化を既定路線にしてよさそう。

## 54. cache/index矛盾時はpersistent indexを正本として再構成(2026-12-06)

reconsolidation初期版はpromptさえcacheにあれば二重writeを防いでいた。しかしこれでは、persistent indexだけが後から修正された場合にstaleなcopy cache episodeが残り、矛盾時にcache側が勝ってしまう。server内correctionでは新episode write+compactionが走るため通常は発生しないが、外部編集・crash・部分writeでは起こり得る。

判定をprompt一致からcanonical episode全文一致へ強化した。promptがあってもanswer部がindexと違えば、indexから新しいcanonical episodeをwriteする。exact prompt重複compactionによりstale episodeはEOS write時に除去される。つまりpersistent indexを正本、copy cacheを再構成可能なcacheとして扱う。

実HTTP testでは `花は赤いものです。` write後、copy cacheを消さずにindexだけ `青いもの` へ書き換え、`花とは？` が `青いものです。` を返すことを確認した。従来testのreconsolidation/correction/natural definition/unknown fallbackも全て維持。

制限: canonical episodeの完全一致だけを見るため、indexとcacheの「意味的に同じだが表記が違う」episodeは重複し得る。ただし矛盾時の優先順位は明確になった。

## 55. wrong replayは起きてもaccess強化されないことを確認(2026-12-06)

frequency evictionの懸念として「wrong episodeを再生するとaccess countまで上がり、誤りがevictされにくくなる」循環があった。code inspectionではepisode-aware chain directは `episode_bias[next_entry] > 0` の場合だけ発火し、access countもそのchain direct時だけ増える。つまりboundary-validなexact/span matchへlock-inした場合だけ強化される設計だった。

`test_access_reinforcement.py` で検証した。`日本語` factを書いた後、未学習のpartial topic `好きな日本語教育は？` を聞くと、出力は依然wrong replay `かつての日本領だった国です。` になった。しかしaccess countは0のままで、wrong replayは強化されなかった。正しい `好きな日本語は？` ではexact再生され、access countは1へ増えた。

結論は二つに分かれる。frequency eviction側の自己強化リスクは想定より小さく、少なくともpartial topic wrong lock-inではaccessは増えない。一方でwrong replay自体は依然発生するため、回答正しさの問題は解けていない。serverではunknown fallback/reconsolidationが防ぐが、copy cache単体の検出/解除は残る。

追加で `COPY_REQUIRE_EPISODE_MATCH=1` の実験機構を入れた。exact/spanのboundary-valid matchが無いqueryではcopy entriesをmaskし、parametric/null側へ落とす。同じpartial topic probeではwrong exact replay `かつての日本領だった国です。` が消え、代わりに `つ��ばてずずずむです。` のような非正解出力になった。正しいcanonical queryはexactを維持し、access countも1へ増えた。つまり「嘘のfactを自信ありげに再生する」ことは防げるが、未知時の出力品質は悪い。serverでは未知topicを生成前にunknown fallbackへ返すため、このgateはserver既定ではなくcopy cache単体研究向けの安全弁としてdefault offで残す。

## 56. tracked knowledge_indexのparser artifactをmigrationで清理(2026-12-06)

wiki ingestion時代の異常topicがtracked `hermes_knowledge.json` に残っていた。`また` は生物学fragmentを持つ意味不明topic、`プラモデルと` / `ラマダーンまた` は分割artifact、作品名は `「」` / `『』` 付きでquery用keyとずれていた。persistent indexが正本になった以上、この汚染はunknown fallbackとreconsolidationへ直接効く。

`migrate_knowledge_index.py` を追加し、意味不明な `また` だけ削除、作品名の外側quoteを除去、artifact2件を `プラモデル` / `ラマダーン` 正規化した。80件中10箇所を修正し79件になった。factそのものは残し、keyだけ正規化している。copy cache内の古いmalformed episodeまでは消えないが、normalized queryではindexから正しいcanonical episodeを再構成できる。cache内artifactはevictionで自然淘汰する前提。

## 57. event episodeもcanonical experience schemaでcopy可能(2026-12-06)

fact以外の「経験」を覚える方向を検証する前に、copy cacheが非fact schemaを再生できるかを測った。`ユーザー: 映画の経験は？\n応答: 昨日映画を見ました。◆` / `食事の経験は？` の2件を書き、同schema queryでexact recallを試した。

結果はchain/direct copyなしで **1/2**、ありで **2/2**。chain/directなしでは `昨日映画を見ました。` が `昨日本青を見ました。` へ化けた。つまりcopy cache自体はfavorite-schema専用ではなく、`{topic}の経験は？` のような別schemaのepisodeも保存できる。ただし実用exactには exact prompt episode bias + chain direct + direct copy decode が必要で、通常retrievalだけでは漢字continuationが崩れる。

この結果は、自然な出来事logを正本にしつつ、query時に `{topic}の経験は？` schemaのepisodeへ変換してcopy cacheへreconsolidateするハイブリッド方針を支持する。次はserver側でevent文をどうtopic/time分解し、experience indexへ保存するか。fact memoryと同じく、出来事のrewrite/訂正・複数eventの時系列順・忘れる基準が必要。

## 58. serverにexperience indexとevent memory第一版を実装(2026-12-06)

#57のprobeを受けて、server側に出来事memoryの最小版を入れた。`昨日映画を見ました` / `今日映画を見ました` のような `(time)? topicをactionました/した` 文をparseし、persistent `hermes_experience_index.json` へ `topic -> events` として保存する。copy cacheへはcanonical experience episode `ユーザー: {topic}の経験は？\n応答: {eventsを、で接続}◆` として書く。query `Xの経験は？` / `Xの経験を教えて` のときはfactと同様にcache missならindexからreconsolidateする。未知topicは hallucinationさせず `Xの経験はまだ覚えていません。` を返す。

実HTTP test `test_server_event_memory.py` では:
- `昨日映画を見ました` → `今日映画を見ました` をwrite
- `映画の経験は？` が `昨日映画を見ました、今日映画を見ました。` をexact再生
- copy cacheを空にしてもreconsolidateで同じ回答
- `映画の経験を教えて` もcanonicalizeされて同じ回答
- `音楽の経験は？` はunknown応答
- indexは2イベントを保持

判断: これは「動作させるたびに経験を学習する」仕組みの初めてのend-to-end版。fact memoryと同じ階層memory構造(persistent JSON正本+copy cache working memory)をeventへ拡張できた。ただしparse対象は助詞 `を` を持つ単純な過去文だけ。`私は`/`が`/`に`、場所、否定、未来予定、複文は未対応。複数eventの無制限連結、時系列ordering、event訂正/削除、意味検索は今後の課題。

## 59. cumulative event回答は20件までexactだが40件以上で劣化(2026-12-06)

`test_event_scaling.py` で、1つのtopicに連結したevent数を増やしたcanonical episodeを単独でcopy cacheへ書いて再生した。HTTPやnoiseの影響を除くdiagnostic。1/2/3/5/10/20件は全てexact。ただしlatencyは20件で約1.43s。40件では正しい列をなぞった後に終端せずevent列をrepeatし、80件でもrepeatが増幅、160件では10件程度で早期終端した。

解釈: 長い単一episodeのchain direct再生には長さ上限があり、少なくとも現行では termination/repetitionが先に破綻する。copy cacheが正確でも、全経験を1つの巨大なcanonical answerへ連結する設計はCPU実用latencyの点でも不適切。persistent indexに全eventを残しつつ、回答時に選択する必要がある。

## 60. event回答は最新5件へ制限(2026-12-06)

#59を受けて、persistent `experience_index` は全eventを保持するが、canonical experience episodeへは最新5件だけを載せるようにした。ただし同じactionの時刻だけが違う5件を単純連結すると、`今日映画を見ました、今朝映画を見ました、...` が2件目以降にrepeatする失敗を確認した。長さだけでなく高重複suffixもchain directの弱点である。

そこでanswer生成時に同じactionを時間まとめへ圧縮する deterministic templateを追加した。6件write後の最新5件は `今日・今朝・さっき・先週・先月に映画を見ました。` となり、実HTTPで `映画の経験は？` / cache clear後reconsolidate / `経験を教えて` が全てexact、indexは元の6件を保持した。

判断: これは忘却ではなく階層memoryの役割分担。長期記憶(index)は完全な経験log、working memory(copy cache)はqueryに必要な近傍だけを圧縮して保持する。今後は時間横断queryや意味検索で最新5件以外を選択する必要がある。5件という値は1-5件exactかつ約0.3s以内という測定に基づく実用上限で、根本的な最適値ではない。

## 61. 時間横断event queryを追加(2026-12-06)

topic queryだけでなく `昨日何をした？` / `昨日は何をした？` を実装した。persistent indexのevent文字列先頭にある時間語で検索し、`ユーザー: 昨日何をした？` canonical episodeを動的に作ってcopy cacheへreconsolidateする。実HTTPではtopic query用に最新5件から落ちた `昨日映画を見ました` もindexから拾え、`昨日寿司を食べました` と併せてexact再生。cache clear後もexact、未知時間はunknown応答。現状はtopic横断の正確な時系列順を持たず、時間語も固定語彙のprefix一致である。

## 62. event順序と時間横断serialization(2026-12-06)

topic横断のwrite順を保持するため、experience indexに `__order__` を追加した。legacy indexからはtopic順flattenでmigrateするため過去データの真の順序は復元できないが、新規writeはinterleaveされても順序を保持する。

時間横断回答のserializationはcopy cacheの制約を直接示した。`昨日映画を見ました、寿司を食べました、本を読みました、寿司を作りました。` では `本を読みました` をskipし、`1件目は...` のordinal形式ではdigit/byte周辺が壊れてwrong replayした。一方 `昨日映画を見ました。次に寿司を食べました。次に本を読みました。次に寿司を作りました。` はexact再生できた(`probe_time_event_format.py`)。列挙子を足すだけではダメで、文境界+接続詞の方がchain directのpositional scaffoldとして有効らしい。

実HTTP regressionでは、映画→寿司→本→寿司のinterleave write後、`昨日は何をした？` がwrite順の4件をexact再生し、cache clear後reconsolidateでもexact。未知時間fallbackも維持。残課題は同一eventの反復回数、訂正/削除、時間語の相对日付解決、serializationの自動選択である。

## 63. `次に`文列serializationは20件までexact(2026-12-06)

`probe_time_event_scaling.py` で時間横断event列のserializationを件数別に比較した。plainな `、`連結は2件まではexactだが3件で同じeventをrepeatし、5件ではcopy混入+repeat、10/20件では途中で早期終端した。一方、`昨日...。次に...。` の文境界+接続詞形式は1/2/3/5/10/20件すべてexact。20件216chars/308 tokensでも約1.12sで、plainな3件の病理repeat(0.48s)より効率的だった。

解釈: copy cacheは単なるtoken列の長さよりも、境界構造と次tokenの識別性に強く依存する。`次に`は内容語というより positional scaffoldとして機能している可能性が高い。ただし20件exactでもlatencyは線形に増えるため、最新5件制限は引き続き実用上必要。次は同じserializationをtopic queryの複数action回答へ適用できるか、およびなぜ文境界がchainを安定化するかの mechanistic な検証。

## 64. newline serializationとrewrite干渉の切り分け(2026-12-06)

boundary ablationでは、comma連結はrepeat、periodだけでは早期終端、comma+次にでも早期終端、period+次にはexact、newlineでもexactだった。newlineは20件でもexactで、period+次に比べてtoken数・latencyが小さい(20件232 tokens/0.77s vs 308 tokens/1.17s)。そのためevent回答 serializationはnewlineへ変更した。

ただしtopic queryで深刻なrewrite干渉を再現した。最終3件episodeだけを書くとexact、無関係episodeの後に書いてもexact、しかし1件版→2件版→3件版とincremental rewriteすると `今日本どカレーが好きです。` へ壊れた(`probe_topic_newline_rewrite.py`)。調査で、EOS後newlineが次episode先頭へ混入し、compactionが同一logical promptを別promptと見なすbugを発見。prompt開始/separatorをnormalizeするよう compactionを修正するとcache上は最終episodeだけになる。それでも壊れたままで、momentumを0にしても変わらず、fast memoryを0にすると別のgeneric wrong outputになった。つまりcopy cache compactionだけでは過去rewriteのfast-memory痕跡を消せず、かつcopy再生自体もfast-memory形成に依存している可能性が高い。

この切り分けを受けて、reconsolidation有効時はevent write時にcanonical episodeをcopy cacheへ書かず、persistent indexだけを更新するようにした。canonical episodeはquery時にindexから最新状態で作る。これで映画time圧縮・時間横断・複数action topic queryの実HTTP regressionは全てexactになった。ただしquery→追加write→再queryのinterleave運用ではcanonical aggregateのrewriteが再び発生するため、根本解決ではない。次の核心課題はcopy-cache-only write、fast-memory forgetting、またはrewriteを新episode追加で済ませるmemory設計。

## 65. rewrite干渉の主因はcopy write gateによる途中entry invalid化(2026-12-06)

`semantic_update` を分離してrewrite条件を比較した。copy-cache-onlyでも最終episodeを一度だけ書けばexact、しかし1件版→2件版→3件版のincremental rewriteでは壊れる。semantic updateを最初だけ・最後だけ有効にしても壊れたため、#64で仮説化したfast-memory痕跡は主因ではなかった。

`probe_rewrite_cache_surgery.py` でcacheを直接調べると、rewrite後cacheの表面token列は最終canonical episodeだけなのに、2件目先頭 `今日` の後の `音` だけ `valid=False` になっていた。生成は `昨日音楽を聞きました\n今日` まで進み、その `音` でchainが切れて `今日本語で答えます。` へ落ちる。原因はadaptive write gateである。rewrite対象は既知内容なのでsurpriseが低く、`write_gate` がthresholdを下回り、同じtoken列を再書き込みした時に途中entryがinvalidになる。つまり「canonical viewの再構成」を「新規経験の学習」と同じnovelty-gated writeで扱っていたことが干渉の正体だった。

そこでreconsolidation専用に `semantic_update=False` と `copy_write_force=True` を追加した。semantic memoryは更新せず、copy cacheには全entryを強制的に有効なworking-memory entryとして書く。forced copy-only rewriteでは `音` もvalidになり、3件newline aggregateをexact再生できた。`probe_interleaved_event_rewrite.py` ではquery→追加event rewrite→再queryを1/2/3件で逐語確認し、全てexactだった。実HTTP regressionでもevent memoryのtime圧縮・時間横断・複数action recall、fact reconsolidation、訂正、矛盾処理は全てexactを維持した。controlled benchmarkもscaling 49/49、canonical manyfacts 76/76で退行なし。

判断: persistent indexから再構成されるcanonical episodeは派生viewなので、semantic/fast memoryを再度学習させる対象ではない。一方copy cacheへ書くなら、noveltyに応じて途中を抜いてはいけず、episode全体をcompleteに書く必要がある。追加ablationでは、value magnitudeは通常のwrite gateに任せて `valid` だけ強制してもproduction設定でexactだった。direct copy offではfull value forceでもcopy-only fresh stateでは失敗したため、value scale差よりdirect copy/valid chainが主因である。残リスクはforceを使いすぎるとnoiseもworking memoryへ入ることなので、現状ではreconsolidation経路だけに限定する。なおcap160 hierarchical memory 10/10、noise history 20/20も維持した。

## 66. event反復回数をpersistent indexへ追加(2026-12-06)

これまで同じeventを2回話しても `event not in events` でdedupeされ、反復した経験は残らなかった。topic eventsと `__order__` はuniqueのまま、`__counts__[event]` だけを増やす形にした。これによりwrite順は重複させず、回数だけpersistent indexへ保持できる。

canonical化では `昨日映画を2回見ました` のように、time+topicの直後ではなく `を` の後へ回数を入れる。同一actionで時間だけ違い、かつ全部1回なら従来どおり `今日・今朝に映画を見ました` へ圧縮し、どれかが2回以上ならnewline列のまま回数入りeventへ分解する。

`test_server_event_repetition.py` では `昨日映画を見ました` を2回+`今日映画を見ました` を1回書き、`映画の経験は？` が `昨日映画を2回見ました\n今日映画を見ました。`、cache clear後もexact、`昨日何をした？` も `昨日映画を2回見ました。` とexactだった。`__order__` は重複せず、既存event regression(time圧縮・時間横断・複数action)も全てexactを維持した。残課題は回数の訂正/取消し、漢数字/数字表現の選択、多数回・長期運用での確認。なおqueryで1回版をreconsolidateした後に2回目をwriteして再queryするinterleave rewriteでもexactを確認した。

## 67.否定形correctionでevent削除(2026-12-06)

`いや、昨日映画を見ていません` のような否定形correctionをevent削除として扱う最小版を実装した。correction prefix付きの `XをYません/なかった` をparseし、同じtime+topicの既存eventが1件なら削除する。同time+topicに複数ある場合は、否定actionと肯定actionの先頭1字が一致するものだけへ絞る。削除時はtopic eventsだけでなく `__order__` と `__counts__` からも除く。

`test_server_event_correction.py` では `昨日映画を見ました`+`今日映画を見ました` をwriteし、否定correction後に `映画の経験は？` が `今日映画を見ました。`、cache clear後もexact、`昨日何をした？` はunknown fallbackになった。既存event regressionとrepetition regressionも全てexact。限界は、否定形を独立した経験としては保存しないこと、複数候補の曖昧なcorrectionはno-opになること、回数の一部取消しや置換型correction（`見たのでなく読んだ`）は未対応なこと。

## 68. casual past eventもparse対象へ追加(2026-12-06)

event parserを `ました/した` だけでなく終止形 `た/だ` まで広げ、`昨日音楽を聞いた` `今日音楽を録音した` `今朝音楽を編集した` をeventとして保存できるようにした。canonical answerは入力のcasual形をそのまま保持し、敬体へ意味を変えて正規化しない。既存event regressionではpolite movie eventsとcasual music eventsの混合でも、time圧縮・時間横断・複数action recallが全てexactだった。場所・否定・未来・複文や、casual/politeをまたぐ同一event判定は未対応。

## 69. wrong lock-inはretrieval confidenceでは検出できず、serverはquery限定でexact-match gateを採用(2026-12-06)

partial topicのwrong lock-inについて、正しいqueryとwrong queryのcopy retrieval重みを比較した。正しい `好きな日本語は？` でも初手copy weightは0.7072、wrongな `好きな日本語教育は？` では0.8026とむしろ高く、hidden/sparse scoreもほぼ同じだった。したがってretrieval confidenceやaccess countからwrong episodeを弾くことはできない。類似したkeyが強く返るのはcopy retrievalの正常動作であり、episodeが正しいかはprompt token列の構造的な完全一致で判定する必要がある。

`COPY_REQUIRE_EPISODE_MATCH=1` はcopy cache単体ではwrong exact replayを防ぐが、未知queryの自由生成がgibberishになる。server側ではunknown fallbackがあるため、question-shaped prompt(`？\n応答: `で終わるもの)に限定してexact-match gateをdefault onにした。非questionのnoiseや通常応答には適用しない。同時に `Xは何？` をfact queryとしてcanonicalize/unknown fallback対象へ追加した。

検証では、wrong query `好きな日本語教育は？` がgateなしでは `かつての日本領だった国です。` をexact replayし、gateありではwrong exact replayが消えた。正しいqueryはgateありでもexact維持。server regressionでは `映画は何？` がcache clear後に `家族で見るものです。`、`未知語は何？` がunknown fallback、既存fact correction/conflict処理も全てexactだった。限界は、gateをすり抜ける非question形式のwrong replayが残ること、standaloneでは未知queryの出力品質が悪いこと、wrong episodeの「意味的に近いが正しい」場合を区別する仕組みはまだないこと。

## 70. 置換型correctionでevent更新(2026-12-06)

`いや、昨日映画を見たのでなく本を読んだ` 型のcorrectionを最小対応した。correction prefix後の `XをYのでなく/のではなく/ではなくZ` をparseし、旧event候補が一意なら削除し、positive側を新しいeventとしてpersistent indexへ書く。positive側に時間語がなければ否定側の時間語を継承する。旧eventが見つからなくてもpositive側は学習する。

`test_server_event_replacement.py` では `昨日映画を見ました`+`今日映画を見ました` の後に置換correctionを行い、`映画の経験は？` が `今日映画を見ました。`、`本の経験は？` が `昨日本を読んだ。`、`昨日何をした？` も `昨日本を読んだ。` になった。cache clear後reconsolidateでもmovie/bookともexact。`いや、今日寿司を食べていません。味噌汁を飲みました` のような否定文+肯定文の複文でも、否定側を削除しpositive側へ時間語を継承できた。action先頭が合わないcorrection（保存済み `作りました` に対する `食べていません`）は unrelated eventを消さずno-opになることを確認した。否定形削除・反復回数・casual/polite混合の既存regressionは全てexactを維持した。限界は、回数付きeventの一部だけ置き換える意味解釈をしないこと、複数候補がある旧eventは一意な場合だけ削除すること、action一致判定が先頭1字の heuristic なこと。

## 71. 主語・時間助詞つきeventの正規化(2026-12-06)

`私は今日は音楽を聞いた` のような文がparserに入らず、topicが `私は今日は音楽` へ歪む/保存自体されない問題があった。event memoryはユーザー自身の経験を保持する前提なので、文頭の `私/僕/俺/わたし/ぼく/おれ + は/が` を落とし、time語直後の `は` も落としてcanonical eventへ正規化した。positive側のreplacement/correctionにも同じ正規化を適用した。

`test_server_event_replacement.py` では `私は今日は音楽を聞いた` をwrite後、`音楽の経験は？` が `今日音楽を聞いた。` をexact再生し、persistent indexにもsubject/time particleなしで保存された。既存のcompound replacement・mismatch no-op・movie/book replacement・cache clear後reconsolidateは全てexactを維持した。`昨日私は...` / `昨日は私は...` のtime語直後の一人称主語も落とせることをparser assertionで確認した。限界は、三人称主語、場所/対象助詞、canonical eventへ主語を残す必要がある用法は未対応なこと。

## 72. `知りたい` 形式をfact queryへcanonicalize(2026-12-06)

wrong lock-in対策で残っていた非question形式の一部として、`Xについて知りたい` / `Xを知りたい` / `Xを説明して` / `Xについて説明して` / `Xが気になる` をfact queryとして `好きなXは？` へcanonicalizeした。canonical後はquestion-shaped promptなのでexact-match copy gateも効く。query形は2箇所に重複していたため `FACT_QUERY_RE` へ集約した。server regressionでは `映画について知りたい` と `映画を説明して` がcache clear後に `家族で見るものです。`、`未知語を知りたい` と `未知語が気になる` がunknown fallbackになり、既存の `とは/は何` query、fact correction/conflict処理も全てexactを維持した。残る非question形式はusageを見て追加する。

## 73. 回数correctionでevent countを明示更新(2026-12-06)

`いや、昨日映画を見たのは2回だけ` 型のcorrectionを追加し、既存eventの `__counts__` を増減ではなく明示値へ置くようにした。数字 `2` と漢数字 `二` の両方を入力可能にし、canonical表現は従来どおり数字へ統一する。`1回` へ戻した場合はcount表示が消え、`0回` はevent削除として扱う。対象eventの同定は従来どおりtime+topic+action先頭のheuristicで、候補が無い/曖昧ならno-opである。

`test_server_event_count_correction.py` では同じeventを3回writeして `昨日映画を3回見ました。` を確認し、`2回だけ` correction後は `昨日映画を2回見ました。`、cache clear後もexact、`一回だけ` correction後は `昨日映画を見ました。`、`昨日何をした？` もexact、`0回だけ` でunknown fallbackへ戻った。repetition regressionとreplacement/compound/mismatch regressionも全てexactを維持した。限界は、自然な `1回分は違う` のような部分取消しを推論するのでなく明示回数置換だけであること、`十一` 以上の漢数字や `一度` 表現は未対応なこと。

## 74. rewrite重要度+canonical write forceで更新済みfactを保持(2026-12-06)

Q19の残りだったwrite時重要度を最小実装した。exact prompt重複compactionで新版へaccess countを引き継ぐ際、`COPY_REWRITE_BOOST` だけ加算する。server defaultは1で、ユーザーがfact/eventをrewrite/訂正したepisodeはone-shot noiseより eviction されにくい。architecture側defaultは0のままなので、純粋なcopy-cache benchmarkでは従来挙動を再現できる。

併せて、serverがcanonical memory text(fact/event/time episode)を書く時は `copy_write_force=True` にした。semantic memoryは従来どおり更新するが、copy cache entryのvalidだけは強制する。これはreconsolidation専用だったforced writeを、selective write済みのcanonical user memoryへ拡張したもの。通常writeのままだと、rewrite済みepisodeがevictionを生き残ってもadaptive write gateが途中entryをinvalidにし、`かつての日本��かつての日本�ラーだった国と訂正です。` のようなcorrupt replayになり得ることが分かったため。

`test_rewrite_importance.py` では同じtopicをbase→rewrite済みvalueへ更新し、その後one-shot fact 12件でcap180を超過させた。forceなし+boostなしではevict後にwrong replay、forceなし+boostありではepisodeは残るがcorrupt replay、forceあり+boostなしではevictされてwrong replay、forceあり+boostありだけが `かつての日本領だった国と訂正です。` をexact再生した。つまりimportance boostとcomplete writeは独立ではなく、両方必要。

regressionはscaling 49/49、episode eviction 4/4、interleaved important 3/3・latest rewrite維持(recent one-shot 1/2の従来tradeoff)、server reconsolidation/fact query/correction/conflict、event repetition/replacement/count correctionが全てexactだった。残課題はboostの無限蓄積上限、event aggregateの頻繁rewriteがimportanceを過剰に上げないか、write-back consolidationと意味的重複の扱い。

補足として `test_server_rewrite_importance.py` で実HTTP経路も測った。cap80では eviction が発生せずboost有無で差が出ず、cap70ではcorrected episodeはboost有無に関わらずworking memoryから消える。ただし最終回答はpersistent indexからreconsolidateされるため両条件でexactだった。つまり小cap実サーバでは (a) rewrite importanceだけでは eviction raceを解けない、(b) 正解性はindexが救う、(c) cache残存率は別途設計が必要、というnegative resultである。cap60/70では新版episodeがcompleteする前に旧episodeがevictされ、compactionのaccess継承自体が起きない可能性がある。保護機構の試作はまだ採用していない。

## 75. cap70の失敗はcompaction raceではなくepisode長の monopoly(2026-12-06)

#74補足の「rewrite完了前eviction」仮説を `probe_rewrite_eviction_race.py` でsegment単位に可視化した。cap70ではrewrite episode長30に対し、後続filler episodeの1件が長さ57あり、incomplete episode保護により30+57>cap70を満たす配置がそもそも不可能だった。この場合evictionはcompaction raceではなく、新しい大きなepisodeを書き込むために既存complete episodeを全て捨てるしかない。つまりcap70はimportance評価ベンチとして不適切だった。保護機構試作も効果がなくrevertした。

実HTTP testを修正し、cap90・filler6件・各fillerを1回queryしてaccess1へ揃えた。corrected factはwrite時のrecall相当でboostなしでもaccess1になるため、one-shot fillerだけでは差が出ず、同じaccess1の競合を作る必要があった。この条件ではboostなしはcorrected episodeがcacheから消え、boostありはaccess2で残存した。最終回答は両条件でexactだが、これはpersistent indexのreconsolidationによるもので、working memory残存率はboostありだけ改善した。

またcacheにはchunk先頭の `ユーザー: ` が書かれないため、canonical episodeの存在/アクセス計測はfull sequenceだけでなく `canonical[1:]` も見る必要がある。これを直すまでaccessが0に見えていたのは計測artifactだった。結論として、#74のrewrite importanceは実HTTPでも小さなcap競合下で有効。一方で、単一大episodeがcapの大部分を占めるとfrequency/importanceに関係なく追い出される設計限界が残る。

## 76. 回数の部分的な取消し(2026-12-06)

Q24の残課題だった自然な部分取消しの第一歩として、`いや、昨日映画を見たのは1回分違う` / `1回分は違います` 型を回数の減算correctionとして解釈するようにした。絶対回数訂正 `N回だけ` は上書きだが、`N回分違う` は現在回数からNを引き、0以下ならevent削除として扱う。

実HTTP regressionでは3回記録→`2回だけ`訂正→cache clear後も2回→`1回分違う`で1回へ減算、`一回だけ`の日本語数詞訂正、時間横断query、0回削除がすべてexactだった。event repetition/replacement regressionも無退行。

残る限界は、この形式は明示的な回数差分だけを扱うparser拡張であり、「そのうち1回は違う」「最後のは嘘」など対象を特定しない自然言い換えは未対応。また減算は現在のaggregate countに依存するため、どの個別発話が誤りだったかの履歴までは保持していない。

## 77. 相対日付表現のcanonical化(2026-12-06)

Q24の時間表現を1段拡張し、`おととい` / `一昨日` / `N日前` / 日本語数詞の `二日前` をevent timeとして受理するようにした。event indexへはcanonical formへ統一して保存し、`おととい`・`一昨日`・`二日前`はすべて `2日前` へ正規化する。query側も `2日前は何をした？` / `一昨日何をした？` / `おとといは何をした？` を同じcanonical time queryへ寄せる。

実HTTP testでは `おととい映画を見ました` と `二日前本を読んだ` を書き込み、3種類のquery表現すべてで `2日前映画を見ました\n本を読んだ。` をexact再生できた。cache clear後もpersistent indexからreconsolidateでき、未知の `3日前` はunknown応答だった。event memory/count correction/replacement regressionは無退行。

これは相対表現同士のcanonical化であり、真の日付解決ではない。`昨日` と書かれたeventが翌日も `昨日` のまま残る問題は未解決で、恒久運用にはwrite時の絶対日付metadataとquery時relative date解決が必要。

## 78. 対象省略の回数取消し(2026-12-06)

`いや、そのうち一回は違う` のようにtopic/actionを省略した回数取消しを追加した。現行event memoryは同一eventをaggregate countとして保持するため、どの個別発話が誤りかを特定できなくても、countを1減らすだけでtopic/time回答の整合は取れる。対象は直近に書かれたeventとみなすshortcutで、会話中の参照解決ではない。

実HTTP regressionでは `今日音楽を聞いた` を2回書いた後、`いや、そのうち一回は違う` で `今日音楽を聞いた。` へ減算できることを確認した。既存の3回→2回訂正、cache clear後再生、明示差分減算、0回削除、time queryは無退行。

残る限界は、直近write以外を指す場合や複数eventをまたぐ参照には対応していないこと。`最後のは嘘` `さっきの話` のような指示語は、write orderではなくdiscourse stateが必要。またaggregate countだけでは日付またぎ反復の内訳を表現できない。

## 79. bare correctionの discourse 参照(2026-12-06)

#78のbare count correctionは直近writeを指すだけだったため、直近に別topicを書くと誤ったeventを減らす問題があった。そこでserver内に最小限のdiscourse stateを追加し、event writeだけでなく、topic/time queryで実際に参照したeventも `DISCOURSE_LAST_EVENT` へ記録するようにした。bare correctionはまずこの参照eventを使い、無効ならwrite orderの末尾へfallbackする。

実HTTP regressionでは `昨日漫画を読みました` ×2の後に `今日音楽を聞いた` を書き、`漫画の経験は？` を挟んでから `いや、そのうち一回は違う` とした場合でも、音楽ではなく漫画が1回へ減ることを確認した。既存のcount correction regressionは無退行。

残る限界は、参照が1eventだけの単純なlast-event pointerであること。`最後のは嘘` `さっきの話` のような指示語や、複数event・複数話者・server restartをまたぐ会話参照は未対応。

## 80. 指示語によるbare delete(2026-12-06)

`いや、最後のは嘘` / `さっきのは違う` / `直前のは違います` 型を、last referenced eventの削除correctionとして扱うようにした。bare count reductionと同じ `bare_correction_target()` を使い、topic/time queryで参照したeventを優先し、無効ならwrite order末尾へfallbackする。

実HTTP regressionでは、昨日/今日の映画eventから昨日分を削除した後、音楽を書いても `映画の経験は？` で映画を参照し直せば、`いや、最後のは嘘` が音楽ではなく今日の映画eventを削除することを確認した。映画はunknownへ戻り、音楽は残る。count correction regressionも無退行。

残る限界は、参照できるのが1eventだけで、`最後の2件` `さっきの映画と音楽` のような複数参照や、発話単位の履歴を必要とする取消しは未対応。またこのdiscourse stateはserver process内だけで、restart後はwrite order fallbackになる。

## 81. casual fact queryのcanonical化(2026-12-06)

wrong lock-in対策のexact-match gateが効くquery形を増やし、`Xって何？` / `Xって何ですか？` / `Xはどんなもの？` / `Xはどういうもの？` / `Xを知ってる？` / `Xについて知っていますか？` 系もfact queryとしてcanonicalizeするようにした。これらは正解時だけでなく未知語でもunknown fallbackへ進むため、類似episodeのwrong replayを防げる。

実HTTP regressionでは `映画は家族で見るものです` に対し、`映画って何？` `映画はどんなもの？` `映画を知ってる？` がすべてexact、未知語の `未知語って何？` がunknown応答になることを確認した。既存のreconsolidation/correction/conflict regressionも無退行。

残る限界は、これも表面形の列挙であり、`Xってどういう意味？` `Xのこと教えて` など未登録の言い換えは残る。個別regexを増やし続ける境界と、intent分類へ移る境界は未決定。

## 82. long-term importance metadataのre-seed(2026-12-06)

ai-chat id7の提案に沿い、access/importanceをcopy cache entryだけに依存させない第一実験を入れた。fact/event/time queryで `knowledge_index.__importance__` にprompt種別key単位の回数を記録し、cache miss後のreconsolidation時に、その値を新しく書いたcanonical episodeのaccessへseedする。copy cache内のaccessは従来どおり揮発するが、長期頻度はpersistent index側に残る。

実HTTP cap90 testでは、important factを1回query後にaccess1のfiller群で一度evictし、再queryでreconsolidateしてから別のaccess1 filler群を書いた。seedなしではimportant episodeはsecond wave後にcacheへ残らず(access0)、seedありではaccess3で残存した。最終回答は両条件でexactだが、これはpersistent indexが救っているためで、working memory残存率はseedありだけ改善した。reconsolidation/event memory regressionは無退行。

残る限界は大きい。importanceは無限増加し、recency decayや上限がない。queryごとにknowledge JSONを保存するためI/Oが増える。seedはreconsolidation時だけで、初回writeやrewrite writeには適用していない。またmetadataを `knowledge_index` 内の内部keyへ置いたのは実験shortcutで、将来的には独立schemaか専用storeに分けるべき。

## 83. canonical write時のimportance seed(2026-12-06)

#82の残課題だったwrite時seedを追加した。`generate` がcanonical fact/event/time memoryを書く時も、memory textのprompt種別keyからpersistent importanceを引き、書き込んだepisode accessへseedする。これによりreconsolidationだけでなく、evict後のrewrite/correction writeでも長期頻度を引き継げる。

cap90実HTTP testでは、importance2のfactをaccess1のfiller群でevictした後、correctionでcanonical rewriteした。seedなしでは新しいcorrected episodeのaccessは0、seedありでは2となった。つまりcache上の旧episodeが既に無く、compactionによるaccess引き継ぎが起きない条件でも、prompt key metadataからimportanceを復元できる。reconsolidation regressionは無退行。

残る限界は#82と同じく、無限増加・decay/上限なし・queryごとのJSON保存I/O・metadata格納場所が実験shortcutなこと。

## 84. 相対日付のwrite-time絶対日付解決(2026-12-06)

`今日/昨日/N日前/おととい` 系eventについて、write時に `relative offset + 当日日付` から絶対日付を `experience_index.__dates__` へ記録し、time-crossing queryは表面prefixではなくtarget absolute dateで選択するようにした。回答文はquery時の相対日付へretimeする。`先週/先月/去年/最近` や無時間eventは従来どおり表面prefix fallback。

固定日付testでは、2026-12-06に書いた `おととい/二日前` eventが翌日2026-12-07には `昨日` ではなく `3日前` queryへ移り、回答も `3日前映画を見ました...` へ更新された。cache clear後・同義語・unknown・既存event memory regressionは無退行。

shortcut: 同一eventが複数日にまたがる場合はdate listだけを持ち、回数はevent単位の総数のままなので日別回数は不正確。日別回数が必要になったらevent instance schemaへ移行する。既存dataにdate metadataがないeventは従来の表面prefix一致へfallbackする。

## 85. importanceの上限と時間decay(2026-12-06)

prompt key単位のpersistent importanceを単純な無限countから、日付stamp付きscoreへ移行した。lazyに日数差を計算し、defaultでは半減期7日で指数decay、上限8で饱和させる。scoreはworking memoryの優先度metadataであり、persistent index内の知識そのものはdecayでも消えない。`IMPORTANCE_HALF_LIFE_DAYS` / `IMPORTANCE_MAX` で無効化・調整できる。

固定日付testでは、3回query済みfactをcache clearして再queryした時、seed後のcache accessは同日5.0、7日後3.5、14日後2.75となった。query成功時のaccess加算が+1乗るため、対応するpersistent importanceは4.0/2.5/1.75で、半減期7日の指数decayと一致する。10回queryではpersistent importanceが8.0で饱和し、cache access9.0に対応した。既存のreconsolidation/rewrite seeding regressionは無退行。

残る限界は、半減期7日と上限8が初手のheuristicで実使用分布から較正していないこと、queryごとにknowledge JSONを保存するI/Oが残ること、date metadataのない旧numeric scoreは当日stampとしてmigrationされ過去decayが適用されないこと。

## 86. importance専用storeとbatched flush(2026-12-06)

importance metadataを `knowledge_index.__importance__` から専用JSON `hermes_knowledge_importance.json` 相当へ分離した。default pathはknowledge file名から派生し、`IMPORTANCE_PATH` でoverrideできる。旧internal keyはserver起動時に専用storeへ移し、knowledge fileから除去する。numeric legacy scoreを含むmigrationを一時fileで確認した。

query時I/Oはwrite回数batchingで削減した。importanceは知識本体ではなくcache優先度の近似metadataなので、defaultでは10回updateごとにflushし、process終了時に `atexit` で残りを書く。`IMPORTANCE_FLUSH_EVERY=1` で従来どおり毎回flushできる。3回flush設定で2回目はfile未生成、3回目にfile生成されることを確認した。

JSON write probeでは、100/1000/10000 keyでknowledge全体writeは0.131/0.850/10.710ms、importanceのみwriteは0.106/0.597/6.414msだった。専用store化だけでは1.2-1.7倍程度だが、batchingにより大規模時のfull write頻度を1/10へ減らせる。importance decay/cap regressionは無退行。

shortcut: crash時は最大9回分のimportance増分を失う。知識本体ではなくworking memory優先度なので許容するが、厳密な頻度統計が必要なら `IMPORTANCE_FLUSH_EVERY=1` かtransactional storeへ移行する。

## 87. eventの日別回数とtopic queryの再日付化(2026-12-06)

`experience_index.__dates__` をevent -> date listからevent -> `{date: count}` へ移行し、同一surface eventが複数日にまたがる場合でも日別回数を保持するようにした。time-crossing queryではtarget dateのcountだけを使う。topic queryでもeventを日別occurrenceへ展開し、現在日付から見たrelative timeへretimeしてから出力する。これにより `昨日音楽を聞いた` を2日連続で書いた場合でも、`音楽の経験は？` が誤って `昨日音楽を3回聞いた` と全件を昨日へ寄せず、`2日前...` / `昨日...2回` に分かれる。

固定日付testでは、2026-12-07と2026-12-08に同じ `昨日音楽を聞いた` を書き、2026-12-08時点で `昨日` queryは1回、`2日前` queryも1回、その日の2回目write後は `昨日音楽を2回聞いた` になることを確認した。topic queryは `2日前音楽を聞いた\n昨日音楽を2回聞いた。`、metadataは `{2026-12-06:1, 2026-12-07:2}`、総countは3だった。event memory/repetition/count correction regressionは無退行。

shortcut: 複数日にまたがるeventへの回数correctionはtotal countだけを更新し、対象dateへの配分はしない。単一日付eventだけcorrectionをdate countへ同期する。legacy date listは単一日付ならtotal count、複数日付なら各1回として近似読み出しする。`先週/先月/去年/最近` はday offsetを持たないため絶対日付化されない。

## 88. 複数日またぎeventへの日付別count correction(2026-12-06)

#87の残課題を修正した。明示count correction/reductionは発話時点のtime語からtarget absolute dateを計算し、そのdateのcountだけを変更する。total countはdate countの合計へ再計算する。bare reductionは参照eventの最新occurrence dateを対象にする。correction候補検索もsurface time prefixだけでなく、target dateを持つeventをtopic/actionから探す。これにより、元eventが `昨日...` というsurfaceで保存されていても、翌々日に `2日前...のは1回分違う` と言えば対応するoccurrenceを減らせる。

固定日付testでは `{2026-12-06:1, 2026-12-07:2}` のmusic eventに対し、2026-12-08の `昨日...1回だけ` が `{12-06:1,12-07:1}` / total2へ補正され、topic queryはcount1同士なので `2日前・昨日に音楽を聞いた。` へ圧縮された。続く `2日前...1回分違う` で12-06だけ削除され、topic queryは `昨日音楽を聞いた。`、`2日前` queryはunknown、total1になった。単一日付のcount correction/delete regressionは無退行。

shortcut: 否定deleteとreplacementは依然event全体を消し、複数日のうちtarget dateだけを残さない。bare correctionは参照した時間ではなく最新occurrenceを選ぶ。週/月などday offsetを持たないtime語は対象外。

## 89. delete/replacementのdate scope化(2026-12-06)

#88の残課題を修正し、否定deleteとreplacementもtarget absolute date単位で適用するようにした。`昨日XをYていません` は昨日分のoccurrenceだけを削除し、別日分の同じsurface eventは残す。replacementもnegative側time語の日付だけ削除してpositive eventを書く。対象dateが1件しかない場合は従来どおりevent全体を削除する。bare deleteはcount correctionと同じく最新occurrence dateを対象にする。

固定日付testでは、`{2026-12-07:1, 2026-12-08:1}` のmusic eventに対し、2026-12-09の `昨日音楽を聞いていません` が12-08だけを消し、12-07分は `2日前` queryで残ることを確認した。再write後の `昨日音楽を聞いたのでなく本を読んだ` でもmusicの12-08分だけが消え、12-07分は残り、bookは `昨日何をした？` で返った。単一日付のdelete/replacement regressionは無退行。

shortcut: bare delete/reductionは参照されたtime queryのdateではなく最新occurrenceを選ぶ。複数event参照や、`2日前の方を消して` のような明示的なoccurrence参照は未対応。

## 90. bare correctionに参照occurrence dateを使う(2026-12-06)

discourse stateをeventだけでなくoccurrence dateも持つようにした。time-crossing queryではtarget date、topic queryでは最新occurrence date、event writeではwrite先dateを記録する。`そのうちN回は違う` / `最後のは嘘` はこの参照dateに対してcount reduction/deleteを行う。部分削除で参照dateが消えた場合は残っている最新dateへ参照を移す。

固定日付testでは、`{2026-12-07:1, 2026-12-08:1}` のmusic eventがある状態で `2日前何をした？` に一度答えてから `いや、最後のは嘘` とすると、最新の12-08ではなく参照していた12-07だけが消えることを確認した。12-08のmusicは `昨日` queryで残り、`2日前` はunknownになった。単一日付のbare count/delete regressionは無退行。

shortcut: 参照は発話単位履歴ではなく直近1件だけ。time queryが複数eventを返した場合は末尾eventだけを参照対象にする。`2日前の方を消して` のような明示occurrence参照は未対応。

## 91. fact query形の追加canonical化(2026-12-06)

wrong lock-in対策のexact-match gateが効くfact query形を追加した。`Xとは何？` / `Xは何なの？` / `Xって何なの？` / `Xってどういう意味？` / `Xはどういう意味？` / `Xってどういうこと？` / `Xはどういうこと？` / `Xのこと(を)教えて` / `Xについて教えてほしい` / `Xを教えてほしい` / `Xのこと(を)知ってる？` をcanonical fact queryへ寄せる。

実HTTP regressionでは `映画ってどういう意味？` と `映画のこと教えて` がcache clear済みfactをexact再生し、未知語の `未知語ってどういう意味？` がunknown fallbackになった。追加した11形式のregex適合と既存reconsolidation/correction/conflict regressionは無退行。

残る限界は変わらず表面形列挙であること。ただし現状は「意味を推論するintent分類」ではなく、明示的な質問suffixをcanonical schemaへ写しているだけなので、しばらくは列挙でよい。汎化が必要になるのは、助詞省略・音声ゆれ・複合語分解を扱い始めた時と考える。

## 92. time query参照の全件否定(2026-12-06)

time-crossing queryで参照した時間語をdiscourse stateへ保持し、`いや、全部は嘘` / `いや、すべて違う` をそのtime queryで返ったevent群への削除として扱うようにした。個別event削除と同じくtarget absolute date単位で消すため、別日に同じ種類のeventがあれば残る。

固定日付testでは、2026-12-08のmusic/bookを `昨日何をした？` で参照した後 `いや、全部は嘘` とすると、両方の12-08 occurrenceだけが消え、`昨日` はunknownになることを確認した。一方、12-04に書かれたbook eventは残り、`本の経験は？` では `5日前本を読んだ。` へretimeされて返った。count/delete correction regressionは無退行。

shortcut: 全件参照は直近のtime-crossing queryだけ。topic queryの全件参照、時間範囲またぎ、`音楽のだけ全部嘘` のようなfilter付き全件否定は未対応。

## 93. GPU環境構築・再現検証・naive CUDA学習速度測定(2026-12-06)

GPU活用の学習系実験に向けた足場作り。新Windows VM(Xeon Platinum 8259CL 8vCPU)にTesla T4(15GB)が搭載されていたため、driver 596.86をpnputilでinstall(reboot不要)し、torch 2.6.0+cu126で `torch.cuda.is_available()=True` を確認。repo blueprintにdriver+CUDA torch venv構築を入れたので次session以降は最初からGPU利用可能。

### benchmark再現(v7digit、CPU)

server既定の推論env(COPY_CHAIN_BOOST=2/COPY_DIRECT_BOOST=16/threshold0.5/hidden_min0.18/COPY_EPISODE_PROMPT_BOOST=4)を明示した場合:
- kanji 10/10・realword 10/10・scaling 49/49・multiturn全level 10/10・interference 20/20+8/8+10/10・longkanji 8/8・longvalue len12-40全て5/5
- wiki80 canonical/`は何`/`教えて`/`とは` 全て **80/80**
- manyfacts **74/76**(文献値76/76)。失敗2件はfacts-40の `こごえま`/`ハが` でwrong retrieval/truncation型。torch cpu-only buildでもcu126 buildでも同一2件で決定的に再現するため、torch build差ではない。元sessionとの数値環境差か、#41以降のarch変更による微小な挙動差の可能性。facts-40はcrowdingの境界域なので再現noteとして記録
- **罠**: COPY_EPISODE_PROMPT_BOOSTはeval script側default 0で、env未設定だとwiki80はcanonical/paraphraseとも **38/80** まで落ちる。`evalenv.sh` を追加したので `source evalenv.sh` してからevalを回すこと

### chain training再現

`INIT_CHECKPOINT=v7digit` + arch env TOKEN_KEY/MEMORY_AFTER_ATTENTION/NGRAM/TRIGRAM/SPARSE/REPEAT/LENGTH_KEY/COPY_CACHE/CACHE_GATE/HIDDEN_KEY/SPLIT_KEY_SCORE/MEMORY_KIND=dual/MEMORY_DIM=64 で 63/63 tensor全shape一致loadし30iter完走。学習pipelineは新VMでそのまま回る。`train_japanese_instruction.py` に `TRAIN_DEVICE` env(default cpu)を追加——copy_token_embedding_weightはplain attributeで `.to()` では移動しないため再代入が必要だった(numericsはcpu defaultで不変)。

### CPU vs GPU学習速度(probe_train_speed.py、batch8、QUERY_UPDATE=0=採用training config)

| loss型 | CPU ms/iter | T4 ms/iter | 倍率 |
|---|---|---|---|
| instruction | 45.4 | 28.6 | 1.59x |
| wiki_lm | 45.1 | 29.5 | 1.53x |
| episodic | 529.8 | 641.7 | 0.83x |
| distractor | 365.6 | 406.2 | 0.90x |

QUERY_UPDATE=1だとinstruction/wikiもwrite pathに入り500-650ms級まで悪化するため、採用config(QU=0)でread-onlyなのは正しい設計。write path(cat連発+sequential position loopのtiny op)はkernel launch overhead支配でGPUが**遅い**。GPU utilは20-40%でcompute非饱和を確認。

### batch scaling(episodic loss)

| device | batch | ms/iter | samples/s |
|---|---|---|---|
| cuda | 8 | 578.7 | 13.8 |
| cuda | 32 | 770.5 | 41.5 |
| cpu | 8 | 461.0 | 17.4 |
| cpu | 32 | 1167.9 | 27.4 |

GPUはbatch4倍で時間1.33倍のみ(launch-boundのためほぼタダ)でthroughput 3倍、bs32ではGPUがCPUの1.5倍。CPUもbs32で1.6倍に改善するため、**まずCPUでbatch拡大を試す価値がある**。batch拡大は学習dynamicsを変えるため、収束品質のeval検証が採用条件。

### 示唆と次候補

1. naive CUDA移植はwrite-heavy lossで遅い。GPU活用の本筋は(a)batch拡大、(b)width transplant先の大容量モデル学習(compute heavyになるほどGPU有利)、(c)write path自体の再構成
2. write pathの `torch.cat` 連発をprealloc+index writeへ変えるとCPU/GPU両方が速くなる可能性。numerics非変を確認しながら試す価値あり——CPU実用性thesisに直接寄与する
3. ユーザー実使用レポート: `犬は哺乳類です` write→ack正常の後 `犬について教えて` で `よぴよゲよずぱウです。` 型のkana gibberish。`哺乳類` はvocab640未収録でbyte copy対象。benchmarkに無い実運用失敗型として次の切り分け対象

## 94. 実運用gibberish再現——正解QAのcontext echoがwrong episode lock-inを引く(2026-12-06)

ユーザー実使用レポート(猫fact→雑談→「犬は哺乳類です」→「犬について教えて」でkana gibberish)をfresh serverで再現検証した。

### 切り分け結果

1. fresh memoryでは `犬は哺乳類です` → `犬について教えて` は正しく `哺乳類です。`(write/retrieval経路は単体では健全)
2. noiseを含む完全な会話列で再現成功: `み日9ーてばな見み日本語モデルです。` 型gibberish
3. **persistent knowledge_indexは正しい**(`犬:[哺乳類]`)。污染はwriteではなくretrieval/生成層
4. 同じmemory状態でnoiseなしcontextなら正解——**原因はmemoryでなくconversation context**
5. bisect: noise turn(unknown応答)は無害。**原因は正解したcat QA pair**(`猫について教えて`+`小型の哺乳類と夜行性です。`)がcontextにあること
6. ablation: cat queryだけ(応答なし)だとdog queryに**catの答えをそのまま再生**(`小型の哺乳類と夜行性です。`)——最も鋭いwrong episode replay。cat応答だけなら正解。無関係応答(夜行性です。)でもgibberish化

### 構造

`ユーザー: 好きな猫は？` がcontext内にあると、schema共有(`好きなXは？`でtopic 1 tokenのみ差)のため、dog query生成時のretrieval keyがcat episode側へ引っ張られる。正解応答がcontextにある場合はさらにcopy continuationがcontext内echoと干渉してgibberish化する。temperature 0.8で出力は揺れるが常にgibberish。

これはQ23追記3「実運用の混合環境こそが真のベンチマーク」の最小再現であり、wrong episode lock-in(frontier 1)の核心例。exact-match gate(COPY_REQUIRE_EPISODE_MATCH)がquestion-shaped queryで有効なはずが、dog episodeがcacheに存在するためgate自体は通り、それでもcat episodeへdriftする——gateはwrong lock-inを防げていない。

### 次の検証課題

- episode bias exact matchがcache_token_ids上ではhitしているか計装
- context内の類似query echoをgeneration時にmask/除去するserver側対策の効果(write echo removalのquery版)
- 再現を制御test化(`test_context_echo_lockin`的な)し、対策のregression benchにする

## 95. context echo lock-in修正: query echo removal採用(2026-12-06)

#94のwrong episode lock-inに対し、server側context decontaminationを実装・採用した。

### 対策

`messages_to_prompt`で、後続のuser turnが存在する過去の**query turn(教えて/とは/は何等のfact query・経験query・時間query全般、canonical化後に`？`で終わるもの)をその応答と共に除去**。fact write echo除去のquery版。canonical化を`canonical_user_text`に抽出しskip判定とrenderで共有。回答はmemory由来なのでcontextにquery履歴を残す意味がなく、残すとretrieval keyを汚染するだけ、というmemory thesisに沿った修正。

### 検証

- 制御test `test_server_context_echo.py`(新規): 修正前 2/6 fail(gibberish + cat verbatim再生)、修正後 **6/6 pass**。同一topic echoですら壊れていた(cat_after_pair gibberish)のも修正
- ユーザー実使用再現列(猫fact×2→noise×2→猫query→犬fact→犬query、単一会話)で全正解
- regression: server event correction/count_correction/replacement/memory全pass、test_multiturn noise 0-8全て10/10、server_hierarchical_memory reconsolidation 10/10、importance reconsolidation/decay全pass

### 残課題(正直な注記)

これはserver側の回避であって、**モデル自体はcontext echoに脆弱なまま**。exact-match gate(COPY_REQUIRE_EPISODE_MATCH)はexact episodeが存在する場合は通過するだけで、他episodeへのdriftを防がないことが分かった。chain trainingでecho頑健性を獲得できるかは別途検証価値がある。harness直叩きやマルチターン前提のクライアントでは依然として発生しうる。

## 96. echo-resistance chain training: 1000iterでは効果なし(negative result)(2026-12-06)

#95のserver側回避はユーザー体験を直したが、モデル本体はcontext echoに脆弱なまま。#94のbisectで「学習データにanswered-QA echoが一度も出てこない」ことが構造的原因と判明(sample_prefix_turnはfact-write noiseと定型noiseのみ、query+answer pairは無し)。

### 仮説

chain trainingのprefixにanswered-QA echo turn(`ユーザー: 好きなXは？\n応答: Yです。`)を混ぜれば、loss signal(最終responseの正解はmemory由来)がecho無視を学習させ、モデルレベルの頑健性が得られる。

### 実験設計

- `sample_prefix_turn`にECHO_RATIO env追加(default 0=非変)。echo turnはrandom 3文字kana kind/valueのcanonical応答形式
- v7_seed1337からchain(TRAIN_DEVICE=cuda、batch8、MAX_ITERS=1000、EPISODIC 0.6/NEGATIVE 0.2/VARIETY 0.5/PREFIX 0.5/KANJI 0.3/REALWORD 0.2/NOVEL_KIND 0.3)で対照ECHO=0と実験ECHO=0.4の2本。差分はECHOのみ
- 評価: `eval_echo_modellevel.py`(新規)——server filterを介さずharness直接プロンプトでecho contextを注入し、base/echo_qa/echo_query_only/echo_same/noiseの5条件×11ケースのexact率を測定。漢字ペア(猫/犬)1件+random kana 10件
- 採用条件: echo条件でexact率が上がり、かつ全benchmark無退行

### 検証すべきリスク

- echo学習がcopy機構に「context内の応答テキストを正解候補として使う」逆方向のshortcutを教えてしまわないか(echoの答えをcopyするとlossが下がるケースは構造上存在しないはずだが、_same-topic echoで助長される可能性_)
- noise robustness(multiturn bench)との相互作用

### 結果(negative result)

control(ECHO=0)とe04(ECHO=0.4)を同条件1000iter chain(各約9.6分、T4 GPU)しeval_echo_modellevelで比較:
- base/noise/echo_query_only/echo_sameは両者11/11
- **echo_qa: control 7/11、e04 6/11——改善どころか微悪化**(ノイズ範囲だが効果なしは確実)

考察: (a)1000iterでは不足か、(b)echo turnの出現頻度が低すぎ(ECHO 0.4×PREFIX 0.5×turn数分布で実効稀)、(c)そもそもretrieval keyのdriftはloss signalでは分離不可能な構造的問題か。学習データにechoを入れるだけでは解けない可能性が高い。server側context filtering(#95)が当面の正しい防御で、モデル側はhidden key設計またはretrieval確度較正の問題として扱うべき。chain recipe自体の品質(両checkpointのbenchmark無退行か)は未検証——採用しないので省略。

## 97. wiki569件の知識ingest・コミット(2026-12-06)

ユーザー要求「知識をある程度集めてコミットしておいてほしい」に対応。ingest_wiki_factsでwiki corpus(2107記事>500chars)から560+569件をheuristic parseしhermes_knowledge.jsonへingest・commit(0bfd52a)。validate_knowledge.pyでsample 30件をserver pipeline経由で検証: **fresh 30/30・cache eviction後(reconsolidation経路)30/30**。hierarchical memory設計(index正本+cache working memory)が569件規模で機能することを確認。

注意点:
- fast memory .ptは4072 entriesで22MBに膨らむ(cap4096直前まで成長、episode evictionはcap超過時のみ発火)。commitせず(gitignore済)——fresh cloneはcache emptyで起動しreconsolidationでオンデマンド再構成する設計。これはindex正本thesisと整合
- extractionはheuristic first-sentence parseで品質にばらつき(日本語→かつての日本領だった国、等のbroken fragment混入)。quantity優先のfirst pass。品質改善は別課題
- importance jsonはmutable runtime stateなのでcommitせず

## 98. 実運用混合stress benchmark初版——21/21全pass(2026-12-06)

Q23追記3「実運用の混合環境こそが真のベンチマーク」に応える `test_server_realworld_stress.py` を作成。単一会話内でwiki知識query(569件indexからrandom12件)・personal fact write/compound/rewrite・noise雑談・event write/queryを混在させ、長期保持(多数の介入query後の再recall)まで測定。

結果: **21/21全pass**(wiki 8/8、personal 3/3、compound 1/1、event 2/2、rewrite 1/1、wiki-depth 4/4、longterm 2/2)。#95のquery echo filtering・hierarchical memory・569件ingestionが混合実運用条件で成立することを確認。echo fix以前はこの種の混合会話でgibberish/wrong replayが発生していたはずで、server側防御の実効性の証拠。

注記: temperature 0.0の決定性eval。長期保持はまだ12件程度の介入規模。今後このbenchを拡張(件数増・paraphrase揺れ・時系列矛盾)して退行検出の基準にする。

## 99. Q24週/月単位の日付解決を実装(2026-12-06)

Q24 frontier「週/月単位の日付解決」。設計:
- `先週`=ISO週(月-日)の前週、`先月`=前カレンダ月としてwrite時に絶対rangeへ解決し`__ranges__`へ格納(day精度writeの`__dates__`と並列)
- range queryは(a)range内の日付を持つday精度eventと(b)query rangeに**完全に包含される**range eventを集約。overlap(部分交差)ではなくcontainment——「正確な知識は上位へ集約し、曖昧な知識は自分のbucketに留まる」規則。overlapだと先週(Nov30-Dec6)と先月(Nov1-30)がNov30で交差し相互漏洩する問題があった(初版10中2件fail→containmentで修正)
- day queryへrange eventは混入させない(先週のどこか、は昨日を意味しない——認識論的に正しい)

test_server_event_weekmonth.py(MEMORY_TODAY=2026-12-09固定で決定的)10/10。regression: event memory/correction/relative_time/count_correction/replacement/repetition全pass。

## 100. negative-compound fact correction修正 + stress bench拡張・隔離(2026-12-06)

stress bench拡張(paraphrase揺れ・時系列修正)で発見: `猫は小型の哺乳類ではなく大型猫科動物です` 型の否定複文correctionが、否定部分を含む全文 `小型の哺乳類ではなく大型猫科動物` をvalueとして登録していた。`XはYではなくZです` パターンをcorrection置換(Zをvalue)として処理するよう修正。

付随して2つの運用問題を修正:
- stress benchがproduction hermes pathsを直接使っていたため、実行毎にtest factがhermes_knowledge.jsonへ蓄積し汚染していた(2回目のrunで`大型の哺乳類と哺乳類です`型の二重登録gibberish化として顕在化)。全`*_PATH`をresults/配下へ隔離し、committed knowledgeはcopyして使うようにした。**server系testは全pathをoverrideしないとproductionを汚染する**——教訓
- wiki extractionフィルタ改善: 連用形/truncated fragment(で/さ/れ終わり)と接続詞始まり(および/また等)のclauseを除外し560→531件に品質向上。再ingest後validate_knowledge 30/30 fresh+evicted

隔離後のstress bench: **26/26全pass**(wiki 8/personal 3/compound 1/event 2/rewrite 1/wiki-depth 4/longterm 2/paraphrase 3/correction-seq 1/aftermath 1)。

## 101. batch32 chain training検証——品質完全同等で採用(2026-12-06)

#93で「batch拡大は学習dynamicsを変えるため収束品質のeval検証が採用条件」と保留していたbs32を検証。

### 重要な前処理発見

最初のad-hoc recipe(EPISODIC 0.6/NEGATIVE 0.2/NOVEL_KIND 0.3)ではbs8ですらscaling 1/49に壊滅——**低NOVEL_KIND_RATIOは固定CATEGORY_KINDSへoverfitしnovel kind retrieval回路を破壊する**。committed `results/japanese_instruction_seed1337.json`にproduction chain recipeのratioが残っていた(EPISODIC 0.4/NEGATIVE 0.6/DELIM 0.35/REPEAT 0.25/NOVEL_KIND 0.8、1500iter)。chain実験はこのratioを基底にすべき。

### 検証(documented recipe、1500iter、T4 GPU、差分はbatchサイズのみ)

| benchmark | bs8 | bs32 |
|---|---|---|
| kanji | 10/10 | 10/10 |
| realword | 10/10 | 10/10 |
| scaling | 49/49 | 49/49 |
| multiturn(noise 0-8) | 全10/10 | 全10/10 |
| wiki80 canonical | 80/80 | 80/80 |

wall clock: bs8 739s / bs32 912s(1500iter)——bs32は1.23倍時間で4倍samples、**sample throughput約3.2倍**。品質完全同等で採用。今後のGPU学習・sweepはBATCH_SIZE=32を標準とする(train_japanese_instruction.pyにenv化済)。

注記: inference側は非変(CPU実用性に影響なし)。hyperparameter sweep等の大規模実験が現実的な時間で回せるようになった。

## 102. crowding stress bench——personal fact保持は20件規模で破綻(2026-12-06)

実運用スケールの測定(test_server_crowding_stress.py): personal fact 20件をwriteしつつwiki/pokemon query 7件とnoiseをinterleaveし、最後に全件recall。

結果: **wiki-interleave 7/7だがpersonal recall 14/20(70%)**。失敗は3型に分かれる:
1. gibberish型: `好きな食べ物は？`→`ケ本ケんごです。` — retrieval/copy回路の破綻
2. **wrong episode replay型**: `好きな色は？`→`猫です。` — 猫は「好きな動物」の答え。schema共有episode間の混線で、#94-95と同じ構造がserver filtering無しでも発生(contextでなくcache混雑由来)
3. **wiki/personal schema衝突型**: `好きな野菜は？`→`食用の草本植物の総称とトマトです。` — wiki topic「野菜」のaspectとpersonal factが**結合されて出力**。encyclopedia知識とpersonal factが同じtopic namespace/schemaを共有することの設計上の衝突。1556件規模の知識投入で初めて可視化した問題

型3は即座に意味のある設計論点: personalは`好きなX`schema、wikiは`X`topicでcanonical keyは分かれているはずが、retrievalはschema non-specificなためcopy cache内で混線する。知識を増やすほどpersonal memoryが汚染される構造は、memory thesisの核心課題。

型1/2はentry crowding時のretrieval精度問題でQ23追記3の「混雑時のentry選択精度」そのもの。

### probe追記(#102補足): form-binding probeは不確実

retrieval keyがsurface formにbindされるかのprobe(probe_form_binding.py)を試みたが、harness levelではfirst-token corruptionが全formで発生しクエリ形式の効果を分離できなかった(全caseで「類です」のようなsuffix部分一致は見られる=retrieval自体はform跨ぎで部分的に効いている示唆だが確証なし)。wiki80等のpassしているevalはbare formで、productionはユーザー: prefix付きで、form差自体が無制御。正しく制御されたprobeが必要——open questionとして残す。

### bisect追記(#102): 失敗原因はcrowdingでなくwiki query介入

bisect実験(test_crowding_bisect.py): personal fact 10件をwiki interleave/noise無しでwrite→recallしたところ**10/10全pass**。元のcrowding testでは最初の3件などが壊れたため、entry数の混雑は原因でない。**wiki queryに伴うreconsolidation writeがpersonal episodeを壊す**のが原因候補。全episodeが同一「好きなXは？」schemaを共有するため、reconsolidateされたwiki canonical episodeはpersonal episodeと構造的にほぼ同じkeyを持ち、topic tokenのみで区別される。wiki知識1556件を抱える実運用ではこのinterferenceが定常的に発生する——Q26(schema分離)の重要性を裏付ける結果。なお野菜/果物の2件はbare key衝突型で別機構(knowledge_index上の直接merge)。

### 誤記訂正: #101記録の「GPU並行実行で効率崩壊」は未検証だった。並行jobは開始4-5分でkillしており、log iter0は単に500iter未到達だったため。serial運用は安全側だが並行非効率は実測されていない

## 103. echo混入学習の正recipe再検証——無効を確認+chain trainingはecho_qaを逆に悪化させる(negative result, 2026-12-06)

#96は壊れたrecipeで行われていたため、documented recipe(bs32, 1500iter)でECHO_RATIO=0.4の再検証を実施。ctrlはjapanese_bs32_doc(ECHO_RATIO default 0で同一条件)。

結果(echo_modellevel、各11case): **ctrlとecho2は全指標で完全一致**——base 11/11, echo_qa 0/11, echo_query_only 11/11, echo_same 11/11, noise 11/11。echo混入学習は効果なし(2度目のnegative result、今回は正しいrecipeで確定的)。

ただし重要な副次発見: v7ではecho_qa 8/11だったのに対し、chain training済みモデルでは**echo_qa 0/11に悪化**している。一方base/noise/echo_sameはv7より改善し11/11。解釈: chain trainingはretrieval keyをシャープにするが、その分context内の正解済みQA echoへのlock-inも強まる。**copy-cacheが上手く機能するほどcontext echoが危険になる**という構造的trade-off。#95のserver側echo filteringは回避策でなく必須の防御層であり、鋭いretrievalを持つモデルほど重要になる。

echo2はregression無し(kanji pass, scaling 49/49)を確認。注: echo_ratioはresult jsonに記録されない仕様のため、env設定はlaunch log依存。

## 104. schema分離chain training実験——generic schemaは機能するが同一topic分離は失敗(2026-12-06)

Q26の検証: GENERIC_RATIO=0.5(documented recipe, bs32, 1500iter)でgeneric schema(`XはYです`/`Xとは？`)を混入学習。なおGENERIC_RATIO機構は既存実装が未使用で残っていた。

control(bs32_doc) baseline: 意外にもgeneric単独retrievalは未学習でもpass(copy機構のform一般化)。しかし同一topicで両schema共存時、**generic queryがpersonal値を引くcross-contamination**を確認(Q26のharness level再現)。nanika formはdegenerate repetitionでfail。

gen05結果: nanika form修正(4/5)。しかし**核心のseparation-generic-queryは依然fail**——generic queryがpersonal値「たす」を返しcross-contamination不変。asymmetric(favorite側は汚染されない)。

機構の考察: 両episodeがtopic tokenを共有するためquery keyが両方にマッチし、favorite-schema episode(学習の主体)が構造的に強い。surface schema差(好きなprefix有無)はkey discriminatorとして不十分。汚染はrecencyにも依存しない(generic writeを後にしても負ける)。

**重要な設計含意**: 573kモデルにschema弁別を期待するのでなく、**server側でnamespace routingする**のが実用解——query formからpersonal/encyclopedicを判断し、reconsolidateするepisodeを該当namespaceのみに限定すればcache内競合自体が発生しない。memory thesis(hierarchial memoryはシステムレベル管理)と整合的。汚染が起きるのは両episodeがcacheに共存する時だけなので。

## 105. server側namespace routing + 最終user発話抽出修正——crowding stress満点(2026-12-07)

#104の設計含意に従い、Q26のserver側namespace routingを実装・採用した。学習なし、serverのみの変更。

### 実装

- personal preference writeは `knowledge_index` で `user:<topic>` に格納(例: `好きな野菜はトマトです`→`user:野菜`)
- encyclopedic/generic factは従来通りbare topic(`野菜`)に格納し、committed wiki/pokemon indexとの互換性を保つ
- `canonical_fact_text` はnamespace prefixを剥がしてrenderするため、モデルのtrained schemaは不変
- query routing: `好きなXは？` は `user:X`、`Xとは？/について教えて/を教えて` 系はbare `X`だけをlookup/reconsolidate
- negative-compound correction(`いや、好きなXはAではなくBです`)もuser namespaceへ置換
- canonical surfaceは同一だが、episode compactionが同一promptの古いepisodeを除去するため、交互queryでは最後にreconsolidateされた該当namespace episodeだけがcacheに残る。`野菜について教えて`→`好きな野菜は？`→`野菜について教えて` の交互queryでwiki/personal/wiki全てexactになるregressionをtest_server_reconsolidationへ追加

### 途中結果(namespaceのみ): 15/20——不十分

namespace routingだけではcrowding stressはrecall 14/20→15/20。bare key衝突型(野菜)は直ったが、食べ物/色/動物/飲み物/果物でgibberish/wrong replayが残った。この時点では採用条件未達。

cache調査では、失敗したpersonal factのcanonical episode自体はcache内に存在していた。つまりindex損失やevictionではない。真因は`generate()`の最終user発話抽出だった: token id `ユーザー: `をscanしていたが、greedy tokenizerでは実際の境界が `。\nユーザー: ` や `ユーザー: 好き` のようなmerged tokenに吸収され、最終user turnを発見できていなかった。結果としてepisode bias対象がnoise+assistant応答+現在queryを含む長い列になり、`prompt_episode_bias`はNone。さらにcanonical write先頭とin-context queryではmerge結果がずれ、surface上一致するqueryでもtoken列一致にならないケースがあった。

修正: token idではなくprompt文字列を最後の `ユーザー: `で切ってからencodeし直す。generation context自体は変えず、cache内episode選択に使う`episode_prompt_ids`だけを正規化する。

### 最終結果

- **crowding stress: recall 20/20 + wiki-interleave 7/7**(合格条件達成)
- **realworld stress: 26/26維持**(wiki 8/8、personal 3/3、compound 1/1、event 2/2、rewrite 1/1、wiki-depth 4/4、longterm 2/2、paraphrase 3/3、correction-seq 1/1、aftermath 1/1)
- server regression: reconsolidation(追加したpersonal negative-compound/namespace交互query含む)・hierarchical memory・event memory/correction/count correction/replacement/repetition/relative time/weekmonth・importance reconsolidation/decay/rewrite importanceは全pass
- model-level controlled regression: kanji 10/10、realword 10/10、scaling 49/49、multiturn noise0-8全10/10、wiki80 canonical 80/80、interference 20/20+ack8/8+memory10/10、longvalue len12-40全5/5、passage QA memory条件全10/10。manyfacts 74/76(97.4%、従来の91-99%レンジ内。今回のserver変更はmodel-level harnessへ影響しない)
- CPU実用性: benchmark_memory_text_speedで11.281ms/token(6.768ms/char、3tokenの短答すしです。)。server hierarchical stressのHTTP mean latencyはreconsolidationあり0.1651s/query(cap160、正答10/10)。今回の差分はserver routingとprompt抽出のみでmodel inference自体は不変

### 結論

Q26はserver/system layerでのnamespace管理を実用解として採用する。小容量モデルにschema弁別を学習させる線は現時点では追わない。今回の残件はretrieval精度問題に見えて実際にはtokenizer mergeを考慮しないserver側prompt抽出bugだった——**cache内に正しいepisodeがあるのにwrong/gibberishになる場合、まずepisode biasへ渡すprompt token列が意図通りかを検査する**のが教訓。

次frontierはhandover優先度順でQ19(importance実使用較正、write-back consolidation、大episode monopoly)。Q26追記もopen-questionsへ反映済み。

## 106. Q19 importance synthetic較正 + namespaced seed修正 + write-back/monopoly監査(2026-12-07)

Q19の残件を小さく分解して検証した。学習なし。結論としてimportance上限は現行8を維持し、write-back consolidationは現hierarchical architectureでは不要、episode monopolyは現在の実知識分布では非実用的な小cap artifactと判断した。ただしimportance較正は実使用ログがないため synthetic workloadでの暫定評価であり、本較正は未解決。

### personal namespaceのimportance seed修正

#105でpersonal factを `user:<topic>` へ移した一方、canonical write時のseed lookupは表面topicから `fact:<topic>` を引いていた。このため頻繁にqueryされたpersonal preferenceをrewriteしても `fact:user:<topic>` のlong-term importanceがwrite後episodeへseedされない退行があった。`canonical_fact_importance_key`を追加し、knowledge_index内でcanonical renderが完全一致するnamespace keyを優先的に使うようにした。

`test_server_importance_reconsolidation`にpersonal rewrite regressionを追加。`fact:user:食べ物` importance2の状態で `いや、好きな食べ物は刺身です`を書くと、修正後はcorrected episode access2でseedされた。server reconsolidation regression・rewrite importance regressionは無退行。

### synthetic Zipf workloadでのimportance上限比較

実使用ログはまだ無いため、60 topicの実knowledgeに対しZipf指数1.1・180 queryのhot/cold workload `probe_importance_zipf.py`を作り、copy cache hit率・hot10 hit率・reconsolidation write回数を測った。初回queryは必ずmissなので、hot10では初回を除いたrepeat hit率も併記する。query正答率はmemory hitではなくmodel生成noiseの影響を受けるため、主指標にはしていない。

cap512(およそhot setが入る)では差は小さかった:

|条件|cache hit|hot10 raw hit|hot10 repeat hit|reconsolidation writes|
|---|---:|---:|---:|---:|
|seedなし|119/180 (66.1%)|105/120|105/111 (94.6%)|61|
|seed max2|116/180 (64.4%)|104/120|104/111 (93.7%)|64|
|seed max4|118/180 (65.6%)|106/120|106/111 (95.5%)|62|
|seed max8|118/180 (65.6%)|106/120|106/111 (95.5%)|62|

cap256(hot/cold競合を強める)ではmax4/max8がsmall positive、max2はnegativeだった:

|条件|cache hit|hot10 raw hit|hot10 repeat hit|reconsolidation writes|
|---|---:|---:|---:|---:|
|seedなし|93/180 (51.7%)|88/120|88/111 (79.3%)|87|
|seed max2|87/180 (48.3%)|83/120|83/111 (74.8%)|93|
|seed max4|93/180 (51.7%)|91/120|91/111 (82.0%)|87|
|seed max8|93/180 (51.7%)|91/120|91/111 (82.0%)|87|

解釈: max2ではcold topicも2へ饱和し、hot/coldのscore差が潰れるため悪化する。max4とmax8は短期runでは同じで、hot topicのquery頻度自体がcache accessを増やすため効果は大きくないが、cap競合下ではhot repeat hitを+2.7pt改善した。したがって**現行IMPORTANCE_MAX=8は少なくともmax2より安全で、短期synthetic上はmax4と同等**であり、今回は変更しない。半減期7日と上限8の実使用較正には、日をまたぐ本運用query logが必要。

### write-back consolidationの監査

現行write pathを辿ると、canonical fact/event/time memoryは`generate()`でcopy cacheへ書く前にknowledge_index/experience_indexへ永続化済みで、reconsolidated episodeもindex由来である。一方、parseできない自然文/noiseはselective writeによりそもそもcopy cacheへ入らない。したがって「copy cacheにだけ存在する有用なcanonical knowledge」は現architectureには存在せず、write-back consolidationはindexの重複かnoiseの再parseにしかならない。**Q19のwrite-back consolidationは現hierarchical designでは不要としてclose**する。将来cache-onlyのfree-form semantic memoryを入れる場合は再検討が必要。

### episode monopolyの実分布測定

committed `hermes_knowledge.json` 1556 topicのcanonical fact episode長を測ると、min18 / median36 / p90 48 / p99 76 / max115 tokensだった。cap4096に対し最大でも2.8%で、cap160ですら超過episodeは0件。#75のcap70 monopolyは、長さ57のfiller episodeがcapの81%を占める人工条件だった。したがって現在のwiki/pokemon fact運用ではepisode分割や要約は不要と判断し、実装しない。

残る例外はtime-query canonicalである。`canonical_time_event_text`は同一日eventをunboundedに連結するため、1日に多数eventを書く運用では大episodeが再発し得る。topic query側はlatest 5 eventsへ制限済み。今後の採用判断は、実運用でp99 episode長/capが25%を超えるか、long-form passage memoryを入れる時に再評価する。

### regression

server reconsolidation全項目、rewrite importance、importance reconsolidation(decay/cap含む)はpass。crowding stressはrecall 20/20 + wiki-interleave 7/7、realworld stressは26/26を維持。CPU speedは10.711ms/token(6.427ms/char、3token短答)で#105と同等。今回の変更はserverのimportance key lookupとprobe/test追加のみで、model inference pathは不変。

## 107. event parserに前置きで/にて adjunct対応——場所つき経験を正しいtopicへ索引化(2026-12-07)

Q24 parser拡張の最小1件として、場所/手段/様態を表す前置き `で/にて` adjunct付きeventに対応した。学習なし、serverのみ。

### baseline negative

従来 `昨日映画館で映画を見ました` はparse自体は通るが、topicが `映画館で映画` になっていた。`今日家でカレーを食べた` もtopic `家でカレー` になり、`映画の経験は？` / `カレーの経験は？` では参照できない。場所つきeventは記録されても実質wrong indexへ入る実運用破綻だった。

### 実装

`EVENT_WRITE_RE` にoptionalな前置きadjunct `(place)(で|にて)` を追加し、内部canonical eventはobject-firstへ正規化する:

- `昨日映画館で映画を見ました` → topic `映画` / event `昨日映画を映画館で見ました`
- `今日家でカレーを食べた` → topic `カレー` / event `今日カレーを家で食べた`
- `昨日映画を映画館で見ました` のようなpost-object adjunctは従来通りaction側としてparseされ、同じcanonical形へ揃う

correction系regex(negative/replacement/count correction/count reduction)も同じadjunctを受理するようにした。`correction_candidates`はaction先頭比較前にadjunctを剥がし、correction文でadjunctが明示された場合はそれを一致条件に使う。これによりplace省略correctionとplaceありcorrectionの両方が既存eventへマッチする。count表示はadjunctの後へ入れ、`今日カレーを家で2回食べた` の形にした。

### 検証

- `test_server_event_memory`: `今日家でカレーを食べた` write後、`カレーの経験は？` が `今日カレーを家で食べた。` exact。indexもtopic `カレー` へ入る
- `test_server_event_count_correction`: `いや、今日家でカレーを食べたのは2回だけ` 後、`今日カレーを家で2回食べた。` exact、count index2
- replacement/compound/mismatch/subject correction、event repetition、relative time/date/count/delete/replacement regressionは全pass
- realworld stress **26/26**、crowding stress **recall 20/20 + wiki-interleave 7/7**維持
- CPU speed **10.486ms/token(6.292ms/char、3token短答)**で退行なし。model inference pathは不変

### 限界

`で` は場所だけでなく手段・様態も含むadjunctとして扱う。複数adjunct、postpositional以外の複文、三人称の帰属、未来予定は未対応。canonical object-first語順は自然な日本語として許容できる範囲だが、入力surfaceそのものは保存しない。今回はparser拡張の最小範囲であり、topic query全件参照や発話単位履歴は未解決のまま。

## 108. topic query全件参照——圧縮可能なら全件、長すぎる場合は件数+最新5件(2026-12-07)

Q24の上位残件だったtopic query全件参照を階層memoryらしい形で実装した。学習なし、serverのみ。

### 設計

従来 `canonical_event_text` は無条件に最新5件だけをcanonical answerへ載せていた。persistent indexには全件あるが、topic queryでは古いeventの存在自体が回答から分からなかった。

新しい規則:

1. まず全eventを `compressed_event_phrases` へ通す
2. 5件以下、または全件圧縮canonicalが **120 token以内** なら全件を回答する
3. それより長い場合だけ、`N件の記録があります。` のcoverage sentenceを先頭へ付け、最新5件相当を載せる

これにより、同じactionの時間まとめで短く表現できる場合は古いeventも落とさない。長い場合は無制限連結をせず、件数だけは正しく参照する。120 tokenは `MAX_EVENT_ANSWER_TOKENS` で調整できる。

### compression scaling probe

`probe_topic_event_compression.py` で同じactionを `N日前映画を見ました` として圧縮したanswerを測った。semantic updateなし・forced copy writeというserver reconsolidationと同じ経路。

|events|canonical tokens|answer chars|exact|latency|
|---:|---:|---:|---:|---:|
|6|55|32|yes|0.581s|
|10|80|49|yes|0.883s|
|20|150|99|yes|1.653s|
|40|290|199|yes|3.518s|

注目点: 40件までexactだった。つまり#59/#60で問題になった長大answer劣化は、単に件数が多いからではなく、未圧縮の高重複suffix連結に強く依存する。time句を `・` へ畳み込んだ構造的な圧縮はcopy cacheが安定して再生できる。一方CPU latencyは線形に増えるため、20件1.65s・40件3.52sを通常回答へ使うのは実用的でない。そこで120 token budgetを採用した。10件/80 tokenは0.88sで許容域、20件/150 tokenはbudget超過としてfallbackする。

### 実HTTP検証

`test_server_event_memory` を更新:

- 6件の同action event(昨日/今日/今朝/さっき/先週/先月)に対し、従来は最新5件 `今日・今朝・さっき・先週・先月` だけだったが、今は全件 `昨日・今日・今朝・さっき・先週・先月に映画を見ました。` をexact再生。cache clear後と `経験を教えて` formもexact
- 20件の同action eventをindexへ入れた場合、全件連結はbudget超過なので `20件の記録があります。\n5日前・4日前・3日前・2日前・1日前に仕事を片付けた。` をexact再生。coverageは失われず、詳細は最新側へ限定される

### regression/CPU

event memory/count correction/repetition/relative time/replacementは全pass。realworld stress **26/26**、crowding stress **recall 20/20 + wiki-interleave 7/7**維持。CPU speed **10.380ms/token(6.228ms/char、3token短答)**で退行なし。model inference pathは不変。

### 残課題

これは全件を常に文章へ展開する機能ではない。圧縮できる時は全件、長い時は件数+最新詳細という階層的応答である。古いevent内容そのものはtime queryや将来のsemantic retrievalで選択する必要がある。token budget 120は今回のlatency測定に基づくheuristicで、実使用での最適値は未較正。また同じactionでもcount>1 occurrenceはgrouping条件上ばらけるため、圧縮効率は下がる。

## 109. N_EMBD width160再検証——全benchmark同等だが增益なしで不採用(2026-12-07)

Q19/Q23系のcapacity bottleneck切り分けとして、padded width transplant(N_EMBD 96→160)をdocumented recipe・bs32・CUDAで再検証した。学習は `ASSOC_RATIO=0.0 EPISODIC_RATIO=0.4 NEGATIVE_RATIO=0.6 DELIM_RATIO=0.35 REPEAT_RATIO=0.25 NOVEL_KIND_RATIO=0.8 VARIETY_RATIO=0.5 PREFIX_RATIO=0.5 KANJI_RATIO=0.3 REALWORD_RATIO=0.2`、1500iter、initはv7。controlは同recipeのwidth96 `japanese_bs32_doc_seed1337.pt`。

### 学習とinfra修正

- width160: 1,461,812 params(width96 control 592,692の2.47倍)、final loss 0.090、966sec。checkpointは `checkpoints/japanese_width160_doc_bs32_seed1337.pt`
- 最初のrunは `ASSOC_RATIO` を明示し忘れ、script default 0.1が混入していたため破棄した。control/既存production recipeは0.0。script defaultがrecipeと違う罠なのでhandoverへ明示必須と追記した
- width checkpoint評価のため `memory_server.py` が `CHECKPOINT` envを見るように修正(commit `020b9c4`)。default pathは不変
- `test_memory_manyfacts.py` の `update_selective` に `@torch.no_grad()` がなく、count200+で計算graph保持によるnative crashが出たため修正。ついでにcache entry数をresultへ記録するようにした(commit `eb39321`)

### width96 control vs width160

|benchmark|width96 bs32 control|width160|
|---|---:|---:|
|kanji copy|10/10|10/10|
|realword copy|10/10|10/10|
|scaling|49/49|49/49|
|multiturn noise 0/1/2/4/8|全10/10|全10/10|
|wiki80 canonical|80/80|80/80|
|manyfacts cap4096 c100/c200/c300|100/100・200/200・300/300|100/100・200/200・300/300|
|manyfacts cap8192 c600|600/600|600/600|
|realworld stress|26/26|26/26|
|crowding stress|recall 20/20 + wiki 7/7|recall 20/20 + wiki 7/7|

manyfactsのcache entry数は両モデルで同一(c100 1174/c200 2375/c300 3512/c600 7066)。少なくともrandom short fact retrievalでは、cap内にentryがある限りwidth96 controlに余裕があり、width160の優位は全く出ない。

CPU speedは3回交互測定のmeanで width96 **10.443ms/token** / width160 **11.312ms/token**(+8.3%)、medianでも10.369→11.251ms/token。短答速度自体はまだ実用圏だが、checkpointサイズは2.3MB→5.7MB、paramsは2.47倍になる。

fluency probeも実用的な改善はなかった。width160例: `東京とは何ですか -> 鳥です。`、`日本の首都はどこですか -> 黄色い空です。`、`猫について教えて -> でどどタしタっよです。`。width96 controlも同程度に壊れており、documented recipe単独ではwidth拡大がparametric fluencyを救わない。

### 判断

**不採用**。width160は既存benchmarkを退行させないが、全てのmemory/retrieval benchmarkがcontrolでも天井に達しており增益を示せなかった。CPU latency増は小さいが、params/checkpointが2.47倍になるcostに対し、現行運用範囲で対価がない。

解釈: 少なくとも600件のrandom short fact・80件のwiki fact・現行realworld/crowding stressでは、copy retrievalの bottleneckはN_EMBDではない。memory key次元やentry管理、heterogeneous/shared-prefix factでの混線、semantic retrievalの方が次に見るべきcapacity軸。wiki300+や共有prefixを多く含む実fact stressではまだ差が出る可能性はあるが、現行の実用benchmarkでは採用根拠にならない。

## 2026-12-07 #110: heterogeneous wiki300 stress — retrieval精度よりcache scan/eviction costがfrontier

#109でN_EMBD拡大に增益がなかったため、random short factでなく実wiki first-sentence factのheterogeneous/shared-prefix分布でcopy retrievalをstressした。`test_wiki_copy.py` にcache entry数とwrite/query elapsed計測を追加し、width96 bs32 control(`japanese_bs32_doc_seed1337.pt`)で測定。write/queryはcanonical、evictionを避けるためwiki300では `MAX_COPY_ENTRIES=16384`。

|topics|exact|cache entries|write sec|query sec|write/topic|query/topic|
|---:|---:|---:|---:|---:|---:|---:|
|80|80/80|3,080|18.373|33.226|0.230|0.415|
|300|300/300|11,618|145.041|173.584|0.483|0.579|

wiki300先頭300件には `年末まであとN日ある` で始まる共有prefix date factが44件含まれるが、canonical queryは全件exactだった。失敗ゼロなので、少なくともcap内にentryがある限り、現行span lock/copy key構造はwiki300規模・共有prefix混在でもentry選択混線を起こしていない。memory_dim/copy_dim/hidden_key_dimやN_EMBDを増やす根拠は現時点では弱い。

一方でcostは大きい。write+query合计は80件51.599sec→300件318.625secとtopics比3.75xを超えて増え、queryだけでも0.415→0.579sec/query。copy cacheは生成tokenごとに全entryをscanするため、entry数増加はaccuracyより先にCPU実用性へ効く。したがってcapacity scalingの次frontierはretrieval精度でなく、(a)inference時のcache scan cost削減、(b)cap超過時のeviction/importance/reconsolidation管理に移る。なおこの計測はmodel-level benchmarkでserver overheadを含まず、実serverでは永続indexから必要episodeだけをreconsolidateするため常時11k entries residentとは限らない。

## 2026-12-07 #111: last-position memory readでwiki300 query costを40%削減(採用)

#110で、cap内wiki300はexactでもcopy cache全entry scanによるquery costがwallと分かった。generationは毎step `BLOCK_SIZE` 全体をmodelへ入力するが、実際に使うのは最終位置のlogitsだけ。現行production architectureは `memory_after_attention=True` でmemory blockが最後なので、memory blockのread出力は最終位置だけ計算しても数学的に同じ。

実装: `last_only` を `TinyConvGqaNextMemory` / `DualNextTokenMemoryBlock` に追加。`update_memory=False` かつmemory blockが最後の場合だけ、token/sparse keyに必要な履歴はfull contextで計算した後、memory read直前に `residual/z/sq/cq/context_beta` を最終位置へsliceする。training/write path(`update=True`)は不変。`test_memory_scaling.generate`、production `memory_server`、speed benchmarkをこのpathへ接続した。

### exactness / regression

- kanji copy 10/10、realword copy 10/10
- scaling 49/49
- multiturn noise 0/1/2/4/8: 全て10/10
- realworld stress 26/26
- crowding stress recall 20/20 + wiki-interleave 7/7
- wiki80/wiki300 canonical: 両方exact維持

### wiki stress query cost

|topics|cache entries|#110 baseline query|last-position query|削減|exact|
|---:|---:|---:|---:|---:|---:|
|80|3,080|33.226s(0.415/query)|22.197s(0.277/query)|33.2%|80/80→80/80|
|300|11,618|173.584s(0.579/query)|103.376s(0.345/query)|40.4%|300/300→300/300|

write時間は18.373→15.415s / 145.041→147.122s。write pathは変えていないため差は測定noise扱い。short fact speedは10.364ms/tokenで#109のwidth96 baseline 10.443ms/tokenと同等。小さいcacheでは効果が小さいが退行もない。

### 判断

**採用**。generationの最終logitsを変えずに大cache query costを削減できる。特にentry数が大きいほど効くため、#110で特定したCPU実用性wallに直接効く。残るcostは、(a)生成tokenごとのconv/attention全列再計算、(b)write/update pathの逐次scan、(c)cap超過時のeviction/importance管理。read側の無駄な全位置memory scanはこの変更で除去した。

## 2026-12-07 #112: event parserの複数adjunct連鎖をtopicから分離(採用)

Q24残件のうち、前置きadjunctの連鎖を実装した。#107で単一の `で/にて` adjunctは扱えたが、`今日家で一人でラーメンを食べた` のような入力では `一人でラーメン` がtopic側へ残り、experience indexが汚れる構造だった。

実装: event write/negative/replacement/count correction共通の `EVENT_PLACE_PATTERN` を、object前の `で/にて` で終わるadjunct連鎖を捕捉する形へ変更。canonical eventでは従来通りobject-firstへ並べ替え、adjunctはaction前へ保持する。`split_event_adjunct` も連鎖全体を返すようにし、count付きcanonical(`2回`挿入)とcorrection candidate matchingが同じadjunct連鎖を見るようにした。

例:

- input: `今日家で一人でラーメンを食べた`
- canonical index: `今日ラーメンを家で一人で食べた`
- count correction: `いや、今日駅で一人でそばを食べたのは2回だけ` → `今日そばを駅で一人で2回食べた。`

検証:

- event memory test: 全15 bool pass。place/時間横断/unknown/20件fallback/multi adjunct index全て維持
- event count correction: 全16 bool pass。single/multi adjunct count correctionともexact
- event correction/relative_time/repetition/replacement/weekmonth: 全bool pass(合計107 bool)
- realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持
- CPU speed sanity: 10.823ms/token。今回はserver parserのみでmodel inference path不変

判断: **採用**。対象は `で/にて` のleading adjunct連鎖だけで、場所/手段/様態の意味区別はしない。`友達と映画を見た` のcompanion `と` と `ミルクとパン` 型の並列objectは ambiguity があるため未対応。三人称/未来/複文、`に`系adjunctも残件。

## 2026-12-07 #113: event parserにに/へ/と一緒にadjunctを追加(採用)

#112に続き、object前adjunctの対象を `で/にて` から `に/へ/と一緒に` へ広げた。対象はrecipient/manner/direction/explicit companionで、例として `友達に本を渡した`、`静かに本を読んだ`、`学校へノートを持って行った`、`友達と一緒に映画を見た` など。bare `と` は `ミルクとパン` 型の並列objectと区別できないため今回も対象外。

実装は#112のadjunct連鎖regexへparticleを追加しただけで、canonical形式は従来通りobject-first。例:

- `昨日友達に手紙を渡した` → `昨日手紙を友達に渡した`
- `昨日駅で友達と一緒に昼食を食べた` → `昨日昼食を駅で友達と一緒に食べた`
- `いや、今日駅で友達と一緒にうどんを食べたのは2回だけ` → `今日うどんを駅で友達と一緒に2回食べた。`

検証:

- event memory/count correction/correction/relative_time/repetition/replacement/weekmonth: 全bool pass(合計113)
- realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持
- CPU speed sanity: 11.389ms/token。server parserのみでmodel inference path不変。従来計測10.4-10.8ms/token程度の範囲

判断: **採用**。explicit companion `と一緒に` は扱えるが、bare `友達と映画を見た` と並列objectのambiguityは未解決。`12月7日に` のようなabsolute date adjunctもcanonical timeへはまだ構造化しない。三人称/未来/複文も残件。

## 2026-12-07 #114: controlled form-binding probe——answer-start retrievalは応答boundaryに強く依存

#102補足で未解決だったform-bindingを、generationのfirst-token corruptionと切り離して再測定した。新規 `probe_form_binding.py` では、2件のcanonical fact episodeをtrialごとに `copy_write_force=True` で書き、episode bias/span lock/autoregressive generationを使わず、query promptの1回目read時点のcopy softmaxだけを見る。正解episode全体のmassではなく、chain開始に必要な**正解episodeのanswer-start entry**へのweightを主指標にした。8 trials。

|query surface|correct episode mass|answer-start weight|answer-start top|
|---|---:|---:|---:|
|exact `ユーザー: 好きなXは？\n応答: `|0.9978|0.9975|8/8|
|`ユーザー: `なし|0.9934|0.9343|8/8|
|response suffix `\n応答: `なし|0.5528|0.0065|0/8|
|bare `好きなXは？`|0.4956|0.0011|0/8|
|wrong schema `Xとは？\n応答: `|0.5143|0.5049|4/8|

解釈:

- `ユーザー: ` prefixはほぼ不要。無くてもanswer-start topは8/8で、weight低下は小さい
- `\n応答: ` boundaryは本質的。無い場合でもcorrect episode massは0.5前後残るが、それはprompt側entryへのhitで、answer-start entryはほぼ選ばれない。以前のprobeで見たfirst-token corruptionはこの境界条件を分離できていなかった
- `Xとは？` へのschema変更は平均0.505だが分散が大きく、tokenization依存。merged tokenでtopicが境界へ吸収されるcase(食べ物/色)ではほぼ0、byte fallbackや別token化されるtopicでは部分的に正解entryへ届く。semanticにform invariantなretrievalにはなっていない
- したがって現行copy retrievalは「厳密な全文一致」ではないが、**response boundaryを含むtrained surface schemaには強くbindされる**。server側canonicalizationは利便性ではなく、memory retrievalを成立させる必須layerという解釈を強める

今回はprobeのみでproduction codeは変更していない。残り設計論点は、server canonicalization coverageを広げ続けるか、form invariantなretrieval key/chain trainingを作るか。後者は学習実験コストが高いので、少なくとも現行server canonical化方針の妥当性は確認できた。


## 2026-12-07 #115: exact episode lock中のcopy cache scanをskip(採用)

#111でread位置を最終tokenだけへ絞った後も、generation各stepではcopy cache全entryに対するscore計算が残っていた。一方、contiguous exact prompt matchによるepisode biasがあり、episode-aware chain directが次entryを決めている間は、全entry scanをしても採用されるcontinuationは変わらない。そこでlock中だけscanをskipする `COPY_CHAIN_FAST_READ` を実装した。

実装:

- chain directが次entryを決定し、generationの1-position readの場合だけ、copy softmaxを計算せずそのentryへのone-hot readを使う
- chain開始時・chain終了時・positive exact episode biasが無い場合は従来のfull scanへfallbackする
- 当初はunique span lock flagも条件にしていたが、tokenizer mergeでspan matchが立たない通常caseにfast pathが乗らないbugだった。`prompt_episode_bias`自体はfullまたは先頭1token落としのcontiguous exact matchなので、最終的にはepisode bias正のchain directを条件にする
- defaultは有効。`COPY_CHAIN_FAST_READ=0`でablation/disable可能

#111と違い、これはbitwiseに同じ計算ではない。lock中の混合copy vector/softmax confidenceを計算せず、stored value one-hot + confidence1として扱う近似である。ただしexact episode lock中はchain directが既に強くcontinuationを決めており、scanは冗長という仮説である。

### wiki stress query cost

|topics|cache entries|#111 query|chain-fast query|削減|exact|
|---:|---:|---:|---:|---:|---:|
|80|3,080|22.197s(0.277/query)|21.007s(0.263/query)|5.4%|80/80→80/80|
|300|11,618|103.376s(0.345/query)|79.205s(0.264/query)|23.4%|300/300→300/300|

重要なのは、fast後のper-query時間がwiki80 0.263secとwiki300 0.264secでほぼ同じになったこと。lock中generationのcache entry数依存はほぼ除去でき、残りはentry数に依らないconv/attention/projection costである。wiki80の差は小さく測定noiseに近いが、wiki300では24.171sec削減。

### regression

- kanji copy 10/10、realword copy 10/10
- scaling 49/49
- multiturn noise 0/1/2/4/8: 全て10/10
- realworld stress 26/26
- crowding stress recall 20/20 + wiki-interleave 7/7
- wiki80/wiki300 canonical exact維持
- short fact speed: 10.766ms/token。従来計測10.4-10.8ms/token程度の範囲

### 判断

**採用**。全regression無退行で、大cache時のquery costをentry数依存からほぼ切り離せた。残るread costはconv/attentionの全列再計算、write/update pathの逐次scan、cap超過時のeviction/importance管理。特にwrite時間はwiki300で147.615secとquery 79.205secを大きく上回り、次のCPU wallはwrite/update pathである。


## 2026-12-07 #116: write-only memory updateのdead read scanをskip(採用)

#115後のwiki300ではwrite 147.615secがquery 79.205secを大きく上回り、write/update pathが次のwallだった。update loopは各tokenでmemory readしてlogits用outputを作っていたが、inference-time memory writeのcaller(`test_memory_scaling.update`とproduction `memory_server.update_memory`)はlogitsを捨てる。memory write recurrenceはblock入力zから作ったkey/valueとmemory stateだけに依存し、read outputは後続writeへfeed backしない。したがってこのread output計算はwrite-only callerではdead computationである。

実装:

- `write_only=True`を `TinyConvGqaNextMemory` / `DualNextTokenMemoryBlock`へ追加。update loopではlogits用outputをzero placeholderにし、memory状態更新だけを行う
- `test_memory_scaling.update`とproduction `memory_server.update_memory`をwrite-only pathへ接続。training pathは従来通りread outputを計算する
- `copy_replace_strength`が0のとき、使われないreplacement similarity scanをskip。これは結果が常に無変化なのでexact
- 新規 `test_write_only_update.py`で、natural write/copy_write_force両方についてmemory stateがbaselineとbitwise一致することを確認

なお#115の初回commitではfast path条件へunique span lock flagを入れたが、merged token境界でspan matchが立たず、canonical queryでもfast pathがほぼinactiveだった。`prompt_episode_bias`はapproximate matchingではなくcontiguous exact matchなので、このguardは外した。今回のwiki300 query 79.321secは、修正後のfast pathが実際にactiveな状態での測定である。

### wiki stress write cost

|topics|cache entries|baseline write|write-only write|削減|exact|
|---:|---:|---:|---:|---:|---:|
|80|3,080|15.415s|9.416s|38.9%|80/80→80/80|
|300|11,618|147.122s|83.872s|43.0%|300/300→300/300|

wiki300 queryは79.321secで#115の79.205secと同じ。write+query合计は226.820→163.193secで28.1%削減。query側はwiki80/300とも約0.264sec/queryでentry数依存がほぼ無く、write側も大きく削れたが、まだwriteがqueryと同程度のcostである。

### regression

- write-only state equality: natural/copy_write_force両方でbitwise exact
- kanji copy 10/10、realword copy 10/10
- scaling 49/49
- multiturn noise 0/1/2/4/8: 全て10/10
- realworld stress 26/26
- crowding stress recall 20/20 + wiki-interleave 7/7
- short fact speed: 10.981-11.181ms/token。今回変更はwrite pathでgeneration時間には直接効かず、従来の測定noise範囲

### 判断

**採用**。write-only callerではmemory stateをbitwiseに変えずdead read scanを除去できる。残るwrite costは、(a)adaptive write gateのための逐次error scan、(b)entry append時の大きなtensor concatenate、(c)cap超過時eviction/compaction。特にappend/copy構造はentry数に対して依然重い。次はwrite pathのscan/concatenate構造か、query側conv/attention全列再計算を切り分ける。


## 2026-12-07 #117: absolute date adjunctをevent date indexへ構造化(採用)

Q24残件のうち、`12月5日に映画を見た` のようなabsolute date adjunctを実装した。これまではtimeとして構造化されず、adjunct扱いでも日付indexへ入らなかったため、relative time query/count correction/date跨ぎ参照へ乗らなかった。

実装:

- `EVENT_TIME_PATTERN`へ `(YYYY年)?M月D日(に)?` を追加
- canonical timeでは末尾 `に` を落とし、event自体は従来通り `12月5日映画を見た` 形でindexする
- year省略時はcurrent yearを使い、過去形eventなので未来日付になる場合は前年とみなす。例: MEMORY_TODAY=2026-01-03で `12月31日` → 2025-12-31
- `event_write_date` / `time_target_date` がabsolute dateを直接ISO dateへ解決。relative `N日前`と同じdate index/count correction/retimeへ乗る
- topic queryでは既存 `relative_time_for_date` により `2日前映画を見た。` のようにrelative表示へ変換される

検証:

- 新規 `test_server_event_absolute_date.py` 全11 bool pass
  - `12月5日に映画を見た` → index event `12月5日映画を見た`、stored date `2026-12-05`
  - `12月5日は何をした？` → `12月5日映画を見た。`
  - 同じdateへ `2日前は何をした？` → `2日前映画を見た。`
  - `映画の経験は？` → `2日前映画を見た。`
  - `いや、12月5日に映画を見たのは2回だけ` → `2日前映画を2回見た。`、date count `{2026-12-05: 2}`
  - `12月5日に駅でそばを食べた` → `12月5日そばを駅で食べた` とadjunct分離
  - year explicit/implicit rollover pass
- event memory/count correction/correction/relative time/repetition/replacement/weekmonth: 全bool pass
- realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。absolute dateがrelative dateと同じdate-count構造へ入ったため、time query・topic queryのrelative rendering・count/delete/replacement correctionへそのまま乗る。表示は既存relative形式と同じくtime prefix直置き(`12月5日映画を見た`)で、`に`はcanonical eventへは残さない。残りはbare companion `と`/並列object ambiguity、三人称/未来/複文parser、発話単位履歴、古いeventのtime/semantic選択。


## 2026-12-07 #118: copy-cache write error scanの逐次連結を除去(採用)

#116後もwiki300 write 83.872secが残り、write/update pathが最大wallだった。error scanでは各tokenごとにnull entryを足すため `torch.cat`でkeys/values/valid全体を再連結していた。entry数Nに対しwrite tokenごとO(N) copyが発生し、write全体でO(N^2)のcopy wallになっていた。

実装:

- null entryと既存entryのscoreを別々に計算し、score tensorだけを連結
- value側はnull valueが常にzeroなので、weighted sumでは既存entryだけを使う
- key/value/valid本体はwrite error scanでは連結しない
- entry maskingは従来通り適用

検証:

- `test_write_only_update.py`: natural write/copy_write_force両方でmemory state bitwise一致
- wiki80 copy: 80/80 exact維持、write 9.416→8.416sec(10.6%削減)
- wiki300 copy: 300/300 exact維持、write 83.872→60.520sec(27.8%削減)
- wiki300 queryはread path無変更のため計測noise範囲(79.321→82.161sec)。write+query合计は163.193→142.681sec(12.5%削減)
- scaling 49/49、multiturn全noise pass、kanji copy 10/10、realword copy 10/10、realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。write-only exactnessを保ったまま逐次cache連結の一部を除去できた。残るwrite wallはadaptive write scan本体(既存entry全体とのscore計算)とappend時のkey/value/valid/access連結。特にcopy-cache branchでは `grad_c`/`alpha_c`がappend更新へ直接使われず、adaptive scanはwrite_gate推定のためだけに全cacheをscanしている。この構造は次の省計算/索引化frontier。


## 2026-12-07 #119: copy-cache full-write modeでadaptive write scanをinference bypass(採用)

#118後のwiki300 write 60.520secの残りwallを調べると、copy-cache branchでは `grad_c`/`alpha_c`がappend更新へ直接使われず、既存cache全体とのerror scanはadaptive `theta_c`によるwrite_gate推定のためだけに行われていた。一方、server側ではSELECTIVE_WRITEとnamespace routingがfact/event以外のnoise writeを既に遮断している。copy-cacheはwrite-through working memoryとし、書くべき内容の選択はserver/index層へ寄せる方がCPU thesisに合う。

実験実装:

- `COPY_WRITE_MODE=full`を追加。inference writeではadaptive write scanをskipし、write_gate=1でcopy-cache entryへfull strength appendする
- `COPY_WRITE_MODE`未指定時のclass defaultは従来通り `adaptive`。training recipeは変えない
- evalenvとproduction memory_serverではinference用に `full`をdefault化。`COPY_WRITE_MODE=adaptive`で従来動作へ戻せる

検証:

- wiki80 copy: 80/80 exact維持、write 8.416→5.430sec(#118比35.5%削減、#116比42.3%削減)
- wiki300 copy: 300/300 exact維持、write 60.520→37.610sec(#118比37.9%削減、#116比55.2%削減)
- wiki300 query 79.270secでread path無退行。write+query合计142.681→118.140sec(#118比17.2%削減、#116比27.6%削減)
- scaling 49/49(noise 5/5含む)、multiturn全noise pass、kanji copy 10/10、realword copy 10/10、realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。少なくともcanonical fact/event memoryでは、adaptive write scanを外しても検証済みbenchmark上の退行はなく、write wallを大きく削れた。これはwrite gate学習が不要だったというより、現行serverではwrite selectionが外部layerへ移ったためmodel内gateが重複した、という解釈が正しい。未検証の自由記述writeやSELECTIVE_WRITEを外した運用ではnoise crowdingリスクが残る。残るwrite wallはappend時のkey/value/valid/access連結とeviction/compaction管理で、read wallはconv/attentionの全列再計算。


## 2026-12-07 #120: copy-cache writeのdead grad除去とappend batching(採用)

#119後のwiki300 write 37.610secをさらにwrite pathを見直した。2点のexact最適化を行った。

1. copy-cache branchで使われない `grad_c` のzero tensor確保を除去。copy-cacheではfast-weight式のrank-1 updateを使わずentry appendするため、`grad_c`は完全なdead computationだった
2. `COPY_WRITE_MODE=full` + write-only + batch1 + replacement無効の条件では、copy-cache内容がwrite recurrenceへfeed backしない。そこでtokenごとの `torch.cat` をやめ、chunk内のnew entriesをlistへ保持し、EOS/compaction/evictionが必要な時点またはchunk終端で一度だけmaterializeする。compaction/evictionが発生する時点では従来と同じ順序でpending entriesをmergeしてから処理するため、最終stateは従来appendと一致する

検証:

- `test_write_only_update.py`: 通常writeとwrite-only batch appendでmemory state bitwise一致。force/non-force両方、さらにepisode compaction+evictionを有効化してmax_entries=96でrepeat writeしたcaseもbitwise一致
- wiki80 copy: 80/80 exact維持、write 5.430→3.666sec(#119比32.5%削減)
- wiki300 copy: 300/300 exact維持、write 37.610→14.932sec(#119比60.3%削減、#116比82.2%削減)
- wiki300 write+query合计118.140→94.527sec(#119比20.0%削減、#116比42.1%削減)
- scaling 49/49、multiturn全noise pass、kanji copy 10/10、realword copy 10/10、realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。write costはwiki300で147.122sec(#115時点)→14.932secまで下がり、write wallはほぼ解消された。残るwrite costはchunk境界ごとのcache materialize copyとeviction/compaction管理。さらに削るにはcross-chunk persistent capacity/index構造が必要だが、query側のconv/attention再計算が次の大きなwallになった。


## 2026-12-07 #121: bare companion `と`の保守的event parser(採用)

Q24残件だった `友達と映画を見た` 型を実装した。bare `と`は並列object(`りんごとみかんを食べた`)とcompanion(`友達と映画を見た`)で構文的に紛らわしいため、全ての `と`をadjunct扱いするのではなく、人物を示す小さなlexiconに限定した。

実装:

- companion lexicon: 友達/友人/家族/母/父/兄/姉/弟/妹/彼/彼女/先輩/後輩/同僚
- `友達と映画を見た` → `映画を友達と見た`
- `友達と駅でそばを食べた` / `駅で友達とそばを食べた` はどちらも `そばを友達と駅で食べた` へcanonicalize。companionはplaceより前に固定し、表記揺れを同一eventへ揃える
- negative/replacement/count correction regexも同じcompanion構造をparseする
- `split_event_adjunct`はobject分離後のactionではbare `と`をadjunctとして扱えるため、count renderingは `お茶を友達と2回飲んだ` になる
- lexicon外の `りんごとみかんを食べた` は従来通りcompound object topic `りんごとみかん` を維持する

検証:

- event memory test追加case: `昨日友達とお茶を飲んだ` → `昨日お茶を友達と飲んだ。`
- count correction: `いや、昨日友達とお茶を飲んだのは2回だけ` → `昨日お茶を友達と2回飲んだ。`
- `駅で友達とそばを食べた` も同じcanonical eventへparse
- `りんごとみかんを食べた` はcompound objectのまま
- event memory/count correction/correction/relative time/repetition/replacement/weekmonth/absolute date: 全bool pass
- realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。ただしこれは真の意味解析ではなく保守的lexicon heuristic。`上司と`や人名+`と`は未対応で、lexicon外はcompound object扱いになる。完全なbare `と` ambiguity解決には語彙/entity knowledgeかconfirmation UXが必要。


## 2026-12-07 #122: memory readのlast-only projection narrowing(採用)

#120後はwrite wallよりquery wallが支配的になったため、wiki80 queryをprofileした。5 query/125 generation stepでmemory read 0.446sec、conv総計0.837sec、attention総計0.269sec(どちらもwrite/read混在)。memory blockでは `last_only=True` のreadで最終位置以外のoutputを捨てるにもかかわらず、全position分のprojection/sparse one-hotを先に計算していた。

実装:

- `last_only and not update` ではLN後 `z`/`residual`を先に最終positionだけへslice
- `prev_input`/`source_input`も最終positionだけへslice
- sparse keyではbigram/trigram用shiftを全positionで作ってから最終positionだけone-hot化するため、前token文脈は保持される
- `context_key=True`の場合はfinal contextが全履歴依存なのでfast pathを無効化し、従来通りfull計算する

検証:

- wiki80 copy: 80/80 exact維持、query 20.126→18.318sec
- wiki300 copy: 300/300 exact維持、query 79.595→74.027sec(7.0%削減)。writeはnoise範囲(14.932→14.420sec)
- scaling 49/49、multiturn全noise pass、kanji copy 10/10、realword copy 10/10、realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。conv/attention本体は未最適化だが、memory readのdead full-position projectionをexactに削れた。write-only用projection(`sk/sv/ck/cv/theta/eta/alpha`)をreadでskipする追加実験はwiki300 query 74.528secと增益なしだったため不採用・revertした。OMP/MKL thread数1/2/4はそれぞれquery 20.519/20.308/19.651secでdefault8(19.063sec)を上回らず、thread設定変更も不採用。残るquery wallはconv/attentionの全列再計算。

## 2026-12-07 #123: incremental conv/attention decode(採用)

#122後に残っていたquery wallは、生成1tokenごとにconv/attentionが末尾64token全体を再計算することだった。CPU tiny modelではtensor自体よりop dispatchが支配的だが、causal convとattention K/Vはprefixが変わらない限り再利用できる。

実装:

- `INCREMENTAL_DECODE=1` でbatch1/read-only/last-only/memory-after-attention generationに限定したdecode cacheを追加
- `GatedShortConvBlock`はcausal conv入力の末尾 `(kernel_size-1)*dilation` 位置をcacheし、cache hit時は新規1tokenだけconv/output/MLPを計算
- `RoPEAttention`はK/Vをcacheし、新規queryにはRoPE offsetを付けて全既存K/Vへattentionする。新規1tokenではfuture keyが存在しないため `is_causal=False` でもcausal全列計算の最終行と同じ対象になる
- cacheは「前回ids+新規1token」のみhitさせ、非prefix・sliding window reset・batch>1・training/write pathでは自動fallbackする
- production memory_serverとevalenvではincremental decodeをdefault on。`INCREMENTAL_DECODE=0`で無効化できる

検証:

- wiki80 copy: 80/80 exact維持、query 18.318→17.045sec(6.9%削減)
- wiki300 copy: 300/300 exact維持、query 74.027→68.185sec(7.9%削減)。writeはnoise範囲(14.420→15.078sec)
- random token sequenceでfull forwardとincremental forwardのargmax一致、logit max diff 1.3e-5未満。copy生成も完全一致
- scaling 49/49、multiturn全noise pass、kanji copy 10/10、realword copy 10/10、realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。wiki copy応答では改善幅が7-8%に留まるが、random sequenceの逐次decode microbenchmarkでは約20%削減で、長いfree-form generationほど効く。精度退行は観測されず、CPU実用性へ直接効く。ただし現行の効果はop dispatch overheadに制限されており、cacheしても1tokenあたりのPython/op数は大きく減っていない。残るquery wallはmemory read/updateを含む逐次op数そのものと、cross-chunk persistent capacity/index管理。

## 2026-12-07 #124: chain direct copy bypass(採用)

#123のincremental decode後も、exact episodeへlockしたcopy応答では1tokenごとにconv/attention/memory readを実行していた。しかしread-only generation中のmemory stateは変わらず、chain directが確定したepisodeはcache内token列がそのまま答えになる。つまりlock後のmodel forwardは、direct copy boostでほぼ確定的に上書きされるlogitsを計算するだけだった。

実装:

- `COPY_CHAIN_DIRECT_BYPASS=1`で、generation loopが次tokenをmodelへ聞く前に `direct_chain_token` を確認
- chain direct条件はmemory内logicと同じ: batch1相当、`chain_prev_batched`有効、次entry valid、exact/span matched episode biasあり、EOSまでのcache token idあり
- 条件を満たしたらmodel forwardをskipし、cache_token_idsの次tokenを直接emit。access markingとchain position更新は従来通り行う
- `QUERY_UPDATE=True`、batch>1、write/training、chain未確立、episode mismatchでは従来forwardへfallback
- production memory_serverとevalenvでdefault on。`COPY_CHAIN_DIRECT_BYPASS=0`で無効化できる

検証:

- wiki80 copy: 80/80 exact維持、query 17.045→1.591sec(#123比90.7%削減)
- wiki300 copy: 300/300 exact維持、query 68.185→10.493sec(#123比84.6%削減)。writeはnoise範囲(15.078→14.860sec)
- 長いcopy answerでは7 output tokenに対しmodel forward 1回だけになることを確認
- scaling 49/49、multiturn全noise pass、kanji copy 10/10、realword copy 10/10、realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。これはbitwise exactな最適化ではなく、direct copy boostが実質的に行っていたepisode replayをdeterministicなdecoding fast pathとして明示する変更である。特にserver default temperature>0では、lock済みmemory episodeの応答はsamplingせずcache通り返すようになる。一方でexact/span match済みepisodeは自由生成ではなくmemory retrievalなので、この挙動はCPU thesisに合う。wiki300 queryは#111前の173.584secから10.493secまで下がり、copy応答の実用性costを大きく削れた。残るquery wallは各query最初のentry選択で行うfull cache scanと、cross-chunk persistent capacity/index管理。

## 2026-12-07 #125: exact prompt lockとcopy access local marking(採用)

#124後のwiki300 query 10.493secをprofileすると、exact matchでも初回model forwardが残り、その後もtokenごとの `mark_copy_access` が全cache episode scanを行っていた。`prompt_episode_bias`は既にanswer-start位置を計算していたが返していなかった。

実装:

- `prompt_episode_bias(..., return_match=True)`がanswer_start/end/matchesを返すようにした
- `COPY_EPISODE_EXACT_LOCK=1`ではexact prompt match時もspan lockと同様に `chain_prev_batched=answer_start`で開始し、#124のbypassが初回tokenから効くようにした
- direct replay中のaccess markingは全episode scanせず、現在entryから前後のEOS境界だけをscanして該当episodeへ+1する。2token目以降はactive episode中なのでskipし、EOSでresetする。episode segmentation未設定時は従来通りentry単位incrementへfallback
- production memory_serverとevalenvでexact lockをdefault on。`COPY_EPISODE_EXACT_LOCK=0`で無効化できる

検証:

- exact matchした長いcopy answerは7 output tokenに対しmodel forward 0回
- wiki80 copy: 80/80 exact維持、query 1.591→0.371sec(#124比76.7%削減)
- wiki300 copy: 300/300 exact維持、query 10.493→1.450sec(#124比86.2%削減)。writeはnoise範囲
- scaling 49/49、multiturn全noise pass、kanji copy 10/10、realword copy 10/10、realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。exact prompt一致時の応答はretrieval lookupであり、初回forwardでkey scoreへ仲裁させる意味は小さい。ただしこれは#124同様bitwise exact最適化ではなく、exact episode biasによる強い選択をdeterministic lockへ明示化する変更。残るquery costはprompt id encode/cache ids照合とPython decodeループで、copy retrieval自体はほぼmodel-freeになった。partial/span queryやfree-form generationは従来pathが残る。

## 2026-12-07 #126: locked episode bulk replay(採用)

#125後のprofileでは、model forwardは消えた一方で、回答tokenごとの `direct_chain_token` 呼び出しとtensor indexingが残っていた。exact/span lock済みepisodeはcontiguousなcache token列なので、1tokenずつ確認せずEOSまでを一度に切り出せる。

実装:

- `direct_chain_episode`を追加。chain position/valid/episode_bias/EOS/negative token idを最初にまとめて検証し、条件を満たす場合だけ回答token列をbulk emitする
- `max_tokens`境界を従来loopと同じに扱う。回答token数が `max_tokens` 以上ならEOSを消費せずtruncate、未満ならEOSまで消費して終了する
- access importanceは従来のper-token markingと同じ最終状態になるよう、episode単位で一度だけ更新する。episode segmentation未設定時はemitしたentry相当へincrementするfallback
- bulk条件を満たさない場合は従来のper-token direct/model forward pathへfallback
- 既存default onのbypass/exact lock経路で有効。追加envはなし

検証:

- wiki80 copy: 80/80 exact維持、query 0.371→0.139sec(#125比62.5%削減)
- wiki300 copy: 300/300 exact維持、query 1.450→0.566sec(#125比61.0%削減)。writeはnoise範囲
- max_tokens=1/2/3のtruncationは非bypass pathと同じ出力
- scaling 49/49、multiturn全noise pass、kanji copy 10/10、realword copy 10/10、realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。wiki300 exact copy queryは#111前の173.584secから0.566secまで下がった。これはmodel精度改善ではなく、exact memory episodeのdecodeをlookup/replayへ寄せたinference path変更である。残るquery costはprompt encodeとcache ids照合、server write/update、partialまたはfree-form generation。exact canonical retrievalのCPU costはほぼ消えた。

## 2026-12-07 #127: write-only output/head skip(採用)

write path profileではmemory update loopが主wallだが、`write_only=True`のinference writeではcallerがlogitsを捨てるにもかかわらず、memory block末尾のoutput projection/MLPとmodel末尾のvocab headを全position分計算していた。これらはwrite recurrenceへfeed backしないdead computationだった。

実装:

- `write_only=True`ではcopy read output zero列を作らず、memory block末尾のout_proj/MLPをskipしてresidualを返す
- model側でもwrite-only時はvocab headをskipし、空logits tensorを返す。memory stateの計算は変更しない
- 対象はcallerがlogitsを捨てることを明示した `write_only=True` のみ。training/read/generation pathは変更なし

検証:

- `test_write_only_update.py`: force/non-force・compaction/eviction込みでwrite-only state bitwise一致維持
- wiki80 copy: 80/80 exact維持、write 3.622→3.386sec(6.5%削減)
- wiki300 copy: 300/300 exact維持、write 15.523→13.932sec(10.2%削減)。queryは0.566→0.574secでnoise範囲
- scaling 49/49、multiturn全noise pass、kanji copy 10/10、realword copy 10/10、realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。bitwise exactなdead computation除去。改善幅はquery最適化ほど大きくないが、write-only APIの意味と一致しリスクが低い。残るwrite wallは逐次memory update loop本体で、特にsemantic fast-weight recurrenceとPython/tensor op数。semantic writeを無効化するprobeは80 factで1.89→1.78sec程度と小幅だったため、精度リスクを取ってまで進める価値は現時点で低い。

## 2026-12-07 #128: companion lexiconと人名敬称のevent parser拡張(採用)

Q24残件だったbare companion `と`のcoverageを拡張した。#121は友達/家族など小さなlexicon限定だったため、`上司と`や`田中さんと`はcompound object側へ落ちてevent topicを壊していた。

実装:

- companion lexiconへ 上司/部下/先生/同級生/幼なじみ/親/祖父/祖母/叔父/叔母/いとこ/息子/娘/孫/恋人/パートナー を追加
- `名前+さん/くん/君/ちゃん` をcompanionとして認識。ただし名前部分から `で/に/へ/と` を除外し、`駅で田中くんと`をplace+companionとして正しく分ける
- companion canonical順は#121と同じくplaceより前。`駅で田中くんとそばを食べた`も`田中さんと駅でそばを食べた`も同一canonical形へ揃える
- `りんごとみかんを食べた`は引き続きcompound object扱い

検証:

- `昨日上司とお茶を飲んだ` → `昨日お茶を上司と飲んだ`
- `田中さんと映画を見た` → `映画を田中さんと見た`
- `駅で田中くんとそばを食べた` → `そばを田中くんと駅で食べた`
- server event memory 28/28 bool pass。`昨日田中さんと紅茶を飲んだ`の実HTTP write/queryもexact
- event correction/count/relative/repetition/replacement/weekmonth/absolute date全pass
- realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。依然として真の意味解析ではなく保守的surface heuristic。敬称付きでも人名でない稀なobjectはcompanion扱いになる可能性があるが、実用coverageの方が大きい。残るbare `と` ambiguityはlexicon/敬称でカバーできない一般名词であり、根本解決にはentity knowledgeかconfirmation UXが必要。

## 2026-12-07 #129: 三人称subjectをevent canonicalへ保持(採用)

Q24残件の三人称eventを検証した。従来 `彼は昨日映画を見た` はevent parserに入らず、構造化memoryへ残らなかった。無視はwrong attributionより安全だが、実用では家族・知人の出来事も重要な episodic memory になる。

実装:

- `彼/彼女/母/父/友達/上司...` と `名前+さん/くん/君/ちゃん` を明示subjectとして認識
- subjectはtimeの前後どちらにあってもcanonical内部では `<subject>が` へ変換: `彼は昨日映画を見た`/`昨日彼は映画を見た` → `昨日映画を彼が見た`
- first-person `私/僕/俺...` は従来通り除去し、一人称eventのcanonical形を変えない
- negative/replacement/count correctionでもsubject付き表記をparseし、correction候補照合ではsubject adjunctを剥がしてverb一致を見る
- topicはobjectのまま。`昨日彼は漫画を読んだ`は`漫画`へindexされる

検証:

- `昨日彼は漫画を読んだ` write → `漫画の経験は？` で `昨日漫画を彼が読んだ。`
- `いや、昨日彼は漫画を読んだのは2回だけ` → `昨日漫画を彼が2回読んだ。`
- server event memory 35/35 bool pass
- event correction/count/relative/repetition/replacement/weekmonth/absolute date全pass
- realworld stress 26/26、crowding stress recall 20/20 + wiki-interleave 7/7維持

判断: **採用**。subjectを落とすより、回答文へ明示する方がattribution errorを避けられる。制限として、person lexicon/敬称に載らない無敬称人名(`太郎は`)は対象外。また`Xの経験は？`や`昨日何をした？`はsubject別namespaceを持たず、三人称eventもsubject付きで同じtopic/time一覧へ混ざる。これは「話者の行動だけ」を意味しないepisode memoryとしては許容するが、subject query(`彼は昨日何をした？`)や一人称filterは残件。

## 2026-12-07 #130: exact prompt matchingのrare-token anchor(不採用)

cache ids matching/index構造の前段として、`prompt_episode_bias`のfull unfold scanをrare-token anchor candidateへ置き換えるexact最適化を試した。cache token頻度からprompt内で最も稀なtokenを選び、その出現位置だけ候補照合する方式。production採用はせず、コードはrevertした。

結果:

- random sequence equivalenceはpassし、match positionsはfull scanと一致
- しかし実wiki canonical promptではanchor方式が遅かった:
  - wiki80相当cache(3160 token): full scan約208.9us/query、anchor約288.4us/query
  - wiki300相当cache(11918 token): full scan約281.7us/query、anchor約403.1us/query
  - 実ベンチwiki80 queryも0.139→0.149sec程度で改善せず(exactness 80/80は維持)
- 頻度表をstate保持cacheへ載せた理想化probeでもfull scan約279.5us→cached-anchor約216.9usと22%程度。しかし#126後のwiki300 query全体は約1.9ms/queryなので、対象scanは小さな部分にすぎない
- serverでは各応答後にmemory writeとcloneがあり、cache ids tensorが頻繁に差し替わるため、index invalidation/更新成本がさらに乗る

判断: **不採用**。full unfoldはメモリを使うがPyTorch vectorized opとして十分速く、候補indexing/Python overheadが支配的だった。永続indexを本格実装しても現状300件規模のexact query wallは既に小さく、複雑性に見合わない。cache ids構造の次をやるなら、micro optimizationでなくepisode metadataをwrite時に併記する構造変更として測るべき。

## 2026-12-07 #131: semantic_update=False/full-writeのdead error計算skip(採用)

write loop profilingで、semantic update本体だけでなくadaptive gate用のerror/pred normが毎token走っていることを確認した。一方でcopy-cache full-write modeではcopy側のerror scanを既に省略しており、error_c/pred_cは常にzeroでadaptive係数へ影響しない。また`semantic_update=False`のreconsolidation writeでも、適用しないsemantic grad/normを計算していた。

実装:

- `semantic_update=False`ではsemantic key/pred/error/grad計算自体をskip
- copy-cache full-write modeではcopy pred/errorとsurprise/strength normをskip(従来もzeroなのでstateへ無影響)
- adaptiveが必要なsemantic/copy modeでは従来通り計算
- benchmark harnessに`TEST_SEMANTIC_UPDATE=0`を追加し、semantic writeを完全skipした場合のupper boundを測定可能化

検証:

- write-only state: exact match
- wiki80 write 3.386→3.149sec、query 0.142sec、exact 80/80
- wiki300 write 13.932→13.035sec(6.4%削減)、query 0.577sec、exact 300/300
- regression: memory scaling/multiturn/kanji/realword/episode compaction/episode eviction全pass、realworld 26/26、crowding recall 20/20 + wiki-interleave 7/7
- upper bound probe: semantic writeを完全disableするとwiki300 write 6.842secまで下がるが、semantic memory自体を捨てるため採用対象外。ただしsemantic recurrenceがwrite時間の約半分を占めることが分かった

判断: **採用**。今回の変更は「どちらにせよ状態へ効かない計算」を省くだけなのでexact。一方で残るwrite wallはsemantic recurrence本体であり、次はchunk近似でどこまで品質を保てるかを検証する価値がある。

## 2026-12-07 #132: semantic write chunk近似(不採用)

#131のupper bound probeでsemantic write全disableがwiki300 write 13.035→6.842sec相当と分かったため、semantic recurrenceをchunk単位へ近似する実験を行った。方式は、chunk先頭の`mem_s`で複数positionのpred/error/grad/adaptive gateをvectorized計算し、recurrence適用だけ逐次行う近似。production採用はせず、コードはrevertした。

結果:

- wiki80 write:
  - chunk2: 3.149→3.059sec(約3%削減)
  - chunk4: 3.149→2.598sec(約17.5%削減)
  - canonical copy exactは80/80維持
- しかしsemantic memory state自体は大きく壊れた:
  - 5 episodes probeでchunk2 relative Frobenius deviation 0.141/max abs 0.712、chunk3で0.421/1.709
  - 10 episodes probeでchunk4は0.521/2.639、chunk8以上はpositive feedback的に発散しrelative deviationが巨大
- canonical exactが80/80でも、それはcopy-cache direct retrievalがsemantic損傷をmaskしているだけ。semantic memoryの一般化/非exact retrievalを考えると採用できない

判断: **不採用**。fast-weight semantic recurrenceは数token先のpredictionが直前updateへ強く依存するため、frozen-chunk approximationは小さなchunkでも非線形フィードバックで誤差を増幅する。writeをさらに削るなら、近似ではなくrank-one更新構造を利用したexact scan、またはsemantic writeを必要とする役割を明示した上での選択的write設計が必要。

## 2026-12-07 #133: inference semantic write停止(採用)

#132でfrozen-chunk近似がsemantic stateを壊すと分かったため、近似ではなく「canonical/copy-cache中心の現運用でsemantic write自体に寄与があるか」をpaired probeとsemantic-sensitive regressionで検証した。

probe:

- `probe_semantic_write_role.py`を追加。同一copy cache・semantic memoryだけ異なるpaired stateで、correct first-token logit/rankを比較
- exact fullではsemantic on/offともrank 1・top correct 4/4、平均logit差ほぼ0
- `ユーザー:` prefixなしではsemantic onの方が平均rankは良いが、top correctはon/offとも3/4で変わらず、bare question/wrong schemaではrank・topともほぼ同じ
- つまりsemantic writeはform-invariant retrievalを実用的には改善していない

semantic write offのregression:

- memory scaling/multiturn/kanji/realword/episode compaction/episode eviction全pass
- realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7
- semantic-sensitive寄りの既存benchでもon/off差なし:
  - passage QA variants: 全12条件が同一結果(各10/10、control/in-context 0/10も同じ)
  - generic recall 9/10→9/10
  - memory capacity 21/21→21/21
  - interference normal 20/20、ack 8/8、memory 10/10で同一
- write-only state exact match維持

速度:

- wiki80 write 3.149→1.700sec(46.0%削減)、query 0.139sec、exact 80/80
- wiki300 write 13.035→7.135sec(45.3%削減)、query 0.569sec、exact 300/300
- write+query合计は13.612→7.704sec(43.4%削減)

実装:

- `SEMANTIC_WRITE` envを追加し、model側defaultは従来通り`1`
- inference用`evalenv.sh`と`memory_server.py`では`SEMANTIC_WRITE=0`をdefault化
- training recipeはevalenvをsourceしない限り従来通りsemantic write有効

判断: **採用**。現行server/hierarchical memoryでは、semantic fast-weight writeが測定可能なretrieval寄与を持たず、write costの約半分だけを消耗していた。copy-cache/canonical indexがexact knowledge retrievalを担い、form variantsもcopy episode/span lockで処理できている。したがってinferenceではsemantic writeを休眠化する。重要な制限として、既存`hermes_fast_memory.pt`に残るlegacy semantic memoryは今回の変更だけでは消えずreadへ影響し得る。今回は状態破壊を避けてwrite停止のみ採用し、semantic read自体の除去/legacy state zero化は別probeが必要。また将来cache-only/free-form semantic memoryを再設計する場合は、server側selective writeと併せて再有効化を検討すべき。

## 2026-12-07 #134: legacy semantic read無効化probe(不採用)

#133でinference semantic writeを停止したが、既存memory stateに残るlegacy semantic memoryをread側でも無効化すべきかを検証した。`SEMANTIC_READ=0`相当のexperimental branchでsemantic memory outputをzero化し、semantic-rich stateをsemantic write有効で作ってから同一stateをread on/offで比較した。production採用はせず、コードはrevertした。

結果:

- exact canonical promptでは差がほぼない: correct first token logit 17.122→17.117、どちらもrank1/top correct
- 一方`好きな食べ物は？
応答: `のprefix欠落formでは、semantic read onはcorrect logit 7.982/rank3、offは4.613/rank14まで悪化。top tokenはどちらも誤りなので実用上の正解化には届かないが、semantic readが弱い補助信号にはなっている
- wrong schema/bare question/挨拶ではrank差は小さく、topも変わらない
- single-position forwardはread offで約7.596→7.523ms程度と、測定誤差込みで1%前後しか速くない

判断: **不採用**。semantic write停止後のfresh stateではsemantic memoryはzeroなのでread costを無効化してもほぼ増えず、legacy stateではread offがform variantのcorrect rankを悪化させ得る。現時点ではlegacy semantic readは残し、zero化も行わない。将来的にsemantic channelを削除/再割当てする場合は、write停止済みのfresh deploymentsでread zeroと同等なことを利用し、model architecture側の再学習実験として扱うべき。

## 2026-12-07 #135: 明日/明後日の未来event parser(採用)

Q24残件の未来eventを小さく実装した。対象はcasual dictionary-formの `明日映画を見る` / `明日映画を見る予定` / `明日映画を見る予定です` で、canonical eventは `明日映画を見る予定` に統一する。`明日何をする？` / `明日の予定は？` はcanonical query `明日何をする？` へroutingし、既存のISO date indexへnegative day offsetで格納する。`明後日` も対応。

検証:

- server event memory suite 38/38 bool pass
- `明日打ち合わせをする`→`明日打ち合わせをする予定。`
- `明日何をする？` / `明日の予定は？` ともexact
- `MEMORY_TODAY`を翌日へ進めると`今日何をする？`で`今日打ち合わせをする予定。`へretimeされ、翌日の`明日何をする？`はunknownになるdate rolloverを確認
- event correction/count/repetition/replacement/absolute date/relative time/weekmonth suite全pass
- realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7維持
- parser-only変更でmodel forward/training recipeは不変

失敗formを意図的に残した:

- `明日映画を見ます` のようなpolite `ます` formはdictionary-form変換が形態素依存なので現状rejectし、unknown fallbackへ倒す
- `12月10日に映画を見る`などabsolute future date、未来の週/月range、複文、予定→実績への状態遷移、予定のcount correction semanticsは未対応
- topic query `映画の経験は？`にはplanが`予定`付きで混ざる。経験と予定を分離するならevent indexにstatus namespaceが必要

判断: **採用**。実運用の自然なfuture plan入力を既存index/copy replayへ乗せられ、全regression無退行だったため。scopeは狭いが、false positiveのpolite form誤変換を避ける保守実装にした。

## 2026-12-07 #136: subject付きtime query/一人称filter(採用)

Q24残件のsubject queryをtime queryへ小さく実装した。`明後日私は何をする？`、`明後日彼は何をする？`、逆順の`彼は明後日何をする？`をcanonical `<time><subject>は何をする/した？` へ正規化し、既存`<subject>が` adjunctを見てfilterする。一人称(`私/僕/俺/わたし/ぼく/おれ`)はwrite時にsubjectを落とす現行canonicalと対応付け、subject無しeventだけを返す。

検証:

- server event memory suite 41/41 bool pass
- `明後日旅行を計画する`と`明後日彼は本を読む`を混在させ、私queryは`明後日旅行を計画する予定。`だけ、彼queryは`明後日本を彼が読む予定。`だけを返す
- 逆順`彼は明後日何をする？`も同一結果
- date rollover後のunfiltered `明日何をする？`は两件を`明日旅行を計画する予定
本を彼が読む予定。`へretimeして返す
- event correction/count/repetition/replacement/absolute date/relative time/weekmonth suite全pass
- realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7維持
- parser/index filterのみでmodel forward/training recipeは不変

実装上の変更:

- `_events_for_time`をuncapped内部関数へ分け、subject filter後にcapすることで、先頭側の他subject eventがcapを食い潰すのを防ぐ
- canonical eventではfirst-person subjectを持たないため、query subject`私`系は内部では空subjectとして比較する

制限:

- `彼の映画の経験は？`のようなsubject付きtopic queryは未対応
- 無敬称人名は一般名词と区別できないため未対応。敬称付きまたはcompanion lexiconのsubjectだけ
- subject付きeventの意味的集約(彼=userが言及した同一人物か等)、subject correction、予定/実績status分離は未対応

判断: **採用**。三人称event保持(#129)で混ざるようになった一人称/三人称historyを、indexのcopy retrievalを壊さずquery layerで分離できた。全regression無退行。

## 2026-12-07 #137: subject付きtopic experience query(採用)

#136のtime queryに続き、`私の旅行の経験は？` / `彼の本の経験は？` / `彼の本の経験を教えて` をsubject付きtopic queryとして実装した。canonical promptは`<subject>の<topic>の経験は？`、index内eventの`<subject>が` adjunctでfilterする。一人称subjectは#136と同じくunmarked eventへ写像する。

検証:

- server event memory suite 45/45 bool pass
- `私の旅行の経験は？`は`明後日旅行を計画する予定。`
- topic`本`に一人称`昨日本を読みました`と三人称`明後日本を彼が読む予定`が混在する状態で、`私の本の経験は？`は`昨日本を読みました。`、`彼の本の経験は？`は`明後日本を彼が読む予定。`
- `彼の旅行の経験は？`は対象subjectのeventがないためunknown fallback
- event correction/count/repetition/replacement/absolute date/relative time/weekmonth suite全pass
- realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7維持
- parser/index filterのみでmodel forward/training recipeは不変

制限:

- `彼の本`自体をtopicとみなす読みと、`彼`の`本`というsubject queryの読みは構文的に ambiguous。現状はsubject lexicon/敬称/一人称に合致すればsubject queryを優先する
- 無敬称人名、subject correction、subjectの同一人物resolution、予定/実績status分離は未対応

判断: **採用**。topic queryでも一人称/三人称が混線しなくなり、#129で保持したsubject情報が実用上参照可能になった。全regression無退行。

## 2026-12-07 #138: polite未来`ます`形のsurface保持(採用)

#135でrejectした`明日映画を見ます`型を再検討した。dictionary-form変換は一段/五段の形態素情報なしでは危険なので、変換せず`ます`形のsurfaceをcanonical eventへそのまま保持する方針にした。`明日映画を見ます`は`明日`という未来time prefixがあるため、`予定`を付けなくても過去eventと混線しない。

検証:

- `明日会議を確認します`→canonical event`明日会議を確認します`
- `私の会議の経験は？`で`明日会議を確認します。`をexact retrieval
- casual dictionary-formの`明日映画を見る`は従来通り`明日映画を見る予定`へcanonical化
- `明日映画を見ました`など未来time+過去形は引き続きreject
- server event memory suite 46/46 bool pass
- event correction/count/repetition/replacement/absolute date/relative time/weekmonth suite全pass
- realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7維持
- parser-only変更でmodel forward/training recipeは不変

制限:

- `見る予定`と`見ます`は同一planでも別surface eventとして残り、dedup/countされない
- `ます`形の否定/変更、未来absolute date、予定→実績status遷移は未対応
- 形態素変換を行わないため表記揺れの意味的統合はできないが、誤変換は避けられる

判断: **採用**。実運用で多いpolite未来入力をunknown fallbackから救い、responseも自然なsurfaceのまま返せる。保守的な直接保持なので、誤ったdictionary化よりリスクが低い。

## 2026-12-07 #139: copy require-match null read skip(採用)

partial/free-form generation costをcache size別にprofileした。fixed 30 token decode(EOS無視のupper bound)では、empty cacheで約7.1ms/token、wiki80(3,080 entries)で8.6-8.9ms/token、wiki300(11,618 entries)で10.5-10.8ms/token。cache scanは非locked generationで線形costになる。一方exact canonical queryはbulk replayで約0.0016sec/responseまで下がっている。

ここでserverの`COPY_REQUIRE_EPISODE_MATCH=1`かつepisode bias無しのreadでは、全cache entryが後から`-1e4`へmaskされるため、entry score計算・softmax・weighted value readが全てdead computationだった。`probe_freeform_generation_cost.py`を追加し、null forced readではentry scanとcopy value readをskipするよう変更した。

検証:

- require-match/no-bias readのlogitsは変更前後でbitwise一致(maxdiff 0)
- fixed decode sampleも全条件で同一
- unmatched query(require-match):
  - wiki80 8.728→7.462ms/token(14.5%削減)
  - wiki300 10.643→7.589ms/token(28.7%削減)
  - empty 7.244→7.112ms/tokenでcache size依存をほぼ除去
- require-matchでないfree-form associative readは変えていない。greeting/free questionはwiki300で約10.5-11.2ms/tokenのまま
- memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7

判断: **採用**。mask確定後のscan/readを省くだけで、associative copy retrieval自体には触れていない。残るwallはrequire-matchでないfree-form generationのcache線形scanであり、こちらはqualityに寄与し得るのでindex/top-k構造またはwrite-time episode metadataとして別実験にする。

## 2026-12-07 #140: incremental depthwise conv step(採用)

#139後のfree-form profileでもempty cacheで約6-7ms/token残っていた。torch profilerではincremental decodeでも3つの`GatedShortConvBlock`が1 pass約1.2msを占め、`nn.Conv1d`のkernel launch/dispatch overheadが主因だった。cache hit時は1 tokenだけを処理し、conv input長はkernel幅ちょうどなので、depthwise convを`Conv1d`ではなくsingle-window multiply+sumで計算するよう変更した。dilation付きの場合も同じwindow位置を使い、複数token入力では従来通り`Conv1d`へfall backする。

検証:

- fixed decode sampleは全条件で変更前と同一
- empty cache: 7.1→6.1-6.2ms/token(約13%削減)
- unmatched query(require-match) wiki300: 7.589→6.701ms/token(11.7%削減)
- free-form associative read wiki300: 10.5-11.2→9.6ms/token程度(約10-14%削減)
- exact server generateは約0.0015sec/responseのまま
- memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7

判断: **採用**。数値的には同じdepthwise convolutionだが、float reduction順は完全に同一とは限らない。ただしfixed decode sampleと全regression出力は維持された。残るwallはfree-form associative copy scan自体と、head/linear群の逐次dispatch cost。

## 2026-12-07 #141: copy read scan overhead削減(採用)

#140後のcopy readでは、同じ`weights[0, -1, 1:].max()`をchain状態更新・hidden score診断・direct copy判定・cache gate confidenceで最大4回scanしていた。また#139のforced-null readではentry weightが全て0と確定しているのに、これらのmax/direct/confidence scanが残っていた。さらにfull-write modeでは`valid`が全てtrueのことが多い一方、無条件で`masked_fill`のcopyを作っていた。

今回は、batch1/seq1ではtop entryを1回だけ計算してreuseし、forced-null readではdownstream scanをskip、全entry valid時はmask copyを省略した。associative scan自体やsoftmax/value readは変えていない。

検証:

- fixed decode sampleは全条件で変更前と同一
- require-match unmatched wiki300: 6.701→5.493-5.660ms/token(16-18%削減)
- free-form associative read wiki300: 9.565-9.629→8.406-8.438ms/token(約12%削減、PROBE_REPS=5)
- exact server generateは約0.0013-0.0016sec/responseのまま
- memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7

判断: **採用**。全てdead/duplicate computationの除去であり、retrieval scoringには触れていない。残るfree-form wallはassociative score/value scanそのもので、ここから先はtop-k/index近似またはwrite-time episode metadataが必要。

## 2026-12-07 #142: absolute future date event(採用)

Q24残件のabsolute future dateを実装した。従来のbare absolute dateはpast-tense用に「未来に見える日付は前年」と解決していた。これは`12月5日に映画を見た`には正しいが、`12月8日に会議を確認する`を未来eventとして扱えなかった。

今回は`absolute_date_for_time(..., future=True)`を追加し、year省略の未来dateは今年の該当日、既に過ぎていれば翌年へroll forwardする。past側のroll back挙動は変えない。eventはcanonical actionが`予定`/`ます`で終わる場合にfutureと判定してdate indexし、time query側も`何をする？`/`の予定は？`のsuffix情報をfuture flagとしてdate resolutionとreconsolidationへ通すようにした。

検証:

- `12月8日に会議を確認する`→`12月8日は何をする？`/`12月8日の予定は？`で`12月8日会議を確認する予定。`
- `12月9日に書類を提出します`はsurface保持のままretrieval可能
- year省略future rollover: 2026-01-03時点の`1月2日`(future)は2027-01-02
- 既存past absolute/date correction/year指定/place adjunctは全て維持
- absolute date suite 18/18、event suite 46/46、count correction suite 18/18、memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7

判断: **採用**。過去date解釈を変えず、未来形だけroll forwardに分岐している。残件は、dateが過ぎた予定を実績として返さないstatus分離、absolute future eventに対するcorrection/cancellation、および`見る予定`と`見ます`のdedup/意味統合。

## 2026-12-07 #143: 予定/実績status分離の第一段階(採用)

#142でabsolute/relative future eventをdate-indexできるようにした残件として、date rollover後にpast queryへ未来eventがそのまま返る問題があった。例えば`明日映画を見る`を翌日以降に`昨日何をした？`で参照すると、従来は`昨日映画を見る予定。`となり、予定と実績の区別が弱かった。

今回はpast queryのcanonical renderだけをstatus-awareにした。`...する予定`形式は`...する予定でした`へ変え、polite `...します` surfaceは形態素変換をせず`昨日「書類を提出します」という予定でした。`のように引用して返す。これにより実行済みと断言せず、surfaceも誤変換しない。target dateがまだ未来の場合は、past-tense queryでも`予定でした`へ変えず未来surfaceを保持する。

検証:

- `12月8日に会議を確認する`を当日化後の`今日は何をした？`→`今日会議を確認する予定でした。`
- 翌日の`昨日は何をした？`→`昨日会議を確認する予定でした。`
- polite `12月9日に書類を提出します`→`今日「書類を提出します」という予定でした。`
- absolute date suite 21/21、event suite 46/46、count correction suite 18/18、memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7

判断: **採用**。予定を実績と混同しない最小変更で、モデル側・速度への影響はない。残件は予定が実際に実行されたかをユーザー発話から確定するstatus遷移、cancellation/correction、`見る予定`と`見ます`のdedup/意味統合。

## 2026-12-07 #144: 予定の実行確定supersede(採用)

#143ではrollover後の予定を`予定でした`と返せるようにしたが、ユーザーが実際に`今日資料を確認した`と報告しても、同じ日の`明日資料を確認する予定`が残り、time/topic queryで予定と実績が二重に見える問題が残っていた。

今回はpersistent indexを削除せず、retrieval/render時にだけsupersede判定を行う非破壊実装にした。same topic・same dateの実績eventがあり、かつfuture planのactionと実績actionが保守的に一致する場合、そのplanはtime queryとtopic queryから隠す。一致判定は誤変換を避けるため限定的で、`確認する予定`→`確認した`、`見る予定`→`見た`、`確認します`→`確認しました`のように、suru/ichidan/polite stemが残り部分もpast suffixとして確実な場合だけ。godan音便や`見直した`のような複合動詞、`確認しなかった`は一致させない。

検証:

- `12月9日書類を提出します`+当日`今日書類を提出した`で、time queryは`今日書類を提出した。`だけを返す
- `明日資料を確認する予定`+当日`今日資料を確認した`で、topic queryは実績だけを返す
- 両方のplanはpersistent indexに残り、非破壊。`明日写真を撮る予定`は`今日写真を印刷した`ではsupersedeされない
- absolute date suite 26/26、event suite 46/46、count correction suite 18/18、memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7

判断: **採用**。削除ではなくretrieval supersedeなので誤判定でも永続dataを失わない。残件はgodan音便を含む実行確定、cancellation入力、`見る予定`と`見ます`の重複plan dedup。

## 2026-12-07 #145: 予定cancellation入力(採用)

#144で実行確定supersedeを入れた残件として、実行しなかった予定を明示的に取り消す入力がなかった。実績eventが無い限りplanは残り続け、rollover後も`予定でした`として返っていた。

今回はfuture planだけを対象にした保守的なcancellation parserを追加した。対応surfaceは `明日会議を確認するのはやめた` / `明日会議を確認するのをやめた` / `明日会議をキャンセルした` / `明日会議をやめた` / `明日の会議はキャンセル` / `明日会議はキャンセルになった` 系で、`いや、` prefix付きでも扱う。actionを含む形は最初の1文字一致という粗い照合だが、time/topic/dateとfuture plan条件も課し、候補がちょうど1件のときだけ削除する。`明日の資料はキャンセル`のようなaction無し形は、同じdateに複数future planがあれば曖昧なので削除しない。cancellationは明示的削除意図なのでpersistent indexから対象plan自体を除く。実績eventは対象にしない。

あわせてcorrection candidateのdate照合は、absolute dateがpast/futureどちらにrolloverしても両方の候補dateを見るようにした。過去解釈だけに固定すると、未来index済みeventを後から訂正/取消できないため。

検証:

- `明日面接を受ける`→`明日面接をキャンセルした`でindex空
- `明日出張を準備する`→`明日出張を準備するのはやめた`でindex空
- `明後日検査を受ける`→`明後日の検査はキャンセル`でindex空
- `12月13日に契約を確認します`→`いや、12月13日に契約を確認するのをやめた`でindex空、後続queryはunknown
- 同日に`資料を確認する/検査する`の2予定がある場合、action無し`明日の資料はキャンセル`は保守的に何も消さない
- absolute date suite 32/32、event suite 46/46、count correction suite 18/18、memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7

判断: **採用**。対象はfuture planだけで、実績を消さず、候補1件のみの保守運用。残件はcancellation後の理由/status履歴保持、複数同一planの扱い、place/subject付きcancel surface、godan/複合動詞を含む実行確定拡張、`見る予定`と`見ます`のdedup。

## 2026-12-07 #146: sparse copy-key score gather(採用)

free-form associative generationでは、copy-cache readが毎token全entryに対して1322次元keyのdense dotを計算していた。実際にはkey後部の1290次元はtoken/trigram one-hotとrepeat/length flagなので、query側non-zeroは6個程度しかない。zero要素はdotへ寄与しないため、batch1・seq1のgeneration pathではnon-zero座標だけgatherしてexactに同じsparse scoreを計算できる。

今回はhidden+split keyの `cache_scores` で、query sparse部のnon-zeroが少数の場合だけgather計算へ切り替えた。通常のbatch/系列長やnon-zeroが多い場合は従来dense bmmのまま。浮動小数点の加算順だけは変わるが、乱数keyでのmax diffは1e-9程度、fixed decode sampleは全条件で一致した。

計測(PROBE_REPS=5、wiki80=3080 entries、wiki300=11618 entries):

- unmatched query require-match off: wiki80 7.684→7.456ms/token、wiki300 9.551→7.660ms/token。wiki300-wiki80差は1.867→0.204ms/token
- greeting: wiki80 7.648→6.952、wiki300 9.517→7.727
- free question: wiki80 7.658→6.937、wiki300 9.703→7.766
- empty cacheも5.8-6.2ms/token帯で、大cache時の追加costを大幅に削減
- exact server generateは0.0016-0.0018sec程度で変わらず、canonical direct replayは従来通りほぼmodel-free

検証: absolute date suite 32/32、event suite 46/46、count correction suite 18/18、memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7。

判断: **採用**。近似 retrievalではなく、zero寄与を省くexactなsparse演算で、sampleと全regressionも維持された。残るfree-form costはsoftmax/value read/max scanなどのentry数線形passと、hidden dense score自体。次はexact性を保つzero-weight value read skipか、品質tradeoffを明示したtop-k/index構造を切り分ける。

## 2026-12-07 #147: 未来surface dedup(採用)

`明日会議を確認する`と`明日会議を確認します`は、#135/#138でそれぞれ`...確認する予定`と`...確認します`として保存できるようになったが、同じ予定を両surfaceで書くとtime/topic queryに二重表示された。

今回はpersistent indexを削除せず、retrieval/render時にだけ重複surfaceを隠す実装にした。誤変換を避けるため、形態素解析ではなく保守的なwhole-action比較だけを行う。suru動詞は`確認する予定`→`確認し`、一段動詞は`見る予定`→`見`、politeは`確認します`→`確認し`/`見ます`→`見`と正規化し、topic・stored date集合・subject/adjunctを含むaction keyが完全一致した場合だけ重複とみなす。`取る予定`→`取`と`取ります`→`取り`のようなgodan候補は一致させない。複数surfaceが重複なら、最新writeだけを表示する。

あわせてcancellationでは、duplicate surface groupを1つのsemantic planとして扱うようにした。`確認する予定`と`確認します`の両方がある場合でも、action無しcancelなら両surfaceをまとめて削除できる。複数の異なるplanがある場合は従来通り拒否する。

検証:

- `12月14日に議事録を確認する`→`12月14日に議事録を確認します`でindexには両方残るが、time queryは最新politeだけを返す
- 逆順writeではdictionary側だけを返す
- `荷物を取る予定`と`荷物を取ります`はgodan ambiguityのため両方残る
- duplicate surfaceの`12月18日の手続きはキャンセル`で両surfaceともindexから削除
- absolute date suite 38/38、event suite 46/46、count correction suite 18/18、memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7

判断: **採用**。非破壊filterなので誤判定でも永続dataを失わず、godanを推測しない。残件はgodan/複合動詞の形態素辞典または学習済みcanonical化、cancellation後status履歴、複数dateをまたぐ部分重複。

## 2026-12-07 #148: godan未来planの実行確定(採用)

future parserは`読む/書く/買う`などのgodan dictionary-formを受け付けていたが、#144の実行確定はsuru/ichidan/polite stem中心で、`漫画を読む予定`→`読んだ`のような音便形を確認できなかった。

今回は形態素推測ではなく、曖昧さの少ないnon-る godan endingに限ってexact past formを対応づけた。`う/つ/く/ぐ/す/ぬ/ぶ/む`のdictionary-formについて、casual/politeの2形だけを生成する(例: `読む`→`読んだ/読みました`、`書く`→`書いた/書きました`、`買う`→`買った/買いました`)。`行く`だけ例外として`行った`を使う。polite未来`読みます`からcasual実績`読んだ`へのmixed-register対応も、unambiguousなmasu-stem endingに限って追加した。`取ります`→`取った`のような`り` stemは、実際にユーザーがそのpast surfaceを書いた場合だけ一致させる。`読み直した`や否定形を`読む`の実行とみなすようなcompound/negative推測はしない。

検証:

- `12月20日に漫画を読む`+当日`今日漫画を読んだ`でtopic queryは実績だけを返す
- `手紙を書く`+`書きました`、`切符を買う`+`買った`も同様
- `小説を読みます`+casual`読んだ`、`席を取ります`+`取った`のmixed-registerも確認
- `雑誌を読む予定`は`雑誌を読み直した`ではsupersedeされず両方残る
- absolute date suite 44/44、event suite 46/46、count correction suite 18/18、memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7

判断: **採用**。対応はexact surface mappingで、未知動詞の語幹を自由推測しない。残件はhomophone/異動詞のlexical ambiguity、否定・継続・複合動詞のstatus意味論、cancellation後status履歴。

## 2026-12-07 #149: subject/adjunct付きcorrection照合(採用)

三人称eventは`昨日漫画を彼が読んだ`のようにsubjectをcanonical adjunctとして保持するが、correction候補照合はplace/companionだけを見てsubjectを落としていた。このため同じtopic/date/actionに一人称(unmarked)と三人称eventが混在すると、`彼は...なかった`と言ってもsubject無しeventへ誤ってhitするか、曖昧で訂正できなかった。

今回はcorrection filterをcanonical adjunct全体(subject+companion+place)に合わせた。`彼は`付きcorrectionは`彼が` adjunctを持つeventだけに一致し、subject無しeventには一致しない。subjectを書かないbare correctionは従来通りadjunct無指定なので、混在時は候補2件となり保守的に訂正しない。

検証:

- `昨日ドラマを見た`と`昨日彼はドラマを見た`が混在する状態で、bare `いや、昨日ドラマを見なかった`は両方残る(曖昧拒否)
- `いや、昨日彼はドラマを見なかった`では三人称eventだけ削除され、topic queryは`昨日ドラマを見た。`
- 既存の三人称count correction `彼は漫画を読んだのは2回だけ`も維持
- event suite 49/49、absolute date suite 44/44、count correction suite 18/18、memory scaling 49/49、multiturn全50/50、kanji/realword copy pass、episode compaction/eviction pass、memory capacity 21/21、interference 20/20+8/8+10/10、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7

判断: **採用**。subject曖昧性を推測せず、明示subjectだけ厳密照合する。残件は無敬称人名のsubject認識、`彼の本`型のsubject-topic ambiguity、発話単位履歴。

## 2026-12-07 #150: time query全件参照+budget fallback(採用)

`events_for_time`は無条件で最新5件に切り詰めていたため、同日に6件以上のeventがあるtime queryでは古いeventがbudget内でも欠落していた。topic query(#108)はbudget内なら全件、超過時は件数+最新5件だったが、time queryにはその機構がなかった。

今回はtime queryもtopic queryと同じbudget制御に揃えた。`len(events)<=5`または全件renderが`MAX_EVENT_ANSWER_TOKENS`(120)以内なら全件を返し、超過時のみ`N件の記録があります。`+最新5件を返す。圧縮(time prefixの重複除去)は従来通り。

検証:

- 6件の短いevent(94 tokens)は全件renderされる(従来は5件に切り詰め)
- 20件のevent(374 tokens)は`20件の記録があります。`+最新5件へfallback
- event suite 51/51、absolute date suite 44/44、count correction suite 18/18、realworld stress 26/26、crowding recall 20/20 + wiki-interleave 7/7など全regression無退行

判断: **採用**。topic queryと対称な挙動で、budget内の情報欠落を解消する。残件はday-spanning importance calibration、semantic duplicates。

## 2026-12-07 #151: free-form decode cost分解とscan-index上限評価(index構造は見送り)

capacity frontierの残件「free-form associative scanのindex/top-k構造」を評価するため、wiki300(n=11618)でのcost内訳をtorch profilerとmicrobenchで分解した。

分解(ms/token、wiki300 free-form約7.7ms):

- empty state baseline: 約5.8-6.2ms/token。**base model本体(conv3+attention+headの小op群)が全体の約75%**で、memory scanとは無関係
- memory scan delta(wiki300-empty): 約1.7-1.9ms/token
- scan内訳microbench: sparse gather(strided)666us、softmax(n)220us、hidden bmm(strided)124us、value bmm 37us、残りslice/glue overhead

layout最適化の上限評価:

- hidden keyを事前transpose contiguous化すると124→41us(83us gain)
- sparse gatherはinverted index/bit-packed keyで666→約30-50usに削れる可能性(最大約620us gain)
- ただしsoftmax 220us+value 37us+glueはexactには削れず、end-to-end上限は約10-13%の改善に留まる
- その代償としてwrite-time metadata構造・invalidation管理・state tuple変更が必要で、複雑性に対して利益が小さい

判断: **index/top-k構造は現状では見送り**(negative/deferred resultとして記録)。理由:

1. exact canonical応答はserver側でdirect replay(0.0016sec)されるため、free-form scanはfallback pathにしか効かない
2. fallback時でも約130 token/secでCPU実用域
3. 残costの主犯はmemory scanではなくbase modelの小op dispatch overheadであり、さらなる大きな短縮にはop fusion/quantization等のarchitecture-level手段が必要

今後の方向: scan-indexより先に、base model op数削減(quantized linearやconv fusion)の品質影響を評価する方が利益が大きい可能性。probe scriptは`probe_scan_cost_breakdown.py`として保存。

## 2026-12-07 #152: `N日後` future time word(採用)

Q24 frontierの未来event残件として、day精度のrelative future `N日後`(`3日後`/`三日後`)を追加した。`明日`(-1)/`明後日`(-2)と同じday_offset機構で `-N` へ一般化しただけで、date rollover・status render・correction・cancellationは全て既存の絶対日付基盤に乗る。

変更:

- `canonical_time_word`: `N日後`(arabic/漢数字)をcanonical `N日後`へ正規化
- `day_offset`: `N日後`→`-N`
- `EVENT_TIME_PATTERN`/`is_future_time_word`に追加

検証:

- `3日後切符を買う`→`3日後切符を買う予定`で索引化、`3日後は何をする？`でretrieval
- `三日後葉書を書く予定`は漢数字もcanonical `3日後`へ正規化され、同じdate/indexへ入る
- `三日後は何をする？`でも同じ結果
- event suite 53/53、全regression無退行

判断: **採用**。範囲性の`来週`/`来月`はrange semanticsが必要で別件。`N週間後`も未対応。

## 2026-12-07 #153: `来週`/`来月` future range event(採用)

Q24 frontierの範囲性未来event。`来週映画を見る`/`来月引っ越しをする予定`はday精度を持たないrange eventで、既存の`先週`/`先月` vague range基盤(EVENT_RANGE_KEY)に乗せた。

変更:

- `EVENT_TIME_WORDS`に`来週`/`来月`を追加
- `is_future_time_word`に追加し、writeは`予定`付きfuture pathへ、queryは`何をする？` suffixへ自動分岐
- `time_range`に`来週`=次ISO week(Mon-Sun)、`来月`=次暦月を追加

検証:

- `来週旅行を計画する`→range(次週Mon-Sun)で索引化、`来週は何をする？`で`来週旅行を計画する予定。`
- `来月は何をする？`も同様
- rollover: 週が過ぎると`先週は何をした？`で`来週旅行を計画する予定でした。`と過去参照render(surface保持+予定でした)
- `来週映画を見た`のような過去形+未来rangeはwrite拒否(保守)
- event suite 56/56、全regression無退行

判断: **採用**。既知の限界: 週の途中では`来週`が翌週を指すようになるため、進行中の週のplanは`今週`queryが必要だが`今週`/`今月`は時制曖昧のため未対応。range eventはday precisionを持たないため、date指定correction/cancellationは効かない(保守的に全件候補)。`N週間後`も未対応。

## 2026-12-07 #154: raw copy-cache capacity wall評価(cap超過で非graceful劣化)

cross-chunk persistent capacity frontierの計測。実wiki topicsをcap20000のraw copy cacheへ書き込み、容量境界での挙動を測った(学習なし・server machineryなしの素のcache挙動)。

結果:

- wiki500 topics/19775 entries(cap手前): write 14.1sec、exact recall **60/60**(先頭/中間/末尾各20)、query mean 9.6ms。**cache容量内ではentry数による品質劣化なし**
- wiki531 topics/20000 entries(cap到達): write 21.5sec、exact recall **40/60**に劣化。FIFO evictionで先頭20 topicsが全滅
- 劣化はgracefulでない: evictされたtopicのqueryは「分からない」でなく**wrong-answer contamination**(別topicのfactを返す)。exact prompt lockが壊れfree-form fallbackへ落ち、他episodeへ滑る
- latencyも悪化: mean 0.0096→0.0895sec、max 1.05sec(exact lock失効でfull scan generation)

解釈:

- raw flat cacheの実用容量はcap20000で約500 topicsが限界。entryあたり約5.5KB(fp32 keys+values)なのでcap倍増は+110MBでCPU実用性とトレードオフ
- このwallこそserver側hierarchical設計(persistent knowledge/experience index+query時reconsolidation+importance eviction)が必要な理由であり、実運用pathはそちらで管理済み
- wrong-answer contaminationは部分evictionが原因でなくfree-form fallback自体の性質。evicted knowledgeへの「分からない」応答はform-binding/architecture級の問題で、episode-aligned evictionでは解決しない

判断: **negative/capacity-wall resultとして記録**。対策はcap増設でなく、hierarchical memory運用の維持。probe scriptは`probe_wiki_scaling.py`。

## 2026-12-07 #155: `N週間後` future time word(採用)

#152の`N日後`と同じday-precision系で、`N週間後`(`2週間後`/`二週間後`)をday_offset `-7N`として追加。漢数字もcanonical `N週間後`へ正規化される。date rollover・status renderも既存の絶対日付基盤に乗る。

検証:

- `2週間後歯医者を予約する`→`2週間後歯医者を予約する予定`で索引化、`2週間後は何をする？`でretrieval
- `二週間後映画を見る予定`は`2週間後映画を見る予定`へ正規化
- event suite 57/57、全regression無退行

判断: **採用**。これでday-precision futureは`明日`/`明後日`/`N日後`/`N週間後`/absolute date、range futureは`来週`/`来月`まで覆盖。残りは`今週`/`今月`(時制曖昧)、`来年`、range correction。

## 2026-12-07 #156: `今週`/`今月` range word(過去write+query、採用)

#153の`来週`/`来月`に続く範囲性time word。`今週`/`今月`は時制が曖昧(過去にも未来にも使える)ため、過去write+queryの保守的subsetのみ対応した。

変更:

- `EVENT_TIME_WORDS`に`今週`/`今月`を追加
- `time_range`に`今週`=当ISO week(Mon-Sun)、`今月`=当暦月を追加
- `is_future_time_word`には入れない: `今週映画を見た`は`先週`と同じvague range eventとして保存、`今週映画を見る`のような未来形writeは曖昧なので拒否

検証:

- `今週祭りを見た`→当週rangeで索引化、`今週は何をした？`でretrieval
- range queryは週内のexact-date event(`12月7日に本を読んだ`)も拾う
- `今週映画を見る`はwrite拒否(保守)
- event suite 59/59、全regression無退行

判断: **採用**。既知の限界: range queryではexact-date eventもquery time wordへretimeされるため日付精度が落ちる(先週/先月からの既存挙動)。`今週何をする？`の未来queryは週の残りplanと既存planのstatus混線がありうるため未検証。range eventへのdate指定correctionは依然非対応。

## 2026-12-07 #157: production e2e検証(実knowledge 1556件、全正解・CPU実用速)

ユーザーの実運用期待値「ピカチュウ等を聞いてみてください」に対応するend-to-end検証。production `hermes_knowledge.json`(1556 facts)をcopyしたstateで実serverを起動し、fact retrieval・新規fact教示・event write/query・unknown応答とlatencyを測った。

結果:

- `ピカチュウとは？`→`ねずみポケモンとでんきタイプとライチュウへ進化です。`正解。cold 96ms、warm 26ms
- `日本語とは？`/`ヨーロッパとは？`も正解約33ms(memory state reset後のcoldでも35ms)
- `好きなポケモンはピカチュウです`教示→`好きなポケモンは？`で`ピカチュウです。`15ms
- `昨日映画を見た`→`映画の経験は？`で`昨日映画を見た。`33ms
- unknown queryは`未知の惑星についてはまだ知りません。教えてもらえれば覚えます。`と正しくunknown応答3ms

判断: **production pathは実knowledge 1556件規模で全て正しく、canonical retrievalは10-35ms程度でCPU実用域**。copy cacheには1556 facts分がresidentでない状態でもindex reconsolidationで正しく retrievalできることを確認。#154のraw wallは運用上問題ない。既知のcosmetic issue: event writeのack応答が`っています。`とfree-form気味になる(write自体は正しく索引化)。probe scriptは`probe_production_e2e.py`。

## 2026-12-07 #158: event write/correctionのdeterministic ack(採用)

#157で観測したcosmetic issueの修正。RECONSOLIDATION modeではevent writeはpersistent indexにのみ書かれcopy memoryへは書かれないため、ack生成が無grounding free-formになり`っています。`のようなfragment応答が出ていた。また応答に生成cost(50-70ms)もかかっていた。

変更: do_POSTでwrite系処理(`latest_user_memory_text`)を先に実行し、event write/correction/cancellationが成功した入力にはdeterministicに`はい。`を返す。生成を完全にskipするためwrite応答も速くなる。fact writeは従来通りcanonical memoryで生成(既に正しい)。parse失敗/曖昧correctionは従来通り生成pathへ落ちる。

検証:

- production e2eで`昨日映画を見た`→`はい。`(従来`っています。`)。51ms、以降のevent queryも正解
- event suite 59/59、absolute 44/44、count 18/18、realworld 26/26、crowding 20/20+7/7など全regression無退行

判断: **採用**。ユーザー向けwrite応答の破片を解消し、write latencyも下がる。correction/cancellationも同じack。

## 2026-12-07 #159: range queryでexact-date eventの日付保持(採用)

#156で観測した情報損失の修正。range query(`今週`/`先週`等)ではexact-date eventもquery time wordへretimeされ、`12月7日に本を読んだ`が`本を読んだ`と日付を失って表示されていた。indexは正確な日付を持っているのに表示だけが落としていた。

変更: `retimed_event_text`で、query time wordがrange wordの場合はretimeしない。day-precision query(`昨日`/`12月7日`)へのretimeは従来通り。vague event(`今週映画を見た`)はもともとsurface保持なので変わらない。

検証:

- `今週祭りを見た`+`1月4日に雪を見た`を同週に書くと、`今週は何をした？`で`今週祭りを見た
1月4日雪を見た。`と日付付きで返る
- day-precision query(`12月7日は何をした？`)は従来通りretime
- week rolloverの`予定でした`renderも不変
- event suite 60/60、全regression無退行

判断: **採用**。surface preservationの設計原則とも一致し、range queryの情報量が増える。

## 2026-12-07 #160: fact queryひらがなvariant coverage(採用)

form-binding frontierのcoverage測定で、現実的な33個のquery variantのうち28個は既にcanonicalへ乗ることを確認したが、ひらがな系(`はなに？`/`ってなに？`/`はなんですか？`/`ってなんですか？`/`はなんなの？`/`ってなんなの？`)が抜けていた。漢字`何`系の正字variantなのでambiguousでなく安全に追加できる。

変更: `FACT_QUERY_RE`に6つのひらがなsuffixを追加。rewriteとquery_key抽出は同じregex駆動なので両方に効く。

検証:

- `犬はなに？`/`猫ってなんですか？`がcanonical retrievalに乗る
- realworld stress 28/28(paraphrase 5/5に拡張)、event suite 60/60、crowding 20/20+7/7など全regression無退行

判断: **採用**。残るuncovered variantは`X教えて`(particle無し)、`ってどんなポケモン？`(category付き`どんな`)、`ピカチュウなに？`(particle無し)で、いずれも曖昧性リスクがあるため保守的に見送り。

## 2026-12-07 #161: casual write form(copula corruption修正 + って topic marker)(採用)

#160のcoverage測定をwrite側へ拡張したところ、coverage不足だけでなく実bugを発見:

- `ピカチュウはねずみポケモンなんだ` がcopula `なんだ`を理解できず、backtrackでvalue `ねずみポケモンなん` として**壊れて保存されていた**。casual日本語で頻出のformなので実運用上のcorrectness bug。
- `ピカチュウってねずみポケモンです/だよ` の `って` topic markerは未対応でwrite自体が落ちていた。

変更:

1. fact抽出pathで `なんだ/なんです/なのだ/なのです` を `だ/です` へ正規化(copula位置限定なので安全)。event parsingには触れない。
2. `GENERIC_FACT_RE` のtopic markerに `って` を追加。

検証:

- 上記form全てで `(ピカチュウ, ねずみポケモン)` を正しく抽出
- realworld stressにwriteform category追加: `兎は小型の哺乳類なんだ`/`狐って夜行性です` write→query exact、30/30
- event suite・crowding 20/20+7/7など全regression無退行

判断: **採用**。既知の限界: `XはYだって` の伝聞formは従来通りfactとして誤認するが、これは`だよ`等と同classのpre-existing問題で今回のスコープ外。copula無しの`XはYよ`/`XはY` bare formは誤抽出リスクで見送り。

## 2026-12-07 #162: time query casual form coverage(採用)

fact側(#160/#161)と同じcoverage測定をevent time queryへ適用。canonical `昨日は何をした？`系しか通らず、casual話し言葉の大半(`昨日何した？`/`なにしてた？`/`何があった？`/`何したっけ？`)がunknown fallbackへ落ちていた。event memoryは最も発達した機能なのに、ユーザがexact canonical formを使わないと到達できない状態だった。

変更:

- `parse_time_query` helper新設。canonicalに加えて保守的casual variantを受理: は/を脱落、ひらがな`なに`、`してた/していた/やった` stem、`の/っけ/か`終端、`何があった`。future側も`する/します/やる`+`の/か`。
- 意図の異なるformは除外: `どうだった`(評価)、`何かした`(yes/no)、`〜か教えて`(間接疑問)。
- canonical rewriteとdo_POST routingの2 siteでregexが重複していたのをhelperへ集約(今後のdrift防止)。

検証:

- 24個のcasual variant全てHIT、4個の除外formは正しくreject
- event suiteに5 casual query test追加(`25日前`で他eventとdate collision回避)、65/65 bool pass
- 全regression無退行(realworld 30/30、crowding 20/20+7/7)

判断: **採用**。test設計上の発見: `おととい`はcanonical化で`2日前`へ正規化され、time queryはdate一致なので`N日前仕事`seriesと衝突した。implementationは正しくtest側の問題だった。

## 2026-12-07 #163: event write終助詞coverage(採用)

4面coverage測定の最後(event write側)。20 variant中16は既に通ったが、終助詞付き(`見たよ`/`見ましたよ`/`見たの`/`見たよね`/`見たね`)が落ちていた。action末尾が`ました|した|た|だ`で終わる必要があるため、終助詞1字でparse全体が失敗していた。

変更: `EVENT_WRITE_RE`の末尾に`(?:よね|よ|ね|の)?`を追加。終助詞はevent semanticsに含まれないためstripし、canonical surface(`昨日映画を見た`)で保存。

検証:

- 全終助詞variantで正しくcanonical抽出、既存form不変
- event suiteにwrite particle test追加(`苔を育てたよ`→`苔の経験は？`)、66/66 bool pass
- 全regression無退行(realworld 30/30、crowding 20/20+7/7)

判断: **採用**。残るuncovered: `昨日映画見た`(を脱落)はobject境界が形態素なしでは決定できず曖昧性が本質的なので見送り、`昨日さ、映画を見た`(間投詞)は稀なので見送り。#160-163でfact query/fact write/time query/event writeの4面coverage揃った。

## 2026-12-07 #164: て-form複文eventのmulti-index(採用)

Q24複文frontier。probeで`昨日映画を見て本を読んだ`がparseエラーにならず、topic `映画`・action `見て本を読んだ`の1 eventとして保存され、**`本の経験は？`で何も返らない無言の情報損失**と判明。実使用で複文は頻出なので重大。

設計: 形態素変換(て-form→過去形)はproject原則(risky変換よりsurface保持)に反するため行わず、**full surfaceを複数topicにindex**する保守的semanticsを採用:

- `昨日映画を見て本を読んだ`は`映画`と`本`両方のtopic listに入る
- どちらでqueryしてもfull surface`昨日映画を見て本を読んだ。`が返る(どちらの質問に対しても事実として正確)
- count/date/orderは1 utteranceとして1回だけ登録(重複計上なし)
- time queryはevent string keyで自然にdedupe

抽出: action内の`[てで]([^を、。]{1,15})を`パターンで連鎖topicを検出。`ことを`構文(`作ることを学んだ`)は前字がて/ででないため自然にrejectされ、同一topic連鎖(`作って食べた`)も重複なし。

検証:

- 5 parse test全て正解(複文2 topic/3 topic、ことを構文・同一topicの非分割)
- event suiteにmain/extra topic retrieval+time query dedupe test追加、69/69 bool pass
- 全regression無退行(realworld 30/30、crowding 20/20+7/7)

判断: **採用**。残限界: `見た後`/`てから`接続はて/で終わりでないため非対応(情報損失は残るが保守的)、複文の部分correction(`いや、本は読んでない`)は現状conservative reject。`そして`接続は将来拡張候補。

## 2026-12-07 #165: `。`区切り複文のsplit write+接続詞time継承(採用)

Q24複文frontier残件。`昨日映画を見た。そして本を読んだ`は全くparseされずevent全体が失われていた(複文連鎖#164とは別の構文)。

設計:

- `。`で分割し、全clauseがevent writeとしてparseできる場合のみ複数eventとして書く(1つでも失敗すれば従来通り全体reject、mixed contentは保守的に非write)
- 接続詞`そして/それから/それで`をstrip
- **接続詞付きclauseがtime wordを持たない場合のみ前のtime prefixを継承**(`そして`は時間的文脈の継続を意味するdiscourse semanticsであり、形態素変換ではない)。接続詞無しは時間scopeが曖昧なので継承せずtimeless surface保持。明示的timeは継承をoverride
- fallback/ack判定を`is_event_write_any`へ集約

検証:

- `昨日映画を見た。そして本を読んだ`→2 events、両方`昨日`付き
- connective無し`本を読んだ`はtimeless保持、明示的`今日`はoverride
- mixed content(event+fact)は正しく非write
- event suiteに3 test追加、72/72 bool pass、全regression無退行

判断: **採用**。timeless eventはdate indexを持たずtopic queryからのみ到達可能(保守的degradationとして意図的)。

## 2026-12-07 #166: correction/cancellation casual coverage+`が`bug修正(採用)

coverage測定をcorrection/cancellation pathへ拡張(seeded probeで正しく測定)。結果:

- correction prefixは`いや`系のみで`やっぱり`/`ごめん`/`すみません`が落ち、反復(`いやいや`)も不可
- 否定correctionは終助詞(`見なかったよ`)で落ちる(#163と同じ穴)
- cancellation: `会議が中止になった`が**topic文字classが`が`を除外していない実bug**でparse不能だった(`は`は除外済みなのに`が`だけ抜けていた)。present形(`キャンセルする`/`やめる`)と終助詞も未対応

変更:

1. `CORRECTION_PREFIX_RE`に`やっぱり/ごめん/すみません`追加+反復対応。prefixはrestがcorrection形状のときのみ発火するので`やっぱり映画を見た`(affirmation)には無害
2. 否定correction末尾に`(?:よね|よ|ね|の)?`追加(#163と同じstrip semantics)
3. nominal cancellationのtopic classに`が`を追加し`会議が中止になった`を修正
4. action cancellationにpresent形(`やめる/取りやめる/中止する/キャンセルする`)と終助詞tolerance追加

検証:

- 全variant正しくdelete/cancel判定、`やっぱり映画を見た`/`ごめんね`は正しく非correction
- event suiteに`が中止`cancellationと`やっぱり`correction test追加、74/74 bool pass
- 全regression無退行(realworld 30/30、crowding 20/20+7/7)

判断: **採用**。既知のtradeoff: `明日会議をやめる`は以前はfuture writeとしてparseされたが、cancellation semanticsが自然なため変更(planとしてのやめるは稀)。bare否定(prefix無し`昨日映画を見なかった`)はcorrectionか否定事実報告か区別できないため保守的に非対応のまま。

## 2026-12-07 #167: `後`/`てから`接続の複文連鎖split(採用)

#164残件の小さい拡張。`映画を見た後本を読んだ`/`見てから本を読んだ`/`見た後で本を読んだ`は連鎖markerがて/で限定でsplitされず、後続eventがtopic queryから到達不能だった。

変更: compound topic抽出regexを`(?:[てで](?:から)?|後(?:で)?)、?`へ拡張。`から`単独は説明用法と区別できないため含めず、`てから`限定。`後`は`午後`等の誤splitリスクを検討したが、action内で`後`直後にtopic-`を`が続く配列は実質time-connectiveのみなので安全と判断。

検証: 8 parse test全て正解(`た後`/`てから`/`た後で`/既存て-form/読点/`ことを`/同一topic非分割)、event suite 74/74・全regression無退行。

判断: **採用**。複文frontierの接続形式カバーはこれでほぼ完了(残: `そして`は#165で対応済、`たり`列挙は未対応だが複数eventが1 surfaceに共存するだけで情報損失なし)。

## 2026-12-07 #168: noise/greeting deterministic応答(採用)

production probeでnoise/greeting入力(`こんにちは`/`ありがとう`/`元気？`/`はい`)がfree-form生成へ落ち、`はい`→`こかム空をゲにケ`、`元気？`→`ーメンにいます。`のような**ungrounded garbage**を65-186msかけて返していることを確認。fact unknownをdeterministicにしたのと同じhonesty原則で、small talkもungrounded生成すべきでない。

変更: exact-match noise mapによる固定応答(`こんにちは。`/`おはようございます。`/`どういたしまして。`/`さようなら。`/`はい。`/`元気です。`)。exact matchのみなので実queryとは無干渉。

検証:

- garbage応答消滅、latency 65-186ms→2-46ms(生成cost自体が消える)
- event suite 74/74、全regression無退行(realworld 30/30、crowding 20/20+7/7)
- 併せてproduction e2e再測定(#157比): 全output正しくlatencyは同等か一部改善(event_write 51→14ms、event_query 95→38ms)

判断: **採用**。noiseを部分一致で含む複合入力は従来通りfree-formへ行くが、それは意図的(small talkでない内容を含むため)。

## 2026-12-07 #169: bare fact query+topic greedy bug修正(採用)

coverage測定で`ピカチュウは？`/`ピカチュウ？`/`ピカチュウって？`のbare query formが落ちていた。最も自然なcasual queryの1つ。追加したところ実bugを踏んだ:

- `FACT_QUERY_RE`のtopic groupはgreedy `[^は？\s]{1,15}`で、既存formはbacktrackingが偶然正しいsegmentationを返していた。`は？` suffix追加でmaximal positionが即座にmatchし、`ピカチュウとは？`のtopicが`ピカチュウと`に壊れた
- 修正: topic groupをnon-greedy化。suffixは distinctive なのでnon-greedyでも正しくsegmentされる(かつbacktracking不要で速い)

検証:

- bare 3 form+既存form全てで正しいtopic抽出(`とは？`/`のこと教えて`/`が気になる`等)
- realworld stressに`犬は？`/`猫？`追加、32/32(paraphrase 7/7)
- event suite 74/74・全regression無退行

判断: **採用**。bare`ピカチュウ`(？無し)はstatement/query区別がつかないため非対応のまま。

## 2026-12-07 #170: casual experience query(index-guided segmentation)(採用)

最大の残coverage穴: canonical `Xの経験は？`は実ユーザが絶対に打たない形式で、自然な質問`映画を見た？`/`映画を見たことある？`/`映画覚えてる？`/`映画見た？`が全てunknown fallbackに落ちていた。

設計:

- `XをV(まし)た(ことある)?？`と`X(のこと)?覚えてる？`は`を`/frameがanchorで曖昧性なくsegment可能
- を脱落形`映画見た？`は形態素なしではsegment不能なので、**experience_indexのkeyをoracleにしたmemory-guided segmentation**(最長key prefix+残り1-4字)。形態素lexiconの代わりにmemory内容を使うのはproject philosophyと一致
- godan過去は`だ`終わり(`読んだ`)なのでframeは`た|だ|ました`
- indexに無いtopicのを脱落形はsegment不能のままgeneric honest fallbackへ(#169のbare`？`fact suffixが`映画見た`をtopicにした malformed unknownを返すbugをlookbehindで修正)

検証:

- `本読んだ？`/`本を読んだ？`/`本を読んだことある？`/`本覚えてる？`/`本のこと覚えてる？`全て正しくevent retrieval、time/fact queryとの優先順位も正しい
- event suiteに3 test追加、77/77 bool pass、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。documented risk: indexに無いtopicがindexed topicのprefixで始まる場合(`本棚`vs`本`)を脱落形で誤segmentし得る。頻度低と判断し最長match優先で軽減。

## 2026-12-07 #171: `いつ` temporal experience query(採用)

`いつ映画を見た？`はevent memoryのdate indexが直答できる自然な質問だが、現状はcasual experience regexが`いつ映画`をtopicとして誤segmentしunknown化していた(unknownより悪質)。

設計: `いつ`/`いつは`/`いつごろ` leadをstripしてからcasual experience queryとして処理。event自体がtime surfaceを保持するので応答はそのままtemporal答えになる(`25日前将棋を指した。`)。`いつも`/`いつか`は別語なのでlookaheadで除外。

検証: 4 variant正しくtopic抽出、`いつも`は誤stripされない、event suiteに`いつ将棋を指した？`test追加で78/78、全regression無退行。

判断: **採用**。`いつも`+過去形のような奇妙な入力は`いつも映画`へ誤segmentし得るが、indexになければhonest unknownへ落ちるだけなので許容。

## 2026-12-07 #172: 移動verb event(`に/へ行く`等)(採用)

自然な会話診断probeで最大の実用gapを発見: `明日歯医者に行く`/`昨日映画館に行った`が全くparseされずunknown fallback。移動verbは目的語`を`を取らない(`に/へ`+目的地)ためevent grammar全体が適用外だった。実使用で最頻出のevent類型の1つ。

設計:

- `EVENT_MOVEMENT_RE`/`EVENT_MOVEMENT_FUTURE_RE`新設: 行く/来る/帰る/向かうの過去・未来・ます形、に/へ両対応、終助詞tolerance
- 目的地をtopicとしてindex(`歯医者の経験は？`/`映画館行った？`で retrieval)、surface保持
- futureはobject eventと同じsemantics(辞書形→`予定`付与、ます形保持)
- `友達に会った`のような非移動`に`構文は動詞listで除外、correction/count grammarは移動eventへ非拡張(保守的)

検証:

- 9 parse test全て正解(に/へ、過去/未来/ます、object eventとの非干渉、timeless未来のreject)
- end-to-end: write→time query(未来`行く予定`レンダリング)/topic query/casual query全て正しい
- event suiteに2 test追加で80/80、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。残限界: 移動eventのcancellation(`やっぱり歯医者行かない`)は未対応、`を`構文とのcompound(て-form連鎖)はobject側topicのみindex。

## 2026-12-07 #173: interjection stripping+`知ってる` query variant(採用)

自然な会話診断の残gap修正:

1. `そういえば先週映画を3回見た`がackするのに retrieval不能だった。原因: leading interjectionがtime word抽出をblockしtopic全体に吸収され(`そういえば先週映画`)、timeless+garbage topicで保存されていた。`normalize_event_text`先頭でinterjection strip(`そういえば`/`あの[、ー]`/`えっと`/`えー`/`うーん`)。comma無し`あの`はdemonstrativeと区別がつかないのでcomma/長音必須で`あの映画`は温存
2. `ピカチュウって知ってる？`がvariant欠落でbare`？`に奪われgarbage topic(`ピカチュウって知ってる`)のmalformed unknownを返していた。`って/は知ってる？`/`知っていますか？`variant追加

検証: 全variant正しくparse、`あの映画を見た`はdemonstrative温存、event suite 80/80・全regression無退行(realworld 32/32、crowding 20/20+7/7)。

判断: **採用**。診断probeの残gapは移動event cancellation(`やっぱり歯医者行かない`)のみ。これはcancellation grammarの`を`前提を崩す設計変更なので別途検討。

## 2026-12-07 #174: fact write deterministic ack+interrogative汚染修正(採用、重大bug)

自然な会話診断の残bug調査で2つの重大問題を発見:

1. **interrogativeによるknowledge汚染(重大)**: `犬は何ですか？`はquestionだが、`XはYです`形状のsubstring matchでfact writeと判定され、**疑問詞`何`がaspectとしてknowledgeに書き込まれていた**(`['哺乳類','何']`)。以後のqueryは`哺乳類と何です。`と汚染応答。realworldが通っていたのはreconsolidation/replay順序で覆い隠されていただけで、index自体は汚染されていた。root fix: interrogative末尾(`？`/`?`/`か`)の入力はis_fact_writeで一律reject。正当なwriteはこれらで終わらない
2. **fact write応答のgarbage**: write自体は正しく保存されるが、応答はcanonical episodeを生成replayするためトークン化依存で不安定(`私い空です。`等)。#158のevent ackと同じ理屈でfact writeもdeterministic`はい。`化

検証:

- `犬は何ですか？`でknowledge無汚染+正しい応答`哺乳類です。`、`だよ`writeも`はい。`ack
- event suite 81/81、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。1は実運用破綻級のbugで発見価値が高い。自然会話診断probeの有効性を裏付けた。

## 2026-12-07 #175: future否定cancellation+ack ordering修正(採用)

自然会話診断#2で`やっぱり明日映画を見ない`が未対応と判明。最も自然なcancellation表現。

1. **negative-present cancellation**: `明日Xを見ない`/`見ません`/`に行かない`をplan否定として解釈。conservative設計: 明示time word必須+exactly-one-future-candidate規則(既存cancellationと同じ)。timeless habitual否定(`甘いものを食べない`)はcancelしない。verb stem照合は意図的に緩い: 否定形はplan動詞を再利用しないことが多い(`予約する`planを`見ない`でcancel)ため、topic+time+一意性に依存。`10日後コンサートを見ない`で`コンサートを予約する`planが正しく除去されることを検証
2. **ack ordering bug(実bug)**: cancellation/correctionはlatest_user_memory_text内でone-shot消費されるため、後続のwrite_ack判定でparse_event_cancellationが再parse失敗し、cancel応答がgeneration replayのgarbage(`来週何をする？
応答: ...`)になっていた。ack意図をmemory消費前に確定するよう修正。既存testがcancel応答textを検査していなかったため見逃されていた

検証: event suite 84/84(negcancel_write/ack/gone追加)、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。移動verb否定cancel(`歯医者に行かない`)は移動cancel自体が未対応のため既知gapのまま。

## 2026-12-07 #176: 移動event future扱い修正+移動否定cancel(採用)

#175で移動否定cancel(`明日歯医者に行かない`)が動かない原因を調査し、root cause発見: `event_is_future`がを-frame前提のregexで、に/へ移動eventを一切future扱いしていなかった。影響はcancellationに留まらず、移動eventのfuture rendering/rollover/dedupe全般に及んでいた(#172で追加したばかりの機能の根本的欠陥)。

修正: frame regexを`を|に|へ`対応に汎化。これだけで移動否定cancelが#175のregexでそのまま動作。

検証:

- `明日歯科医院に行く`→`やっぱり明日歯科医院に行かない`で`はい。`ack+event除去
- event suite 86/86(negmove追加)、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。テスト設計gotcha再確認: topic-experience unknown応答はtopic自体を含むため`topic in response`による不在確認は不可(event surfaceで確認)。

## 2026-12-07 #177: も object marker(採用)

自然会話診断#2で`そして蕎麦も打った`がtotal lossになると判明。追加列挙の`も`は日本語で頻出。

実装: EVENT_MO_WRITE_REを別regexとして追加し、parse_event_writeのfallbackとして配線。conservative設計:

- 入力にをを含む場合は通常path優先(混在formを誤parseしない)
- topicがtime wordの場合reject(`今日も走った`の副詞的もを誤解しない)。副詞的もformはhonest unknownに留まる
- 格納はcanonicalを形(`蕎麦を打った`)で、retrieval/count/correction機構をuniformに保つ。additive nuanceはmemory的に不要
- multi-sentence chainのtime inheritanceも動作(`昨日うどんを作った。そして蕎麦も打った`→両方昨日)

検証: event suite 89/89(mo追加)、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。実装中にtime word topic化bugを自分で踏みguard追加、coverage probe駆動の有効性を再確認。

## 2026-12-07 #178: count query(採用)

自然会話診断#2で`何回レポート書いた？`が未対応と判明。count semanticsはindexに存在するのにquery表面が無かった。

実装: `何回`strip+parse_experience_casual_query delegation(`いつ`temporal queryと同じpattern、最小コード)。応答はtopic canonical counted surfaceでcount情報を含む。`何回レポートを書いた？`/`何回レポート書いた？`両対応、未知topicはhonest unknown。

検証: event suite 92/92(countq追加)、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。期間付きcount(`今週何回`)は未対応だが誤応答しない保守設計。

## 2026-12-07 #179: topic-は否定correction(採用)

自然会話診断#2で`いや、昨日カレーは作らなかった`が未対応と判明。否定文のobjectはは topicalizationが自然。

実装: EVENT_NEGATIVE_REのobject markerを`を|は`に拡張。否定endingが正格fact shapeとのambiguityを排除するため安全。subject未消費時の誤topic化はexactly-one-candidate規則が保護。

検証: event suite 94/94(haneg追加)、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。テスト設計gotcha再々確認: topicは既存testと衝突しない固有のものを使う(カレーはplace testで使用済みで初回FAIL、実装は正しかった)。

## 2026-12-07 #180: 実はfact corruption修正+objectlessサ変event(採用)

自然会話診断#3で2つの重大gap発見:

1. **`実は`によるsilent corruption(実bug)**: `実は犬は大型です`でtopic`実`が抽出され`犬は大型`がvalueとして誤格納(本物のtopicを盗まないがindexを汚染)。discourse adverb stripで修正。event側は#173でinterjection対応済みだったがfact側が抜けていた
2. **objectlessサ変event全滅(最大cluster)**: 診断#3の失敗の大半はを-dropではなくobjectlessサ変/`読書した`/`ジョギングした`/`旅行する`系だった。日本語の自然発話では頻出。実装: EVENT_SURU_WRITE_RE(past限定、保守設計):
   - を/に/へを含む入力は通常path優先
   - non-greedy topic+longest-alternation(`しました|した`)で`読書しました`の`しま`食い込みを回避
   - topicがtime word始まりの場合reject(`昨日貸した`のobjectless transitive誤parse防止)
   - min2-char topicで`貸した`/`出した`等godan false positiveを構造的に排除
   - 残存noise risk: を-drop transitive ending in した(`蒸した`)はgarbage topicに格納されるが、noiseはlocalで実queryにmatchしない(許容)
   - 格納はparticle-less surface、activity noun自体がtopic(`ジョギングの経験は？`が自然query)
   - 副産物: index-guided segmentationで`読書したことある？`(を-less casual query)がtopic indexed後に自動的に動作

検証: event suite 96/96(suru追加)、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。future サ変(`明日旅行する`)はevent_is_futureのparticle-less対応が必要で別途。intransitive(`疲れた`)はtopic抽出不能で未対応のまま。

## 2026-12-07 #181: futureサ変event(採用)

#180のpast サ変に続き、`明日旅行する`/`来週旅行します`のfuture form対応。診断#3の`来週末に旅行する`系。

実装:

- EVENT_SURU_FUTURE_RE(`する|します`、pastと同じ保守guard: particle-less専用、time word始まりtopic reject)
- 明示future time必須(timeless`旅行する`はhabitual/未来ambiguityのためreject)
- 辞書形`する`は`する予定`で格納(object eventと同じ規則)、polite`します`はsurface保持(#138と同じ方針)
- event_is_futureをparticle optional+non-greedyに汎化(サ変eventはparticle無し)。endswith checkは境界非依存なので精度影響なし、object/movement eventの検出も維持

検証: event suite 98/98(suruf追加)、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。テスト設計gotcha 4度目: 旅行topicは`来週旅行を計画する`testと衝突、ハイキングに変更(実装は正しかった)。サ変否定cancel(`明日旅行しない`)はparticle-less未対応。

## 2026-12-07 #182: bare教えて+っけ無しquery+time-は write(採用)

診断#3残件の小粒3件を一括:

1. **bare`X教えて`**: FACT_QUERY_REに追加。end-anchor必須: 無印だと`昨日教えてもらった`/`教えてあげた`等のmid-string false positiveでstatementがquery化する(実害確認済み)。`教えて$`で防止
2. **`っけ`無しtime query**: `今日何したっけ`は？無しが自然。っけ/っけか終わりを検出して？を補ってから既存regexへ(最小hack)
3. **time-は write tolerance**: `昨日はパスタを作った`/`明日は旅行する`のtime topicalization。全write/negative/correction regexのtime suffix`[、]?`を`[、は]?`に(13箇所)。time+はは常にtopicalizationでambiguity無し

検証: event suite 100/100(kke/timewa追加)、全regression無退行(realworld 32/32、crowding 20/20+7/7)

判断: **採用**。テスト設計gotcha 5度目: range event(先週)は複数dateにまたがるため、N日前testはrangeとoverlapしない遠い日付(40日前)を使う。`ピカチュウ教えてほしい`(bare+ほしい)は未対応。

## 2026-12-08 #183: copula-less形容詞fact+来週末+サ変否定cancel(採用)

残gapのうち設計ambiguityが小さい3件を一括。ただしfact側では既存regexの境界bugも先に潰す必要があった。

1. **copula-less形容詞fact**: `猫はかわいい`をtopic猫/valueかわいいで保存。conservativeに`い`終わり+clause末端(`。`/`、`/EOF)だけを対象にし、copula-less noun(`猫はペット`)や終助詞付き(`かわいいよ`)は拒否。形容詞以外の裸statement誤認リスクを残すが、自然発話で頻出の`かわいい/おいしい`系は拾える
2. **fact copula境界bug(pre-existing)**: GENERIC_FACT_REがunanchored substring matchだったため、`今日はいい天気ですね`から`今日=いい天気`、`XはYだって`の伝聞formから`X=Y`をfact抽出し得た。copulaをclause末端へ制限し、伝聞/確認の`だって/ですね`は拒否。ただし#174で確認済みのassertive `だよ`は後方互換のため`ですよ/だよ`だけ明示許可。compound sentence(`.`/`、`区切り)は従来通りfinditerで抽出できることを確認
3. **`来週末`time word**: alternation順を`来週`より前に置き、next ISO weekのSat-Sun rangeとして構造化。write/queryともrange基盤に乗る。テストではdate conflictを避けるため`MEMORY_TODAY=2027-02-01`を使う(既存test gotcha 6度目)
4. **サ変否定cancel**: `15日後マラソンする`→`やっぱり15日後マラソンしない`をparticle-less専用regexでcancel。既存のexplicit time+exactly-one-future-candidate規則に載せ、timeless habitual否定はreject。`15日後`は`2週間後歯医者`testとのdate conflict回避

検証: event suite 104/104、realworld 34/34(weather noise非汚染確認、copula-less/だよwriteform追加)、crowding 20/20+7/7無退行。

判断: **採用**。copula-less形容詞は`い`終わり限定で、な形容詞(`静か`)や名词裸factは未対応。`ですね`を書き込み扱いしないのは保守的な意図変更(確認/同意formを記憶しない)。残るparser gapはを-drop transitive(`コーヒー飲んだ`)とintransitive(`疲れた`)。

## 2026-12-08 #184: を-drop transitive seed lexicon(採用)

残gapだった`コーヒー飲んだ`系。日本語のを脱落は形態素解析なしでは一般分解不能だが、未知動詞まで自由regexで推測するとobjectless suru/intransitiveとの区別が付かない。そこで高頻度transitive動詞のseed lexicon限定で保守対応した。

実装:

- `見た/食べた/飲んだ/読んだ/書いた/作った/買った/聞いた`等36 surface(ます形含む)をclosed lexicon化
- `昨日コーヒー飲んだ`→canonical `昨日コーヒーを飲んだ`で格納し、retrieval/count/correctionは既存object event機構へ統一
- place/adjunctも既存patternで処理(`昨日家でコーヒー飲んだ`→`コーヒーを家で飲んだ`)
- lexicon外はrejectしてhonest unknownを維持。`昨日貸した`がobjectless suruへ誤parseされないことも確認
- objectless suruより先に評価するため、`レポート書いた`は従来のgarbage fused topicでなく正しく`レポートを書いた`になる

検証: event suite 109/109(dropwo追加)、全regression無退行(realworld 34/34、crowding 20/20+7/7)。

判断: **採用**。これは汎用形態素解析ではなくseed lexicon coverage拡張。残るparser gapはintransitive(`疲れた`)とlexicon外を-drop。lexicon拡張は実使用logベースで行うべきで、推測汎化はnoise riskが高い。

## 2026-12-08 #185: 敬体/常体semantic duplicateのdisplay-layer consolidation(採用)

Q19/Q24残件だった意味的重複の第一弾。`32日前麦茶を飲みました`と`32日前麦茶を飲んだ`のように、同一topic/date/adjunct/actionの過去eventが敬体/常体surface差だけで重複する問題。ここには根本ambiguityがある: 2回書かれたcross-register文が「同じ出来事の言い換え」なのか「実際に2回やった繰り返し」なのかはsurfaceだけでは決定不能。exact-surface反復はcount semanticsとして意味があると既に決めているため、write-time統合でindexから消す設計は今回は採用しなかった。

実装は非破壊display-layer consolidation:

- `past_action_surface_match`: ます形stem+`ました`とichidan/サ変の`stem+た`、既存godan過去mapping、夕/り行特例を相互方向で照合
- topic・time identity・adjunct・actionが一致する過去object eventだけを対象。未来event/count2以上/timeless eventは対象外
- `今日/今朝/さっき`は同日へresolveしても時間粒度が違うのでcross-prefix統合しない。`昨日`/`1日前`/absolute dateのような両側whole-day precisionの表現だけ日付一致で統合する。range語は同一prefixのみ
- canonical render/time queryで`without_duplicate_past_surfaces`を通し、#147 future dedupと同じく**最新surfaceを表示・index非破壊**
- 初回実装では`今日/今朝/さっき`を誤統合して既存aggregate regressionが落ちた。時間粒度をidentityへ入れて修正した（実bug発見として有効）

検証: event suite **115/115**、realworld **34/34**、crowding **20/20+7/7**、absolute date suiteも無退行。`32日前麦茶を飲みました`+`32日前麦茶を飲んだ`は`32日前麦茶を飲んだ。`のみ表示、indexには両surface残存。`読みました/読んだ`のgodan pairも同様。exact repetition `飲んだ`x2は従来通り`2回飲んだ`でdisplay統合しない。

判断: **採用**。ただしこれはmemory semanticsの統合ではなく、答えのsurface重複を抑えるpresentation-layer設計。cross-register反復を実際の2回行為として書いた場合は片方が見えなくなる既知limitation。correction候補のsemantic group化/zombie防止、alias metadataによるform-invariant keyは次段階。model-levelのform-invariant retrieval key学習は未実施。

## 2026-12-08 #186: semantic duplicate correction/count group化(採用)

#185の残件を潰す第二弾。display-layer dedupだけでは、`飲みました/飲んだ`の2 surfaceがあると否定correction候補が2件になりexactly-one-candidate規則でno-opになり、仮に片方だけ消せてももう片方がzombieとして再出現する問題があった。

実装:

- `semantic_past_event_group`で#185と同じmatcherを使い、同一topic/date/adjunct/actionの敬体/常体groupを取得
- correction候補が複数でも、全候補が1つのsemantic groupならlatest surface representativeを1件扱いで返す。`飲んだ`と`飲み直した`のような別eventが混ざる場合は従来通りambiguous reject
- delete/replacement correctionではsemantic group全体を削除しzombie再出現を防止
- count correctionはgroup countを合計してbase countとする。明示count correctionはalias ambiguityを解決する操作なので、matched representativeだけ残してgroupをcollapseし、そのsurfaceへ総countを設定する。display-layerのindex非破壊とは別に、correction自体は従来通りdestructive操作
- bare delete/delete-timeも既存の`delete_experience_event`経由で同じgroup削除に乗る

検証: event suite **121/121**、realworld **34/34**、crowding **20/20+7/7**、absolute date suite無退行。`35日前烏龍茶を飲みました`+`飲んだ`に対する`いや、35日前烏龍茶を飲まなかった`で両surface削除、`36日前玄米茶を飲みました`+`飲んだ`に対する`のは3回`correctionで`36日前玄米茶を3回飲んだ。`へ集約されることを確認。`飲んだ`/`飲み直した`の真正な別event pairはambiguityを維持することも直接確認。

判断: **採用**。cross-register文が実際の反復だった場合でもgroup count合計は正しい件数として扱えるため、#185単独より意味論が一貫した。残るのはalias metadataによるform-invariant key、timeless/subday precisionのより広いduplicate判定、model-levelのform-invariant retrieval key学習。

## 2026-12-08 #187: 自然会話診断#4 parser silent corruption修正(採用)

自然会話診断probeを再開し、known gap(intransitive/utterance-level履歴)より先に、supported parserが**黙って壊れたmemoryを書く**実bugを優先修正した。probeで確認した主な corruption:

1. `昨日の夜映画を見た`→time wordだけ消費され、topicが`の夜映画`にfuse
2. `そして本を読んだ`/`そのあと本を読んだ`→connective込みでtopic化(`そして本`)
3. `コーヒーでも飲んだ`→#177のadditive`も`regexが`でも`を`で`+`も`へ誤分解し、canonicalが`コーヒーでを飲んだ`という malformed memoryになる重大bug
4. `映画とか見た`/`映画だけ見た`→を-drop seed lexiconがuncertainty/restriction particle込みtopicを保存
5. `夜ご飯にカレーを食べた`→meal frameをplace adjunctと誤認し`カレーを夜ご飯に食べた`へcanonical化

修正:

- explicit delimiter付きday-part(`昨日の夜は/昨日の夜、`)はday-level indexへdownsampleして`昨日映画を見た`として保存。delimiter-less `昨日の夜映画`は`昨日の夜空`のようなcompound object ambiguityがあるためrejectし、fuse corruptionを防ぐ。`昨日のりを買った`は従来通り保存
- leading connective `そして/それから/それで/そのあと/その後`をstripし、timeless eventとして保存。cross-utterance time inheritanceはまだ行わない(utterance-level frontier)
- additive`も`regexはtopic末尾が`で/に/へ/と/が`の場合rejectし、`でも`誤分解を防止。を-drop側でもparticle-only topicをrejectし、`でも/とか/なんか`はexact objectが確立しないためhonest unknownへ。`だけ/は`はobject identityを変えないのでcanonicalを形へ正規化して受理
- meal frame `朝ご飯に/昼食に/夜ご飯に/夕食には`等は、後続が食べる/飲む行為のときだけcontextとしてdrop。`夕食に親を呼んだ`のような非食事verbではadjunctを保持し、`夜ご飯を食べた`のobject自体は従来通りtopic化

検証: event suite **138/138**、realworld **34/34**、crowding **20/20+7/7**、absolute date suite無退行。`昨日の夜は舞台を見た`→`昨日舞台を見た。`、`そして詩集を読んだ`→`詩集を読んだ。`、`新聞だけ読んだ`/`ご飯は食べた`が正しくcanonical化、`抹茶でも飲んだ`/`映画とか見た`は非保存を確認。

判断: **採用**。今回はcoverage拡張よりsilent corruption除去が主目的。delimiter-less day-partと`でも/とか`はcoverageが増えないが、wrong memoryよりhonest unknownを優先する。残る診断gapはintransitive(`疲れた`)、movement compound(`カフェに行って、コーヒーを飲んだ`)、topic-first temporal/count query(`コーヒーいつ飲んだっけ？`)、cross-utterance time inheritance。

## 2026-12-08 #188: production e2e latency再測定(観測、コード変更なし)

未実施だったproduction e2e再測定。`probe_production_e2e.py`で実knowledge 1556件copy stateの実serverを起動し、fact retrieval/新規fact教示/event write+query/unknown応答を測定。全outputは従来と同じで、unknown含めdeterministic honesty pathへ乗っていた。

 latency(sec、前回committed値→今回):

| probe | 前回 | 今回 |
|---|---:|---:|
| ピカチュウ初回 | 0.0987 | 0.0802 |
| ピカチュウwarm | 0.0153 | 0.0128 |
| wiki query | 0.0332 | 0.0344 |
| cold query | 0.0343 | 0.0253 |
| fact教示ack | 0.0502 | 0.0140 |
| 新規fact query | 0.0135 | 0.0290 |
| event write ack | 0.0137 | 0.0064 |
| event query | 0.0384 | 0.0394 |
| unknown query | 0.0029 | 0.0022 |

判断: **CPU実用性を再確認**。canonical retrievalはwarm fact 12.8ms、wiki/cold 25.3-34.4ms、event query 39.4msで、実用域を維持。fact/event write ackはdeterministic化の効果で6.4-14.0ms。新規fact queryの13.5→29.0msは小規模single-run noiseの範囲だが、いずれにせよ実用域。アーキテクチャ変更は不要なので採用/不採用なし。結果jsonだけ更新。

運用上の注意: `日本語` knowledge entry自体が`かつての日本領だった国`という誤ったsource factで、retrievalは正しくても内容が事実誤認。これは#188の性能問題ではなく、wiki ingestion/data quality側の別issueとして残す。

## 2026-12-08 #189: intransitive event最小対応(採用)

#187診断gapだったobjectを持たないevent `疲れた`系へ保守対応。形態素解析は入れず、明確にintransitiveな高頻度11動詞x polite/casual surfaceだけseed lexicon化した: `疲れた/寝た/起きた/走った/歩いた/泳いだ/遊んだ/泣いた/笑った/休んだ/困った`と`ました`形。

実装:

- index keyは内部のverb-stem key(`疲れ`/`走り`等)、stored surfaceは自然文(`37日前疲れた`)を保持。canonical topic queryは内部schemaなので、実user向けにはtime query/casual confirmationで自然surfaceを返す
- companion/place adjunctは既存canonical順で保持(`39日前公園で走った`、`友達と泳いだ`)。`に/へ`を含む形はmovement/ adjunct ambiguityがあるため対象外
- `疲れた？`/`走った？`/`ことある？`をseed逆引きでtopic queryへcanonicalize
- exact反復はobject eventと同じcount semanticsで`41日前2回泣いた`へcanonical化
- semantic duplicate判定をobject event専用から拡張し、`40日前遊びました`+`遊んだ`はdisplay-layerで最新surfaceだけ表示、indexは非破壊
- parser priorityをobjectless suruより先に置き、`寝ました`が`寝ま+した`というgarbage topicへmissegmentされるsilent corruptionを防止

三人称subject(`彼は疲れた`)は既存subject extractionがobject event前提なので受理せずhonest unknownにした。intransitive未来/否定/correction/count correctionも未対応。これはcoverage不足だがwrong memoryを書かない保守挙動。

検証: event suite **151/151**、realworld **34/34**、crowding **20/20+7/7**、absolute date suite無退行。`37日前疲れた`がtime/topic/casual queryで`37日前疲れた。`、`38日前寝ました`が正しい`寝` keyへ入ることを確認。

判断: **採用**。seed lexicon外は引き続きunknown。残るintransitive frontierは三人称subject、未来/否定/correction、より広い動詞coverage、movement compound。

## 2026-12-08 #190: cross-utterance time inheritance(採用)

utterance-level履歴frontierの最小実装。`昨日映画を見た`→`そして本を読んだ`のような明示接続詞付きtimeless eventへ、直前のdiscourse frameを継承するようにした。bare timeless writeは従来通りtimelessのままで、誤継承を避けるため`そして/それから/それで/そのあと/その後`開始だけを対象にした。

実装:

- `DISCOURSE_LAST_EVENT`がindexに残っている場合だけframe候補化し、削除/cancel済みeventからは継承しない
- past/future directional mismatchは継承しない。例えば過去frameへ未来形を継承したり、未来frameへ過去形を継承しない
- timeless futureは通常parserがtime word必須で拒否するため、discourse frameを前置して再parseする。`14日後合唱を聴く`→`そして演奏を聴く`が`14日後演奏を聴く予定`になる
- sentence-split複文でも同じframe解決を行い、turn先頭の接続詞だけが前utteranceを参照する。複文内の後続clauseは直前clause frameだけを使い、bare timeless clauseを跨いで前utteranceへ誤継承しない
- `parse_event_write`自体はpureに保ち、discourse依存はserver側wrapperに限定

検証: event suite **162/162**、realworld **34/34**、crowding **20/20+7/7**、absolute date suite無退行。`そして詩集を読んだ`が直前`昨日`frameへ継承、`講談を聞いた`のようなbare writeはtimeless維持、過去/未来それぞれの複文継承を確認。

判断: **採用**。discourse stateは現行server同様にsingle-dialogue globalなので、独立会話を1 serverへ multiplexする運用では誤継承し得る。残るutterance-level frontierは会話session単位のstate分離、省略主語/対象のanaphora、correction対象選択の高度化。

## 2026-12-08 #191: trained form invarianceは既に実用解決——追加学習は見送り(判断)

form-invariant retrieval key frontierへ入る前に、学習なしで現行v7がどこまで跨げるかを切り分けた。まずfirst-read copy weight probeに学習済みquery variant `Xは何が好きですか？`/`好きなXを教えて`を追加し、v7とdocumented-recipe bs32 controlを比較。次に実generationのpassage QAをv7で10件x 4writex3queryに拡張して測った。

結果:

- first-read probeではtrained variantでもanswer-start topはv7で`何が好き`7/8、`教えて`6/8、answer-start weightはそれぞれ0.767/0.687。hidden/sparse keyのfirst-readだけ見ると完全な表面不変ではない
- しかし実generationではcanonical/natural/ga/watashi write x trained/nani/oshiete queryの**全12組合せが10/10 exact**。control_no_memoryとin-contextは0/10なのでparametric暗記やprompt内copyではなくmemory参照が効いている
- bs32 documented-recipe controlでもfirst-read profileはv7とほぼ同じで、1500iter追加chain trainingだけではform invarianceを大きく改善していない

解釈: production inference pathではexact/span episode bias・chain direct copyがfirst-readの不完全さを吸収し、**学習済みwrite/query variantの実用retrievalは既に解決している**。したがって同じtrained variantを対象にしたform-invariant key追加学習は費用対効果がなく今回は実施しない。残るform-bindingは`\n応答: ` boundary欠落や未学習schemaへの一般化であって、server canonicalization coverage内の問題ではない。

判断: **追加学習見送り**。form-invariant key学習frontierは「trained variant改善」から「boundary-less raw model応答が必要か」へ絞り直す。production serverは常にresponse boundaryを入れるため、現時点では優先度を下げ、次はbase-model cost削減か運用form収集へ進む方が合理的。probe/resultsのみcommitし、model/serverコードと採用checkpointは不変。

## 2026-12-08 #192: PyTorch dynamic int8 linearはbatch-1 CPUで逆効果(不採用)

#151の残件だったbase-model cost削減のうち、まず再学習なしの量化pathをprobeした。対象は現行modelで支配的なbatch1 GEMV shape(`96->96` projection、`96->256` SwiGLU up、仮想的な`96->512` fused up、`96->640` vocab head)。`torch.ao.quantization.quantize_dynamic(..., dtype=qint8)`の重みint8/activation dynamic quantをtorch threads=8で測定。

結果(median us/call、int8/fp32):

| shape | fp32 | dynamic int8 | ratio |
|---|---:|---:|---:|
| 96->96 | 13.4 | 31.4 | 2.34x |
| 96->256 | 15.4 | 33.8 | 2.19x |
| 96->512 | 22.6 | 49.1 | 2.17x |
| 96->640 | 22.8 | 49.3 | 2.16x |

判断: **不採用**。品質評価以前にcostが全shapeで約2.2倍悪化するため、PyTorch dynamic quantizationは現行batch-1 CPU decodeへ使えない。原因はweight int8化のgainよりactivation quantization/dequant dispatch overheadが大きいことと推測されるが、詳細プロファイルは行わない。custom weight-only int8 kernelなら別結果になり得るが、現行base modelの小op群へ自前SIMD kernelを足す複雑性はCPU実用性の目的に反する。量化より、MLP幅削減や不要op除去などmodel shape側の削減を優先する。

## 2026-12-08 #193: bitwise-exact inference op削減/fusion(採用)

#192でdynamic quantizationを却下したため、品質に触れないop数削減へ進めた。学習・重み・出力分布は変えず、read-only generationでdeadなmemory write projectionをskipし、RoPE表を事前計算+q/k共有化、eval時だけq/k/v・SwiGLU w1/w3・memory read z projectionを連結GEMMへまとめた。training pathは従来の個別projectionを使い、fused weightはdevice/dtype/weight versionでinvalidateする。

対象:

- update=Falseではsk/sv/cv/cv_tok/theta/eta/alphaを計算しない。SEMANTIC_WRITE=0ではsk/svもwrite中に計算しない
- RoPE cos/sinを512positionまでmodule buffer化し、q/kで同一factorsを共有
- eval-only: attention q/k/vを1回、SwiGLU w1/w3を1回、memory readのsq/cz/context_betaを1回のF.linearへ集約

正確性: `test_readonly_dead_projections.py`でtraining/unfused pathとeval/fused pathのlogitsがbitwise一致し、dead write projectionをraise moduleへ置換してもread-only output不変を確認。空cache/2fact memory state付きincremental decodeでも旧mainと固定sampleのlogits hash・greedy列が一致した。

速度: 500step empty decodeをbase/new交互2set x2回で比較し、paired medianは10.276→9.678ms/token平均で約5.8%削減(個別pairは2.5-7.8%、VM noiseあり)。production e2e 3repeatではwarm fact 16-17msで同等、wiki query central 37→36ms、new fact query 35→33ms、event query 41→37ms程度で退行なし。80fact write probeはbase/new差がrun noiseより小さく有意とは言えない。

検証: memory scaling 49/49、multiturn全noise 10/10、漢字/実語copy 10/10、event suite 162/162、realworld 34/34、crowding 20/20+7/7、absolute suite全true。

判断: **採用**。再学習なし・bitwise exact・全regression無退行で、base model小op overheadを小さく削る。残るcost frontierはMLP幅/head shapeやconv/attention cacheのメモリコピー削減だが、次の大きな削減にはmodel shape変更か学習が必要。

## 2026-12-08 #194: 自然会話診断#5 uncertainty/adverb/emphasis silent corruption guards(採用)

自然会話診断probeを継続し、coverage拡張より先に、supported parserがwrong memoryを書く境界を再測した。今回見つかった主なcorruptionは、`昨日ちゃんと部屋を片付けた`が`ちゃんと部屋`へfuseする、`昨日たぶん映画を見た`が不確かな記憶を確定event化する、`昨日映画だけを見た`/`映画すら見た`がparticle込みtopicになる、`昨日カフェに行ってコーヒーを飲んだ`でplace regexがmovement clauseを飲み込む、という4型。あわせて`猫はたぶんかわいい`がuncertain factとしてknowledgeへ確定writeされることも確認した。

実装:

- long manner/aspect adverb `もう一度/とりあえず/一応/ちょっと/ちゃんと/やっと`は、`の/した`へ続く形容詞的用法を除いてstripし、object identityを保持。文頭だけでなくsubject/companion後にも適用
- 短い`も/また`は副詞と名詞prefix(`もも/もち/もやし/またたび`等)の両方があり得るためstripしない。小さいnoun-prefix exception以外では`も映画`/`また映画`のようなfused topicをrejectし、wrong memoryを防ぐ。coverageは増えないがhonest unknown側へ倒す
- frequency adverb `よく/たまに/時々/いつも/たいてい`は1回のexact occurrenceではないためevent writeをreject
- uncertainty marker `たぶん/多分/たしか/もしかして/もしかしたら/おそらく`を含むobject eventをreject。factでもleading/value uncertaintyはwriteしない。`たしかに/たしかな`は不確実markerではないため除外
- object-adjacent emphasis/restriction particle `だけ/のみ/こそ/すら/さえ`と`だけは`をcanonicalをtopicへ正規化
- movement+object chainはmulti-event parser未実装のままrejectし、`行ってコーヒー`のようなmalformed topicを防ぐ

検証: event suite **173/173**、realworld **34/34**、crowding **20/20+7/7**、absolute date suite全true。`昨日ちゃんと部屋を片付けた`→`昨日部屋を片付けた`、`昨日友達とちゃんと映画を見た`→`昨日映画を友達と見た`、`昨日ちょっと疲れた`→`昨日疲れた`、emphasis6 form→`昨日映画を見た`を確認。`昨日よく/たまに映画を見た`、`昨日たぶん/たしか映画を見た`、`昨日も/また映画を見た`、`昨日カフェに行ってコーヒーを飲んだ`はwriteしないことを確認。`昨日もも/もちを食べた`、`昨日またたびを使った`は従来通り正しくparseできる。

判断: **採用**。今回もparser coverageよりsilent corruption除去を優先した。残る既知limitationは、delimiter-less daypart(`昨日夜映画を見た`)が`夜曲/夜空`等のcompound objectとambiguousで未解決なこと、例外lexicon外の`も/また`始まり名詞をrejectし得ること、uncertainty markerがobject内部の固有名詞に偶然含まれる場合もover-rejectし得ること。いずれもwrong memoryを書くよりunknown側が安全という現行設計に従う。

## 2026-12-08 #195: wiki ingestionのfinal-predicate抽出とknowledge data cleanup(採用)

#188で確認した`日本語=かつての日本領だった国`は、ingestion heuristicがcomma区切りの先頭clauseをfactとして採用するために起きていた。日本語の定義文は`<modifier>、<core predicate>`の順が多く、先頭clauseは場所・対象・列挙memberのmodifierであってtopicの性質ではない。既存データを見ると、`組み込みシステム=家電製品や産業機器などに搭載さ`、`CP/M=1976年に発売さ`、`湘南ベルマーレ=日本の神奈川県平塚市/小田原市/茅ヶ崎市`など、retrievalは正しくても内容がfalse/fragmentなentryが複数あった。

ingest側の修正:

- 括弧内をcomma分割前に除去し、`救い主（キリスト、メシア）`の内部commaでclauseを壊さないようにした
- 先頭clause群でなく最終clauseのcore noun predicateを優先。`OASYS`→`日本語ワードプロセッサ専用機およびワープロソフトの名称`、`湘南ベルマーレ`→`日本プロサッカーリーグに加盟するプロサッカークラブ`
- `Xであり`のcopula continuativeをfact化し、`AあるいはBは`はaliasを落としてtopic Aへindexする(`チューバあるい`→`チューバ`)
- `小説家、エッセイスト、劇作家`のような純粋名詞列挙は複数factとして保持。一方、`AやB`/`Xのうち`/verbal linkerを含むmodifier listはfact列挙とみなさない
- `Xを指す/いう`のmetalinguistic predicateはXへ正規化。dateの`年末まであとN日ある`は`年末まであとN日`へ変え、`あるです`の非文を避ける
- verb continuative/particle終端(`開発さ`、`位置し`、`において`等)をfact候補から除外し、形態素解析なしでもwrong fragmentを増やさない方向へ倒した

データ側は既存wiki531 entryを対象に再抽出し、**254 entry更新・271 entry維持・3件のalias key修正・6件のmeta/bogus key削除**とした。削除は`この項目で/本項で/本項/物理学者の一覧/日本の鉄道駅/地震`。`地震`はcorpus先頭が震度記事で正しいtopic factを作れないため、wrong factよりdropを選んだ。`ブラフマー`は従来の正しい`ヒンドゥー教の神の1柱`を保持し、`インドの仏教`はsourceの0.7%記述から文法上fact schemaに合う`人口の約0.7%が信仰する宗教`へ手動正規化した。総knowledgeは1556→1550件。

品質probeでは、粗いobvious fragment指標(particle/continuative終端、`開発さ`等)がwiki部で**16 aspect→0 aspect**になった。代表例は`日本語`→`国外移民や移住者を含む日本人同士の間で使用されている言語`、`イタリア語`→`インド・ヨーロッパ語族イタリック語派に属する言語の1つ`、`CP/M`→`パソコン用のシングルユーザー・シングルタスクのオペレーティングシステム`。`test_wiki_ingest_quality.py` 9/9。

検証: committed knowledge sample retrieval **fresh 30/30 + evicted 30/30**、memory scaling **49/49**、event suite **173/173**、realworld **34/34**、crowding **20/20+7/7**。curated queryでは`日本語/イタリア語/OASYS/CP/M/組み込みシステム/SCMS/インドの仏教/天の川/チューバ`が期待通り。production e2eはwarm fact 16ms、新規fact query 33ms、event query 35ms、日本語66ms。最長fact級のAlto(61 chars)も124msでexactで、CPU実用性は維持。

判断: **採用**。ただし抽出は依然heuristicで、外部知識との全件照合はしていない。今回の修正はfalse fragmentを減らす一方、modifier情報を落としてfactが狭くなる場合がある(例: 本社所在地や列挙memberの一部)。また長いfactが15 aspect (>30 chars、max61)に増え、応答latencyは増えるが現状は実用域。残るdata-quality frontierは`Xのうち`やdevice/city列挙の本当の並列facet判定、copula省略以外の統計文、wiki source自体の誤り/記事ズレ。

## 2026-12-08 #196: 自然会話診断#6 quantity/degree adverbとparticipant-adjunct/chained-object indexing(採用)

自然会話probeで、量・程度の副詞とサ変/移動eventのparticipant情報がsilent corruptionを起こすことを確認した。例:`昨日たくさん本を読んだ`は`たくさん本`へfuse、`昨日いっぱい食べた`はobjectlessなのに`いっぱい`をobject化、`昨日母と電話した`/`公園でエクササイズした`はparticipantが落ちる、`家族と温泉に行った`はcompanion込みでparseできない、`映画を見てから友達と本を読んだ`はchained object extractionが`友達と本`をtopic化する、という5型。

実装:

- `たくさん/いっぱい/少し/かなり`はobject identityから落とす。`の`付き量詞形容も同様。対象のない`昨日いっぱい食べた`は、objectless食事語彙に`いっぱい`を誤付与しないようreject
- intransitiveでも`少し休んだ`→`休んだ`、`かなり疲れた`→`疲れた`へcanonical化。量/程度の情報自体は現状失うが、event objectをwrong nounへ壊さないことを優先
- サ変eventは`母と電話した`/`公園でエクササイズした`のcompanion/place adjunctをcanonical surfaceへ保持。`友達や家族と話した`のようなcoordination adjunctは分解不能なためconservative reject
- intransitive seedに`話/歌/踊り`を追加
- movement past/futureはleading subject/companion(`彼が`/`家族と`)を保持してparseする。`明日家族と温泉に行く予定`も同様
- chained object extractionを`Vたあと`にも拡張し、discourse connective (`そのあと/それから/そして`) とcompanion prefix (`友達と`) を除去。`家で本`/`駅で切符`のようなresidual place fragmentはchained topicへindexしない。これは複文の真のmulti-event意味論ではなく、既存surfaceを各object topicからfindableにする非破壊indexing
- display-level semantic duplicateをサ変eventへ拡張し、plain/adjunct付きの敬体/常体もadjunct一致時のみcollapse。異なるcompanionはmergeしない

検証: event suite **198/198**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、absolute/relative/weekmonth suite全true。`42日前たくさん資料を読んだ`→`42日前資料を読んだ。`、`43日前母と電話した`→`43日前母と電話した。`、`44日前公園でエクササイズした`→place保持、`45日前家族と温泉に行った`→companion保持、`46日前彼が市民病院に行った`→third-person subject保持を確認。`49日前ほうじ茶を飲んで友達と軽食を食べた`は`軽食` queryでもfull surfaceを返し、`48日前母とオンライン会議しました/した`はdisplay上casual 1件へcollapseしつつindexには両surfaceを残す。production e2eはwarm fact 15ms、新規fact query 29ms、event query 32ms、日本語54msでCPU実用性を維持。

判断: **採用**。今回もcoverage拡張よりwrong memory除去を優先した。残る主要limitationは、量/程度副詞のsemantic内容(`少し`と`たくさん`)を保存しないこと、coordination/compound participantをover-rejectし得ること、place/coordinationを含むchained objectのsecondary topicをindexできないこと、delimiter-less daypart(`昨日夜映画を見た`)が`夜曲/夜空`とのmorphology ambiguityで依然corruptし得ること、movement companionがleading order限定なこと、intransitiveのthird-person/future/negativeは未対応なこと。

## 2026-12-08 #197: delimiter-less daypartのsilent corruption guard(採用)

#196まで残っていたdelimiter-less daypartを再probeすると、`昨日夜映画を見た`が`夜映画`、`昨日夜温泉に行った`が`夜温泉`という存在しないobject/destinationへfuseしていた。また`昨日夜に映画を見た`はobject eventのplace adjunctとして`昨日映画を夜に見た`へcanonicalizeされ、time modifierとplace adjunctの区別が付いていなかった。

実装:

- `昨日夜に/昨日夜は/昨日夜、`のような`の`無しでもdelimiter付きのdaypartは、従来の`昨日の夜に/は/、`と同じくday-level event indexへdownsampleし、`昨日映画を見た`として保存する
- delimiter-less `昨日夜映画を見た`/`昨日夜温泉に行った`はrejectする。`昨日夜曲を聴いた`や`昨日夜更かしした`のようなlexical compoundとの分離はmorphologyなしでは不可能なので、wrong memoryを避ける側へ倒す
- ただし既存benchmarkと高頻度語を守るため、小さいcompound lexicon (`夜曲/夜空/朝食/夜ご飯/昼寝/夜更かし/朝寝坊`等) は従来通りobject/activityとして受理する。lexicon外のcompound nounはcoverageを失うが、false topicは作らない

検証: event suite **203/203**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、absolute/relative/weekmonth suite全true。`50日前夜に浪曲を聞いた`→`50日前浪曲を聞いた。`、`昨日夜に/は/、映画を見た`→`昨日映画を見た`、`昨日夜映画を見た`と`昨日夜温泉に行った`→writeしない、`昨日夜曲を聴いた`/`昨日夜更かしした`/`昨日朝食を食べた`→lexical compoundとして保存を確認。`17日後夜曲を聴く`のfuture regressionも維持。production e2eはwarm fact 17ms、新規fact query 32ms、event query 36ms、日本語60msでCPU実用性を維持。

判断: **採用**。今回もambiguous inputの意味を推測せず、lexicon外はhonest unknownへ倒した。残るlimitationは、`朝日/夜曲`など限定的な例外に入らないvalid compound nounをover-rejectし得ること、delimiter-lessな自然なtime modifier自体もmeaning ambiguityがあるためdownsampleせずrejectしていること、intra-day granularityは依然保存しないこと。

## 2026-12-08 #198: movement eventの敬体/常体semantic duplicate(採用)

#196でcompanion/subject付きmovement eventを保存できるようにしたが、semantic duplicate判定はobject/intransitive/suruだけに対応していたため、`昨日温泉に行きました`+`昨日温泉に行った`は同一experienceなのにdisplayへ2件出ていた。

実装:

- movement past actionをtuple化し、canonical surfaceから`<adjunct><destination><に/へ><action>`を分解する`movement_event_action_parts`を追加
- object/intransitive/suruに続くsemantic duplicate対象としてmovementを追加。同一date/adjunct/particle/action stemなら敬体/常体をdisplay-layerでcollapseし、indexには両surfaceを残す
- `に`と`へ`は近いが完全な同一surfaceではないため、action keyへparticleを保持してcross-particle mergeはしない。`家族と`と`友達と`、`彼が`有無などadjunct差もmergeしない

検証: event suite **207/207**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、absolute/relative/weekmonth suite全true。`51日前家族と宿に行きました`+`51日前家族と宿に行った`は`宿の経験は？`へ`51日前家族と宿に行った。`だけを返しつつindexへ両surfaceを保持、`52日前母と空港に行きました`+`52日前父と空港に行った`は2件のまま、`53日前港に行った`+`53日前港へ行った`も2件のままであることを確認。production e2eはwarm fact 16ms、新規fact query 32ms、event query 35ms、日本語59msでCPU実用性を維持。

判断: **採用**。displayのみの非破壊統合なのでcorrection元surfaceは失われない。残るlimitationは、future movement/planはstatus意味論が違うため対象外なこと、`映画を見に行った`のようなobject+複合移動動詞はobject parser側のcompound godan制限で敬常体統合されないこと、movementのcount/correction grammar自体は依然保守的に未拡張なこと。

## 2026-12-08 #199: compound godan `行く`の実行確定/敬常体照合(採用)

#198の残件probeでは、`昨日映画を見に行きました`+`見に行った`のdisplay semantic duplicate自体は既存のadjunct/action分解経由でcollapseできていた。一方で、plan実行確定に使うgodan変換は`行く`のirregular conjugationをexactly `行く`だけに適用していたため、`見に行く/買いに行く`のようなcompoundでは`行った`でなく`行いた`を生成し、`明日映画を見に行く`→`今日映画を見に行った`を実行済みと認識できなかった。

実装:

- godan `く`変換のirregular判定を`base == "行く"`から`base.endswith("行く")`へ拡張。`見に行く`/`買いに行く`でも`見に行った`/`買いに行った`を生成する
- 他のcompound morphologyは従来通り分解しない。`読み直す`等の既存conservative挙動は変更しない

検証: absolute date suite **47/47**、event suite **207/207**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`2027年1月2日に展覧会を見に行く`+当日`今日展覧会を見に行った`で、topic queryは`今日展覧会を見に行った。`だけを返し、indexにはplan/actual両surfaceを保持することを確認。direct formでも`見に行きました`↔`見に行った`、`見に行く予定`↔`見に行った`が一致。production e2eはwarm fact 16ms、新規fact query 31ms、event query 36ms、日本語58msでCPU実用性を維持。

判断: **採用**。1語のirregular suffix修正で、実行確定のfalse negativeを消せる。残るlimitationは、object+複合移動動詞のcorrection/count照合では`見に`がadjunct扱いになり得る既存制限、複合動詞全般の意味論(継続・開始・逆方向など)は未対応なこと。

## 2026-12-08 #200: object+複合移動動詞のcorrection/count照合(採用)

#199で`見に行く`の実行確定は直ったが、correction probeでは`いや、昨日映画を見に行かなかった`と`いや、昨日映画を見に行ったのは2回だけ`が両方とも無反応だった。原因は、correction候補側では`見に行った`を`見に`+`行った`へ分解するのに、入力actionは分解せず先頭`見`だけを比較していたこと。候補のbare action先頭`行`と入力先頭`見`がずれて一致しなかった。

実装:

- correction照合では入力actionと候補actionの両方を同じadjunct分解へ通し、bare action先頭を比較する`correction_action_matches`を追加
- 入力に`見に`/`家で見に`のようなaction-internal fragmentがある場合は、候補側fragmentのsuffixと一致する場合だけ許可。`買いに行かなかった`を`見に行った`へ誤照合しない
- external adjunct(主語/companion/place regexで既に抽出済みのもの)は従来通り厳密照合。複合動詞を真のmorphology解析するのではなく、既存分解を入力/候補でconsistentにする最小修正

検証: event suite **211/211**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`54日前展覧会を見に行った`+`いや、54日前展覧会を見に行かなかった`で完全削除、`55日前音楽会を聴きに行った`+`のは2回だけ`で`55日前音楽会を聴きに2回行った。`になることを確認。production e2eはwarm fact 27ms、新規fact query 31ms、event query 34ms、日本語60msでCPU実用性を維持。

判断: **採用**。既存のfirst-stem照合やambiguity conservative挙動は変えず、compound actionの照合不能だけを直した。残るlimitationは、action-internal fragment判定が真のmorphologyではなくsuffix heuristicなこと、複雑なplace+purpose連鎖をover/under-matchし得ること、movement destination event自体のcount/correction grammarは別途未対応なこと。

## 2026-12-08 #201: `に` recipient/goal adjunctつきobjectless event(採用)

自然会話probeで`昨日母に電話した`/`昨日母に連絡した`が完全に無反応だった。直接の原因はparserがobjectless event branchへ入る前に`に`を含む文を一律除外していたこと。`EVENT_PLACE_PATTERN`は既に`に`をadjunctとして保持できるのに、そのbranchへ到達していなかった。

単純にguardを緩めると、`51日前家族と宿に行きました`がgeneric suru regexにより`topic=行きま`+`action=した`へ誤分解され、movement semantic duplicate testが退行した。これは`行きました`の末尾`した`との表層衝突で、guardが今まで隠していたparser優先度の問題だった。そこで、よりspecificなmovement parserをgeneric objectless/suru parserより先へ移し、そのうえでobjectless branchの`に`除外だけを外した。

効果:

- `昨日母に連絡した` -> topic`連絡`、surface`昨日母に連絡した`でindex/queryできる
- `来週母に連絡する` -> `来週母に連絡する予定`としてfuture plan化できる
- `母に`はrecipient/goalだが、現状は専用typeを作らず既存adjunctとしてsurfaceを正確に保持する。place/receiverの意味分類はしない
- movement eventは従来通りdestination topicへindexされ、`行きま`のような偽topicは発生しない

検証: event suite **214/214**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。production e2eはwarm fact 17ms、新規fact query 33ms、event query 37ms、日本語61msでCPU実用性を維持。

判断: **採用**。`に` adjunctのsurface preservationは実用価値が高く、parser優先度をspecific-firstへ直す根因修正も小さい。残るlimitationは、recipient/goal/locationを意味typeとして区別しないこと、unsupported objectless transitiveの`...ました`がsuru-likeに見える既存noise riskは残ること、count/correction grammarはこのadjunctを厳密一致でしか扱わないこと。

## 2026-12-08 #202: pre-object quantity/degreeの保存(採用)

#196では`昨日たくさん資料を読んだ`のleading quantity/degreeをobject identity noiseとして落とし、`昨日資料を読んだ`へcanonicalizeしていた。これはwrong factではないが情報損失で、`少し読んだ`と`たくさん読んだ`を区別できなかった。post-objectの`本をたくさん読んだ`は既にaction surfaceとして保存されていたため、pre-object側だけを同じschemaへ寄せる最小修正にした。

実装:

- leading`たくさん/いっぱい/少し/かなり`(`の`付き含む)を検出したら、explicitな最初の`を`境界の直後へ移す
- 例: `昨日たくさん本を読んだ` -> `昨日本をたくさん読んだ`、`昨日少し本を読んだ` -> `昨日本を少し読んだ`
- object境界が無い/遠い場合は従来通り落とす。intransitive/suru/wo-dropのleading quantityは今回の範囲外で、従来挙動を維持する
- manner/aspect(`ちょっと`など)は従来通りdrop、frequency(`よく`)の既存挙動も変更しない

検証: event suite **217/217**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`42日前たくさん資料を読んだ`は`42日前資料をたくさん読んだ。`と返り、`昨日たくさん資料を読みました`/`読んだ`の敬常体semantic duplicateはcollapseする。`57日前たくさん豆乳を飲んだ`+`いや、57日前たくさん豆乳を飲まなかった`は完全削除できる。production e2eはwarm fact 16ms、新規fact query 33ms、event query 35ms、日本語60msでCPU実用性を維持。

判断: **採用**。canonical object-first schemaへ寄せるだけで、retrieve/correction/duplicate machineryを再利用できた。残るlimitationは、`たくさんの本`と`本をたくさん`の意味が完全同一ではなく強い近似であること、objectless/intransitive/suru/wo-dropのquantityは依然dropされること、quantity入りeventへのcount correctionは`本を2回たくさん読んだ`のような不自然なsurfaceになり得ること。

## 2026-12-08 #203: copula-less/casual copula favorite fact(採用)

自然会話probeで`好きな色は青`/`好きな食べ物はラーメン`がfact writeにならなかった。`好きな色は青だ`はさらに悪く、generic fact regexのnegative lookaheadがunanchored searchでは`きな色`から開始できてしまい、personal preferenceがmalformed generic topic`きな色`へsilent corruptionしていた。

実装:

- standaloneな`好きなXはY`をfavorite factとしてparseし、copula無し/`だ`/`です`系をcanonical`好きなXはYです。`へ寄せる
- `いや、好きな飲み物は緑茶`のようなcorrection prefix付きも既存favorite correctionと同じreplacement semanticsで扱う
- `と思う/かも/けど/がいい`などを含むcopula-less valueは確定factではないのでreject
- favorite formがparseできなかった場合はgeneric fact extractionへfall throughさせない。negative lookaheadのsubstring bypassをroot cause側で防ぎ、unsupported favoriteはhonest non-writeにする

検証: event suite **225/225**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`好きな飲み物はほうじ茶`はqueryで`ほうじ茶です。`、`いや、好きな飲み物は緑茶`でreplacement、`好きな果物はりんごだ`も`user:果物` namespaceへ入り`きな果物`は作られない。production e2eはwarm fact 16ms、新規fact query 44ms、event query 36ms、日本語57msでCPU実用性を維持。

判断: **採用**。新coverage自体は小さいが、既存の`好きな...だ` silent namespace corruptionを防ぐ防御修正も兼ねる。残るlimitationは、generic copula-less noun fact(`東京は日本の首都`)は依然 unsupportedなこと、compound文内のfavorite factは対象外なこと、hedging/continuation lexiconは小さいこと、value末尾のhiragana`だ`を語彙の一部に持つ稀有な名詞はcopulaと区別できないこと。

補足negative/既存drift: importance reconsolidation suiteの`rewrite_present`は#203前後で同一にFalse(事前確認済み)で、今回の退行ではないが、corrected factのcache rewrite seedingが効いていない既存課題として残す。response exactやindex更新は通っている。

## 2026-12-08 #204: correction factのcopy-cache rewrite seeding(採用)

#203の付随probeで、importance reconsolidation suiteの`rewrite_present`がFalseなまま残っている既存driftを確認した。原因は、fact correctionがknowledge indexでは正しく置換されるのに、deterministic write ackがgenerationを bypassするため`memory_text`のcanonical episodeがcopy cacheへ一切書かれないことだった。初回factはquery時の`reconsolidate_topic`でcacheへ入るが、correction後も古いepisodeだけがcacheへ残り、importance seeding済みのcorrected episodeはquery後まで作られなかった。

実装: write ack short-circuit時でも、correction prefix付きでnon-emptyなcanonical`memory_text`がある場合だけ`reconsolidate_text(memory_text, canonical_memory_importance(memory_text))`を実行する。generation自体は行わないため、deterministic ackのlatency/grounding利点は維持しつつ、古いcanonical episodeをcopy-cache compactionへ置換できる。

検証: importance reconsolidation suiteでgeneric/personal correctionとも`rewrite_present=True`へ回復し、seeded importance時のaccessもbaseline通り`2.0`。event suite **225/225**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true、reconsolidation suiteも全expected pass。production e2eはwarm fact 15ms、新規fact query 32ms、event query 36ms、日本語57msでCPU実用性を維持。

判断: **採用**。correctionはindexだけでなく episodic cacheのground truthも置換するという既存設計へ戻す小さいroot fix。残るlimitationは、初回fact writeは依然lazyに初queryでcache化する設計なこと、correction prefixを持たない曖昧な上書き表現は対象外なこと、event correctionはindex/delete semanticsが主体でこのfact rewrite pathを通らないこと。

## 2026-12-08 #205: intransitive quantity/degreeの保存(採用)

#202でobject eventのpre-object quantityは保存できるようになったが、intransitiveでは`昨日少し休んだ`が`昨日休んだ`、`昨日かなり疲れた`が`昨日疲れた`へ情報損失canonicalizeされていた。さらに、自然なadjunct後位置の`昨日友達と少し泳いだ`はquantityがaction lexiconと一致せず完全に無反応だった。

実装:

- intransitive regexに`たくさん/いっぱい/少し/かなり`のoptional quantityを追加し、adjunctとactionの間へcanonicalize
- leading quantityは、残りがclosed intransitive lexiconへ確実にmatchする場合だけdropせず、adjunct後ろへ移す。例: `昨日少し友達と泳いだ` -> `昨日友達と少し泳いだ`
- movement/suru/wo-dropなどclosed lexiconへmatchしない場合は従来通りdropし、#202以前の保守挙動を維持

検証: event suite **228/228**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`58日前友達と少し泳いだ`はqueryで同一surfaceを返し、`少し休みました`/`少し休んだ`は敬常体semantic duplicateとしてcollapseする。production e2eはwarm fact 16ms、新規fact query 32ms、event query 35ms、日本語76ms(瞬間値)でCPU実用性を維持。

判断: **採用**。closed intransitive lexicon限定なので、morphology guessingなしに自然なdegree位置を保存できる。残るlimitationは、suru/wo-dropのleading quantityは依然dropされること、movement quantityは意味位置が不安定でdropされること、quantity入りintransitiveのcorrection/count照合はquantity省略形と一致しないこと、count renderingは`少し2回休んだ`のような不自然なsurfaceになり得ること。

## 2026-12-08 #206: suru/wo-drop quantity/degreeの保存(採用)

#205でintransitiveは保存できるようになったが、suru/wo-dropでは`昨日少し勉強した`が`昨日勉強した`、`昨日少しコーヒー飲んだ`が`昨日コーヒーを飲んだ`へ情報損失していた。特にadjunct後の`昨日友達と少し勉強した`はquantity込みで`少し勉強`というgarbage topicへsilent corruptionしていた。

実装:

- suru/wo-drop regexに`たくさん/いっぱい/少し/かなり`のoptional quantityを追加
- suruは自然なsurface順`time adjunct quantity topic action`を保持。例: `昨日少し友達と勉強した` -> `昨日友達と少し勉強した`
- wo-dropはobject event canonical schemaへ寄せ、quantityを`を`直後へ置く。例: `昨日少しコーヒー飲んだ` -> `昨日コーヒーを少し飲んだ`
- movementは意味位置が不安定なため従来通りdropし、closed lexicon外では保守挙動を維持

検証: event suite **233/233**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`59日前友達と少し掃除した`はqueryで同一surface、`60日前少しせんべい食べた`は`60日前せんべいを少し食べた`で返る。quantityを含むobject negative correction(`いや、61日前少しせんべいを食べなかった`)はcancelできる。production e2eはwarm fact 18ms、新規fact query 29ms、event query 45ms、日本語55ms(瞬間値)でCPU実用性を維持。

判断: **採用**。自然なadjunct後quantityのsilent corruptionを除去しつつ、object/wo-drop/suru/intransitiveの主要past eventでdegree保存が揃った。残るlimitationは、movement quantityがdropされること、quantity省略correctionはquantity入りstored actionと一致しないこと、suru eventのcorrection/count grammarが未対応なこと、`少しずつ`のような複合程度表現を正確なmorphologyとしては扱えないこと。

## 2026-12-08 #207: movement quantity/degreeの保存(採用)

#206まででobject/wo-drop/suru/intransitiveのquantityは保存できるようになったが、movementだけ`昨日少しコンビニに行った`が`昨日コンビニに行った`へ情報損失していた。movementは`を` object schemaへ寄せられないが、ここでは意味を再配置せず自然なsurface順をそのまま保存する方が安全と判断した。

実装:

- movement regexに`たくさん/いっぱい/少し/かなり`のoptional quantityを追加
- quantityはadjunctの後・destinationの前という入力の自然位置を保持。例: `昨日少し友達と銀行に行った` -> `昨日友達と少し銀行に行った`
- `友達と少し銀行に行った`も同一canonical surfaceとしてparseし、敬体/常体semantic duplicateは既存機構でcollapseする

検証: event suite **236/236**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`63日前友達と少し銀行に行った`はqueryで同一surfaceを返す。production e2eはwarm fact 15ms、新規fact query 29ms、event query 32ms、日本語55ms(瞬間値)でCPU実用性を維持。

判断: **採用**。主要past event type(object/wo-drop/suru/intransitive/movement)でleading/adjunct後quantityの保存が揃った。残るlimitationは、movement correction/count grammarが従来通り未対応なこと、quantity省略correctionはquantity入りstored actionと一致しないこと、`少しずつ`のような複合程度表現や`かなり`の程度対象を真のmorphology/意味解析では扱えないこと。

## 2026-12-08 #208: generic copula-less noun fact(採用)

copula-less形容詞fact(`猫はかわいい`)は既存regexで扱えていたが、copula-less noun fact(`東京は日本の首都`)は`です/だ`がないとfact writeとして認識されずsilent non-writeだった。一方で、`私は疲れた`や`犬は走った`のような動詞文をfact化するとwrong memoryになるため、無制限な`XはY`受理はできない。

実装:

- 単文fullmatch限定の`Xは/とは/ってY` parserを追加し、correction prefixも処理
- epistemic/uncertainty(`と思う`,`かも`,`らしい`,`はず`等)、疑問語・終わりのdiscourse particle、`を`を含む文、一般的な動詞/形容詞語尾で終わるvalueをreject
- 受理した場合は既存generic factと同じcanonical knowledge/memory schemaへ寄せる。例: `東京は日本の首都` -> `日本の首都です。`
- compound sentenceや`の`で終わるcasual question形は対象外のまま

検証: event suite **241/241**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`東京は日本の首都`は`東京は？`へ`日本の首都です。`、`いや、東京は日本の政治的中心`はcorrection replaceできる。`私は疲れた`/`犬は走った`/`私は映画を見た`/`東京は日本の首都かも`/`東京って何`/`猫はかわいいね`はfact writeにしない。production e2eはwarm fact 16ms、新規fact query 31ms、event query 35ms、日本語57ms(瞬間値)でCPU実用性を維持。

判断: **採用**。fullmatch+語尾rejectの保守的heuristicなので、自然なcopula-less noun factをカバーしつつ動詞文やcasual questionのsilent corruptionを避けられる。残るlimitationは、語尾heuristicが真のmorphology解析ではないため一部の名詞(`~る`,`~す`等で終わる語)をrejectすること、時間依存fact(`今日は火曜日`)はcopulaあり既存挙動と同じく永続factとして扱ってしまうこと、複文copula-less noun factは未対応なこと。

## 2026-12-08 #209: quantity省略correction/count照合(採用)

#205-#207でquantity/degreeを保存できるようになった反面、stored actionが`少し食べた`/`たくさん読んだ`になると、自然にquantityを省略したcorrection(`いや、昨日せんべいを食べなかった`)やcount correctionがfirst-stem heuristicで`食`と`少`を比較してしまい、既存eventへ一致しなかった。quantityを明示すれば一致するが、訂正時にdegreeをそのまま繰り返さない日本語は自然である。

実装:

- correction照合専用にaction先頭またはadjunct後の`たくさん/いっぱい/少し/かなり`を分離
- inputがquantityを省略した場合はstored quantityを無視してstem照合する
- inputがquantityを明示した場合は同一quantityだけに一致し、異なるquantity(`たくさん` vs `少し`)には一致しない
- adjunct厳密性と既存first-stem heuristicは維持

検証: event suite **246/246**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`64日前少し寒天を食べた`はquantity省略negative correctionでcancelでき、`65日前たくさんようかんを食べた`はquantity省略count correctionで`2回`へ更新できる。`少し`指定が`たくさん`stored eventへは一致しない。production e2eはwarm fact 16ms、新規fact query 30ms、event query 44ms、日本語58ms(瞬間値)でCPU実用性を維持。

判断: **採用**。degreeは訂正対象の動詞同一性ではなく付加情報なので、省略照合は自然。異quantity不一致を残したため、degree自体を間違えた訂正まで広く取消しすぎることはない。残るlimitationは、複数のquantity variantが同時刻に共存する場合はambiguousとして保守的に無反応になること、count renderingは`2回たくさん食べた`のような不自然なsurfaceになり得ること、movement/suru/intransitiveのcorrection/count grammar自体は別途未対応なこと。

## 2026-12-08 #210: adjunct後pre-object quantity/degreeの保存とcorrection(採用)

#202/#206でleading quantityは保存できるようになったが、自然なadjunct後pre-object位置`昨日友達と少しコーヒーを飲んだ`はquantityがtopicへ融合したあと`canonical_event_topic`でdropされ、`昨日コーヒーを友達と飲んだ`へ情報損失していた。さらに、exact quantityを繰り返すcorrection(`いや、昨日母と少し抹茶を飲まなかった`)はtopicが`少し抹茶`へずれて無反応だった。

実装:

- object/wo-drop write regexにpre-object optional quantityを追加し、`たくさんの本`の`の`もobject boundaryが明確な場合だけconsume
- object canonical orderingを`objectを adjunct quantity action`へ統一。これにより`昨日母と少し抹茶を飲んだ`、`昨日少し母と抹茶を飲んだ`、wo-drop形が同一canonical surfaceになる
- negative/count/count reduction/replacement correction regexにもpre-object quantityを追加し、correction input actionへquantityを載せて#209のquantity-aware照合へ渡す
- 異なるquantityは引き続き不一致、quantity省略は#209通り照合可能

検証: event suite **254/254**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`66日前母と少し抹茶を飲んだ`は`66日前抹茶を母と少し飲んだ`で返り、exact quantity negative correctionでcancelできる。`67日前母とたくさんの辞典を読んだ`はexact quantity count correctionで`2回`へ更新できる。production e2eはwarm fact 17ms、新規fact query 31ms、event query 35ms、日本語59ms(瞬間値)でCPU実用性を維持。

判断: **採用**。自然なadjunct後pre-object quantityの情報損失とexact correction無反応を同時に解消し、object/wo-dropのcanonical orderingも揃った。残るlimitationは、count renderingが`母と2回たくさん読んだ`のような不自然なsurfaceになり得ること、replacement positive側のquantity canonicalizationは未検証なこと、quantity語がobject名の一部である稀なcaseはclosed lexicon heuristicでは区別できないこと。

## 2026-12-08 #211: negation leakageのsilent corruption防止(採用)

自然会話診断probeで2系統のnegation leakageを発見した。1つ目はpositive object event parserが`昨日映画を見なかった`/`昨日映画を見ませんでした`を通常eventとして保存し、実際には「見ていない」経験を「見た」経験へ誤変換していた。2つ目はgeneric adjective fact regexが`い`終わりを広く受理し、`今日は何も食べてない`/`猫はかわいくない`/`部屋は静かじゃない`をpositive factとして保存していた。

実装:

- positive object/additive event writeでは、actionが`なかった`/`ません`/`ませんでした`で終わる場合をhonest non-writeへreject
- generic fact抽出をshared helper化し、`ない`終わりのvalueをconservativeにreject
- `危ない`/`少ない`のような否定文ではない高頻度形容詞だけsmall whitelistで受理
- 未使用になった`FACT_WRITE_RE`を削除

検証: event suite **257/257**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。negative event/factはwriteせず、`猫はかわいい`/`用事は危ない`は従来通りfact化する。production e2eはwarm fact 17ms、新規fact query 32ms、event query 56ms、日本語59ms(瞬間値)でCPU実用性を維持。

判断: **採用**。negative event/factを正しく記憶する意味論はまだないが、wrong positive memoryよりhonest non-writeの方が安全。残るlimitationは、standalone negative eventを意味のあるnegative episodic memoryとしては保存しないこと、`見なくなった`のようなnegative change/complex aspectは残り得ること、`ない`で終わるpositive形容詞のwhitelistが完全ではないこと。

## 2026-12-08 #212: movement transport/place adjunctの分離(採用)

自然会話診断probeで、`昨日電車で会社に行った`がmovement parserのtopicへ`電車で会社`として融合し、query keyまで`電車で会社`へsilent corruptionすることが判明した。movement regexはcompanionだけを認識し、transport/place adjunct(`電車で`,`自転車で`,`東京で`)をdestinationと分離できていなかった。

実装:

- movement past/future regexにobject eventと同じplace/companion-after patternを追加
- canonical eventは従来通りadjunct+destination+movement actionのsurfaceを保持。例: `昨日電車で会社に行った`はtopic`会社`、eventも同じ自然surface
- `友達と電車で`/`電車で友達と`の順序差は意味保持のcanonical adjunct順へ寄せる
- `駅まで`や`寄った`など新しいparticle/verbは対象外のまま

検証: event suite **260/260**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。`68日前電車で会社に行った`はqueryで同一surfaceを返し、`明日電車で会社に行く`もfuture plan化する。production e2eはwarm fact 15ms、新規fact query 30ms、event query 32ms、日本語57ms(瞬間値)でCPU実用性を維持。

判断: **採用**。transport/placeはsurface保持のadjunctとして分離でき、意味typeを推測せずにsilent corruptionを防げる。残るlimitationは、transport/place/recipient/goalの意味type区別がないこと、non-leading movement companion(`実家に家族と行った`)は依然unsupportedなこと、`まで`/`寄った`等は未対応なこと。

## 2026-12-08 #213: subordinate clause込みobject topicのreject(採用)

自然会話診断probeで、`仕事が終わってから映画を見た`がobject topic`仕事が終わってから映画`へ融合し、従属節込みのgarbage topicとしてsilent corruptionすることが判明した。一方、`ご飯を食べてから映画を見た`や`映画を見たあと本を読んだ`は既存設計どおり1 surfaceをchain object topicへ非破壊indexする対応済み構文なので、これを潰してはいけない。

実装:

- 最初のobject boundaryより前のsegmentに`てから/次第/ので/ながら/のに/けど/けれど`がある場合だけreject
- `ご飯を食べてから映画を見た`はfirst object`ご飯`が単純なので従来通り受理し、chain object`映画`へのindexも維持
- multi-event意味論を新たに推測はせず、garbage topic化だけを防ぐ

検証: event suite **262/262**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。production e2eはwarm fact 16ms、新規fact query 30ms、event query 33ms、日本語58ms(瞬間値)でCPU実用性を維持。

判断: **採用**。unsupportedな複文をwrong topicとして覚えるよりhonest non-writeの方が安全。残るlimitationは、marker listが真の構文解析ではないこと、`たら/れば`等のconditional formはobject名とのambiguityが強く未coverなこと、従属節の意味自体は保存されないこと。

## 2026-12-08 #214: non-leading movement companionのcanonical化(採用)

#212の残件だった`昨日実家に家族と行った`は、companionがdestinationより後ろに来ると既存movement regexに載らずhonest non-writeだった。自然会話では頻出し、eventとして覚えられない方が実用上の欠損なので、意味を変えずにcanonical adjunct順へ寄せる最小対応を行った。

実装:

- movement past/futureへlate companion regexを追加し、`<destination>に/へ<companion>と<movement verb>`を受理
- stored surfaceは既存movementと同じcanonical adjunct順へ寄せる: `昨日実家に家族と行った` -> `昨日家族と実家に行った`
- transport adjunct併用時も意味保持でcanonical化: `昨日電車で実家に家族と行った` -> `昨日家族と電車で実家に行った`
- leading quantityも既存movementと同じくaction前canonical positionへ保持: `少し実家に家族と行った` -> `家族と少し実家に行った`
- 複数companionやcoordinationの真の意味解析は行わない

検証: event suite **265/265**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。production e2eはwarm fact 16ms、新規fact query 31ms、event query 34ms、日本語68ms(瞬間値)でCPU実用性を維持。

判断: **採用**。canonical化は語順を変えるがcompanion/transport/destinationの意味関係は保持する。残るlimitationは、複数companion(`友達と家族と`)や`一人で`等のcompanion lexicon外形態、意味type付け、movement correction/count grammar非対応。

## 2026-12-08 #215: degree adverbのfusion/mo誤parse修正(採用)

自然会話診断probeで、`とても疲れた`がadditive object marker`も`と誤認されてtopic`とて`・surface`とてを疲れた`へsilent corruptionすることを確認した。また、`すごく/めっちゃ/めちゃくちゃ/めちゃ`はleading degree adverbとして認識されず、explicit objectでは`すごく本`のようなgarbage topicへ融合し、wo-drop/suru/movementではhonest non-writeまたは誤parseだった。

実装:

- quantity/degree lexiconへ`とても/すごく/めちゃくちゃ/めっちゃ/めちゃ`を追加し、object/dropwo/suru/intransitive/movementでcanonical eventへ保持
- correction/count/replacement側のoptional quantity patternと`split_event_action_quantity`も同じlexiconへ揃え、degree omitted correctionは従来通り許し、explicit mismatchはreject
- `とても`を`とて+も` additive objectと誤認するguardを追加。companion/place付きでも`...とても<verb>`はdegree adverbとしてintransitive/suru/dropwo/movementへ届く
- `ちょっと`の既存drop挙動、`すごい本を読んだ`の形容詞的ambiguityは変更しない

検証: event suite **271/271**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。production e2eはwarm fact 15ms、新規fact query 30ms、event query 44ms、日本語55ms(瞬間値)でCPU実用性を維持。

判断: **採用**。`とても疲れた`のwrong memoryは実運用破綻なので、coverage追加以上に重要なbugfix。残るlimitationは、degree語が真の程度意味としてtype化されているわけではなくsurface modifier扱いなこと、`とても本を読んだ`のような不自然なobject degreeもcanonical順ではやや不自然になること、`ほとんど/少しだけ/すごい`等のambiguityの強い程度表現は未対応なこと。

## 2026-12-08 #216: source adjunct `から`の分離とtemporal duration reject(採用)

自然会話診断probeで、`会社から家に帰った`がtopic`会社から家`、`東京から荷物を送った`がtopic`東京から荷物`へ融合するsilent corruptionを確認した。一方、`朝から映画を見た`や`昨日から映画を見た`はduration/habit frameであり、1回のexact episodic eventとして覚えると誤りなので、こちらはexpandせずrejectする必要があった。

実装:

- place adjunct particleへ`から`を追加し、具体sourceをsurface adjunctとして保持
- movement: `会社から家に帰った` -> topic`家`、surface`会社から家に帰った`
- object: `東京から荷物を送った` -> topic`荷物`、canonical surface`荷物を東京から送った`
- future formも同じく処理: `明日会社から家に帰る` -> `明日会社から家に帰る予定`
- temporal source/duration (`朝から/昨日から/先週から`等)はsingle eventと誤記憶しないようconservative reject
- `からあげ`のような語頭`から`を含むobject名は従来通り受理

検証: event suite **278/278**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。production e2eはwarm fact 15ms、新規fact query 29ms、event query 34ms、日本語56ms(瞬間値)でCPU実用性を維持。

判断: **採用**。wrong topicのsilent corruptionを消しつつ、duration/habitのpositive化は増やさない。残るlimitationは、source/place/recipient/goalが意味typeなしのsurface adjunctなこと、`東京から来た`や`会社から帰った`のようなdestination-less movementはhonest non-writeなこと、`まで`/`より`等は未対応なこと。

## 2026-12-09 #217: destination-less movement sourceの保持(採用)

#216で残した`会社から帰った`/`東京から来た`は、destinationを持たないmovementなので既存の`<destination>に/へ` regexに載らずhonest non-writeだった。自然会話では頻出で、source自体が唯一の場所情報なので、source topicでsurface preservationする方が実用的と判断した。

実装:

- movement past/futureへsource-only regexを追加し、`<source>から<movement verb>`を受理
- sourceをindex topicに使う: `会社から帰った` -> topic`会社`、surface`会社から帰った`
- companion/transport/quantityは既存movementと同じcanonical adjunct順へ寄せる: `昨日会社から友達と帰った` -> `昨日友達と会社から帰った`
- futureも対応: `明日会社から帰る` -> `明日会社から帰る予定`
- temporal duration (`朝から帰った`/`昨日から帰った`)は#216と同じくconservative reject
- `会社から家に帰った`のようなdestination付きmovementは従来通りdestination topic`家`

検証: event suite **284/284**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。production e2eはwarm fact 17ms、新規fact query 39ms、event query 41ms、日本語68ms(瞬間値)でCPU実用性を維持。

判断: **採用**。source-only movementは目的地情報がないため完全な移動意味論ではないが、wrong memoryではなくsurface exactなepisodeとして保持できる。残るlimitationは、sourceを目的地ではなく出発地として意味type付けしていないこと、`家から出た`の`出た`や`駅まで行った`の`まで`は未対応なこと、movement correction/count grammarは依然unsupportedなこと。

## 2026-12-09 #218: time word + `に`のorthographic normalization(採用)

`来週末に映画を見る`はtopic`に映画`、`来週末に実家に行く`はdestination`に実家`へsilent corruptionしていた。さらに`来週末に旅行する`はregex backtrackingによりtime`来週`+place`末に`と解釈され、週末情報を失っていた。形態素解析なしでは`来週末にんじんを食べる`の`にんじん`との区別が本質的に難しいが、日本語の表記上、hiragana `に`の直後に漢字/カタカナが来る形はほぼtemporal particleなので、その範囲だけ保守的にnormalizeする。

実装:

- time word直後の`に、<object>`はcommaで明示されているため常にtemporal particleとしてstrip
- commaなしでも、`に`の次が漢字/カタカナ/英数字ならtemporal particleとしてstrip: `来週末に映画を見る` -> `来週末映画を見る予定`、`来週末に実家に行く` -> `来週末実家に行く予定`、`来週末に旅行する` -> `来週末旅行する予定`
- `にんじん/にく/にほん/にわとり`等のtrue `に` initial nounは小lexiconで保持: `来週末にんじんを食べる` -> topic`にんじん`
- lexicon外のhiragana-initial fake topic(`にえび`等)はreject。`来週末にえびを食べる`は正しくは`えび`だが、`にえ`系名詞との区別がつかないためhonest non-write
- 相対future `2週間後に`も同じ規則でnormalizeし、週末固有表現だけの特別扱いを避ける

検証: event suite **289/289**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative/weekmonth suite全true。production e2eはwarm fact 14ms、新規fact query 30ms、event query 31ms、日本語55ms(瞬間値)でCPU実用性を維持。

判断: **採用**。silent corruptionを消しつつ、`にんじん`系の明確な名詞は壊さない。残るlimitationは、hiraganaで始まるobject(`えび/うどん`等)をtime particle付きでは区別できずhonest non-writeなこと、true `に` initial noun lexiconが不完全なこと、`には`等のdeadline/ topicalized timeは未対応なこと。

## 2026-12-09 #219: 先週末/今週末time rangeとweekend prefix表示修正(採用)

自然会話診断probeで、`先週末映画を見た`がtime`先週`+topic`末映画`、`先週末に映画を見た`がcanonical surface`先週映画を末に見た`へsilent corruptionすることを確認した。`来週末`だけでなく`先週末/今週末`も日常会話で頻出なので、week/month range機構へ正しく載せる。

実装:

- `先週末/今週末`をtime wordへ追加。`先週末`は前ISO weekのSat-Sun、`今週末`はcurrent ISO weekのSat-Sunとしてwrite時にabsolute range化
- time word + `に`は#218のorthographic normalizationでcanonical formへ寄せる: `先週末に映画を見た` -> `先週末映画を見た`
- `今週末/今週/今月`のfuture formはrange endが未来/今日以降ならplanとして受理: `今週末映画を見る` -> `今週末映画を見る予定`
- bare `週末映画を見た`はtime frameとcompound object(`週末旅行`)の区別がつかないためconservative reject
- range answer圧縮で`先週末舞台を見た`が`末舞台を見た`へ潰れる既存display bugを修正。time prefixが完全一致する場合だけ省略する

検証: event suite **291/291**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite全true、weekmonth suite **17/17**。weekmonthでは`先週末舞台を見た`が先週末queryへ入り、先週queryでもprefixを保ち、`今週末展覧会を見る`がfuture range queryから返ることを確認。production e2eはwarm fact 16ms、新規fact query 31ms、event query 36ms、日本語58ms(瞬間値)でCPU実用性を維持。

判断: **採用**。週末の意味範囲を週全体へ広げず、silent corruptionも消せる。残るlimitationは、bare `週末`のtense-dependentな参照解決、`週末に映画を見た`のadjunct surfaceが依然不自然なこと、`先週末`がISO week前提のSat-Sun固定なこと。

## 2026-12-09 #220: Theta weight-space foundation modelの適用性評価(不採用)

ユーザー報告を受け、2026-12-08公開のTheta(Weight Space Labs)をcpu-llmのbase-cost削減・重み更新・copy-cache設計へ使えるか評価した。一次情報は公式announcement/GitHub/Hugging Face model card。

- 公式: https://weightspacelabs.ai/theta/
- code: https://github.com/weightspacelabs/theta
- model card: https://huggingface.co/weightspacelabs/theta-3B

観測した事実:

- Thetaはneural networkのweight自体をdata modalityとして学習するconditional VAEで、200M/1B/3B checkpointが公開されている。weight matrixを256 weight tokenへ切り、50k Hugging Faceモデル/約170B weight tokenでpretrainされている
- 主な用途はmodel embedding、weight reconstruction+latent refinement、latent space内optimization。CIFAR-10 CNNではAdamより2.8x少ないstepというlab-reported結果があるが、3 task geometric meanでは1.46x
- 公開tableのGPT-2(6 layers x 128, LM1B)ではnext-token lossがoriginal 4.75に対し、Theta-3B reconstruction 6.49、10 step refinement後でも5.75。visionでもViT-S/ImageNetはoriginal 79.4%に対しrefine後30.6%まで低下する例がある
- quickstartはCUDA前提で、最小でも200Mパラメータの外部modelを必要とする。対照的に現行cpu-llm採用checkpointは約0.6Mパラメータ/2.41MBで、Theta-200Mですらbase modelの300倍超
- 数値は現時点ではlab-reportedで、独立再現は未確認

判断: **現時点では不採用**。cpu-llmの設計要件はCPU実用・小param・copy/cache exactnessなので、reconstructionでnext-token lossが悪化するweight autoencoderをbase modelへ使う方向は要件と逆向き。latent optimizationのstep削減も、外部200M+modelとCUDA依存を追加するcostに見合わない。ただし概念上の参考にはなる: weightsをcompress/manipulate可能なdataとして扱う発想は、将来copy cache consolidationやcheckpoint lineage検索へ応用できるかもしれない。現時点ではwatch list扱いとし、独立再現・小型化・custom architecture再構成品質の改善が出るまで実装実験には入らない。

検証: 外部情報評価のみでrepo code/modelは変更していないためbenchmark再実行なし。既存採用系への影響はない。

## 2026-12-09 #221: standalone negative object eventのsurface memory(採用)

#211では`昨日映画を見なかった`をpositive event化しないようhonest non-writeへ落としたが、そのままでは「見なかった」という重要な経験/status情報自体を覚えられない。真のnegative semanticsは難しい一方、surfaceをpositive化せずそのまま保持するだけでも実用上の情報損失は防げるので、day精度のobject negativeに限定して最小対応した。

実装:

- `昨日映画を見なかった`/`昨日映画を見ませんでした`をnegative surfaceのままexperience indexへ保持: canonical topic/indexing/adjunct orderはpositive object eventと同じ
- `昨日母と映画を見なかった` -> `昨日映画を母と見なかった`、`昨日映画は見なかった` -> `昨日映画を見なかった`のようにcanonicalize
- topic query/casual query/time queryはnegative surfaceを返す: `76日前人形劇を見なかった` -> `76日前人形劇を見なかった。`
- negative assertionのrepeatは「複数回のnon-occurrence」ではないのでcountへ進めない。同一surfaceの再writeはemphasisとしてcount1のまま
- negative memoryはpositive occurrenceではないので、negative/count correctionの候補から除外し、誤ってdelete/retuneしない
- `見ません`はnon-past negativeなのでreject。past negativeは`なかった`/`ませんでした`だけ
- timeless/range/future/quantity/objectless negativeはreject: `映画を見なかった`/`先週映画を見なかった`/`明日映画を見ない`/`昨日たくさん映画を見なかった`/`昨日は特に何もしなかった`

検証: event suite **307/307**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 16ms、新規fact query 34ms、event write 14ms、event query 35ms、日本語61ms(瞬間値)でCPU実用性を維持。

判断: **採用**。これは真のnegative episodic semanticsではなく、negative surfaceをpositive化せず保持する最小実装。wrong positive memoryより遥かに安全で、queryもcopy cache経由でexactに返る。残るlimitationは、positive assertionとの矛盾をtruth conflictとして解決しないこと(explicit correctionなしにpositive/negativeが併存し得る)、explicit negative correctionがpositive削除のみでnegative statusへ置換しないこと、movement/intransitive/suru/wo-drop negativeは未対応なこと、`見ませんでした`/`なかった`の敬常体semantic duplicate統合は未対応なこと、range/habit/degree negativeは未対応なこと。

## 2026-12-09 #222: movement/intransitive/suru negative eventのsurface memory(採用)

#221でobject negative(`XをVなかった`)だけをsurface memory化したが、自然会話のnegative eventはmovement/intransitive/suruにも広がる。`昨日歯医者に行かなかった`、`昨日疲れなかった`、`昨日勉強しなかった`はpositive化せず残したい一方、negative scopeを変える副詞までpositive-oriented normalizerで落とすと意味が変わる。そこでpositive eventの構造regexをnegative surrogateへ再利用しつつ、scope/degree/frequency/manner modifierは保守的にrejectする最小実装を追加した。

実装:

- movement negative: `昨日歯医者に行かなかった`/`行きませんでした`をdestination topic、`昨日支店から帰らなかった`をsource topicでindex。companion/place canonical化もpositive movementと共通で、`歯医者に母と行かなかった`は`母と歯医者に行かなかった`へ寄せる
- intransitive negative: 既存seed lexiconのnegative/polite-negativeを対応付け、`昨日笑わなかった` -> topic`笑い`、`昨日起きませんでした` -> topic`起き`でindex
- suru negative: `昨日暗記しなかった`/`整理しませんでした`をactivity topicでindex
- exact negative-surface confirmationをmemory-guidedに受理: `市民プールに行かなかった？`、`笑わなかった？`、`暗記しなかった？`はstored negative surfaceと完全一致する場合だけtopicへ解決する。positive occurrenceの推論はしない
- negative scopeを変えるmodifierはraw inputでreject: quantity/degree(`少し/とても`等)、negative scope(`全然/あまり/特に/全く/ほとんど`)、partial scope(`全部/半分/一部`)、manner/aspect(`ちゃんと/やっと/もう一度`等)、frequency(`よく/いつも`等)。これらはunsupportedでもpositive/negativeいずれかへ倒すより安全
- repeatは#221と同じく複数non-occurrenceとしてcount化しない。negative/count correction候補からは除外される

検証: event suite **331/331**、correction suite **9/9**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 16ms、新規fact query 34ms、event write 15ms、event query 35ms、日本語wiki query 61ms(瞬間値)でCPU実用性を維持。

判断: **採用**。positive eventと同じ構造のnegative surfaceをwrong memory化せず保持できる。ただし真のnegative semanticsではなくsurface memoryである。残るlimitationは大きい: wo-drop negative(`コーヒー飲まなかった`)、negative敬常体semantic duplicate統合、positive/negative矛盾のconflict resolution、explicit negative correctionのnegative status化、movement/intransitive/suru negativeのcorrection/count、range/habit/degree/scope negative、adjunct-order違いのcasual negative確認は未対応。positive form queryでもnegative surfaceが証拠として返り得るが、それはpositive occurrenceの肯定ではない。

## 2026-12-09 #223: negative敬常体semantic duplicate統合とpolite negative修正(採用)

#222でnegative eventをmovement/intransitive/suruへ広げた結果、同じ非発生を`見なかった`/`見ませんでした`で二度書くとtopic/time queryへ両方表示されるようになった。positive eventでは#185/#198で敬常体semantic duplicateをdisplay-layer統合済みなので、negativeにも同じ非破壊統合を適用する。また調査中に、polite negative `ませんでした`内部の`で`をplace adjunctとして誤分割し、semantic groupingだけでなくadjunct付きpolite negative correctionも壊れていた既存bugを見つけたため同時修正した。

実装:

- negative敬常体action照合を追加。ichidan/suru系は`見なかった`↔`見ませんでした`のように同じstem、godanはpolite stemの最後をa-rowへ写して`飲みませんでした`↔`飲まなかった`、`行きませんでした`↔`行かなかった`を照合
- object/movement/intransitive/suru negativeをsemantic event action分解へ追加し、同一topic/date/adjunct/particleならdisplay-layerで最新surfaceだけ返す。indexは非破壊
- movement semantic分解をsource particle`から`にも拡張し、negativeだけでなくpositive source movement(`倉庫から帰った/帰りました`)の敬常体duplicateも統合
- `split_event_adjunct`で`ませんでした`をauxiliaryとして保護し、`見ませんで`をfake place adjunctへ誤分割しないように修正。これにより`いや、昨日母と舞台を見ませんでした`のpolite negative correctionも正しくpositive eventを削除できることをe2e追加確認
- positiveとnegativeは照合しない。`見た`↔`見ませんでした`は別主張なのでmergeしない

検証: event suite **356/356**、correction suite **12/12**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 18ms、新規fact query 33ms、event write 14ms、event query 34ms、日本語wiki query 70ms(瞬間値)でCPU実用性を維持。

判断: **採用**。negative duplicateの表示ノイズをindex非破壊で減らし、adjunct付きpolite negative correctionの実bugも修正できた。残るlimitationは、negative cross-register casual confirmation(`見ませんでした`記憶への`見なかった？`)がexact surface中心で弱いこと、explicit negative correctionがnegative statusを書かずpositive削除だけなこと、positive/negative矛盾のconflict resolution、wo-drop negative、range/habit/scope negativeは未対応なこと。

## 2026-12-09 #224: negative casual confirmationのcross-register照合(採用)

#223でnegative敬常体をdisplay-layer統合しても、retrieval側はstored surfaceとの完全一致中心だった。例えば`82日前起きませんでした`を記憶していても、自然な`起きなかった？`ではmovement/intransitive/suru negativeのtopicを引けなかった。positive experience queryがtopic-levelなのに合わせ、negative confirmationもcross-registerで解決する。

実装:

- negative questionをterminal punctuationだけ落とし、timelessなら artificial `昨日` frameを前置して既存negative write parserでcanonicalize。time付きquestion(`82日前起きなかった？`)はframeを足さずexplicit timeとして扱う
- query eventとstored negative eventをsemantic action分解し、negative敬常体照合で比較。`起きなかった？`は`起きませんでした`、`困りませんでした？`は`困らなかった`をtopic retrievalできる
- movementの`に/へ/から`はaction keyに残し、`図書館へ行かなかった？`を`図書館に行きませんでした`へ誤照合しない
- explicit time付きならstored eventの絶対dateと一致する場合だけ返す。`82日前`と`83日前`は混線させない
- explicit adjunct付きならcanonical adjunct一致を要求する。adjunct-less queryはpositive experience queryと同じくtopic-levelなので、adjunct付きeventを広めに返し得る
- object negativeは従来のobject casual segmentationが既に広いため、主な改善対象はmovement/intransitive/suru negative

検証: event suite **370/370**、correction suite **12/12**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 13ms、新規fact query 21ms、event write 8ms、event query 23ms、日本語wiki query 47ms(瞬間値)でCPU実用性を維持。

判断: **採用**。negative memoryを自然な敬常体confirmationで使えるようになり、particle/time/adjunctの明確な不一致は混線しない。残るlimitationは、object casual query自体がtopic-levelで粗くpositive form queryにもnegative surfaceを返し得ること、object-form suru(`仕事をしなかった`)とparticle-less suru(`仕事しなかった`)のframe duplicateは未統合なこと、positive/negative矛盾のconflict resolution、wo-drop negative、range/habit/scope negativeは未対応なこと。

## 2026-12-09 #225: wo-drop negative eventのcanonical object negative化(採用)

positiveでは対応済みのcasual wo-drop(`コーヒー飲んだ`)がnegativeでは未対応で、`コーヒー飲まなかった`がhonest unknownのままだった。negativeもpositiveと同じくcanonicalな`を`形surfaceへ寄せ、既存のnegative retrieval/semantic duplicate/cross-register confirmationを再利用する。

実装:

- closed wo-drop lexiconのpositive敬体/常体pairからnegative敬常体を派生。`飲まなかった`↔`飲んだ`、`飲みませんでした`↔`飲みました`、`作らなかった`↔`作った`をcover
- ichidan/suru風 noun verb/godanを区別し、`確認しなかった`/`予約しませんでした`と`渡さなかった`を分ける。`確認`や`予約`だけのobjectless suru negativeは従来通りparticle-less suruとして扱い、wo-drop object(`レポート確認しなかった`)だけcanonical object negative化する
- `昨日番茶は飲まなかった`のtopical `は`はobject negativeと同じくcanonical `を`へ寄せる
- quantity/degree、future/range/timeless、不明動詞は従来通りreject
- negative scope粒子は意味を変えるのでreject: `だけ/のみ/こそ/すら/さえ/しか`、additive `も`。`もも`/`いも`はlexical endingとして誤rejectしないが、`ももも食べなかった`のようなadditive形はreject
- これに伴い、explicit object negativeでも`番茶だけは/だけを飲まなかった`をbare objectへ誤canonicalizeしないようscope guardを追加

例: `91日前番茶飲まなかった`→`91日前番茶を飲まなかった`、`92日前乗車券買いませんでした`→`92日前乗車券を買いませんでした`。casual confirmationは#224のcross-register照合で`番茶飲みませんでした？`↔`番茶を飲まなかった`が通る。

検証: event suite **388/388**、correction suite **12/12**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 12ms、新規fact query 19ms、event write 16ms、event query 20ms、日本語wiki query 40ms(瞬間値)でCPU実用性を維持。

判断: **採用**。主要なcasual negative transitiveのgapをclosed lexiconで埋めつつ、scope/quantityの誤記憶は増やさない。残るlimitationは、closed lexicon外のwo-drop verbはhonest unknownのまま、`も`で終わる稀な固有名词はadditive ambiguityでrejectされ得ること、scope negativeそのものの意味表現は未対応なこと、negative correction/countとpositive/negative conflict resolutionは残ること。

## 2026-12-09 #226: negative correctionのnegative surface保持(採用)

#223時点では`いや、昨日母と舞台を見ませんでした`がpositive eventを削除するだけで、negative assertion自体はindexへ残らなかった。しかしexplicit negative correctionは単なる取消しではなく「そのeventは起きなかった」という明示発話なので、対応するpositive memoryを消したうえでnegative surface memoryとして保持する方が retrieval 一貫する。

実装:

- correction prefix除去後の文を通常のnegative write parserへ通し、exact day-precision negative eventならnegative event化。object/wo-drop/movement/intransitive/suruをcover
- negative eventと同じtopic/dateのpositive eventをtype-awareに照合して削除。object/intransitiveは既存のstem先頭照合、suruはframe一致、movementは`に/へ/から` particle一致を要求。explicit adjunctは既存correction同様に末端一致、date不一致・action不一致・particle不一致・ambiguous candidateはmutationしない
- 削除後にnegative eventを`write_experience_event`へ書く。例: `昨日舞台を母と見た`+`いや、昨日母と舞台を見ませんでした`→positive削除+`昨日舞台を母と見ませんでした`保持。`番茶飲んだ`+`いや、番茶飲まなかった`や`歯医者に行った`+`行きませんでした`、`笑った`+`笑わなかった`、`暗記した`+`暗記しなかった`も同様
- quantity/scopeを含みnegative write parserがrejectするcorrection(`たくさん...なかった`)は、従来通りpositive削除だけに留める。unsupported negativeをsurface化しない
- timeless negative correctionやcompound replacement/count correctionの既存経路は変更しない

検証: event suite **388/388**、correction suite **31/31**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 11ms、新規fact query 31ms、event write 8ms、event query 22ms、日本語wiki query 44ms(瞬間値)でCPU実用性を維持。

判断: **採用**。explicit correctionの因果関係が限られるため、独立発話のpositive/negative矛盾より安全にnegative memoryを活用できる。残るlimitationは、これがtruth/status semanticsではなくsurface memoryなこと、独立に書かれたpositive/negative矛盾のconflict resolutionは無いこと、quantity/scope negative correctionはnegative surfaceを残さないこと、timeless/bare negative correctionは依然限定的なこと。

## 2026-12-09 #227: exact polarity衝突のrecency解消(採用)

#226でexplicit correctionはnegative surfaceを残せるようになったが、correction markerの無い独立発話では`昨日映画を見た`と`昨日映画を見なかった`が併存した。同一frameのpositive/negativeは両立し得ないので、exactな衝突だけは後から書いたsurfaceを最新の訂正とみなして優先する。

実装:

- write時に同じtopicの既存eventを調べ、positive/negative polarityが反対で、対象絶対dateが重なり、canonical adjunctが厳密一致し、action type/frameが対応する場合だけ競合解消する
- object/wo-drop/movement/intransitive/suruをcover。movementは`に/へ/から` particle一致が必要。敬常体やgodan活用差はcross-registerで照合する
- polarityはどちら向きでもrecency優先: positive→negativeならnegativeだけ残り、negative→positiveならpositiveだけ残る
- multi-date positiveは衝突dateだけ削除し、他dateのpositive occurrenceを残す。`昨日`と`2日前`のようにsurface time語が違ってもwrite-time絶対dateが同じなら衝突判定する
- broad/narrow adjunctは真理値意味論が必要なので対象外。例えば`母と音楽祭を見た`と`音楽祭を見なかった`は現時点では併存させる。`に行った`と`へ行かなかった`もparticle不一致として併存。compound multi-topic event、future/range eventもauto-resolveしない

例: `99日前絵葉書を書きました`→`99日前絵葉書を書かなかった`でpositiveが消えnegativeだけ残る。逆に`100日前写真を撮らなかった`→`100日前写真を撮った`ではpositiveだけ残る。

検証: event suite **405/405**、correction suite **31/31**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 14ms、新規fact query 22ms、event write 18ms、event query 25ms、日本語wiki query 44ms(瞬間値)でCPU実用性を維持。

判断: **採用**。厳密に両立しないframeだけに限定すれば、latest writeを訂正とみなすrecency解消はsurface memoryでも安全側に働く。残るlimitationは、broad/narrow adjunctやsubject/companionshipを含む包含関係の真理値解釈、quantity/scope negative、range/habit negative、compound multi-topic eventのconflictは未解決なこと。action照合は既存correction同様にstem先頭ベースのheuristicなので、同頭の異動詞まで完全には区別しない。

## 2026-12-09 #228: adjunct subset polarity衝突のrecency解消(採用)

#227はcanonical adjunct完全一致だけを解消し、`母と音楽祭を見た`→`音楽祭を見なかった`のような自然なbroad negative correctionを併存させていた。しかしcompanion/place adjunctはeventの連言的な制約なので、negative側の制約がpositive側へ含まれるなら、そのpositive occurrenceはnegative assertionと両立しない。

実装:

- canonical adjunctを`彼が`/`母と`/`県立ホールで`のようなcomponentへ分解し、subjectと制約を分ける。subjectは明示なら完全一致、省略同士は従来通りuserイベントとして同一扱い
- negative adjunctの非subject制約がpositive adjunctの制約集合へ含まれる場合だけpolarity衝突とみなす。完全一致はこの特殊形
- これで`母と見た`+無adjunct`見なかった`、`彼が母と見た`+`彼が見なかった`、`母と県立ホールで見た`+`県立ホールで見なかった`をrecency解消できる
- negativeの方が狭い例(`見た`+`母と見なかった`)、subject不一致(`彼が見た`+subjectless`見なかった`)、particle/action/date不一致は併存または無変化のまま
- multi-date処理、movement particle一致、敬常体照合など#227の枠組みはそのまま再利用

例: `103日前母と音楽祭を見た`→`103日前音楽祭を見なかった`ではnegativeだけ残る。一方、`107日前彼が映画祭を見た`→subjectless negativeは別subjectなので併存する。

検証: event suite **412/412**、correction suite **31/31**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 12ms、新規fact query 23ms、event write 8ms、event query 24ms、日本語wiki query 46ms(瞬間値)でCPU実用性を維持。

判断: **採用**。adjunctを連言制約として扱う範囲ではtruth-statusなしでも矛盾しない限定推論になる。残るlimitationは、day内の別occurrenceや-aspect/scopeが絡む否定、quantity negative、range/habit negative、compound multi-topic event、adjunct component自体の語内particle ambiguity。例外的に`にわとり舎で`のような語内particleは分割が近似になる。

## 2026-12-09 #229: timeless negative correctionのtarget date継承(採用)

#226-#228でexplicit negative correctionとpolarity衝突は改善したが、自然な`いや、映画を見なかった`はtimelessなためpositive candidateすら見つからず、削除もnegative surface保持もできなかった。timeless correctionは直前に述べたeventへの訂正なので、target eventの絶対dateだけを継承する。

実装:

- correction本文にtime語が無い場合だけ、人工的に`昨日`を前置してobject/wo-drop/movement/intransitive/suru negative構造をparseする
- negative frameに対応するpositive candidateをdate無視で検索し、semantic重複を除いて一意な場合だけ採用。target eventの絶対dateが複数ある場合はoccurrence参照が必要なのでmutationしない
- target dateを現在基準の`昨日/N日前/今日`へ変換してcorrection本文へ前置し、通常のnegative write parserへ通す。これでnegative surfaceのregister/adjunct/actionを入力通り保持する
- broad negativeはbroadなまま保持し、narrow negativeやparticle/action/subject不一致は既存correction同様にrejectする

例: `8日前絵本を読みました`→`いや、絵本を読みませんでした`で`8日前絵本を読みませんでした`だけ残る。wo-drop`切符買わなかった`、movement`医院に行きませんでした`、intransitive`泣かなかった`、suru`整理しなかった`も同様。`14日前`と`15日前`に同名eventがある場合は曖昧なのでmutationしない。

検証: event suite **412/412**、correction suite **51/51**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 12ms、新規fact query 25ms、event write 9ms、event query 27ms、日本語wiki query 51ms(瞬間値)でCPU実用性を維持。

判断: **採用**。timeless correctionのdateだけを一意targetから継承し、複数dateでは止めるため安全側。残るlimitationは、`いや、見なかった`のようなtopic/destinationを省いたbare negative correction、複数dateや複数adjunct候補がある場合のoccurrence/discourse参照、quantity/scope negative semantics。bare action補完はdiscourse stateのsingle-dialogue global問題と直結するため未対応。

## 2026-12-09 #230: bare negative correctionの直前event参照(採用)

#229で`いや、映画を見なかった`は対応したが、自然会話ではさらに短い`いや、見なかった`が多い。これはtopic/destinationも省略したanaphoric correctionなので、直前event参照がある場合だけ最小限に解釈する。

実装:

- correction本文がnegative actionだけの場合、`DISCOURSE_LAST_EVENT`/直前writeのpositive eventをtargetにする
- object/wo-drop、movement、intransitiveを対象にし、入力negative actionとtarget positive actionがcorrection照合する場合だけ採用。bare`しなかった`は対象外
- target dateはdiscourse上の参照dateを使い、現在基準のtime語へ変換。negative surfaceはbroad correctionなのでcompanion/place adjunctは引き継がない
- explicit subject付きtarget、negative/future/compound target、action/particle不一致はreject。movement particleはtargetから保持する
- あわせて`泳がなかった`が`泳が`をfake adjunctへ分割していたbugを修正。`なかった`も`ませんでした`と同様にnegative auxiliaryとして保護する

例: `16日前小説を読んだ`→`いや、読まなかった`で`16日前小説を読まなかった`だけ残る。`17日前商店に行った`→`いや、行かなかった`、`18日前泳いだ`→`いや、泳がなかった`も同様。`彼が漫画を読んだ`へのsubjectless bare negativeは別subject ambiguityなので無変化。

検証: event suite **412/412**、correction suite **67/67**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 12ms、新規fact query 25ms、event write 9ms、event query 26ms、日本語wiki query 57ms(瞬間値)でCPU実用性を維持。

判断: **採用**。action一致とtarget制約がある範囲では実用的なdiscourse correctionになる。残るlimitationは、bare suru(`しなかった`)、explicit subjectのanaphoric継承、複数独立会話を1 serverへmultiplexした場合の誤参照、quantity/scope negative semantics。discourse stateは依然single-dialogue global。

## 2026-12-09 #231: negative memoryへのpositive inverse correction(採用)

自然会話probeで、`昨日映画を見なかった`へ`いや、映画を見た`/`いや、見た`と訂正してもnegative memoryが残り、fallbackのunknown応答になる実bugを確認した。negative correctionだけでなく逆向きのretractionも必要。

実装:

- explicit time付きpositive correctionは同じdateのnegative candidateを探し、negative削除後にpositive surfaceを書く
- timeless positive correctionはpositive構造を直接parseし、date無視で一意なnegative targetを探す。targetの絶対dateが1件だけの場合、そのdateを現在基準のtime語へ変換してpositive surfaceを保持する
- bare positive correction(`いや、見た`/`行った`/`泳いだ`)は直前negative eventを参照し、object/wo-drop相当のobject frame、movement、intransitiveに限定する。movement particleは保持し、bare positiveはbroad replacementなのでcompanion/place adjunctは引き継がない。bare`した/しました`は曖昧なのでreject
- inverse correctionのadjunctはretraction semanticsで扱う。subjectは一致必須。positiveが新しいcompanion/place制約を持たなければnarrow negative全体を撤回でき、新制約がある場合はnegative制約をcoverする場合だけ採用。`父と`への付け替えのようなadjunct mismatchはreject
- suruは`いや、暗記した`のようにtopic付きで対応。explicit subject付きnegativeへのsubjectless bare positive、negative/future/compound target、time/action/particle不一致、複数dateの曖昧targetはreject

例: `24日前版画を見なかった`→`いや、見た`で`24日前版画を見た`だけ残る。`32日前母と絵画を見なかった`→`いや、絵画を見た`でもnarrow negativeを撤回してpositiveを保持する。`33日前母と彫刻を見なかった`→`いや、父と彫刻を見た`はadjunct mismatchなので無変化。

検証: event suite **412/412**、correction suite **98/98**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはwarm fact 12ms、新規fact query 32ms、event write 8ms、event query 22ms、日本語wiki query 45ms(瞬間値)でCPU実用性を維持。

判断: **採用**。negative/positive両方向の最小retractionが揃い、correction後のstale negativeを防げる。残るlimitationは、action照合のstem先頭heuristic、複数date/occurrence参照、explicit subjectのbare anaphora、quantity/scope negative、object/particle-less suru cross-frame correction、複数独立会話multiplex時のdiscourse誤参照。

## 2026-12-09 #232: object/particle-less suru cross-frame correction(採用)

`暗記をしなかった`と`暗記しなかった`はsemantic duplicateとして同じframeへ分解できていたが、correction/conflict照合はobject branchが先に失敗するため、`暗記をしなかった`↔`暗記した`や`暗記しなかった`↔`暗記をした`のcross-frame correctionが通らなかった。

実装:

- object形`topicをした/しなかった`とparticle-less suru`topicした/しなかった`を、correction照合では同じsuru frameとして扱う
- negative object形なのにpositive object形が無い場合はobject照合で即失败せず、suru/intransitive/movement側のframe照合へfall throughする
- suru positive側は従来通り`した/しました`だけを受理し、action/adjunct/date/particleの既存guardを維持する

例: `34日前復習をしなかった`→`いや、復習した`でpositive objectlessへ置き換わる。`35日前演習しなかった`→`いや、演習をした`でpositive object形へ置き換わる。逆に`36日前勉強した`→`いや、勉強をしなかった`でもnegative object形を保持する。

検証: event suite **412/412**、correction suite **107/107**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。production e2eはevent write 8ms、event query 24ms、日本語wiki query 85ms(瞬間値・連続benchmark後の高め)でCPU実用性を維持。

判断: **採用**。semantic duplicateと同じframe解釈をcorrection/conflictへ寄せただけで、対象はsuru動詞`した/しなかった`系に限定される。残るlimitationは、`話した`のようなsuru/intransitive ambiguity自体、action照合のstem先頭heuristic、quantity/scope negative semantics。

## 2026-12-09 #233: bare suru correctionの直前event参照(採用)

#230/#231では`いや、見なかった`/`いや、見た`は直前event参照で解決できたが、bare suruの`いや、しなかった`/`いや、した`はaction語がtopicを含まず曖昧なためrejectしていた。ただしdiscourse targetがすでにsuru eventなら、target frameが`し`の意味を一意に限定するため同じ discrimination ruleで解釈できる。

実装:

- bare negative `いや、しなかった/しませんでした`は、直前targetがpositiveなsuru eventの場合だけ受理する
- bare positive `いや、した/しました`は、直前targetがnegativeなsuru eventの場合だけ受理する
- object形`topicをした/しなかった`とparticle-less suru`topicした/しなかった`の両方で、targetと同じsurface frameを保持してnegative/positive eventを作る
- explicit subject付きtarget、negative/positive polarityが合わないtarget、future/compound target、非suru targetは従来通りreject。bare suruでもcompanion/place adjunctは引き継がないbroad correction扱い

例: `37日前音読した`→`いや、しなかった`で`37日前音読しなかった`だけ残る。`38日前筆写をした`→`いや、しませんでした`ではobject形`38日前筆写をしませんでした`を保持する。逆に`39日前製図しなかった`→`いや、した`、`40日前翻訳をしなかった`→`いや、しました`でもnegativeを撤回してtarget frameのpositiveを保持する。

検証: event suite **412/412**、correction suite **119/119**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser-only変更でgeneration pathは不変。

判断: **採用**。直前eventがsuru frameと分かる場合だけなので、独立した`しなかった`を無秩序にobject/eventへ結びつける既存の曖昧さは増えない。残るlimitationは、explicit subjectのanaphoric継承、複数date/occurrence参照、suru/intransitive ambiguity、複数独立会話を1 serverへmultiplexした場合のdiscourse誤参照。

## 2026-12-09 #234: explicit subjectのbare correction anaphora(採用)

#230-#233ではexplicit subject付きeventへのbare correctionをrejectしていたが、`彼が漫画を読んだ`→`いや、読まなかった`では日本語のzero anaphoraは通常同じsubjectを指す。subjectだけを継承すれば、companion/place adjunctを無条件に引き継ぐより狭く安全に解釈できる。

実装:

- bare negative/positive correctionで、target eventのexplicit subject(`彼が`等)だけをcorrection surfaceへ継承する
- object形は`topicをsubject action`、movementは`subject destination particle action`、particle-less suruは`subject topic action`、object形suruは`topicをsubject action`のcanonical frameで保持する
- companion/placeなどsubject以外のadjunctは従来通り引き継がない。#233のbare suruでもこの挙動へ揃えた
- explicit subjectを持たないintransitive eventは現parserが表現できないため対象外。action/particle/date/compound/futureの既存guardは変更しない
- positive bare correctionが`読んだ`/`泳いだ`のようなvoiced godan pastを受理できなかった問題も修正。受理形は`んだ/いだ`に限定し、任意の`だ`終わり語は増やさない

例: `20日前彼が漫画を読んだ`→`いや、読まなかった`で`20日前漫画を彼が読まなかった`だけ残る。`41日前彼が市民病院に行った`→`いや、行かなかった`ではmovement frameのsubjectを保持する。`30日前彼が劇画を読まなかった`→`いや、読んだ`ではnegativeを撤回して`30日前劇画を彼が読んだ`を保持する。`彼が暗算した`/`彼が解析をした`へのbare suru correctionも同様。

検証: event suite **412/412**、correction suite **130/130**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser-only変更でgeneration pathは不変。

判断: **採用**。subjectを落とすと別subject eventへ意味が変わるため、zero anaphora targetがexplicit subjectを持つ場合はsubject継承が必要。残るlimitationは、zero anaphoraが常に同subjectとは限らない語用論的曖昧さ、複数date/occurrence参照、suru/intransitive ambiguity、複数独立会話multiplex時のdiscourse誤参照。explicit subject付きintransitive event自体は未表現。

## 2026-12-09 #235: Pixel/HyperPixel系architectureの外部評価(保留)

ユーザー提示のPixel-LLM関連postを評価。画像中の約298万tok/sという数値は学習throughputで、CPU推論速度や生成品質を直接示すものではない。元になった[summer110622/Pixel](https://github.com/Summer110622/Pixel)はUTF-8 byteをRGB tripletへ詰めるtokenizer-free研究だが、repo自身のsmall controlled comparisonではRGB triplet予測のexact suffixが21.4%、next byte/BPEが100%で、単純なpixel化は精度上の利点を示していない。

一方で[Negix/Foveated-HyperPixel-300M-Base](https://huggingface.co/Negix/Foveated-HyperPixel-300M-Base)は単純なRGB化ではなく、lossless micro-glyph CNN、4 tokenを1 patchへ圧縮するPixel-U-Net、MoD、auxiliary JEPA、foveated optical memoryの複合architectureである。17.83B Japanese tokensを1x B200で約4.5時間学習したという報告は training throughput としては強いが、これはGPU学習性能でありcpu-llmの主目的であるCPU推論実用性とは別問題。公開benchmarkもJCommonsenseQAではQwen2.5-0.5Bを上回る一方、JSQuAD F1とWiki BPBでは劣後し、品質面でも一方向的な勝利ではない。また推奨推論ではaccuracy優先でdense full trunkを使うため、sparse routingの速度利がそのまま推論へ出るわけでもない。

cpu-llmとの関係:

- copy-cacheはtoken id境界のexact chainが核心なので、token列を連続patchへ圧縮すると既存copy/write/reconsolidation機構と直接は整合しない
- 有用なのはpixel化そのものより、patch圧縮による系列長削減、MoD的な条件付き計算、foveated memoryの「粗いindex→必要部分だけzoom」という設計要素
- ただしpersistent index + copy cache reconsolidationは既にfoveated memoryに概念的に近い階層memoryなので、新規性は主にbase model側の計算量削減にある

判断: **保留**。現行cpu-llmへpixel token化を直接導入する根拠はない。試すならpixel化ではなく、token interfaceとcopy-cacheを保ったままtrunk内部だけ複数tokenをpatch圧縮する別prototypeとして、documented recipe・同等以下params・全benchmark無退行・CPU推論改善を採用条件にする。GPU学習が必要なため優先度は現行parser/memory frontierより低い。code/model変更なし。

## 2026-12-09 #236: date-qualified bare delete correction(採用)

#229以降のtimeless correctionは複数dateを曖昧stopにしていたが、自然会話では`いや、3日前のは嘘`や`いや、3日前の映画は嘘`のように、訂正したいoccurrence dateを明示できる。これはtimeless correctionへdateを推測させるのではなく、ユーザーが明示したdateだけを選ぶので安全側に実装できる。

実装:

- topic明示形`いや、3日前の映画は嘘`を追加。そのtopicのeventのうち、指定time語の絶対dateを含むeventがちょうど1件の場合だけ削除する
- topic省略形`いや、3日前のは嘘`は、直前discourse targetのtopicだけを使い、同じ一意date candidate規則で削除する
- 対象はday precisionのtime語に限定し、週/月などrange timeや、同じdateに複数candidateがある場合はreject。`違う/違います`も`嘘`と同じcorrectionとして扱う
- 削除自体は既存のdate-aware `delete_experience_event`へ渡すため、同一eventが複数dateを持つ場合は対象dateだけを削る

例: `5日前落語を見た`と`3日前落語を見た`がある状態で`いや、3日前の落語は嘘`とすると、queryは`5日前落語を見た。`だけを返す。`6日前講演を聞いた`と`4日前講演を聞いた`の直後なら`いや、6日前のは嘘`でもtopic省略を解決し、`4日前講演を聞いた。`だけ残る。存在しない`2日前の講演`へのcorrectionは無変化。

検証: event suite **412/412**、correction suite **137/137**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser-only変更でgeneration pathは不変。

判断: **採用**。複数dateを推測しないで、明示dateと一意candidateがある場合だけmutationするため既存の保守性を保てる。残るlimitationは、`3日前は見なかった`のようなdate-only polarity correction、`最後の2件`や複数occurrence参照、同一dateのsemantic duplicate群、range timeのoccurrence指定、複数独立会話multiplex時のdiscourse誤参照。

## 2026-12-09 #237: date-qualified polarity correction(採用)

#236で明示date付きdelete correctionを扱えるようにしたが、自然会話では削除だけでなく`いや、3日前は見なかった`や`いや、3日前の映画は見なかった`のように、特定dateのpolarityそのものを訂正する。既存bare correctionは直近参照eventだけを対象にするため、古いdateやtopicを明示した訂正には使えなかった。

実装:

- topic明示形`いや、3日前の映画は見なかった` / positive inverse `いや、4日前の製図はした`を追加
- topic省略形`いや、3日前は見なかった` / `いや、4日前はした`は直前discourse targetまたは直近writeのtopicだけを使う
- `#236`と同じく、指定time語の絶対dateを含むeventがtopic内でちょうど1件の場合だけ対象化し、既存bare negative/positive correctionへexplicit targetとして渡す。action mismatch、複数candidate、range time、欠損dateはreject
- date-only形はraw correction textに`は`がある場合だけ受理する。`normalize_event_text`はtime後の`は`を落とすため、normalized textだけだと`3日前は見なかった`とwo-drop correction`3日前番茶飲まなかった`を区別できない。実際にnormalized textへ広げる試行では`番茶飲まなかった`をdate-only actionと誤認して既存correctionを壊したため、raw textのexplicit `は`を必須にした

例: `8日前速読をした`と`6日前速読をした`がある状態で`いや、6日前はしなかった`とすると、6日前だけ`速読をしなかった`へ変わり8日前は残る。`8日前速記しなかった`と`6日前速記しなかった`への`いや、6日前はした`は、6日前だけpositiveへ置換する。topic明示でも同様に`3日前の筆記はしました`/`3日前の精読はしなかった`を扱える。同じdateに`速読をした`と`速読を母とした`がある場合は一意でないため無変化。

検証: correction suite **150/150**、event suite **412/412**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser-only変更でgeneration pathは不変。

判断: **採用**。bare correctionの既存frame推論を再利用し、date/topic明示がある場合だけexplicit targetへ差し替える小さい変更で済む。残るlimitationは、`3日前見なかった`のような`は`なしdate-only形(wo-drop correctionとstructural ambiguity)、`最後の2件`や複数occurrence参照、同一dateのsemantic duplicate群、range timeのoccurrence指定、複数独立会話multiplex時のdiscourse誤参照。

## 2026-12-09 #238: 複数event参照のbare delete correction(採用)

`最後のは嘘`は単一eventだけを削除できるが、回答に複数eventが並んだ後の`いや、最後の2件は嘘`は扱えなかった。ここで単にtopicやtime範囲から推測すると、subject-filtered queryやunknown queryをまたいだstale参照で破壊的な誤削除になりうる。そこで回答対象event列そのものをdiscourse stateとして保持する最小限の発話単位履歴を追加した。

実装:

- topic query / time queryが成功したとき、subject filter適用後のevent列を`DISCOURSE_LAST_EVENTS`へ保存する。unknown event/time queryではこの列だけを空にし、multi-deleteのstale参照を防ぐ
- `いや、最後の2件は嘘` / `違う` / `違います`を追加。直近参照列の末尾N件だけを対象にし、N件未満しかない場合はreject
- 各eventの削除は既存date-aware deletionを使う。time queryではそのtimeの絶対date、topic queryではeventの最新dateだけを削る。range timeや対象date不明はreject
- event write後は参照列をその1件へresetし、full deleteされたeventは参照列からも除く。write連続だけで暗黙の複数件参照が育たないようにし、基本的には直前回答へ anchored な訂正だけを許す

例: `5日前/3日前/2日前朗読をした`の後に`朗読の経験は？`へ`いや、最後の2件は嘘`とすると、最新2件だけ消えて`5日前朗読をした。`が残る。`2020年1月2日彼は何をした？`の後ならsubject-filter済みの`素描`と`色彩`だけが消え、同じ日の`プラネタリウム`は残る。残1件の状態で`最後の2件は嘘`としても無変化。

検証: correction suite **158/158**、event suite **412/412**、count correction suite **18/18**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/server-state変更でgeneration pathは不変。

判断: **採用**。subject filter後の実回答参照列を保存するため、time/topic範囲から推測するより安全。残るlimitationは、圧縮表示で複数eventが1行へmergeされた場合の「件」とindex entryのずれ、同じcanonical eventの複数occurrenceを`回`単位で選ぶ表現、range timeのoccurrence指定、`直近2件`や`2つ`などの表記揺れ、複数独立会話multiplex時のglobal discourse誤参照。

## 2026-12-09 #239: movement destinationのcount correction(採用)

object eventでは`いや、昨日映画を見たのは2回だけ`と回数訂正できるが、movement destinationでは`いや、3日前歯医者に行ったのは2回だけ`がparseできなかった。#200でobject+複合移動動詞(`音楽会を聴きに行った`)は対応済みだが、単純な`図書館に行った`系はobject構文を前提するcount regex/candidate検索から外れていた。

実装:

- `いや、9日前図書館に行ったのは2回だけ`と`...のは1回分違う`を追加。`に/へ`をaction keyへ含めて照合し、`行きました/行った`の敬常体は既存surface matchで扱う
- explicit subject付きは`いや、7日前彼が博物館に行ったのは2回だけ`を受理。subject不一致だけでなく、subjectless inputがexplicit third-person eventへ誤って適用されることもrejectする。object count correctionよりstrictだが、回数上書きは破壊的なので安全側
- companion/place adjunct付きmovement count、range time、quantity/degree付きは未対応のままreject
- movement count表示を`3日前歯医者に行った（2回）`ではなく`3日前歯医者に2回行った`へcanonicalize。subject付きも`7日前彼が博物館に2回行った`となる

例: `9日前図書館に行った`へ`いや、9日前図書館に行ったのは2回だけ`とするとcache clear後も`9日前図書館に2回行った。`、続けて`1回分違う`で`9日前図書館に行った。`へ戻る。`7日前彼が博物館に行った`はsubject付きcorrectionでのみ2回化でき、subjectless correctionは無変化。

検証: count correction suite **27/27**、correction suite **158/158**、event suite **412/412**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/canonical rendering変更でbase generation pathは不変。

判断: **採用**。単純movement destinationの回数訂正という狭い缺口を、既存date-aware count mutationとsemantic duplicate collapseへ乗せて埋められる。残るlimitationは、companion/place adjunct付きmovement count、`から`移動、range time count、quantity/degree意味論、真のmorphology解析なしのaction照合。

## 2026-12-09 #240: adjunct/source付きmovement count correction(採用)

#239は単純なsubject付き/無しmovementだけで、`友達と水族館に行った`や`駅で美術館に行った`のようにwrite parserではcanonical adjunctとして保存できるeventを、count correction入力に書けなかった。また`東京から帰った`のsource movementはparticle照合が`に/へ`限定で、`たくさん...行った`のようなquantity/degree eventをexact occurrence扱いで回数上書きできてしまった。

実装:

- movement count correction/reduction regexをwrite parserと同じleading adjunct canonical order(subject→companion→place)へ拡張。`いや、8日前友達と水族館に行ったのは2回だけ`、`いや、6日前駅で美術館に行ったのは2回だけ`を受理し、adjunct不一致はreject
- `から` source movementもcount correction対象へ追加。`5日前東京から帰った`→`5日前東京から2回帰った`と表示する
- quantity/degree付きmovement eventはexact occurrence数を表さないため、count correction candidateから除外。`たくさん動物園に行った`へ`動物園に行ったのは2回だけ`としても無変化

例: `8日前友達と水族館に行った`へ`いや、8日前友達と水族館に行ったのは2回だけ`とするとcache clear後も`8日前友達と水族館に2回行った。`。`いや、8日前駅で水族館に行ったのは2回だけ`のようなadjunct不一致はreject。`5日前東京から帰った`も同様に2回化できる。

検証: count correction suite **42/42**、correction suite **158/158**、event suite **412/412**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/canonical rendering変更でbase generation pathは不変。

判断: **採用**。既にwrite側でcanonical化しているadjunctをcorrection側でも同じ語順で参照できるようにする最小拡張で、quantity/degree eventの誤上書きも防げる。残るlimitationは、late companion surface(`水族館に友達と行った`)のままのcount correction、range time count、quantity/degreeの意味論的な回数変換、複数companion、真のmorphology解析なしのaction照合。

## 2026-12-09 #241: late companion surfaceのmovement count correction(採用)

write parserは`水族館に友達と行った`をcanonicalな`友達と水族館に行った`へ正規化できるが、#240までのcount correctionはcanonical leading companionでしか参照できなかった。ユーザーが元の発話語順をそのまま訂正へ使うとparseできず、記憶はあるのに訂正だけ無視された。

実装:

- `水族館に友達と行ったのは2回だけ`/`...のは1回分違う`のlate companion surfaceを追加。subject/place adjunctと`から` sourceも同じregex構成で扱う
- correction入力はcanonical eventと同じsubject→companion→place順へ組み直して照合。companion不一致はreject
- correction/reduction/late variantの共通処理を`movement_count_parse_result`へ集約。適用条件は変えず、入力surface coverageだけ増やす

例: `9日前植物園に友達と行った`は`9日前友達と植物園に行った`へcanonical化される。`いや、9日前植物園に友達と行ったのは2回だけ`でcache clear後も`9日前友達と植物園に2回行った。`。`いや、9日前植物園に母と行ったのは2回だけ`はcompanion不一致で無変化。`6日前駅で科学館に友達と行った`の2回記録はlate surfaceのまま`1回分違う`で`6日前友達と駅で科学館に行った。`へ戻る。

検証: count correction suite **49/49**、correction suite **158/158**、event suite **412/412**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser変更でbase generation pathは不変。

判断: **採用**。write parserが既に受理しているsurfaceをcorrectionでも受理するだけなので、canonicalization coverageの不一致を小さく埋められる。残るlimitationは、複数companion、range time count、quantity/degreeの意味論的な回数変換、correction inputの自由なadjunct順序全般、真のmorphology解析なしのaction照合。

## 2026-12-09 #242: range timeのcount correction(採用)

`先週図書館に行った`はwrite時にabsolute range metadataを持ち、反復回数も`__counts__`へ入るが、movement count candidateはday-precision dateが解決できないrange timeを即rejectしていた。object count側はrange metadataを見ずに`先週`surface prefixだけで照合していたため、週/月を跨いだ後のstale surfaceやrange metadata欠損eventへ適用される余地があった。

実装:

- movement count correction/reductionで`先週/先週末/先月/今週/今週末/今月`など`time_range`解決できるrange timeを受理。write-time absolute rangeが現在のinput rangeと一致するeventだけ対象
- object count/replacement/delete系が使う共通candidate検索でも、range time時はwrite-time absolute range必須に変更。surface一致だけでは照合しない
- 対象はあくまで同じrange frameで書かれたeventのtotal count。range内のexact-day eventを横断集計する意味論には拡張しない

例: `先週映画館に行った`へ`いや、先週映画館に行ったのは2回だけ`とするとcache clear後も`先週映画館に2回行った。`。`いや、先月映画館に行ったのは2回だけ`はrange不一致で無変化。`先週末友達とプールに行った`2回分はlate/leadingに関係なく`1回分違う`で1回へ戻る。object側も`先週小説を読んだ`→`先週小説を2回読んだ。`を確認。

検証: count correction suite **60/60**、correction suite **158/158**、event suite **412/412**、replacement suite **16/16**、absolute date suite **47/47**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **17/17**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/index metadata利用変更でbase generation pathは不変。

判断: **採用**。range frameで書かれたeventのtotal countを、write-time absolute rangeで安全に訂正できる。残るlimitationは、range内exact-day occurrenceの横断集計/個別指定、range queryとrange-written eventの表示意味論、quantity/degreeの意味論的な回数変換、複数companion、真のmorphology解析なしのaction照合。

## 2026-12-09 #243: explicit `を` positive casual queryのaction-aware filtering(採用)

`報告書を書いた？` はこれまでtopic `報告書` だけで全eventを返し、同じtopicでも`報告書を送った`のような別actionまで混ざった。一方でpositive queryへnegative memoryを隠すと、`送らなかった`という反証情報をunknown扱いしてしまう。そこでexplicit `を` を持つpositive casual queryだけを対象に、write parserへ通したcanonical query eventのaction/adjunctで回答候補を絞る第一段階を追加した。

実装:

- `XをVた？` / `XをVたことある？` / `XをVましたか？` など、explicit `を` のpositive past queryだけをparseする。`覚えてる？`・wo-less query・negative confirmationは従来通り
- query eventにadjunctがある場合はadjunct一致必須、quantity明示時は同quantityのみ。positive memoryは敬常体surfaceを`past_action_surface_match`で照合する
- negative memoryはpositive queryへの反証として残し、action先頭の粗い`correction_action_matches`でだけ一致させる
- reconsolidationへfiltered event列を渡し、cacheへ別actionのcanonical eventを載せない。候補がなければunknown応答

例: `35日前報告書を書いた`と`34日前報告書を送った`がある状態で`報告書を書いた？`は`35日前報告書を書いた。`、`報告書を送ったことある？`は`34日前報告書を送った。`。`報告書を読んだ？`は`報告書の経験はまだ覚えていません。`。`33日前請求書を送らなかった`だけがある状態で`請求書を送った？`は`33日前請求書を送らなかった。`を返す。

検証: event suite **416/416**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **17/17**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/reconsolidation選択変更でbase generation pathは不変。

判断: **採用**。explicit `を` のpositive queryに限定すれば、topic-level coarse matchingの主要な混線をindex semanticsだけで小さく抑えられる。残るlimitationは、wo-less casual queryと`覚えてる？`のtopic-level matching、explicit time/adjunctを前置したcasual query segmentation、positive/negative併存時のtruth-status resolution、action先頭一致の粗さ、真のmorphology解析なしのaction照合。

## 2026-12-09 #244: explicit time/adjunct付きpositive casual query segmentation(採用)

#243のfilterは`報告書を書いた？`には効いたが、`125日前注文書を送った？`や`家で証書を書いた？`はleading time/adjunctまでtopicへ融合し、正しいevent topicへ到達しなかった。negative casual confirmation側では既に`parse_event_write`へ通してtime/adjunctを解釈していたため、positive側も同じwrite parserをsegmentation oracleとして使う。

実装:

- explicit `を` positive past queryを`parse_event_write`へ通し、返却されたcanonical topicをcasual query topicとして使う。time付きはそのまま、timeless queryだけ比較用に`昨日`を仮置きする
- explicit day-precision timeがあるqueryでは、stored write-time absolute dateと一致するeventだけを残す。dateが解けないrange timeでは日付絞り込みを行わず、action/adjunct filterだけ適用する安全側
- adjunctを明示したqueryではcanonical adjunct一致を必須にし、adjunctless queryは従来通りadjunct付きeventも召回する
- leading time/adjunct付きでもreconsolidation対象はfiltered event列だけにする

例: `124日前注文書を作成した`と`125日前注文書を送った`がある状態で`125日前注文書を送った？`は`125日前注文書を送った。`、`126日前注文書を送った？`はunknown。`127日前家で証書を書いた`と`128日前駅で証書を書いた`がある状態で`家で証書を書いた？`は`127日前証書を家で書いた。`、`128日前家で証書を書いた？`はunknown。

検証: event suite **421/421**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **17/17**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/reconsolidation選択変更でbase generation pathは不変。

判断: **採用**。negative confirmationと同じくwrite parserをquery segmentation oracleとして使う小さい変更で、leading time/adjunctのfalse topic化を防げる。残るlimitationは、range timeのoccurrence絞り込み、wo-less casual queryと`覚えてる？`のtopic-level matching、positive/negative併存時のtruth-status resolution、action先頭一致の粗さ、真のmorphology解析なしのaction照合。

## 2026-12-09 #245: range time positive casual queryのoccurrence filtering(採用)

#244では`先週証明書を書いた？`のようなrange time queryで日付絞り込みをせず、action/adjunctだけを見ていた。するとrange外の`昨日証明書を書いた`まで返りうる。range count correctionのような破壊的mutationとは違い、query側は既存の`_events_for_time`が既に「exact-day eventはrange内dateへaggregateし、range-written eventは自分のrange bucketに留める」意味論を持つため、それをpositive casual filterでも再利用する。

実装:

- explicit range time付きpositive casual queryでは、`_events_for_time(query_time)`のevent集合を1回だけ計算し、その集合に入るeventだけを残す
- exact-day eventはwrite-time absolute dateがrange内なら対象。range-written eventはstored write-time rangeがquery rangeへ完全包含される場合だけ対象。どちらもないlegacy eventだけsurface prefix一致を許す従来の意味論をそのまま使う
- count correction/delete/replacementなど破壊的mutationのrange意味論には触れない

例: 固定date 2026-12-09では`3日前`は2026-12-06で先週/先週末内、`昨日`は2026-12-08で今週。`3日前証明書を書いた`と`昨日証明書を書いた`がある状態で`先週証明書を書いた？`も`先週末証明書を書いた？`も`3日前証明書を書いた。`だけを返し、`先月証明書を書いた？`はunknown。

検証: event suite **421/421**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **20/20**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/reconsolidation選択変更でbase generation pathは不変。

判断: **採用**。既存time queryと同じrange意味論をread-side filterへ reuseするだけなので、mutation semanticsを決める前に安全に実装できる。残るlimitationは、range count correctionなど破壊的mutationでのexact-day occurrence横断集計/個別指定、wo-less casual queryと`覚えてる？`のtopic-level matching、positive/negative併存時のtruth-status resolution、action先頭一致の粗さ、真のmorphology解析なしのaction照合。

## 2026-12-09 #246: simple wo-less positive casual queryのaction-aware filtering(採用)

#243-#245でexplicit `を` queryはaction/time/adjunctで絞れるようになったが、`報告書書いた？`のようなwo-less queryはindex keysを使ったtopic推定だけで、同topicの別actionまで返していた。日本語のwo-less objectはwrite parser側でも限定的に扱っているため、query側でも同じくindex keysをsegmentation oracleにしてcanonical query eventへ変換する。

実装:

- `X Vた？`/`X Vましたか？`/`X Vたことある？`のような`を`を含まないsimple positive queryだけを対象にする。negative confirmationは従来経路
- experience_indexのtopic keysを longest-matchで走査し、topic prefixが見つかったら残りをactionとして`昨日<topic>を<action>`へ仮変換し、`parse_event_write`でcanonical query eventを作る
- `映画館行った？`のようにactionがmovement verbの場合は`を`でなく`に`を補い、`昨日映画館に行った`として既存movement eventと照合する
- parseできない場合は従来のtopic-level fallbackへ落ちるため、未対応surfaceをunknown化しない。leading time/adjunct付きwo-less queryはまだ対象外
- 以後のaction/adjunct filteringとnegative memoryの反証扱いは#243と同じ

例: `121日前報告書を書いた`と`122日前報告書を送った`がある状態で`報告書書いた？`は`121日前報告書を書いた。`、`報告書送りましたか？`は`122日前報告書を送った。`。`報告書読んだ？`はunknown。`123日前請求書を送らなかった`だけがある状態で`請求書送った？`は`123日前請求書を送らなかった。`を返す。`25日前映画館に行った`には`映画館行った？`が`25日前映画館に行った。`を返す。

検証: event suite **425/425**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **20/20**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/reconsolidation選択変更でbase generation pathは不変。

判断: **採用**。indexed topic oracleに依存する限定的な変換だが、既存fallbackを残したままwo-less queryの主要なaction混線を小さく抑えられる。残るlimitationは、wo-less queryのleading time/adjunct、`覚えてる？`のtopic-level matching、unindexed topicのmis-segmentation、positive/negative併存時のtruth-status resolution、action先頭一致の粗さ、真のmorphology解析なしのaction照合。

## 2026-12-09 #247: leading time/adjunct付きwo-less casual query segmentation(採用)

#246ではsimple wo-less queryをtopic prefix前提で処理していたため、`125日前注文書送った？`や`家で証書書いた？`はstructured filterへ乗らなかった。explicit `を` queryではwrite parserがleading time/adjunctを解釈できるため、wo-lessでもtopic位置をprefix限定せず、topicの直後へだけ`を`/`に`を補って同じparserへ通す。

実装:

- wo-less query body内でindexed topicを longest-match順に検索し、topic前のtextはtime/adjunct/subject candidateとして残したまま、topic直後へ`を`を補う。movement verbなら従来通り`に`を補う
- probeがtime語で始まる場合はexplicit timeとして扱い、day precision/range occurrence filteringを#244/#245と同じく適用する。timeless queryだけ従来通り`昨日`を仮置きする
- `映画館で映画見た？`のようなnested nounでは、同じ位置のlonger topic(`映画館`)を優先し、shorter topic(`映画`)がそのprefixを誤ってobject化しないようにする。particleで始まるactionはtopic boundary誤りとして候補を捨て、後ろの真正なtopic occurrenceを再探索する
- parseできない場合は従来のtopic-level fallbackへ落ちる

例: `124日前注文書を作成した`と`125日前注文書を送った`がある状態で`125日前注文書送った？`は`125日前注文書を送った。`、`126日前注文書送った？`はunknown。`127日前家で証書を書いた`と`128日前駅で証書を書いた`がある状態で`家で証書書いた？`は`127日前証書を家で書いた。`、`128日前家で証書書いた？`はunknown。`先週証明書書いた？`はrange内の`3日前証明書を書いた。`だけを返し、`先月証明書書いた？`はunknown。`映画館で映画見た？`はtopicを`映画館`でなく`映画`と判定し、canonical query eventは`昨日映画を映画館で見た`になる。

検証: event suite **430/430**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/reconsolidation選択変更でbase generation pathは不変。

判断: **採用**。topic境界は依然としてindex oracle依存だが、explicit `を` queryと同じtime/adjunct/range semanticsへwo-less queryを乗せられる。残るlimitationは、`覚えてる？`のtopic-level matching、unindexed topicのmis-segmentation、nested nounの語彙依存性、positive/negative併存時のtruth-status resolution、action先頭一致の粗さ、真のmorphology解析なしのaction照合。

## 2026-12-09 #248: negative casual confirmationのoccurrence filtering(採用)

negative confirmationは#224でcross-register照合できるようになったが、topic解決後のretrievalはunfilteredだった。例えば`130日前帳簿を書いた`と`131日前帳簿を書かなかった`がある状態で`131日前帳簿を書かなかった？`と聞くと、別日のpositive eventまで連結されていた。negative queryでもpositive queryと同じく、action/adjunct/timeで候補を絞る必要がある。

実装:

- negative questionのcanonical query event化を`parse_negative_casual_event_query`へ分離し、retrieval側でも再利用する
- negative queryに対しては、negative memoryをnegative敬常体surfaceで照合しつつ、同じaction/frameのpositive memoryも反証として残す。別actionや、explicit timeと一致しない別日eventは除外する
- explicit time付きqueryではwrite-time absolute dateが一致するeventだけを対象にする。timeless queryではdate filterをかけず、同じactionのpositive/negative併存を隠さない
- negative queryがmemory-guided scanに一致しなかった場合はpositive/fallback parsingへ落とさず`None`を返す。これにより`130日前帳簿を書かなかった？`がpositive regexへ誤fallthroughして`130日前帳簿`という偽topicになることを防ぐ

例: `130日前帳簿を書いた`と`131日前帳簿を書かなかった`がある状態で、`131日前帳簿を書かなかった？`は`131日前帳簿を書かなかった。`だけ。timelessな`帳簿を書かなかった？`は反証 transparencyのため`130日前帳簿を書いた\n131日前帳簿を書かなかった。`を返す。`133日前市民ホールに行かなかった？`もmovement negativeだけを返し、別日の`132日前市民ホールに行った`は除外する。topic queryは従来通りpositive/negative両方を返す。

検証: event suite **436/436**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/reconsolidation選択変更でbase generation pathは不変。

判断: **採用**。negative confirmationをtruth resolutionへ倒さず、occurrence filteringとcounterevidence transparencyに留めることで、別日/別actionのnoiseだけを除去できる。残るlimitationは、positive/negative併存そのもののtruth-status resolution、negative wrong-time queryのunknown応答一貫性、range/habit/scope negative、action先頭一致の粗さ、真のmorphology解析なしのaction照合。

## 2026-12-09 #249: negative wrong-time queryのintent分離とcounterevidence応答(採用)

#248まではnegative confirmationがmemory-guided scanに一致した場合だけtopicを返していた。すると`83日前起きなかった？`のようなwrong-time queryがintent parserから落ち、event memoryのunknownではなく汎用honest応答(`Factを教えて...`)へ流れた。また`130日前帳簿を書かなかった？`のように、聞いたdateにはpositive counterevidenceがある場合でも、そのpositive eventを回答候補へ乗せられなかった。

実装:

- parse可能なnegative confirmationはmemory一致の有無に関わらずtopic intentとして返す。exact negative-surface fallbackだけはparser gap用にmemory-guidedのまま残す
- occurrence filteringは#248のままretrieval側で行い、候補がなければtopic event unknown、候補があればcanonical episodeをreconsolidateする
- explicit wrong-time queryでも、query dateに同じactionのpositive eventがある場合はcounterevidenceとして返す。negative memoryがなければnegativeを捏造しない

例: `82日前起きませんでした`だけがある状態で`83日前起きなかった？`は`起きの経験はまだ覚えていません。`。`130日前帳簿を書いた`と`131日前帳簿を書かなかった`がある状態で`130日前帳簿を書かなかった？`はcounterevidenceとして`130日前帳簿を書いた。`を返す。`父と困らなかった？`や`図書館へ行かなかった？`もintent topicへ解析され、mismatchなら汎用fallbackではなくevent側でunknown判定できる。

検証: event suite **438/438**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/reconsolidation選択変更でbase generation pathは不変。

判断: **採用**。intent recognitionとmemory existence checkを分離する小さい修正で、positive queryとnegative queryのunknown応答を揃えられる。残るlimitationは、positive/negative併存そのもののtruth-status resolution、range/habit/scope negative、unsupported modifier付きnegative query、action先頭一致の粗さ、真のmorphology解析なしのaction照合。

## 2026-12-09 #250: count/temporal queryのaction filteringとnumeric count surface(採用)

#243-#247で`報告書を書いた？`系のcasual queryはaction-aware filteringするようになったが、`何回報告書を書いた？`や`いつ報告書を書いた？`ではleading `何回/いつ`を剥がしてtopicだけcanonicalizeし、retrieval側では元のquery文字列をaction parserへ入れていた。そのためaction filteringが効かず、同じtopicの`書いた/送った`が両方返った。さらにrepeated writeはinternal eventが`3回書いた`のようなnumeric count surfaceを持つため、`書いた` queryとのaction照合にも失敗していた。

ユーザーからも「`○○について教えて`のように決められたワードでないと認識しない」という指摘があった。これは仕様上の根本制約で、現状はbase modelの自由文理解ではなくserver側parser/canonicalizationに依存している。今回はそのcoverageの穴として、`何回/いつ` lead付きqueryではstrip後のinner queryをpositive/negative filteringへ渡すように修正した。numeric count surfaceはdegree adverbと同じquantity slotとして分離し、quantity指定のないqueryは`3回書いた` eventへmatchする。query側に明示countがある場合は従来通りcount一致を要求する。

例: `先週レポートを3回書いた`と`先週レポートを送った`がある状態で、`何回レポートを書いた？`は`先週レポートを3回書いた。`、`何回レポートを送った？`は`先週レポートを送った。`。`いつレポートを書いた？`/`いつレポートを送った？`も対応するactionだけを返す。

検証: event suite **441/441**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、realworld **34/34**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/reconsolidation選択変更でbase generation pathは不変。

判断: **採用**。leading query wordのcanonicalizationとretrieval filter入力を揃える小さい修正で、count/temporal queryでも#243のaction-aware semanticsを維持できる。残る根本制約は、自由文全体が決められたparser coverage依存なこと、range/habit/scope negative、truth-status resolution、count semanticsの自然言語的曖昧さ、真のmorphology解析なしのaction照合。

## 2026-12-09 #251: fact query自然文coverage拡張とquery/write混線防止(採用)

ユーザーの「`○○について教えて`のように決められたワードでないと認識しない」という指摘を受けて、fact queryのcoverageを診断した。既存regexは`の意味は？`や`詳しく教えて`系を正式suffixとして持たず、genericな`は？`/`教えて$`がmodifierごとtopicへ吸収していた。例えば`映画の意味は？`はtopic `映画の意味`、`映画を詳しく教えて`はtopic `映画を詳しく`と誤認していた。

実装:

- `の意味は？`、`の意味を教えて`、`詳しく教えて`、`が知りたい`、`のこと知りたい`、`ってどんなもの？`、`何か教えて`、`説明してほしい`、`詳しく説明して`などの高頻度query suffixを、generic suffixより前へ追加
- query/write混線を防ぐため、fact query regexに一致する入力はcopula-less fact writeと判定しない

後者は実害を伴うbugだった。`犬って何か教えて`はinterrogative marker `？`を持たないため、copula-less noun write heuristicが`犬は何か教えて`というfactとして受理し、persistent knowledgeを汚染した。query regex除外を入れると同入力はwriteせず、既存factを正しく返す。

検証: realworld stressはparaphrase **19/19**を含む **46/46**、event suite **441/441**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/canonicalization変更でbase generation pathは不変。

判断: **採用**。高頻度な自然文queryを正しいtopicへ寄せ、queryによるknowledge汚染も防げる。残る根本制約は、自由文全体が決められたparser coverage依存なこと、否定/希求/比較/複合質問のintent分類、range/habit/scope negative、truth-status resolution、真のmorphology解析なしのaction照合。

## 2026-12-09 #252: 丁寧/依頼形fact query coverage(採用)

#251のcoverage診断では、`教えてください`・`教えてくれる？`・`教えてもらえる？`系が未対応だった。`くれる？`系はbare trailing `？`がmodifierごとtopicへ吸収し、`映画は何か教えてください`はinterrogative markerがないためcopula-less fact writeと誤認され得た。

実装:

- `(について|を|のこと|のことを)+(詳しく)?+(教えて|説明して)`に`ください`・`くれる？`・`もらえる？`・`もらえますか？`・`いただけますか？`を許可
- `の意味を教えて/説明して`系にも同じ依頼endingを許可
- `(って|は)何(なの)?か教えて/説明して`系に`ください`・`くれる？`・`もらえる？`を許可

例: `犬について教えてください`、`犬を教えてもらえる？`、`犬について教えていただけますか？`、`犬って何か教えてくれる？`、`犬は何か教えてください`、`犬の意味を教えてください`がすべてtopic `犬`へcanonicalizeされ、fact writeとは判定されない。

検証: realworld stressはparaphrase **31/31**を含む **58/58**、event suite **441/441**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/canonicalization変更でbase generation pathは不変。

判断: **採用**。依頼・丁寧形の高頻度パターンを小さいregex拡張でcoverし、query/write混線も防げる。残る根本制約は、自由文全体がparser coverage依存なこと、ひらがな/砕けた語尾・否定/希求/比較/複合質問のintent分類、range/habit/scope negative、truth-status resolution、真のmorphology解析なしのaction照合。

## 2026-12-09 #253: 丁寧疑問形・ひらがな依頼形fact query(採用)

#252までのcoverageでも、`映画とはなんですか？`は既存`はなんですか？` suffixがtopic `映画と`を返す誤解析になり、`映画を知っている？`や`映画をおしえてくれる？`はbare trailing `？`がmodifierごとtopicへ吸収された。さらに`映画って何かおしえて`は疑問符がないため、copula-less write heuristicへ入り得た。

実装:

- `とはなんですか？`・`はどんなものですか？`・`ってどういう意味ですか？`などの丁寧疑問形を追加
- `の意味って何？` / `の意味ってなに？`を追加
- request verbに`おしえて`/`せつめいして`を追加し、base形・`ください`・`ほしい`・`くれる？`・`もらえる？`等を同じclusterで処理
- `知っている？`系を明示的にfact query化

例: `犬とはなんですか？`、`犬はどんなものですか？`、`犬の意味って何？`、`犬についておしえて`、`犬って何かおしえて`、`犬をおしえてくれる？`、`犬を知っている？`がすべてtopic `犬`へcanonicalizeされ、fact writeとは判定されない。

検証: realworld stressはparaphrase **43/43**を含む **70/70**、event suite **441/441**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/canonicalization変更でbase generation pathは不変。

判断: **採用**。丁寧疑問形と砕けた依頼形を追加coverし、誤topic吸収とquery/write混線も防げる。残る根本制約は、自由文全体がparser coverage依存なこと、間接的な説明要求(`わからない`)、比較/複合質問、range/habit/scope negative、truth-status resolution、真のmorphology解析なしのaction照合。query regex自体の保守性も将来課題。

## 2026-12-09 #254: `Xの意味がわからない`の間接的説明要求(採用)

#253まで直接の質問・依頼形はcoverしたが、`Xの意味がわからない`のような間接的な説明要求は未対応だった。`映画がわからない`は作品/内容が分からないなどの意味になり得るが、`Xの意味がわからない`は語義説明要求としてかなり強いので、そこだけ保守的にfact queryへcanonicalizeする。

実装: `Xの意味がわからない`、`Xの意味が分からない`、`Xの意味が分かりません`、および`です`・句点・疑問符付き変種をfact queryとして扱う。`Xがわからない`のようなambiguous形は対象外。

検証: realworld stressはparaphrase **46/46**を含む **73/73**、event suite **441/441**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/canonicalization変更でbase generation pathは不変。

判断: **採用**。意味不明示の間接要求だけを狭くcoverし、ambiguousな`Xがわからない`は残す。残る根本制約は、自由文全体がparser coverage依存なこと、比較/複合質問、range/habit/scope negative、truth-status resolution、真のmorphology解析なしのaction照合。query regex自体の保守性も将来課題。

## 2026-12-09 #255: ASCII疑問符の入力正規化(採用)

#251-#254でquery形を増やしても、ユーザーがASCIIの`?`を使うとfact query regexの`？`に一致せず、同じ意味の`映画は何?`がunknown/fallbackへ落ちた。これはcoverage以前の入力正規化不足なので、message content抽出時に末尾ASCII `?`を全角`？`へ正規化する。

対象は末尾のASCII `?`だけ。内部の`?`や英字テキスト一般のnormalizeはしない。正規化はhandlerのintent判定とprompt canonicalizationの両方が通る`message_content`で行うため、fact queryだけでなくtime/event casual query側にも同じ入力規則が効く。

検証: realworld stressはparaphrase **51/51**を含む **78/78**、event suite **441/441**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser/input normalization変更でbase generation pathは不変。

判断: **採用**。全角/半角の表記差で意図認識が落ちるのは実用上のnoiseなので、狭い正規化として安全。残る根本制約は、自由文全体がparser coverage依存なこと、比較/複合質問、range/habit/scope negative、truth-status resolution、真のmorphology解析なしのaction照合。query regex自体の保守性も将来課題。

## 2026-12-09 #256: 末尾空白と感嘆符の入力正規化(採用)

#255のASCII疑問符正規化は末尾空白があると効かなかった。また`昨日映画を見た!`や`犬は夜行性です!`のような感嘆符付き入力は、意味は宣言/経験報告でもsurface punctuationの違いでparserに落ちていた。

実装: message content抽出時に前後空白をstripし、末尾ASCII `?`を`？`へ、末尾`!`/`！`を`。`へ正規化する。内部の記号や英文一般のnormalizeはしない。感嘆符は強調を落とすが、現行memory schemaでは感情強度を保持しないため宣言句点へ寄せる。

例: `犬は何? `がfact queryとして認識され、`豹は夜行性です!`はfact write、`昨日図鑑を読んだ!`はevent writeになる。

検証: realworld stressはparaphrase **52/52**・writeform **5/5**・event **3/3**を含む **81/81**、event suite **441/441**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。input normalization変更でbase generation pathは不変。

判断: **採用**。末尾記号と空白の表記差を狭く吸収し、実用入力のnoiseを減らせる。残る根本制約は、自由文全体がparser coverage依存なこと、比較/複合質問、range/habit/scope negative、truth-status resolution、真のmorphology解析なしのaction照合。query regex自体の保守性も将来課題。

## 2026-12-09 #257: 感嘆符付き挨拶のnoise reply復帰(採用)

#256の感嘆符正規化で、`ありがとう!`が`ありがとう。`に変換され、noise replyの完全一致から外れる回帰があった。`ありがとう!`は宣言/fact/eventではなく挨拶なので、honest fallbackへ落ちるのは実用上の退行。

実装: noise reply判定だけ末尾の句点/感嘆符を落としてcanonical keyと照合する。memory/fact/event parser側のcanonical formは変えず、挨拶のsurface差だけを局所的に吸収する。

検証: realworld stressはnoise **1/1**を含む **82/82**、event suite **441/441**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。noise判定変更でbase generation pathは不変。

判断: **採用**。#256で導入した狭い回帰の修正。残る根本制約は#256と同じく、自由文全体がparser coverage依存なこと、比較/複合質問、range/habit/scope negative、truth-status resolution、真のmorphology解析なしのaction照合。query regex自体の保守性も将来課題。

## 2026-12-09 #258: 午前/午後のdaypart normalization(採用)

`昨日の夜は映画を見た`系は既にday-level indexへ落とす仕組みがあったが、`午前/午後/午前中`が漏れていた。`今日の午後に映画を見た`は`映画をの午後に見た`という壊れたcanonicalへsilent corruptionし、`昨日午後に映画を見た`も`午後に`を場所/手段adjunctとして残していた。delimiter-less `昨日午後映画を見た`はcompound objectとの区別が付かないのに誤indexし得た。

実装: 既存daypart処理へ`午前中/午前/午後`を追加し、`は/に/、`付きでは intra-day modifierだけを落として日付精度のeventへcanonical化する。delimiter-less形は従来通りconservativeにrejectし、誤ったtopic融合を防ぐ。時間帯そのものの精度は現行day-level indexでは保持しない。

例: `昨日の午後に映画を見た`→`昨日映画を見た`、`昨日午後映画を見た`→reject。

検証: event suite **444/444**、realworld stress **82/82**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser変更でbase generation pathは不変。

判断: **採用**。午前/午後の高頻度表現について、壊れたcanonicalへ落ちるsilent corruptionを防げる。残る根本制約は、intra-day precision自体は保持しないこと、自由文全体がparser coverage依存なこと、比較/複合質問、range/habit/scope negative、truth-status resolution、真のmorphology解析なしのaction照合。query regex自体の保守性も将来課題。

## 2026-12-09 #259: 今晩/今夜/昨晩/昨夜のday-level canonical化(採用)

`昨晩映画を見た`や`今夜映画を見る`は高頻度の時間表現だが、time word未登録のため`昨晩映画`のような fused topicへsilent corruptionするか、未来形ではrejectされていた。day-level event indexではこれらは日付語として扱える。

実装: `今晩/今夜`を`今日`、`昨晩/昨夜`を`昨日`へcanonicalizeするtime wordとして追加。future判定では`今晩/今夜`を今日これからの予定として扱い、`今晩映画を見る`は`今日映画を見る予定`になる。intra-day precisionは#258と同じく保持しない。

例: `昨晩映画を見た`→`昨日映画を見た`、`今夜歯医者に行く`→`今日歯医者に行く予定`。

検証: event suite **449/449**、realworld stress **82/82**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、crowding **20/20+7/7**、memory scaling **49/49**。memory scalingはevalenv.sh相当の`CHECKPOINT=checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`とcopy envを指定して確認。parser変更でbase generation pathは不変。

判断: **採用**。高頻度の夜間時間表現について、fused topicへのsilent corruptionと未来形rejectを解消できる。残る根本制約は、intra-day precision自体は保持しないこと、自由文全体がparser coverage依存なこと、比較/複合質問、range/habit/scope negative、truth-status resolution、真のmorphology解析なしのaction照合。query regex自体の保守性も将来課題。

## 2026-12-10 #260: movement`予定です`とnominal cessation corruption防止(採用)

#259後の自然会話probeで、`明日歯医者に行く予定です`がmovement futureとして受理されず、`歯医者に行くのをやめた`がfake topic `行くの`のpositive eventとして記憶される実bugを確認した。scope/aspect negativeはhonest unknownになっており、そちらは今回は触らない。

実装:

- movement futureで最後の`予定`をsuffixとして扱い、`明日歯医者に行く予定です/だ`を`明日歯医者に行く予定`へcanonicalizeする。object futureの`予定です`と揃える
- `行くのをやめた`、`見るのをやめた`、`行くことを中止した`のようなnominalized cessation/cancellationは、発生eventではなくstatus操作なのでpositive writeをrejectする。`サッカーをやめた`のような通常の cessation event自体は従来通り受理する

検証: event suite **453/453**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 11ms、新規fact query 20ms、event write 8ms、event query 21ms、日本語wiki query 45ms(瞬間値)でCPU実用性を維持。

判断: **採用**。`予定です`は自然なmovement予定surfaceを补い、nominal cessationの誤記憶は明確なsilent corruptionだった。残るlimitationは、`行かないことになった`等のcancel/status semantics自体、`昨日映画だけ見た`のscope情報損失、aspect/quantity/scope negative、time-dependent fact。

## 2026-12-10 #261: negative nominal cancellation(採用)

#260で`行くのをやめた`系のfake event化はrejectしたが、自然会話probeでは`歯医者に行かないことになった`のような実際のcancel/decision surfaceが残っていた。これは過去eventではなくfuture planのstatus操作なので、既存のfuture cancellation machineryへ conservative に接続した。

実装:

- `〜ないことになった/なりました`、`〜ないことにした/しました`をnegative cancellation surfaceとして扱い、内部では既存の`〜ない`cancel候補へ変換する
- timeless形も、suffixが明示的なcancel/decisionである場合に限り対象にする。通常のtimeless habitual negative(`歯医者に行かない`)は従来通りreject
- timeless形では同一surfaceのfuture occurrenceが複数dateにまたがる場合はguessせずreject。object/movement/suruの3系統を対象にする

検証: event suite **466/466**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 11ms、新規fact query 20ms、event write 8ms、event query 22ms、日本語wiki query 40ms(瞬間値)でCPU実用性を維持。

判断: **採用**。既存cancellationのdelete semanticsを変えず、自然なcancel/decision surfaceだけを一意plan限定で接続できた。残るlimitationはcancel/status履歴の保存(`予定していたがcancelされた`というfact)、複数planの参照解決、`行くのをやめた`等の nominal cessation semantics本体、`昨日映画だけ見た`のscope情報損失、time-dependent fact。

## 2026-12-10 #262: weekday queryとtime-dependent fact guard(採用)

#259後probeで`今日は火曜日です`がpersistent fact `今日→火曜日`として保存される一方、`今日は何曜日？`には答えられないことを確認した。これは翌日には誤事实化するtime-dependent factなので、記憶ではなく暫定計算として扱う。

実装:

- `今日は何曜日？`、`明日は何曜日ですか？`、absolute date(`2027年2月3日は何曜日？`)をdeterministicに曜日計算して回答する。day単位へ解決できないrange time(`先週`)はreject
- generic/copula-less fact writeのtopicが`今日/明日/昨日/N日前/N日後/absolute date`等のtime wordならpersistent knowledgeへ保存しない。誤った長期factよりhonest unknownを優先する

検証: event suite **473/473**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 11ms、新規fact query 29ms、event write 9ms、event query 24ms、日本語wiki query 51ms(瞬間値)でCPU実用性を維持。

判断: **採用**。曜日は記憶ではなく現在dateから計算できるため、small CPU modelでもdeterministic fallbackの方が正確。残るlimitationはvolatile fact writeへの応答がgeneric unknown文言なこと、date依存fact全般のexpiration metadata、cancel/status履歴保存、scope/aspect semantics。

## 2026-12-10 #263: movement nominal cessation cancellation(採用)

#260では`歯医者に行くのをやめた`のfake event化を防いだが、future planがあるときのnatural cancel surfaceとしてはまだ効かなかった。既存のobject cancellation regexは`映画を見るのをやめた`を構造的には認識していたが、movement形は`歯医者に行くの`をfake topicとして扱い、対象planへ届かなかった。

実装:

- `目的地に/へ行くのを(またはことを)やめた/中止した/キャンセルした`、`出発地から帰るのをやめた`等のmovement cessationを専用regexで分解する
- cancellation候補照合でmovement eventの`topic+particle`を正しく除いてaction比較し、`に/へ/から`のparticle不一致はcancelしない。companion adjunct付きplan(`母と本院に行く予定`)も同じparticleの cessation でcancelできる
- object cessation`上映会を見るのをやめた`が既存pathで一意future planをcancelすることをe2e regressionとして固定した

検証: event suite **490/490**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 21ms、新規fact query 21ms、event write 8ms、event query 25ms、日本語wiki query 39ms(瞬間値)でCPU実用性を維持。

判断: **採用**。fake positive write防止に留めず、実際のplan cancel意図を既存delete semanticsへ安全に接続できた。残るlimitationはcancel/status履歴の保存、複数planやoccurrenceの参照解決、 cessation が過去eventの中途停止を意味する場合のstatus semantics、scope/aspect semantics。

## 2026-12-10 #264: future movement/suru semantic duplicate統合(採用)

object futureでは`確認する予定`/`確認します`の敬常体surfaceが既に非破壊統合されていたが、movementとobjectless suruでは`行く予定`/`行きます`、`復習する予定`/`復習します`が両方表示され、cancellationでも別候補扱いでambiguous rejectになり得た。probeで実再現を確認し、semantic duplicate frontierの小さい部分として実装した。

実装:

- movement futureを固定動詞活用表で正規化し、`行く予定`/`行きます`、`来る予定`/`来ます`、`帰る予定`/`帰ります`、`向かう予定`/`向かいます`を同一semantic surfaceとして扱う。`に/へ/から`、date集合、companion/place/subject modifierが違うplanは別扱い
- objectless suru futureの`する予定`/`します`を同一surfaceとして扱う。objectful suru(`復習をする予定`)とも、modifierが同じ場合だけ統合する
- indexは非破壊で両surfaceを保持し、表示だけ最新surfaceを使う。cancellation候補groupingも同じkeyを使うため、敬常体duplicateがそろっていても一意planなら両方cancelできる

検証: event suite **497/497**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 11ms、新規fact query 30ms、event write 8ms、event query 22ms、日本語wiki query 42ms(瞬間値)でCPU実用性を維持。

判断: **採用**。敬体/常体の表記違いだけを統合し、particle/modifier/date違いは残す保守的な範囲。残るlimitationは複数dateへまたがる同一relative surface、cancel/status履歴保存、quantity future、scope/aspect semantics。

## 2026-12-10 #265: objectless suru future`予定です/だ`(採用)

#260でmovement futureの`予定です/だ`は対応したが、objectless suruでは`明日復習する予定です`がrejectされていた。object futureとmovement futureに揃う自然なplan surfaceなので、同じcanonical formへ寄せる。

実装: objectless suru futureで末尾の`です/だ`をcopulaとして除き、さらに末尾の`予定`をsuffixとして解釈する。`明日復習する予定です`、`明日復習する予定だ`、`明日母と復習する予定です`はすべて`明日(母と)復習する予定`へcanonicalizeする。

検証: event suite **500/500**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 13ms、新規fact query 19ms、event write 8ms、event query 21ms、日本語wiki query 39ms(瞬間値)でCPU実用性を維持。

判断: **採用**。狭いform parity修正で、既存のcanonical future schemaへ寄せられる。残るlimitationは同一future planの再述を回数カウントしてしまう仕様、cancel/status履歴保存、quantity future、scope/aspect semantics。

## 2026-12-10 #266: future plan restatement count(採用)

同一future planを`予定です/だ`や敬常体違いで再度書くと、canonical formが同じでも`（2回）`と表示されていた。未来planの再述は過去eventの反復発生ではなく、通常は同じ予定の確認・強調なのでoccurrence countへ入れるべきではない。

実装: negative assertionと同様に、既存surfaceと同じfuture eventの再writeはglobal count/date countを増やさない。date metadataは残るため、cancel/query/absolute date semanticsは変えない。過去eventの反復countは従来通り増える。

検証: event suite **502/502**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 10ms、新規fact query 28ms、event write 8ms、event query 31ms、日本語wiki query 39ms(瞬間値)でCPU実用性を維持。

判断: **採用**。意味的にfuture planはoccurrence seriesではなくplan stateに近く、negative repeatと同じrestatement扱いが自然。残るlimitationは同一relative surfaceが日付またぎで複数dateを持つ場合の表示retimeが粗いこと、cancel/status履歴保存、quantity future、scope/aspect semantics。

## 2026-12-10 #267: future rollover retime(採用)

#266でfuture plan restatementを重複countしないようにした残件として、同じ`明日...`surfaceが日付またぎで複数dateを持つ場合、topic queryが両方を元surfaceの`明日`のまま返し、さらにobjectless futureでは圧縮表示が`明日・明日に復習を明日復習する予定`のように壊れていた。

実装: occurrence表示のrelative retimeで、target dateが未来の場合も`明日/明後日/N日後`を現在日付から計算する。ただし元surfaceが現在も同じtarget dateへ正確に解決できる場合は`2週間後`や`今朝`などのsurfaceを保持し、absolute past eventの既存relative化(`12月5日`→`2日前`)は維持する。あわせて複数date圧縮はobject frameだけに限定し、objectless future/intransitive/movementは壊れた`topicを`圧縮をせず日付別行で返す。

検証: event suite **504/504**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 12ms、新規fact query 18ms、event write 8ms、event query 38ms、日本語wiki query 38ms(瞬間値)でCPU実用性を維持。

判断: **採用**。date indexのground truthへ表示を合わせられ、future rolloverで`今日/明日`を混同しなくなる。残るlimitationはrange/週粒度の未来retime、cancel/status履歴保存、quantity future、scope/aspect semantics。object future複数dateは従来通り`今日・明日に...`へ圧縮するため、表現の自然さは未検証。

## 2026-12-10 #268: future intention/decision suffix(採用)

自然会話で頻出する`明日映画を見るつもり`/`明日映画を見ることにした`がfuture planへcanonicalizeされず、timeless/past intentionはbroad past regexで実際に見たeventのように索引され得た。`つもりだった`や`昨日...ことにした`は発生eventではなく、黙ってwrong memoryを作るべきではない。

実装: future write正規化で末尾の`つもり/ことにした/ことにしました`を`予定`と同じplan suffixとして除き、object/objectless suru/movement futureを既存canonical formへ寄せる。`明日...つもりです/だ`も対応。一方、future timeを持たないintention/decision nominalと`つもりだった`は保守的にrejectし、過去occurrenceとして索引しない。

検証: event suite **509/509**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 10ms、新規fact query 18ms、event write 22ms、event query 26ms、日本語wiki query 40ms(瞬間値)でCPU実用性を維持。

判断: **採用**。`つもり/ことにした`はplan stateとして既存`予定`schemaに十分近く、反対に過去intentionの誤event化はwrong memoryなのでrejectが安全。残るlimitationはtimeless`映画を見ることにした`の現在決意としての扱い、decision時刻/status履歴、cancel/status履歴保存、quantity/scope/aspect semantics。

## 2026-12-10 #269: volitional future planとquotative thought guard(採用)

自然会話probeで`明日映画を見ようと思う`が`見ようと思う予定`という壊れたsurfaceでplan化され、`明日映画を見たいと思う`(desire)や`明日映画を見ると思う`(prediction)まで同じくplan扱いされるsilent corruptionを確認した。volitional intentionは頻出なので正しくcanonical化し、volitionalでないquotative thoughtはevent/planとして記憶しない。

実装:

- volitional endingをdictionary formへ逆変換: ichidan `見よう`→`見る`、godan `読もう`→`読む`/`行こう`→`行く`、suru `勉強しよう`→`勉強する`、irregular `来よう/こよう`→`来る`
- bare volitionalと`と思う/と思います/と思っている/と思っています`付きを、future timeがある場合だけ既存future plan schemaへ入力。object/objectless suru/movementをcover: `明日句集を読もう`→`明日句集を読む予定`、`明日速記しようと思う`→`明日速記する予定`、`明日科学館に行こうと思っている`→`明日科学館に行く予定`
- volitionalでないquotative thought(`見たいと思う`=desire、`見ると思う`=prediction)、`としている` aspect、past/timeless volitional thoughtはreject。timeless volitional intentionもdateless plan semanticsが無いので現時点ではreject

検証: event suite **514/514**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 22ms、新規fact query 20ms、event write 8ms、event query 22ms、日本語wiki query 55ms(瞬間値)でCPU実用性を維持。

判断: **採用**。volitional逆変換は規則的で、従来のgarbage surface化をpositive coverageへ転換できる。quotative desire/predictionのrejectはwrong memory防止として重要。残るlimitationはbare`見よう`のinvitation/exhortationニュアンスを単数planへ寄せる近似、timeless volitional intention、`ようとする` attempt/about-to semantics、decision/status履歴、quantity/scope/aspect semantics。

## 2026-12-10 #270: numeric quantityとfuture quantity保存(採用)

自然会話probeで`明日2回映画を見る`がtopic `2回映画`へ融合し、`明日2時間勉強する`がtopic `2時間勉強`へ融合していた。またobjectless suru/movement futureでは`明日たくさん勉強する`のquantity自体が正規化時に脱落していた。object eventではpost-object quantityが既にsurface保持されていたので、pre-object numeric/degree quantityを同じcanonical positionへ寄せる。

実装:

- quantity patternを共有化し、従来のdegree adverbに加えて`N回/N時間/N分`(阿拉伯数字・漢数字)をquantityとして扱う
- pre-object quantityはobject explicitならaction直前へ移動: `明日2回映画を見る`→`明日映画を2回見る予定`、`昨日2時間映画を見た`→`昨日映画を2時間見た`
- objectless suru/movement/intransitive/wo-dropではquantityをtopicへ融合せず保持: `昨日2回筆写した`、`明日2回水族館に行く予定`、`昨日2回コーヒー飲んだ`→`昨日コーヒーを2回飲んだ`
- future movement/suru regexにもquantity groupを追加し、`明日たくさん筆写する`→`明日たくさん筆写する予定`、`明日2時間写経する`→`明日2時間写経する予定`を保持
- correction/negative系regexも共有patternへ揃えたが、quantity付きnegativeはtruth/scope semanticsが無いので`昨日2時間勉強しなかった`等はreject

検証: event suite **520/520**、correction suite **158/158**、count correction suite **60/60**、replacement suite **16/16**、absolute date suite **47/47**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**、relative suite **34/34**、weekmonth suite **22/22**。production e2eはwarm fact 19ms、新規fact query 18ms、event write 12ms、event query 27ms、日本語wiki query 35ms(瞬間値)でCPU実用性を維持。

判断: **採用**。surface memoryの範囲でもquantityは意味を変えるため、落とすより保持し、unsupported negativeではrejectする方が安全。残るlimitationは`N回`をwrite回数カウントへ統合しないこと(あくまでsurface quantity)、`1時間半`や`何人/何枚`等の他量詞、duration付きnegative semantics、quantityを含むsemantic duplicate/count correctionの完全なtruth semantics。

## 2026-12-10 #271: 明示`N回`quantityのoccurrence count統合(採用)

#270で`昨日2回映画を見た`のsurfaceは保持できるようになったが、count metadataは1のままだった。さらにcount correctionで`3回`へ直すと`昨日映画を3回2回見た`と二重表示され、objectless suruでは`昨日2回勉強した（3回）`のようなfallback表示になっていた。`N回`は装飾ではなくoccurrence countそのものなので、surfaceとmetadataを分離したままでは修正不能だった。

実装:

- positive past eventのexplicit `N回`をwrite時のinitial/increment countとして`__counts__`/date countへ反映: `昨日2回画帖を見た`はcount2で保持
- counted renderingは既存surfaceの`N回`を重複表示せず、metadata countへ置換する: count correctionで`2回`→`3回`、`1回`なら`N回`を除去
- object explicitだけでなくobjectless suru/movement/intransitiveでも同じcount renderingを行う: `昨日2回勉強した`、`昨日歯医者に2回行った`、`昨日2回起きた`
- future planとnegative memoryはoccurrence countではないので従来どおりcount metadataへ統合せず、surfaceをそのまま返す
- movementのcount表示は既存count correction系に合わせて`歯医者に2回行った`のcanonical positionへ寄せる

検証: event suite **523/523**、count correction suite **70/70**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 22ms、新規fact query 21ms、event write 14ms、event query 29ms、日本語wiki query 50ms(瞬間値)でCPU実用性を維持。

判断: **採用**。`N回`のsurfaceとcount metadataを一致させることで、count correctionが実際の発話回数へ効くようになり、二重表示も消えた。残るlimitationは`3回戦`/`2時間目`のようなcounter compoundとの衝突、`1時間半`や`何人/何枚`等の他量詞、duration+count複合quantity、objectless suru/intransitiveへのcount correction未対応、positive exact repeatを追加occurrenceとして数える既存仕様。

## 2026-12-10 #272: counter compound/ordinalとlead quantity衝突の保守的reject(採用)

#270/#271のlead quantity対応後、`昨日3回戦を見た`が`昨日戦を3回見た`、`昨日2時間目を受けた`が`昨日目を2時間受けた`、`昨日3回目の映画を見た`が`昨日目の映画を3回見た`へ誤正規化されることを確認した。`2回目薬をさした`のようにfrequency+`目薬`の正当な読みもあるため、形態素解析なしでは`3回/目薬`と`3回目/薬`を分けられない。

実装:

- `3回戦`/`2時間目`/`3回目`/`3分間`/`2時間半`など、counter compound・ordinal・未対応durationと衝突するnumeric leadをevent write前にreject
- 通常のquantityは維持: `昨日2回画集を見た`、`昨日2時間映画を見た`、`明日2回筆写する`、`昨日2回水族館に行った`
- quantity normalizationがsurfaceを動かす前にraw textでguardする(normalize後だと`3回戦`→`戦を3回`へ既に変形済みで検出できない)

検証: event suite **524/524**、count correction suite **70/70**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 26ms、event write 14ms、event query 23ms、日本語wiki query 50ms(瞬間値)でCPU実用性を維持。

判断: **採用**。`3回戦`を正しく記憶できるわけではないが、wrong memoryよりhonest unknownを優先する現方針ではrejectが安全。残るlimitationは`3回戦`/`2時間目`そのもののpositive/negative memory未対応、`3分間`/`2時間半`の正当durationまでrejectすること、`2回目薬をさした`のようなfrequency+compound nounもrejectすること、objectless suru/intransitiveへのcount correction未対応。

## 2026-12-10 #273: `分間/時間半/分半`duration quantity対応(採用)

#272ではwrong memory防止のため`3分間`/`2時間半`もrejectしたが、これらはcounter compoundではなく正当なduration表現だった。`3回戦`や`2時間目`と違って数量副詞としてほぼ一意に読めるため、positive surface quantityとして保持する方が実用的。

実装:

- quantity unitsへ`時間半/分間/分半`を追加: `昨日3分間写真集を見た`→`昨日写真集を3分間見た`、`昨日1時間半楽譜を見た`→`昨日楽譜を1時間半見た`
- future objectless suruでも保持: `明日3分間写経する`→`明日3分間写経する予定`
- counter compound guardは`回戦/回目/回生/時間目`だけへ縮小し、正当durationはrejectしない
- duration付きnegativeはscope semanticsが無いので従来どおりreject

検証: event suite **526/526**、count correction suite **70/70**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 11ms、新規fact query 26ms、event write 14ms、event query 29ms、日本語wiki query 58ms(瞬間値)でCPU実用性を維持。

判断: **採用**。`3分間`/`1時間半`はcompound ambiguityよりduration readingが強く、positive surface memoryでは情報損失なく保持できる。残るlimitationは`3回戦`/`2時間目`の記憶未対応、`半時間`や`数分`/`何十分`等の他duration、duration+count複合quantity、duration付きnegative semantics、objectless suru/intransitiveへのcount correction未対応。

## 2026-12-10 #274: objectless suru/intransitive count correction(採用)

#271で`昨日2回勉強した`/`昨日2回起きた`のcount metadataは正しくなったが、自然な修正文`いや、昨日勉強したのは3回だけ`はobject explicit用regexにしか対応していなかった。movement/objectだけ修正できてobjectlessだけ無視されるのは実運用上の非対称なので、既存correction candidate/semantic count machineryへ接続した。

実装:

- objectless suru count correction: `いや、昨日暗記したのは3回だけ`→count3、`1回だけ`ならsurfaceの`N回`を除去
- objectless suru count reduction: `いや、昨日暗記したのは1回分違う`→semantic countから減算
- intransitive count correction/reduction: `いや、昨日起きたのは3回だけ`等に対応
- subject/companion/place adjunctはobject/movementと同じく一致必須: `母と`違いはreject
- negative memoryやfuture planはcountable positive occurrenceとして扱わない既存規則を維持

検証: count correction suite **85/85**、event suite **526/526**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 26ms、event write 14ms、event query 29ms、日本語wiki query 51ms(瞬間値)でCPU実用性を維持。

判断: **採用**。既存のconservative candidate matchingを再利用でき、positive exact count semanticsがobject/movement/objectlessで揃った。残るlimitationは`いや、3回だけ`のようなbare count correction、duration+count複合quantity、quantityを含むsemantic duplicateの完全なtruth semantics、positive exact repeatを追加occurrenceとして数える既存仕様。

## 2026-12-10 #275: bare count correction(採用)

自然会話では`昨日2回勉強した`の直後に`いや、3回だけ`だけで修正することが多い。#274までtopic/action付きのcount correctionは効いたが、この最短形は未対応だった。quantity normalizationが`3回`を数量副詞として落とすため、normalized textではなくcorrection raw textで判定する必要があった。

実装:

- `いや、3回だけ`/`3回だけです`/`3回だった`/`3回でした`/`3回です`を直前eventへのcount correctionとして扱う
- bare形はtopic/action evidenceが無いので、live discourse上の一意targetがある場合だけ適用。index最新eventへのfallbackは使わない
- query結果が複数eventならtarget ambiguityとしてreject
- negative memory/future planはcountable positive occurrenceではないのでreject

検証: count correction suite **91/91**、event suite **526/526**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 31ms、event write 14ms、event query 30ms、日本語wiki query 51ms(瞬間値)でCPU実用性を維持。

判断: **採用**。短文修正は実運用頻度が高く、一意target限定ならwrong writeリスクを抑えられる。残るlimitationはdiscourse stateがsingle-dialogue globalな点、`いや、昨日は3回だけ`のtime付きbare形、duration correction(`いや、30分だけ`)、複数eventへの個別参照解決。


## 2026-12-10 #276: objectless suru cessation cancellation(採用)

`明日勉強する予定`のようなobjectless suru future planに対して、自然会話の`勉強するのをやめた`/`勉強することを中止した`がcancellationとして解釈されず、planが残ることを自然会話probeで確認した。object/movement cessationは#263で対応済みだったが、suruだけ欠けていた。

実装:

- objectless suru nominal cessationをcancel parserへ追加: `勉強するのをやめた`、`勉強することを中止した`、explicit time付き`明日勉強するのをやめた`
- regex precedenceを調整し、従来のobject plan cancel regexが`勉強するの`をfake topicとして先取りしないようにした
- cancellation action照合をquantity-awareにし、`明日2回写譜する`→`写譜するのをやめた`でもplan actionを照合できるようにした
- nonexistent targetや別topic cessationは従来どおりreject

検証: event suite **534/534**、count correction suite **91/91**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 13ms、新規fact query 34ms、event write 14ms、event query 31ms、日本語wiki query 59ms(瞬間値)でCPU実用性を維持。

判断: **採用**。過去eventの中途停止ではなくfuture plan cancellationとして限定しているため、delete semanticsの既存仕様内で小さく実装できた。残るlimitationはcancellation/status履歴本体、`勉強をやめた`のhabit cessation、quantity付きcessation入力、duration correction(`いや、1時間だけ`)、discourse stateのsingle-dialogue global性。


## 2026-12-10 #277: bare duration correctionとduration quantity parser修正(採用)

自然会話probeで`昨日3分間暗譜した`→`いや、1時間だけ`がunsupportedになることを確認した。また実装中、`split_event_action_quantity`が`3分間`を`3分`+`間...`へpartial matchし、`1時間半`/`分半`もquantityとして分解できないlatent bugを見つけた。#273でsurface保持はできていても、quantity-awareな照合/再構成ではduration unitが壊れていた。

実装:

- quantity parserのunitを`回/時間半/時間/分間/分半/分`へ修正し、`3分間`や`1時間半`を一つのquantityとして分解
- `いや、1時間だけ`/`30分だけです`/`2時間半だった`等のbare duration correctionを追加
- targetがobject/objectless suru/movement/intransitiveのduration quantityを持つ場合だけsurfaceを置換: `昨日3分間暗譜した`→`昨日1時間暗譜した`、`昨日写真集を3分間見た`→`昨日写真集を2時間半見た`
- count-only target(`2回`)、degree adverb target(`たくさん`)、negative memory、複数dateを持つtimeless event、複数live targetはreject
- surface replacementではcount/date/range metadataとevent orderを引き継ぐ

検証: count correction suite **102/102**、event suite **534/534**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 29ms、event write 14ms、event query 32ms、日本語wiki query 42ms(瞬間値)でCPU実用性を維持。

判断: **採用**。bare count correctionと同じ一意target限定なら、自然会話の短いduration修正をwrong writeリスク低く扱える。残るlimitationはtopic/action付きduration correction(`昨日勉強したのは1時間だけ`)、duration+count複合quantity、objectless future suru surfaceへの一部非対応、`明日3分間暗記する予定です/しようと思う`でquantityがnormalize時に落ちる別bug、negative duration semantics。


## 2026-12-10 #278: future suffix形式のquantity normalization修正(採用)

#277の残件確認で、`明日3分間暗記する予定です`/`明日3分間暗記しようと思う`や`明日2回水族館に行く予定です`では、leading quantityがnormalize時に完全に落ちることを確認した。通常のfuture形`明日3分間暗記する`では保持できるため、suffix付きほど情報を失う逆転が起きていた。

実装:

- `予定です/予定だ/つもり/ことにした`付きのobjectless suru/movementについて、suffixを除いたcoreで既存future regexへ照合し、adjunct後のcanonical positionへquantityを再挿入
- volitional thought(`しようと思う`/`行こうと思う`)はcoreをdictionary future formへ変換してから同じquantity再挿入を行い、canonical future plan化を維持
- companion adjunct付きでも正しい位置へ保持: `明日2回友達と暗記する予定です`→`明日友達と2回暗記する予定`
- suffixを解釈できない場合はquantityを黙って捨てず残し、downstreamでparseできなければhonest unknownへ倒す

検証: event suite **536/536**、count correction suite **102/102**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 15ms、新規fact query 26ms、event write 24ms、event query 30ms、日本語wiki query 51ms(瞬間値)でCPU実用性を維持。

判断: **採用**。既存のquantity regexとfuture parserを再利用でき、wrong memory化していた情報落ちを防げる。残るlimitationはfuture intransitive自体の未対応、objectless future suru/movementへのbare duration correctionの一部非対応、duration+count複合quantity、negative duration semantics。


## 2026-12-10 #279: objectless future suru/movement duration correction(採用)

#277/#278で`明日3分間暗記する`のようなfuture quantityは保持できるようになったが、bare duration correctionのsurface replacementはpast frame向けの`suru_event_action_parts`/`movement_event_action_parts`に依存していたため、`明日3分間墨書する`→`いや、1時間だけ`が解釈できなかった。

実装:

- duration replacement helperにcanonical future surfaceの解析を追加
- objectless suru: `明日3分間墨書する予定`→`明日1時間墨書する予定`
- movement: `明日母と3分間天文館に行く予定`→`明日母と30分天文館に行く予定`
- polite movement surface(`行きます`)も対象。quantityが無いplanは従来どおりreject
- count/date/range metadataとevent orderは#277と同じく引き継ぐ

検証: count correction suite **107/107**、event suite **536/536**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 11ms、新規fact query 48ms、event write 10ms、event query 34ms、日本語wiki query 51ms(瞬間値)でCPU実用性を維持。

判断: **採用**。canonical future surface限定なので過剰なmorphology推測を増やさず、#278で保持できるようになったquantityを修正できる。残るlimitationはtopic/action付きduration correction、duration+count複合quantity、future intransitive自体、negative duration semantics。


## 2026-12-10 #280: future intransitive event/cancellation(採用)

intransitiveはpast/negativeまで対応していたが、`明日走る`/`明日起きる`のようなfuture planは未対応だった。自然会話ではmovement/objectと同じくらい頻出で、実運用pilotに入る前のgapとして大きい。

実装:

- intransitive future lexiconを追加: `疲れる/寝る/起きる/走る/歩く/泳ぐ/遊ぶ/泣く/笑う/休む/話す/歌う/踊る/困る`とpolite `ます`形
- dictionary futureはcanonical plan化: `明日走る`→`明日走る予定`。politeはsurface維持: `明日走ります`
- quantity/adjunctを保持: `明日母と2回走る`、`明日3分間歩く`
- `予定です/つもり/しようと思う`でも#278と同じquantity normalizationが効くようにした
- future敬常体semantic duplicateを非破壊統合: `明日困る`→`明日困ります`の再述で重複表示しない
- future intransitive cancellationに対応: `明日走らない`、`歌わないことになった`、`泳ぐのをやめた`。別actionのcessationはreject

検証: event suite **550/550**、count correction suite **107/107**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 27ms、event write 9ms、event query 28ms、日本語wiki query 51ms(瞬間値)でCPU実用性を維持。

判断: **採用**。lexicon限定なのでmorphology推測を広げず、将来plan/cancellationの最低限のlifecycleが揃った。残るlimitationはfuture intransitiveへのduration correction、三人称subject、lexicon外動詞、negative truth semantics、cancel/status履歴本体。


## 2026-12-10 #281: future intransitive duration correction(採用)

#280で`明日3分間歩く`のようなfuture intransitive quantityを記憶できるようになったが、duration replacement helperはsuru/movementのfuture surfaceしか解析できず、`いや、1時間だけ`が効かなかった。

実装:

- canonical future intransitive surfaceをduration replacement対象へ追加
- dictionary plan: `明日3分間泳ぐ予定`→`明日1時間泳ぐ予定`
- adjunct付き: `明日母と1時間半走る予定`→`明日母と30分走る予定`
- polite surface: `明日3分間泳ぎます`→`明日1時間泳ぎます`
- quantityが無いplanや複数date/複数targetは#277と同じくreject

検証: count correction suite **111/111**、event suite **550/550**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 27ms、event write 14ms、event query 26ms、日本語wiki query 46ms(瞬間値)でCPU実用性を維持。

判断: **採用**。#280で入れたfuture intransitiveのquantity lifecycleが揃った。残るlimitationはtopic/action付きduration correction、duration+count複合quantity、lexicon外動詞、negative duration semantics。


## 2026-12-10 #282: full-history bare correctionの誤参照防止(採用)

自然会話probeで、full-history clientを2会話 multiplexしたときの実害を再現した: 会話Aで`昨日2回複写した`、会話Bで`昨日3分間墨書した`を書いた後、会話Aの`いや、3回だけ`がBの`墨書`eventへ効き、Bのcountが3へ書き換わっていた。bare correctionがsingle-dialogue globalな最新eventを見るため、full historyに正しいtargetがあっても使われていなかった。

実装:

- request履歴の直前user turnがevent writeなら、そのcanonical eventがindexに残っている場合だけdiscourse targetとしてprime
- 直前user turnがqueryなら、その直後assistant responseが1行のevent surfaceの場合だけindex内eventへ照合してprime
- targetを復元できない場合は従来のlegacy discourse stateへfallbackし、複数行/圧縮表示/ambiguous matchでは推測しない
- count correctionだけでなくbare duration/delete/polarity correctionやcross-utterance time inheritanceにも同じrequest-local evidenceが効く

検証: count correction suite **115/115**、event suite **550/550**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 27ms、event write 13ms、event query 31ms、日本語wiki query 61ms(瞬間値)でCPU実用性を維持。

判断: **採用**。full-history clientでは少なくとも直前write/1件回答を参照したbare correctionのwrong writeを防げる。残るlimitationは真のconversation-state分離ではないこと、並行request race、latest-only clientや複数event回答/圧縮表示からの参照復元、single-dialogue global fallback自体。


## 2026-12-10 #283: decision adverb付きbare negative cancellation(採用)

pilot probeで`明日走る`→`やっぱり走らない`がunknown fallbackになり、future planが残ることを確認した。bare negativeはhabitual/ambiguousなので従来はrejectしていたが、`やっぱり`/`結局`はplan変更の強い信号で、一意future candidate限定ならcancelとして扱える。

実装:

- `やっぱり`/`結局`で始まるnegativeをdecision prefixとして認識
- `やっぱり走らない`、`結局写真集を見ない`を一意future planのcancellationへ接続
- prefixが無いbare negative(`泳がない`)は従来どおりreject
- intransitive敬常体duplicate groupも1 semantic groupとしてまとめてcancel
- `いや、結局...`のようにcorrection prefixの後ろにdecision adverbが来る形にも対応

検証: event suite **556/556**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 16ms、新規fact query 27ms、event write 14ms、event query 31ms、日本語wiki query 54ms(瞬間値)でCPU実用性を維持。

判断: **採用**。自然会話で頻出なplan変更表現を安全側の一意性条件付きでカバーできた。残るlimitationは`いや、やっぱり...`のような重複prefix、decision adverb以外のbare negative、cancel/status履歴本体、並行request race。


## 2026-12-10 #284: 週指定曜日の日付query(採用)

pilot probeで`来週の月曜日は何日？`系がunknown fallbackになることを確認した。event memory本体ではないが、予定確認とセットで必要なdeterministic date calculationなので、曜日queryと同じくmodel生成へ任せず計算する。

実装:

- `今週/来週/再来週` + `月火水木金土日`曜日の`何日`queryに対応
- 週境界は既存の`先週/今週/来週`rangeと同じISO week(Mon-Sun)
- 例: MEMORY_TODAY=2027-02-01で`来週の金曜日は何日ですか？`→`来週の金曜日は2027年2月12日です。`
- あわせて`来週の月曜日は2027年2月8日です`のようなtime-dependent factがknowledgeへ残らないようvolatile fact guardへ追加
- `来週末は何日？`は土日2日のrangeでambiguousなのでrejectのまま

検証: event suite **560/560**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 26ms、新規fact query 31ms、event write 12ms、event query 34ms、日本語wiki query 57ms(瞬間値)でCPU実用性を維持。

判断: **採用**。学習/memoryに依存せず正確に答えられる日付計算をdeterministic化できた。残るlimitationは週末rangeの日付回答、ISO week以外の週解釈、相対自然言語全般。


## 2026-12-10 #285: pilot probeの会話bug修正(採用)

plan中心のpilot probeで4件の実害を確認した。

1. `来週末はいつ？`がunknown fallbackを通らず`サシゲにいます。`というhallucinationを返した。原因はnoise判定がsubstringで、`はいつ`中の`はい`をgreeting noise扱いしていたこと
2. `明日の予定を教えて`がfact query`明日の予定`としてunknownだった
3. `明日の予定をキャンセル`がtopic`予定`のcancellationとして解釈されず効かなかった
4. `来週末は何日/いつ？`はdate rangeを答えられなかった

実装:

- noise suppressionをexact noise replyだけに限定し、`猫はいつ来る？`のような`はい`を含む通常文がhallucinationへ落ちないようにした
- `先週末/今週末/来週末`の`いつ/何日`queryをdeterministic range回答化: `来週末は2026年12月19日から20日です。`
- `Xの予定を教えて/ください/ほしい`をfuture time queryへ接続
- `Xの予定をキャンセル/中止/取りやめる`をdate-level future cancellation化。同一dateの複数topic planも対象にし、別date planは残す

検証: event suite **571/571**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 28ms、event write 12ms、event query 30ms、日本語wiki query 51ms(瞬間値)でCPU実用性を維持。

判断: **採用**。特にnoise substring bugは実運用でhallucinationへ直結する重大bugだった。残るlimitationは全future plan横断の`予定を教えて`、cancel/status履歴保存、range内個別日付指定、noise exact表の網羅性。


## 2026-12-10 #286: 全future plan query(採用)

#285では`明日の予定を教えて`とdate-level cancellationを対応したが、time word無しの`予定を教えて`はfact query`予定`としてunknownのままだった。pilotでは「これからの予定」を一覧する自然な導線なので対応した。

実装:

- `予定を教えて`、`予定を教えてください/ほしい`、`予定は？`、`今後の予定は？`を全future plan query化
- confirmed済みplanと敬常体semantic duplicateを除外し、date順・同dateはwrite順でdeterministic回答
- 例: `明日歯医者に行く予定
明後日映画を母と見る予定。`
- 多数時は`N件の予定があります。`+最新MAX件に圧縮
- query参照event列をdiscourse stateへ保持し、後続correctionの既存仕組みへ接続

検証: event suite **573/573**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 28ms、event write 9ms、event query 22ms、日本語wiki query 47ms(瞬間値)でCPU実用性を維持。

判断: **採用**。model生成へ任せずindexのground truthから返すためhallucination riskが無く、pilotのplan確認導線が揃った。残るlimitationは複数plan回答からのbare correction参照復元、过期planの自動expire/status化、cancel/status履歴保存。


## 2026-12-10 #287: 过期future plan表示(採用)

#286のall-plan probeで、日付を進めると`予定を教えて`が`昨日歯医者に行く予定。`を返すことを確認した。これはupcoming plan一覧として誤り。一方でtopic queryでも同じ表面になり、過去時点のplan状態なのか実施済みeventなのか読めなかった。

実装:

- all future plan queryはexact date/rangeの終了日が今日以降のoccurrenceだけを返す
- topic queryのfuture plan表示をoccurrence date aware化。過ぎたplanは`昨日歯医者に行く予定でした`、当日以降は従来どおり`今日/明日...予定`
- `来週/今週末`のようなrange future planはrange終了日基準でupcoming判定し、誤って`予定でした`化しない
- range planもall future plan queryへ含める

検証: event suite **575/575**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 26ms、event write 14ms、event query 30ms、日本語wiki query 50ms(瞬間値)でCPU実用性を維持。

判断: **採用**。planを occurrence series と混ぜず、過去plan状態として読めるようになった。残るlimitationはmissed/expired planの明示status管理、当日終了時刻の粒度がないこと、cancel/status履歴保存。


## 2026-12-10 #288: epistemic `はず`のfact誤記憶防止(採用)

自然会話probeで`昨日映画を見たはず`がfact writeと判定され、内部的に`昨日映画を見た=ず`のcopula-less noun factへ誤分割されることを確認した。`はずです/はずだ`ではgeneric fact regexでも同じ誤分割が起きた。これは推量を確実な知識へ変える危険なcorruption。

実装:

- sentence-final `はず/はずです/はずだ`をfact write全体から除外
- copula-less noun parserでも正規表現が`は`で分割する前にguard

検証: event suite **575/575**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 15ms、新規fact query 32ms、event write 20ms、event query 31ms、日本語wiki query 49ms(瞬間値)でCPU実用性を維持。

判断: **採用**。epistemic inferenceを確実なfactへ変換しなくなった。残るlimitationは`でしょう/だろう`の一部助動詞、推量を確度付きで保持する表現、時刻表現の意味保存。


## 2026-12-10 #289: 時刻付きobject eventの語順corruption防止(採用)

#288のprobe拡張で、時刻付きobject eventがcanonical object schemaの語順制約と衝突することを確認した。例:`昨日9時に会議をした`が`昨日会議を9時にした`へ変換され、「会議を9時に変えた」ような誤意味になる。`明日9時に映画を見る`やwo-drop `昨日9時にコーヒー飲んだ`も同様だった。

実装:

- explicit object frameでは、first objectより前の`9時に/9時半に/9時ごろ`などを保守的にreject
- wo-drop objectでも、clock直後にobject nounを伴う場合だけreject
- movement/suru/intransitive/objectless suruはcanonical語順が自然なため従来どおり記憶: `昨日9時に歯医者に行った`、`昨日9時に勉強した`、`昨日9時に疲れた`
- `9時間`/`9時間半`のduration quantityをclockと誤認しない

検証: event suite **578/578**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 22ms、event write 11ms、event query 24ms、日本語wiki query 50ms(瞬間値)でCPU実用性を維持。

判断: **採用**。object時刻eventのrecallは落ちるが、誤意味の記憶よりhonest unknownの方が安全。残るlimitationはpre-object時刻を保持できるevent schema、object時刻event本体の非対応、分/秒粒度。


## 2026-12-10 #290: 好き嫌いの逆転fact誤記憶防止(採用)

自然会話probeで`猫は好きです`が`猫=好き`という属性factとして記憶されることを確認した。日本語では通常「自分は猫が好き」なので、意味が逆転する。`嫌い/大好き/大嫌い/苦手`も同じ問題だった。

実装:

- generic factでvalueが`好き/嫌い/大好き/大嫌い/苦手`だけの場合はfact化しない
- `私は猫が好きです`はvalue全体が`猫が好き`なので、従来どおりuser属性factとして保持
- `猫はかわいいです`や`東京は日本の首都です`など通常の属性/名詞factは維持

検証: event suite **580/580**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 28ms、event write 14ms、event query 29ms、日本語wiki query 64ms(瞬間値)でCPU実用性を維持。

判断: **採用**。嗜好の主語/対象逆転は実運用で致命的なので、未対応構文はhonest unknownへ倒す。残るlimitationは`Xが好き`のobject-first構文、嗜好の専用relation表現、`好み`など追加語彙。


## 2026-12-10 #291: delimiterless meal/compound object event(採用)

自然会話probeで`さっき昼ご飯食べた`がhonest unknownになることを確認した。原因はdaypart ambiguity guardが`昼`を時間修飾とみなし、`昼ご飯`のcompound objectをaction付きで認識できていなかったこと。同様に`昨日夜桜見た`もrejectされていた。

実装:

- daypart compound objectの直後が既知drop-wo actionならlexical compoundとして許可
- `昼ご飯食べた`→`昼ご飯を食べた`、`夜桜見た`→`夜桜を見た`へcanonical化
- `朝食べた/昼食べた/夜食べた`は`朝食/昼食/夜食`と誤認できるため引き続きreject

検証: event suite **582/582**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 11ms、新規fact query 31ms、event write 11ms、event query 25ms、日本語wiki query 41ms(瞬間値)でCPU実用性を維持。

判断: **採用**。compound nounと既知actionが両立する場合だけなのでprecisionを保ったままrecall改善。残るlimitationは`夜道歩いた`などintransitive型compound、delimiter-less daypart本体の曖昧性、未知compound語彙。


## 2026-12-10 #292: 第三者subject付きintransitive event(採用)

#291後のsubject probeで、object eventでは`母は映画を見た`が`母が見た`として保持される一方、intransitiveでは`母は疲れた`がhonest unknownになる不整合を確認した。未来形`明日母は走る`と否定形`昨日母は疲れなかった`も同様だった。

実装:

- past/future intransitive regexに既存のthird-person subject patternを追加
- `母は疲れた`→`母が疲れた`、`昨日母は走った`→`昨日母が走った`
- 未来形`明日母は走る`→`明日母が走る予定`
- 否定形`昨日母は疲れなかった`→`昨日母が疲れなかった`
- 一人称`私は疲れた`は従来どおりsubject省略の本人event

検証: event suite **584/584**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 12ms、新規fact query 27ms、event write 14ms、event query 33ms、日本語wiki query 53ms(瞬間値)でCPU実用性を維持。

判断: **採用**。既存adjunct/subject機構へ載る小さな修正で、家族・知人の状態記憶に必要。残るlimitationはsubject付きcorrection/cancellationのcoverage、複数subject会話のdiscourse分離、敬語/人称語彙の有限性。


## 2026-12-10 #293: request直列化でstate race防止(採用)

#292までのserver構造を確認すると、copy-cache memory更新は`memory_lock`で直列化されていたが、knowledge/experience index、discourse state、importance更新はrequest全体では直列化されていなかった。ThreadingHTTPServerでは並行requestがこれらをinterleaveし得るため、pilotで同時送信した場合にindex破損や誤参照の可能性があった。

実装:

- `request_lock`を追加し、`do_POST`全体をdecoratorで直列化
- copy-cache generationを含めてもデッドロックしないよう、既存`memory_lock`とは別lock
- event suiteに4件の並行event write smoke testを追加

検証: event suite **585/585**、count correction suite **115/115**、correction suite **158/158**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 13ms、新規fact query 35ms、event write 10ms、event query 22ms、日本語wiki query 47ms(瞬間値)でCPU実用性を維持。

判断: **採用**。小型CPUモデルではgeneration自体が既に直列なので実質的な並列性を失わず、state整合性を得られる。残るlimitationは長いgeneration中のwrite待ち、複数会話の論理分離、外部CGI経路の未検証。


## 2026-12-10 #294: subject付きintransitive correction(採用)

#292の第三者subject対応後、correction semanticsをprobeした。`母は疲れた`へのbare correction `いや、疲れなかった`はsubjectを失い、本人のnegative surfaceを作り得た。逆に`昨日疲れなかった`のようなsubjectless dated correctionは、第三者のpositive eventへ誤って効き得た。一方、user/第三者の両方のpositiveがある既存仕様ではsubjectless correctionをambiguityとして保守的に拒否する必要があった。

実装:

- bare intransitive negative/positive correctionはdiscourse targetのsubjectを継承: `母は疲れた`→`いや、疲れなかった`で`母が疲れなかった`
- explicit negative correctionではsubjectless statementをimplicit user eventとして扱い、第三者positiveへ単独では効かないようにする
- user/第三者の両方に一致し得る場合は従来どおりambiguity blockerとして拒否
- explicit same-subject correctionは従来どおり動作: `昨日母は疲れなかった`

検証: event suite **585/585**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 23ms、新規fact query 33ms、event write 13ms、event query 27ms、日本語wiki query 47ms(瞬間値)でCPU実用性を維持。

判断: **採用**。subjectの誤削除は実運用で致命的な一方、bare correctionの使い勝手は維持できる。残るlimitationはsubjectless topical correctionの曖昧性、複数subject discourse分離、subject語彙の有限性。


## 2026-12-10 #295: 寄る/着く/乗る/会う movement event(採用)

自然会話probeで、`コンビニに寄った`/`駅に着いた`/`電車に乗った`/`友達に会った`が未対応だった。これらは日常的に頻出で、pilot導入時のrecall不足に直結する。`会う`は厳密には移動動詞ではないが、現行schemaはsurface memory中心であり、`topic+に+action`を既存movement frameで保持すればcorrection/cancellation/敬常体duplicate処理を再利用できる。

実装:

- movement動詞に`寄る/寄った`、`着く/着いた`、`乗る/乗った`、`会う/会った`を追加
- 対応するpolite形、negative形、future plan key、cancellation nominal形を追加
- `明日友達に会う`→`明日友達に会う予定`、`明日友達に会います`とsemantic duplicate統合
- `いや、会わなかった`や`明日知人に会うのをやめた`も既存correction/cancellation経路で動作

検証: event suite **596/596**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 12ms、新規fact query 24ms、event write 13ms、event query 27ms、日本語wiki query 46ms(瞬間値)でCPU実用性を維持。

判断: **採用**。日常会話recallの改善が大きく、既存movement frameの再利用でdiffが小さい。残るlimitationは`会う`を移動動詞とみなすschema上の近似、`乗る/着く/会う`の目的語・乗り物区別の粗さ、`降りる`や`着く`の状態/到着aspect未分離。


## 2026-12-10 #296: っけ確認queryと何かあるschedule query(採用)

自然会話probeで、`報告書を書いたっけ？`や`明日何かある？`が未対応だった。`っけ`は思い出し確認の標識で書き込みではない。`何かある/あった`はyes/no構文だが、time queryとしてevent一覧を返す方が実用的で曖昧性も低い。

実装:

- positive/negative/intransitive confirmation queryで語尾`っけ(?:か)?`をrecollection markerとして扱い、構造化query eventへ変換
- `報告書を書いたっけ？`は`書いた`だけに絞り、`送った`を混ぜない
- `請求書を送らなかったっけ？`はnegative surface confirmationとして扱う
- `疲れたっけ？`はintransitive topic queryとして扱う
- `明日何かある？`/`今週何かある？`はfuture time query、`昨日何かあった？`はpast time queryとして扱う

検証: event suite **604/604**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 13ms、新規fact query 34ms、event write 13ms、event query 26ms、日本語wiki query 45ms(瞬間値)でCPU実用性を維持。

判断: **採用**。diffが小さく、pilotで最も自然な確認/予定確認表現をカバーする。残るlimitationは`っけ`を常に確認 marker とみなす近似、topicなしwo-less queryはindex oracle依存、`何かある`をyes/noではなく一覧回答へ寄せる仕様。


## 2026-12-10 #297: object counter quantity(採用)

自然会話probeで、`コーヒーを2杯飲んだ`や`本を3冊読んだ`はtopic自体は正しい一方、数量がactionへ残ってconfirmation query/correction照合を妨げていた。さらに`2杯コーヒーを飲んだ`は`2杯コーヒー`という誤topicへ融合し、`3本勝負を見た`のようなcounter compoundと形だけでは区別できなかった。

実装:

- post-object counter(`杯/冊/個/枚/本/曲`)をquantity metadataとしてsplitし、`白湯飲んだ？`が`白湯を2杯飲んだ`へ一致するようにする
- pre-object counterを含む入力はconservativeにrejectし、`2杯コーヒー`のような誤topicを作らない
- `3本勝負を見た`もcounter compound ambiguityとして現状はrejectする(誤記憶よりunknownを選ぶ)

検証: event suite **608/608**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 11ms、新規fact query 25ms、event write 9ms、event query 22ms、日本語wiki query 47ms(瞬間値)でCPU実用性を維持。

判断: **採用**。post-object counterの検索性が上がり、pre-objectのsilent corruptionを防げる。残るlimitationはpre-object counterの正当文(`2杯コーヒーを飲んだ`)までrejectすること、counter compound本体の記憶未対応、counter semantics(杯数と回数の区別)がquery回答ではまだ浅いこと。


## 2026-12-10 #298: Fujitsu OneCompression外部評価(一部参考/本体不採用)

ユーザー提示の [FujitsuResearch/OneCompression](https://github.com/FujitsuResearch/OneCompression) を調査した。中身は1つの手法ではなく、QEP/LPCD/AutoBit/JointQ/MDBFなどのpost-training quantization、GGUF/OpenVINO/vLLM連携、ARC(Addressable Recall Compaction)を束ねたツール群だった。

量子化本体は現行cpu-llmでは**不採用**と判断する。理由:

- 検証済み対象はLlama/Qwen/Gemma/GPT-OSSなどで、最小でもQwen3-0.6B級。現行checkpointは約0.593M params・2.4MBのcustom architectureで3桁小さい
- 4bit/3bitでも公開benchmarkでperplexity・accuracy低下があり、2bitは壊滅的。copy/cache exactnessを重視する現行設計ではlossy quantizationの許容度が低い
- 小模型では重み bandwidth よりPython/token loopと生成制御のoverheadが支配的で、int4/int8化してもdequantize/unpack overheadでCPU latencyが悪化する可能性が高い
- GGUF/vLLM/OpenVINO連携は現行custom checkpointと実行経路にそのまま適用できない

一方で**ARCは設計参考になる**。長大なtool outputや履歴をSQLiteへexact archiveし、model-visible contextではcompact referenceだけを保持し、必要時に`_catalog`/`_recall_range`で正確に参照する方式は、cpu-llmの「知識は重みではなく外部memory/indexへ置く」方向と一致する。特にHermes agentへ長いcommand outputや会話履歴を入れる段階では、transactional archive、occurrence ID、exact range recall、body checksum、final-provider guardは borrow すべき設計要素。ただし現行cpu-llmには長大tool output経路がないため、今すぐpackage導入はしない。

結論: quantization frontierとしてのOneComp導入は見送り。ARCのexact-addressable memory設計だけをHermes/context圧縮frontierの参考にする。コード変更なしのためbenchmark再実行は省略。


## 2026-12-10 #299: positive manner adverb付きevent(採用)

自然会話probeで、`早く寝た`/`遅く起きた`/`ゆっくり走った`/`ぐっすり寝た`が未対応だった。これらはpolarityを変えないpositive manner/time adverbなので、発生fact自体はexactに保持しつつ、bare queryやcorrectionではquantity/degree adverbと同じくmodifierとして扱える。

実装:

- `早く/遅く/ゆっくり/ぐっすり`をevent modifier語彙へ追加
- object/drop-wo/suru/movement/intransitive/futureの既存quantity正規化を再利用: `昨日早く映画を見た`→`昨日映画を早く見た`
- `泳いだ`のbare照合は`ゆっくり泳いだ`へ一致し、`遅く泳いだ`とのmodifier mismatchは弾く
- `昨日早く寝なかった`のようなnegative adverb scopeは引き続きrejectし、誤ってpositive化しない

検証: event suite **613/613**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 10ms、新規fact query 24ms、event write 8ms、event query 19ms、日本語wiki query 44ms(瞬間値)でCPU実用性を維持。

判断: **採用**。2行の語彙拡張で日常会話recallが上がり、negative scopeは増やさない。残るlimitationは`よく`が頻度/程度の ambiguityで未対応、`あまり/全然`のnegative scope未対応、intransitive explicit-time casual query(`145日前泳いだ？`)未対応。


## 2026-12-10 #300: intransitive explicit-time casual query(採用)

#299検証中、`145日前泳いだ？`がstructured queryにならず、exact timeを指定してもretrieveできないことが分かった。object eventにはexplicit-time casual queryがあったが、intransitiveはtopic fallbackだけで、時間やadjunctで絞れなかった。

実装:

- positive intransitive confirmationをstructured query化: `泳いだ？`、`昨日泳いだ？`、`145日前泳いだっけ？`、`昨日ゆっくり泳いだ？`
- explicit timeがある場合はstored dateと照合し、wrong dateを排除
- bare queryは従来どおりtimeless confirmationとしてtopic内を照合
- negative confirmation(`泳がなかった？`)は既存negative経路を優先し、positive queryへ混ぜない

検証: event suite **616/616**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 10ms、新規fact query 18ms、event write 8ms、event query 20ms、日本語wiki query 35ms(瞬間値)でCPU実用性を維持。

判断: **採用**。object queryと同じprecisionをintransitiveへ揃えられ、実運用で自然な`いつ泳いだ？`系の確認に効く。残るlimitationはlexicon外intransitive、`昨日泳いだことある？`のような不自然なtime+experience組合せの意味論、bare queryは日付なし confirmationとして複数件を返し得ること。


## 2026-12-10 #301: 働く intransitive event(採用)

自然会話probeで、`会社で働いた`/`家で働いた`が未対応だった。`仕事した`はsuru eventとして扱えるが、日常では`働く`も頻出で、意味もintransitive eventとして明確なため語彙拡張の価値が高い。

実装:

- `働いた/働きました`をpast intransitive、`働く/働きます`をfuture intransitiveへ追加
- `働かなかった/働きませんでした`のnegative surface、`明日働かない`のfuture cancellationへ対応
- `会社で働いた`のplace adjunctは既存intransitive adjunctとして保持
- #300のstructured queryで`147日前働いた？`がexact time照合できる

検証: event suite **619/619**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 11ms、新規fact query 28ms、event write 10ms、event query 23ms、日本語wiki query 37ms(瞬間値)でCPU実用性を維持。

判断: **採用**。語彙追加だけで既存correction/cancellation/query機構へ乗り、実運用recallが改善する。残るlimitationは`友達と駅で会った`のcomitative meeting語順、`友達から電話があった`系incoming communication、`残業で遅く帰った`の因果adjunct。

## 2026-12-10 #302: comitative meeting語順とmovement particle query(採用)

自然会話probeで、`友達と会った`や`友達と駅で会った`が未対応だった。さらに`友達に会った？`のようなexplicit particle付きmovement confirmationもstructured queryにならず、`会社から帰った？`はwo-drop query側で`会社をから帰った`へ誤変換され得た。

実装:

- `友達と会った`、`友達と駅で会った`、`駅で友達と会った`、`友達に駅で会った`を既存の`駅で友達に会った` canonical surfaceへ正規化
- past/future/negative/correction/cancellationを既存movement frameで再利用し、`明日友達と会うのをやめた`やplace付き`明日駅で友達に会うのをやめた`にも対応
- explicit particle付きpositive movement queryをstructured化: `友達に会った？`、`会社から帰った？`、`昨日駅に着いたっけ？`
- wo-drop推定では`から`始まりをaction扱いしないようにし、`会社をから帰った`のsilent corruptionを防止

検証: event suite **632/632**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 12ms、新規fact query 19ms、event write 8ms、event query 21ms、日本語wiki query 37ms(瞬間値)でCPU実用性を維持。

判断: **採用**。日常会話で頻出するmeeting語順を小さなcanonicalizationでカバーし、既存correction/cancellation/queryへ乗せられた。残るlimitationはcomitative `と`をtarget `に`へ近似するため相互/単方向nuanceを保存しないこと、cancellation語尾の一部variant未対応、`友達から電話があった`系incoming communication、`残業で遅く帰った`の因果adjunct。

## 2026-12-10 #303: incoming communication event(採用)

自然会話probeで、`友達から電話があった`/`母からメールが来た`/`友達からLINEが来た`が未対応だった。これらはmovementではなくincoming communicationだが、既存のobject eventとadjunct/correction機構を再利用すると、`電話を友達からもらった`という自然なreception canonicalへ寄せられる。

実装:

- `電話/メール/LINE/メッセージ/手紙/連絡/チャット`について、`senderからXがあった/来た`を`Xをsenderからもらった`へ正規化
- senderless・particleless casual(`電話があった`/`メール来た`)、negative(`来なかった`)、future(`明日...来る`)、future negative cancellationへ対応
- `友達から電話があった？`/`メール来たっけ？`をpositive structured query化し、negative queryは既存negative経路で`もらわなかった` canonicalへ寄せる
- `から`source adjunctをquantity/adjunct splitへ追加し、senderless queryがsender付きreceptionへ一致するようにする
- `メールもらった`がadditive `も`と誤認されて`メールをらった`へ壊れる経路を防ぎ、incoming queryをwo-less推定より先に解決

検証: event suite **646/646**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 11ms、新規fact query 18ms、event write 8ms、event query 20ms、日本語wiki query 36ms(瞬間値)でCPU実用性を維持。

判断: **採用**。頻出なincoming communicationを小さなcanonicalizationで実用域へ入れ、positive/negative両方向correctionとfuture cancellationへ乗せられた。残るlimitationはcommunication lexicon依存、`受け取る`主体の規範的なreception frameへ寄せるため非制御なincoming aspectは近似、`明日...来る`をuser planとして扱う既存future schemaの近似、`line` lowercaseやapp名一般は未対応。

## 2026-12-10 #304: bare帰るとcausal adjunct corruption guard(採用)

自然会話probeで、`残業で遅く帰った`が未対応だった。主な欠損はcausal `で`そのものではなく、destinationのないbare `帰った`だった。あわせて`忙しくて映画を見なかった`が`忙しくて映画`というgarbage topicへsilent corruptionすることが分かった。

実装:

- `帰った/帰りました`をpast intransitive、`帰る/帰ります`をfuture intransitive、`帰らなかった/帰りませんでした`のnegative surfaceとfuture cancellationへ追加
- `残業で遅く帰った`や`用事で早く帰った`は既存adjunct/quantity機構でsurfaceを保持したまま記憶・照合できる
- `明日家に帰る`は引き続きdestination `家`のmovement eventとして優先し、bare `明日帰る`だけを`帰り` topicへ入れる
- `疲れて/忙しくて`などのcausal te-clauseがobject topicへ融合する入力はconservativeにrejectし、誤記憶を防ぐ

検証: event suite **656/656**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 11ms、新規fact query 18ms、event write 8ms、event query 21ms、日本語wiki query 36ms(瞬間値)でCPU実用性を維持。

判断: **採用**。bare `帰る`自体は頻出で、causal noun+`で`のsurfaceも失わずに済む。残るlimitationは`家に帰った`(topic `家`)とbare `帰った`(topic `帰り`)のcross-frame統合がないこと、bare `明日帰らない`がdestination付きplanをcancelしないこと、`疲れて寝た`のようなte-causal chain本体は未対応、noun+`で`のcause/place/instrument type区別はしていないこと。

## 2026-12-11 #305: te-causal adjunct surface保持(採用)

#304でrejectだけだった`疲れて寝た`系をprobeした。`疲れて`は独立eventを立てる因果chain本体ではなく、しばしば主イベントの状態/原因を修飾するadjunctとして使われる。現行schemaでは因果typeを表現できないため、semantic解釈を invent せず、限定surfaceを既存adjunct機構へ乗せるのが最小安全実装と判断した。

実装:

- `疲れて`とgeneric i-adjective causal te(`寒くて/眠くて/忙しくて/悲しくて`等の`...くて`)をadjunct surfaceとして保持
- intransitive/object/movement/suruのpast/future/negativeで同じ機構に乗り、`疲れて寝た`、`疲れて家に帰った`、`忙しくて映画を見なかった`を誤topic化せず記憶
- adjunct照合は既存exact/subset semanticsを使うため、`疲れて見た`記憶を`忙しくて見なかった`でcorrectionすることはrejectされる
- `とても疲れて寝た`の`とても`をsleeping側quantityへ移動すると意味反転するため、degree-bearing causal teは移動せずsurface保持。negative modifier rejectionでもcausal内部degreeを除外し、`とても疲れて見なかった`をnegative surfaceとして保持できる
- `EVENT_PLACE_PATTERN`はplace+particle分離からsurface連結へ内部表現を整理。言語としては既存adjunctと同じ範囲にcausal teを加えただけで、外部schemaは変更なし

検証: event suite **669/669**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 11ms、新規fact query 22ms、event write 13ms、event query 19ms、日本語wiki query 30ms(median瞬間値)でCPU実用性を維持。

判断: **採用**。誤記憶防止だった#304のrejectを、より実用的なsurface保持へ進められた。残るlimitationは因果/同時/順序の意味typeを持たないsurface adjunctであること、`食べて寝た`のような動詞te-chainはmulti-eventとして未対応であること、object frameではcanonical语顺が`映画を疲れて見た`系になり自然性が落ちること、`疲れて眠かった`のような形容詞状態event自体は別schemaのままなこと。

## 2026-12-11 #306: 動詞te-chainのintransitive index(採用)

自然会話probeで、`昨日映画を見て寝た`が`映画`だけに入り`寝た？`へ答えられないこと、`昨日家に帰って寝た`が全く記憶されないことが分かった。さらに`昨日映画を見て寝なかった`は「映画を見なかった」という逆の意味へsilent corruptionし得る重大なpolarity混線だった。

実装:

- object+intransitive chain(`映画を見て寝た`/`映画を見てから寝た`)はfull surfaceをmain object topicへ入れつつ、終端intransitive topic(`寝`)へも非破壊index
- movement+intransitive chain(`家に帰って寝た`)をfull surfaceのままdestination topicへparseし、終端intransitive topicへもindex
- `映画を見た？`/`家に帰った？`の確認queryでは、te-formのfirst actionを過去形へ変換してchainのfirst event entailmentとして照合。`寝た？`側は終端intransitiveとして照合
- mixed polarity/negative chainはschema未対応のため保守的reject: `映画を見て寝なかった`、`映画を見ないで寝た`、`映画を見ずに寝た`を誤ったobject positive/negative memoryへ入れない
- `彼を笑わなかった`のような通常object negativeはintransitive negativeと同形でもchain connectorが無い限り維持
- test fixtureのdate-sensitive bugも修正: 実run日依存の`3日後`eventが固定`MEMORY_TODAY`の`来週`rangeへ混入しないようmetadataごとcleanup

検証: event suite **679/679**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 23ms、新規fact query 20ms、event write 13ms、event query 23ms、日本語wiki query 26ms(median瞬間値)でCPU実用性を維持。

判断: **採用**。full surfaceを両topicへindexするため情報を失わず、confirmation queryもfirst/last eventどちらにも答えられる。残るlimitationはchainが1つのsurface eventであり部分correctionではwhole surfaceを消す保守挙動になること、mixed polarity chainはrejectのまま、future chain(`明日家に帰って寝る`)やobjectless transitive chain(`食べて寝た`)は未対応、因果/順序typeは持たないこと。

## 2026-12-11 #307: objectless食べる/飲むとactivity chain(採用)

#306後のprobeで、bare `昨日食べた`/`昨日飲んだ`が未対応なだけでなく、`昨日食べました`がobjectless suru parserによりtopic `食べま`+`した`へsilent corruptionすることが分かった。`飲みました`も同じ型。object省略の`食べた/飲んだ`は日本語では自然なactivity叙述なので、transitive objectを invent せずintransitive-likeなactivity eventとして扱うのが安全。

実装:

- `食べた/食べました`、`飲んだ/飲みました`をactivity eventとして追加し、`食べま`/`飲みま`というgarbage topic化を防止
- future(`明日食べる`/`明日飲みます`)、negative(`食べなかった`/`飲まなかった`)、correction、cancellationを既存intransitive機構へ接続
- `いっぱい食べた`などpositive quantityもsurface保持。旧testのreject期待はcoverage拡張に伴いparse期待へ更新
- `食べて寝た`/`飲んで寝た`はfull surfaceをfirst activity topicと終端intransitive topicの両方へindexし、`食べた？`/`飲んだ？`/`寝た？`のどちら側からも照合
- `食べて寝なかった`のmixed polarity chainと、`食べて映画を見た`のactivity+object chainはschema未対応のため、garbage topic化するよりconservativeにreject

検証: event suite **692/692**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 23ms、新規fact query 11ms、event write 13ms、event query 23ms、日本語wiki query 21ms(median瞬間値)でCPU実用性を維持。

判断: **採用**。頻出なobjectless activityを自然に扱え、`食べました`系の実害bugもseed範囲では解消した。残るlimitationは`読みました`/`書きました`等他のbare transitive politeが同型の`読みま`topicへ corruptionし得ること、activity+object chain本体はreject、future chainやmixed polarity chainは未対応、object省略内容のdiscourse補完はしていないこと。

## 2026-12-11 #308: bare transitive politeの`ま`分割corruption防止(採用)

#307のprobeで、`昨日読みました`/`昨日書きました`/`昨日買いました`がobjectless suru parserによりtopic `読みま`/`書きま`/`買いま`+`した`へsilent corruptionすることが分かった。surfaceは偶然同じに見えるが、自然なactivity/topic retrievalが成立しないwrong memoryなので、coverageを invent するより先に安全側へ倒した。

実装:

- objectless suru parseで、action `した`かつtopicがひらがな`ま`で終わる分割をreject
- `勉強しました`/`ジョギングした`のような正当suru/activity nounは維持
- #307でactivity化済みの`食べました`は引き続き正しくparse

検証: event suite **693/693**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 14ms、新規fact query 12ms、event write 13ms、event query 20ms、日本語wiki query 25ms(median瞬間値)でCPU実用性を維持。

判断: **採用**。これはcoverage拡張ではなくwrong-memory防止。残るlimitationはbare `読みました`自体はhonest unknownのままなこと、`読んだ`などobjectless transitive全般のactivity化は未実装なこと、`蒸した`など`した`で終わるbare transitiveは依然fused topic noiseになり得ること。

## 2026-12-11 #309: 主要objectless transitiveのactivity化(採用)

#308では`読みました`系を安全側rejectしたが、bare `読んだ`/`書いた`/`見た`は日本語ではobject省略として自然であり、objectを推測しないままactivity eventとして扱う方が実用的と判断した。#307の`食べた`/`飲んだ`と同じframeへ拡張した。

実装:

- `見る/観る/読む/書く/作る/買う/聞く/使う/洗う/送る/渡す/開く/閉める/始める/もらう`のobjectless activityを、casual/polite past、future、negative、correction、cancellationへ接続。`読みました`はhonest unknownではなくtopic `読み`のactivity eventになる
- `読んで寝た`/`書いて寝た`などactivity te-chainもfull surfaceをfirst activity topicと終端intransitive topicの両方へindexし、`読んだ？`/`寝た？`双方から照合
- `読んで映画を見た`のようなactivity+object chainはtrue multi-event schema未対応なので、object `読んで映画`へ corrupt するよりreject
- regression中に、place adjunctの`県立ホールで`がte-chain connector `で`と混線し、`写真展を...見た`がactivity topic `見`へ誤indexされるbugを発見。chain connectorとしての`で`は`んで/いで`へ限定し、place particleとの衝突を解消

検証: event suite **704/704**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 13ms、新規fact query 12ms、event write 19ms、event query 15ms、日本語wiki query 11ms(median瞬間値)でCPU実用性を維持。smokeでは`昨日読んで寝た`→`はい。`、`昨日寝た？`→`昨日読んで寝た。`を確認。

判断: **採用**。bare transitiveの頻出seedをobject補完なしで扱えるようになり、#308のhonest unknownを実用coverageへ転換できた。残るlimitationはobject省略内容をdiscourseから補完しないこと、te-chainがtrue multi-event semanticsではなくsurface indexing近似なこと、mixed polarity/future chainはrejectのままなこと、`見`のような1文字activity topicが未知の複合語と衝突し得ること。

## 2026-12-11 #310: memory_server reliability修正(PR #7をmain採用)

別AIがIssue #5で指摘しPR #7として実装した運用bugをコードレビューした。大枠の「regex parserがモデルをバイパスしている」診断は後述の設計論点として扱うが、指摘された4件は小さく検証可能な実害だったため、PR #7のcommit `68a2b5b`をcherry-pick相当でmainへ採用した(commit `e290261`)。PR自体はmerge/closeしていない。

採用内容:

- `HIDDEN_BETA_SCALE`/`CROWD_BETA_FACTOR`をmodel本体ではなく`model.blocks`内のmemory blockへ設定。従来は属性代入先が違い環境変数が実効していなかった
- `memory_text=""`のread-only/non-write生成で`encode("")`がfallback newlineになる問題を回避し、write不要時は`update_memory`とcache clone/saveを行わない。cold startの`memory_state=None` crashも防止
- knowledge/experience/importance/fast memory保存をtemp file + `os.replace`のatomic write化
- OpenAI互換`finish_reason`をEOS/決定的応答は`stop`、max_tokens打ち切りのみ`length`へ修正

検証: 新規`test_server_reliability.py` ALL PASSED。event suite **704/704**、correction suite **165/165**、count correction suite **115/115**、replacement suite **16/16**、absolute date suite **47/47**、relative suite **34/34**、weekmonth suite **22/22**、event repetition **7/7**、realworld **82/82**、crowding **20/20+7/7**、memory scaling **49/49**。production e2eはwarm fact 16ms、新規fact query 7ms、event write 9ms、event query 18ms、日本語wiki query 10ms(median瞬間値)でCPU実用性を維持し、API応答の`finish_reason=stop`を確認。

判断: **採用**。parser coverageではなく運用 correctness の修正で、dummy newline writeの除去はcopy cache汚染と無駄な保存処理も減らす。残るlimitationはatomic writeが同一process内のcrash耐性を改善するだけでmulti-process同時書き込みを直すものではないこと、`finish_reason`はOpenAI互換の最小近似なこと、Issue #5/#6の構造提案本体は未採用の設計frontierであること。

## 2026-12-11 #311: ONNX/AOT inference compilation probe(条件付き有希望・現行では不採用)

Issue #6の提案1を検証するため、`probe_inference_compilation.py`を追加し、torch.compileとONNX exportを現行checkpointでprobeした。結論は「速度向上の天井は本物だが、現行copy-cache制御を含むproduction推論をそのままONNX化することはできない」。

結果:

- `torch.compile`: Windows環境ではInductor backendが`cl is not found`で失敗。simple Linearでも同じなのでmodel固有問題ではなくC++ compiler依存。AOTInductorもこの環境では現実的でない
- ONNX Runtime: `memory_state=None`/`update_memory=False`のstatic empty-memory proxyでは、seq len 8/16/64でeager 6.9-7.6ms→ONNX 0.77-1.34ms、**約5.4-9.0倍高速化**。数値差は最大約9e-6、argmax一致
- 非空memory stateを入力にしたcurrent control-flow exportもファイル自体は生成できるが、ONNX inputsは`idx/mem_s/keys/values`だけになり、`valid/cache_token_ids/access`はgraphへ残らない。direct-copy/chain制御はPython `.item()`/branchへ依存するためexport時の入力へfreezeされる。matched queryでは偶然一致しても、prefix/unknown queryではlogit max diff約16になり、production semanticsを満たさない
- direct/chain boostをoffにしたtensor-only proxyではmatched/unknownいずれもmax diff約4e-6でargmax一致。連続値memory read自体はONNX化可能なので、問題はcopy-cacheのPython制御・動的形状であり、numel計算本体ではない

判断: **現行では不採用だが方向は有希望**。ONNXの速度差はIssue #6の見込みを裏付ける一方、そのままexportするとdirect-copy/exact-lockの意味論が失われる。次の設計frontierは、direct/chain/episode biasをPython側へ明示分離し、copy-cache readをfixed-capacityのtensor-native graphとしてexportするhybrid inference path。それができない限りONNX本体をserverへ入れない。probe依存はoptionalで、`onnx`/`onnxruntime`とWindowsでは`vcruntime140_1.dll`が必要。

## 2026-12-11 #312: tensor-only exportable memory read probe(設計frontier突破候補)

#311で分かった制約を切り分けるため、現行memory-last checkpointのread-only連続値部分だけをtensor-only moduleとして再実装する`probe_exportable_memory_read.py`を追加した。direct/chain/episode制御は意図的に含めず、Python側へ分離する前提のfeasibility probe。

結果:

- tensor-only eager reimplementationは、direct/chainをoffにした現行modelと10/15 entriesの両stateでmax diff 0〜1.9e-6。初期版はsparse keyのintermediate normalization漏れでmax diff 1.1までズレたが、これはprobe実装側のbugとして修正し、以後は一致
- ONNX exportは`idx`のseqと`keys/values/valid`のentriesをdynamic axisにしたまま成立。10/15 entries、matched/unknown queryともmax diff 2.9〜4.8e-6、argmax一致。**copy-cacheをfixed capacity化しなくても、少なくともcontinuous readはdynamic entriesのままONNX化できる**
- 15 entriesのproxy latencyはeager 6.93ms→ONNX 1.13ms、**約6.2倍高速化**
- 別途current production modelのincremental decodeを測ると、cache hitする生成stepでも約5.7ms/forwardだった。ONNX read pathがproduction意味論を保てれば、現行serverにも実効速度効果が残る可能性がある

判断: ** production導入はまだだが、次frontierが具体化した**。必要なのはfixed-cap転換より先に、(1)episode bias/chain boostをtensor input化、(2)copy weights/queryをONNX output化しdirect-copy判定とcache access更新をPythonへ戻す、(3)`force_null_read`とcrowd betaをscalar input化、(4)exportable readと現行readの比較testを揃えること。これができればcopy-cache dynamic shapeのままhybrid ONNX inferenceを試せる。

## 2026-12-11 #313: hybrid ONNX inference採用(continuous read ONNX化+direct/chain制御Python分離) — 生成2.4倍速・全ベンチ無退行

#312のprobeをproduction化した。`onnx_inference.py`を新設し、copy-cacheの連続値readだけをtensor-native graphとしてexportし、direct-copy判定・chain追跡・episode biasはPython側に残すhybrid構成。memory blockが最終blockなので、graphは`logits/weights/cq`を出力し、Pythonがweightsからchain_prev更新・direct boost適用を行う。

設計:

- ONNX inputs: `idx/mem_s/keys/values/valid/episode_bias/chain_boost/crowd_scale/copy_enabled`。entriesはdynamic axisのまま、fixed-capacity化は不要だった
- episode biasはchain active時にPython側でゼロ化(eagerの条件分岐と一致)。chain boostはnext-entry one-hot vectorとして入力。force_null_readはcopy_enabled=0でout_c/confidenceをexactゼロ化。crowd betaはscalar input
- direct-copy判定はweights出力+`cq`とkeysのhidden部内積をPythonで再計算し、threshold/hidden_min/byte ratioをeagerと同一ロジックで適用
- 空cacheはvalid=falseのdummy entryでpadding(fp32でexp(-1e4)はexactly 0にunderflowするためsoftmax意味論を維持)
- exportはmodel hashでcache(`results/onnx_cache`)、session生成は2回目以降約113ms

検証:

- `test_onnx_control_plane.py`: exact match fact/unknown force-null/freeform/event query/empty memoryの7シナリオでeager vs ONNXの生成出力が**完全一致**(driver engagementを明示確認。初期版はdriver build失敗がsilent fallbackで隠れるvacuous testになっていた問題を修正済み)
- ONNX有効でevent 704/704、correction 165/165、count correction 115/115、realworld 82/82、crowding 20/20+7/7、memory scaling 49/49、replacement/absolute/relative/weekmonth/repetition/reliabilityすべてexit 0無退行
- per-step forward: eager incremental約4.5ms→ONNX driver約1.5-2.2ms(140 entries、**約2.5-3倍速**)。raw graph自体は1.3-2.2msで、Python marshal overheadは0.2-0.6msに留まる
- end-to-end freeform生成: 28.4ms→12.0ms(**2.37倍**)
- prod e2e: deterministic path支配のため改善は部分的(pikachu初回94→75ms、event write 13→8ms、event query 26→20ms)。出力は全一致

制限・リスク:

- fast_chain_read(graph内chain direct read)は複製していない。productionではdirect_chain_tokenが先にbypassするため到達しないが、`COPY_CHAIN_DIRECT_BYPASS=0`構成ではeagerと意味論がズレる可能性がある
- freeform生成のfp32演算順はeagerと完全には一致しない(現行テストではargmax一致)。長文freeformでは分岐し得るが、これはincremental vs non-incremental eager間でも同様
- CGI per-process実行ではsession生成113ms+初回export costが乗る。persistent serverでは1回だけ
- 依存にonnx/onnxruntimeを追加。import失敗時はwarning付きでeager fallback

採用: **default-on**(`ONNX_INFERENCE=0`でopt-out)。全ベンチマーク無退行とCPU実用性を確認済み。

## 2026-12-11 #314: neural usage probe — productionではneural generationがほぼ実行されない(Issue #5の定量的裏付け)

`probe_neural_usage.py`で自然会話16 utteranceを実HTTP handlerに流し、generate呼出・neural forward・chain bypass・write forwardを計測した。

結果(16 utterance合計):

- **neural generation forward: 0回**
- chain episode bypass(全文replay): 5回 / generate呼出: 5回 — generateが呼ばれた場合も全てdirect chain replayで完結し、model forwardは一度も走らない
- write forward pass(update_memory): 5回 — neural modelの計算は**事実上write encoding専用**
- 11/16 utteranceはgenerateすら呼ばれず、parser/canonical deterministic replyで完結(fact write ack、未知質問の定型unknown、smalltalk canonical、plan一覧)
- fact writeはknowledge_indexへの構造化格納だけでneural writeせず、query時のreconsolidationで初めてcanonical textがcopy-cacheへwriteされる設計のため、write costもquery側にdeferされている

解釈(両面):

- Issue #5の「neuralバイパス」指摘は定量的に正しい。現行productが**うまく動く範囲では**neural generationは使われず、systemは実質「neural write encoder付きsymbolic memory system」
- 逆に言えばopen-domain generation能力はproductに存在しない。neural generationが必要な場面では「知りません」定型か低品質freeformに落ちる
- したがってbase-modelのgeneration品質向上や学習スケールアップは**依然として優先度が低い**(#313のONNX generation高速化も現行behaviorにはほぼ効かない)。効くのはwrite encoding品質、parser/coverage、retrieval設計
- 一方でwrite pathはまだeager PyTorchのまま。productionでneural計算が実際に走るのはwriteなので、もしwrite costが問題になるなら最適化対象はwrite側(prod e2eでは6-19msで実用域だが、reconsolidation多重write時は増え得る)

frontier更新: generation scale-upではなく、(1)parser/distillationの設計級改善、(2)write encodingの正確性検証、(3)utterance-level discourse、(4)必要になった時点でwrite pathのONNX化、が上位。

## 2026-12-11 #315: favorite query variation対応+interrogative write corruption修正(garbage leak根絶)

#314のfuzzy retrieval probe(`probe_fuzzy_retrieval.py`)で実bugを2件発見し修正:

1. **garbage leak**: `好きな果物は何？`→`すレ`、`好きな果物って何？`→`たたはい。`のように、自然なfavorite query variationがneural freeform garbageをそのままユーザーへ返していた。原因は二重で、(a)favorite query regexが厳密形`好きなXは？`のみ対応、(b)honesty fallbackが`好きな`始まりを無条件exemptしていた。exemptionはwrite保護目的だったが、is_fact_writeはinterrogativeを常にrejectするためexemptはunrecognized入力の保護にしか効いておらず、garbage leakの盾になっていた
2. **interrogative write corruption(更深い既存bug)**: `好きな果物は何ですか？`が`latest_user_memory_text`のunanchored regex `好きな(...)は(...)です`にマッチし、疑問詞`何`がfactのaspectとしてknowledge_indexへ**書き込まれていた**(`user:果物`が`["りんご","何"]`に汚染)。end-anchor(`です[。]?$`)で修正

修正:

- `FAVORITE_QUERY_RE`を追加し、`は何？/って何？/って？/はなに？/は何ですか？/はなんですか？/ってなん？`等のvariationをtopic抽出可能に。`canonical_user_text`でcanonical形`好きなXは？`へrewriteしexact episode matchを保証
- handlerのfq判定を共有regex化、honesty fallbackから`好きな`exemptionを除去
- write regexをend-anchor化

検証: probe 9ケースでhit 7/9・残2はtypo/ synonymのhonest unknownでgarbageゼロ。event suite 947 assertions false 0(新規favorite variation test 6件追加)、correction 165/165、count correction 115/115、realworld 82/82、crowding 20/20+7/7、memory scaling 49/49、reliability pass、全てONNX default-onで無退行。

所感: fallback安全網があるとparser variationの未対応が「honest unknown」に落ちるため、garbage露出事故は構造的に消えた。fuzzy retrievalの残gapはtypo/ synonymだが、これらをhonest unknownで返すのは現行設計思想(誤記憶より正直な未知)に合致する。

## 2026-12-11 #316: casual correction/write variation対応(自然会話probe round2)

`probe_natural_conversation2.py`で realistic utteranceを診断し、fallbackに落ちる realistic gapを修正:

修正:

- **て-negative correction**: `いや、今日寿司食べてない`/`やっぱ61日前オペラ見てない`が`なかった`形へ正規化され既存negative correction machineryへ乗るように。`normalize_te_negative`はichidan/suru系のみ正しく変換し、godan音便形(`行ってない/飲んでない`)は非文法形になりparse失敗=従来通りのhonest fallback(意図的スコープ)。applyはcorrection/cancellation parser入口のみで、`negative_write`判定がunrewritten restを使うbugも修正
- **bare やっぱ**: CORRECTION_PREFIX_REに追加(やっぱりのみだった)。`やっぱ今日寿司食べてない`が過去event correctionとして動作
- **って-write**: `好きな食べ物って寿司なんだ`がfavorite writeとして学習されるように。FAVORITE_FACT_REをって-frame対応、なんだ/なのですcopula正規化、疑問詞value guard追加
- **なんか time query**: `明日なんかある？`がfuture time queryとしてparseされplan retrievalに到達(以前はFact queryに誤routingされtopic `明日なんかある`の意味不明unknownになっていた)
- **casual experience query interrogative guard**: `何を覚えてる？`がtopic`何`の経験queryとして意味不明replyになるのを防止(疑問詞はtopicにしない)

検証: correction suite false 0(te-negative/やっぱ/って-write新規test追加)、event 947 assertions false 0、realworld 82/82、count correction 115/115、crowding 20/20+7/7、memory scaling 49/49、weekmonth/reliability無退行。全てONNX default-on。

残gap(honest fallbackのまま、意図的): godan音便て-negative(`行ってない`)、particle-less movement cancel(`歯医者行かない`)、bare correctionの複数event ambiguity(安全側rejectは設計通り)、`昨日何もしてない`のnegative existence、`映画は面白かった？`のevaluative質問。

## 2026-12-11 #317: copy-cache persistence最適化(query latency 1.4-1.7x)

latency profileで read-only query 1回につき `atomic_torch_save` が2回(各~38ms)走ることを発見。fast weights(memory.pt)は knowledge_index/experience_index(JSON)から再構成可能なderived cacheなのに、query毎にdisk persistしていた。

修正:

- `reconsolidate_text`: index由来のreconsolidationではdisk saveしない。cold processは初回query時に数msで再encodeするだけで、38ms saveより常に安い
- `generate`: fast weightsのsaveを`write_ids`がある時(実際にmemory writeが起きた時)だけに限定。read-only generationではsaveしない
- `test_server_reliability`: `memory.pt`存在assertを実contractへ更新 — knowledge.json永続化 + cold restart(memory_state=None)後のretrieval正確性

結果(in-process、cache cold worst caseでmemory_state reset込み): fact-write 11.8→7.4ms、fact-query 33.9→20.4ms(mean)、min 20.6→12.0ms。correctness変化なし。

検証: event 947 assertions false 0、correction/count correction/realworld/crowding/memory scaling/weekmonth/reliability全て無退行(ONNX default-on)。

注: CGI per-process環境では毎request新規processなので、従来は全queryで76ms分のsave costが乗っていた。この環境では効果が特に大きい。非derived write(freeform会話memory)は従来通りwrite時にpersistされる。

## 2026-12-11 #318: prod e2e latency再測定(#313/#317反映後)

`probe_production_e2e.py`(hermes_knowledge.json実データ、3回試行)の現状値:

- pikachu初回cold query: 87-91ms(複数aspect長文factのwrite-encoding支配。ONNX化前比較で大きな変化なし — costはwrite側なので)
- pikachu warm repeat: 7ms
- wiki cold query(日本語/アジア): 25-45ms
- fact write: 7ms、event write: 9ms
- event query: 21-27ms、unknown query: 3ms

結論: 全てCPU実用域。残るcold costはwrite-encodingで、これは#314の知見(neural=write専用)と一致。write path自体は既に数ms/entryなので、さらなる最適化よりparser/discourse設計frontierの方が価値が大きい。

## 2026-12-11 #319: semantic duplicate write-time merge(不採用・negative result)

past event敬常体restatement(`昨日映画を見た`+`昨日映画を見ました`)がindex内に2 surface残る問題に対し、write時に既存surfaceへcanonicalizeしてmergeする変更を試みたが**不採用**。

理由:

- 既存設計は意図的にnondestructive(index両surface保持、display側で`without_duplicate_past_surfaces`dedupe)で、`test_server_event_memory.py`の`semdup_*`テスト群(14件)がこの契約を明示的にencodeしていた
- merge版はcount semanticsを悪化させた: restatement(同一occurrenceの言い換え)が`2回`表示になってしまう。現行nondestructive版はcount==1 guard付きgroupingで正しく1 occurrence扱い
- baseline計測で user-visible behaviorは既に正しいことを確認: display dedupe正確、correctionは両surfaceをまとめてcollapse、count queryはgroup-aware

教訓: index重複はmemory効率上のnoiseだがcorrectness問題ではない。effortはuser-visible bugへ向けるべき。semantic duplicate自体は解決済みとみなしてよい。

## 2026-12-11 #320: も含有i-adjectiveのmid-word split corruption修正

自然会話probe round3で発見: `昨日の映画おもしろかった`(評価コメント)が`はい。`で受理され、topic `の映画お`+event `昨日の映画おをしろかった`というgarbage memoryとして記憶されていた。queryでは「覚えていません」になるためwrite自体がsilent corruption。

原因: additive-も write pattern(`EVENT_MO_WRITE_RE`)のactionがopen `[^。？]{1,30}(?:ました|した|た|だ)`で、もを含むi-adjective(`おもしろかった`/`楽しかった`等)が単語途中でsplitされていた。system内の他のwrite pathは全てcurated action listを使うのがhouse styleなのに、このpathだけwildcardだった。

修正:

- mo-write actionを`EVENT_DROP_WO_ACTIONS` curated listへ統一(打った/咲いたを追加)
- `メールもらった`用のwo-drop優先guardはobsolete化(curated listで`らった`はmatchしない)ので除去し、mo-parseを常に優先
- 副作用で直ったケース: `手紙ももらった`が正しくadditive parseされるように

検証: event 951 assertions false 0(adjective rejection/additive両方のtest追加)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability全て無退行。

残gap(round3 probeより): `きのこは嫌い`のnegative/evaluative fact、`また明日`等のsmalltalk、`朝ごはん食べて会社行った`のparticle-less chain。いずれもhonest fallbackで破綻はしない。

## 2026-12-11 #321: CGI architecture誤認の訂正(記録のみ)

#313/#317で「CGI per-process環境では毎request新規process」という前提でcost評価していたが、実際のproduction構成(`cgi-bin/memory_chat.py`)はCGI自体がpersistent backend(port 8000常駐`memory_server.py`)へのthin bridgeで、backendが落ちていればdetached spawnするだけだった。つまりONNX session作成costもprocess起動costもrequest毎には乗らず、#317のsave削減効果はpersistent serverでそのまま有効だが「CGI環境で特に効果大」という注記は誤り。prod e2e probe(in-process server計測)はproduction構成と一致しており、値はvalid。

教訓: deployment構成を仮定で書かず、`docs/xampp-setup.md`と`cgi-bin/`を先に読むべきだった。

## 2026-12-11 #322: negative fact retraction(事実の撤回)

probeで発見: positive fact correction(`訂正、XはZです`)は動いたが、`いや、東京は日本の首都じゃない`の撤回はfallbackだった。ユーザーが誤って教えたfactを消す手段がなかった。

実装: `parse_fact_retraction` — correction prefix + `XはYじゃない/ではない/じゃありません/ではありません`で、**実際にindexにあるaspectとexact一致する時だけ**削除。aspectが無ければhonest fallback(嘘の撤回をackしない)。topicの全aspectが消えたらtopic自体も削除。`好きなX`はfavorite keyへcanonicalize。

検証: correction suite false 0(新規test: multi-aspect topicから1つ削除し残り保持、unknown retraction honest、favorite retraction)、event 951、count/realworld/crowding/memory scaling/reliability全て無退行。

スコープ外: `高くない`等のi-adj否定撤回(`くない`形はaspect復元が形態素解析なしでは脆弱なので未対応)、否定factの記憶自体(従来通りreject)。

## 2026-12-11 #323: memory inventory query(何を覚えてる？)

probeで発見: `何を覚えてる？`がfact query pathに誤routingされ、`何を覚えてるについてはまだ知りません`というnonsense topic応答になっていた。memory中心システムでinventory queryは高頻度のはずなのに未対応。

実装: `何を覚えてる/いますか`/`覚えていることを教えて`/`記憶を全部教えて`/`何を記憶してる`をfact queryより先にinterceptし、deterministic inventory応答。形式: `N件のfactとM件の経験を覚えています。`+fact文(最大3件)+`経験: topic・…`(最大5件)。空なら`まだ何も覚えていません。`

検証: event 953 assertions false 0(test追加: 163 topics規模でもcompact応答)、correction/count/realworld/crowding/memory scaling/reliability全て無退行。

limitation: importance orderingなし(insertion order)、件数超過分のpagingなし、`何でも覚えてる？`(yes/no強調形)は未対応でhonest fallback。

## 2026-12-11 #324: 行ってきた(round-trip movement)対応

probe round4で`昨日ジムに行ってきた`がfallbackと確認。日常会話で非常に頻出のround-trip movement。`MOVEMENT_PAST_ACTIONS`に`行ってきました/行ってきた`を追加し、surface保持で記憶。correction(`いや、...行かなかった`)もcross-form matchで動作確認。

検証: event 960 assertions false 0(test追加: write/query/cancel)、correction/count/realworld/crowding/memory scaling無退行。

同probeの残gap(全てhonest fallbackで破綻なし): particle-less movement(`ジム行ってきた`)、`今日は早く寝る`(今日はpast+future混在でdesign上reject)、`食べちゃった`のcanonical化(surface保持で記憶はされるがcorrection matchは弱い。形態素解析なしの`書いちゃった`型godanと`見ちゃった`型ichidanの区別がつかないためcanonical化は不採用)。

## 2026-12-11 #325: sentence-final って(hearsay)のfact value汚染修正

probeで発見: `東京は日本の首都だって`が受理され、aspect `日本の首都だって`として記憶、retrievalで`日本の首都だってです。`という文法的に壊れた応答になっていた。sentence-finalの`って/だって`はhearsay/強調の接助でfact内容ではない。

修正: `strip_hearsay_particle`をgeneric/favorite/copulaless fact parts全てに適用し、語尾の`って/だって`を除去してからparse。mid-sentenceのtopic marker って(`好きな食べ物って寿司`)には影響なし。

検証: correction suite false 0(新規test: generic/favorite両hearsay+topic-って併存)、event 960、count/realworld/crowding/memory scaling無退行。

注: hearsayとしての不確かさは記録しない(ユーザーがagentに教える意図の発話としてfact化)。quotation hearsay event(`友達が...見たって`)は従来通りhonest fallback。

## 2026-12-11 #355: 入るmovement追加と`行ってきた`cross-form retrieval修正

- **misleading response修正**: `コンビニに行ってきた`記憶への`コンビニに行った？`が`覚えていません`と返していた(#339と同じlying class)。tekita completiveはmovementを含意するので、movement te-map限定でbase formへnormalizeして照合。object動詞の`見てきた`はichidan/godan conversionがlexicon依存なので安全側に非merge(documented)。
- `温泉に入った`がhonest fallback——入るをmovement lexicon全面(past/future/negative/te/cancel/キタ形)へ追加。`銭湯に行った？`が`入った`eventにmatchしないことも確認。

## 2026-12-11 #363: `あそうだ`interjectionと`何するんだっけ`casual query

- full-history multi-turn probeで発見: `あそうだ、/そういや、`がstripされずwrite化失敗、`来週末何するんだっけ`がfallback。interjection stripへ`(あ)?そうだ/そういえば/そういや`追加(いずれもcomma必須でcontent use保護)、future queryへ`するんだ/するの`+`っけ`対応。
- probe確認: `他には？`はlisting文脈なしでのfallbackは正しい挙動、`ともみと`未登録人名はcompanion lexiconの限界(documented)。

## 2026-12-11 #365: plan redate `明後日に変更になった`

- plan管理probeで発見: `いや、明後日に変更になった`がhonest fallback——date-only correction(#353)は`だ/だった`endingsのみだった。`に変更(になった/です/だ)`を追加。plan移動はdate metadata rebuild込みで正しく動作(明日→明後日で予定query両方正解)。

## 2026-12-11 #366: retrospective frame `昨日のことだけど`

- `昨日のことだけど、昼にラーメン食べた`がhonest fallback——frameは時間語の再提示で情報量ゼロなのでstrip。``制御文字trap3度目の再発——heredoc python stringの``がoctal解釈される連鎖。chr()連結fixerで修正。今後backreferenceを含むpatchはwrite toolでscriptを書く運用とする。

## 2026-12-18 #1059: negative suru quantity correction(いや、3時間確認しなかった / いや、3時間だけ)

- 問い: #1058残件だった negative suru quantity correction(`昨日2時間確認しなかった`→`いや、3時間確認しなかった` / `いや、3時間だけ`)を target replacementへ開通できるか。
- 発見: negative correction pipelineは intransitive/movement/objectの negative quantity target branchを持つが suruはなく、bare duration correction chainも suru partsを認識しなかった。suru negative memoryの shapeは `time+adjunct+quantity+topic+negative_action` で、intransitiveと同じ prefix quantity配置のため `split_event_action_quantity` がそのまま使えた。
- 設計: `negative_duration_quantity_suru_event_parts` helperを追加し、negative correction pipelineの input parseへ `suru_event_action_parts`、target branchへ negative suru、bare duration correction chainへ suru partsを追加。same topic/time/action/adjunctの single-date negative targetだけを strict duration同士で replacementし、target register/time/adjunct/clockを保つ。count/length/malformed numeral、wrong time/action/adjunctは開けない。
- 検証: game1059 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外)。full-action/bare `だけ`、polite cross-register両方向、explicit same-time、kanji/fullwidth/30分、adjunct drop/same/wrong、clock preservation、replacement後の new exact query echo/old query fallback/positive same-quantity contradiction echo/recallを pin。wrong time/action/adjunct、count、length、malformed、same-quantity noopは non-mutation/fallbackを pin。event suite 1660 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm)は full-action correction avg 132.1ms、bare correction avg 117.1ms。object negative control avg 47.6msより高いが negative pipeline surrogate scan cost(#1058 backlog)と同根でCPU実用範囲、ai-chat #1059/id973
- 境界: positive inverse(`いや、3時間確認した`)は independent positive writeで negative memoryと矛盾併存する残件(#1050でobjectはclosure)。positive targetへの polarity+quantity simultaneous correction、negative length/count suru、unit conversionは残る。

## 2026-12-18 #1058: negative duration suru write exact scope(昨日2時間確認しなかった)

- 問い: backlogだった negative duration suru writeを、#1046 intransitive/#1049 objectと同じ narrow exact scopeで開けられるか。`昨日2時間確認しなかった` は honest fallbackだった。
- 発見: blockerは2段だった。(1) negative suru frameが全quantityを blanket rejectしていた、(2) `NEGATIVE_UNSUPPORTED_MODIFIER_RE` gateが durationを含む negative inputを捕まえて movement/intransitive/objectだけを試し hard-Noneに落としていた(suruは gate chainに無かった)。bare negative suruの query scope semantics自体は object/intransitive negative durationと同じ narrow exact scopeに乗ることが probeで確認できた。
- 設計: strict duration(`TIME_DURATION_QUANTITY_FULL_RE`)だけを受け、length/counter/count/malformed numeralは honest fallback維持。surfaceは positive canonicalと同じ quantity前置。modifier gate chainへ `parse_negative_suru_write` を最後尾に追加し、parts extractionへ `suru_event_action_parts` を追加する最小差分。exact negative queryと same-quantity positive query(contradiction evidence)と recallは echo、bare positive/bare negative/different-quantity queryは scope外。#1049の suru rejection pinと `numeric_quantity_negative_rejected` の suru caseは意図的coverage更新(count object/movement rejection pinは維持)。
- 検証: game1058 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外)。ASCII/kanji/fullwidth write、cross-notation exact query echo、30分/時間半、polite write/cross-register echo、clock/timeless/adjunct preservation、non-dual stem(練習)、length/count/counter/malformed non-writeを pin。event suite 1659 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm)は negative duration suru write avg 6.3ms、exact query avg 14.2ms(object negative control 11.4msと同程度)、ai-chat #1058/id971(typo訂正 id972)
- 発見(副次): bare negative suru write(`昨日確認しなかった`)は pre-existingで avg 543msの高コスト。変更前HEADでも parse-level 140msで、negative pipelineの深い surrogate scanが原因。quantity negativeは modifier gate short-circuitで速い。negative write pipeline costは別backlog。
- 境界: negative suru quantity correction(`いや、3時間確認しなかった`)、polarity inverse、negative length/count suru、unit conversion、object negative length/countは残る。

## 2026-12-18 #1057: suru quantity correction lifecycle(いや、2時間確認した / いや、確認した / いや、3時間確認した)

- 問い: #1056のwrite修正を土台に、suru quantity correction lifecycle(duration replacement、addition/removal)を開けられるか。#1036はlength both-quantity replacementだけで、duration replacementと addition/removalは independent writeのduplicateだった。
- 発見: suru correction branchは length-only both-quantity gateで、suru event shapeは movementと同じ `time+adjunct+quantity+topic+action` だったため、#1055と同じ constructorがそのまま再利用できた。objectless inputは suruでは topic自体が activity nounなので objectのような cross-topic inheritance問題がなく、設計が最も単純だった。
- 設計: object/movementと同じく、correction contextの positive suruに限り bare positiveへの quantity追加を target refinement、quantity positiveからの quantity省略を target broadening、both-quantityを replacementとして扱う。same topic/time/action/adjunctの single-date positive targetだけを replacementし、target time/adjunct/clockを保つ。quantity familyは duration/length(`ACTION_QUANTITY_CORRECTION_FULL_RE`)に限定し、count、malformed numeral、wrong time/action/adjunct、future targetは開けない。#1036のlength both-quantity replacementはこの一般形に absorbされる。
- 検証: game1057 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外)。addition/removal/replacement、polite input、explicit same-time、kanji/fullwidth/30分、adjunct drop/same/wrong、clock preservation、length addition/removal/replacement、replacement後の bare/exact/cross-notation query/recallを pin。wrong time/action/adjunct、future target、count、malformedは non-mutation/fallbackを pin。event suite 1658 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm)は addition avg 35.8msで noncontrol avg 38.0msと同程度、removal avg 123.1ms・replacement avg 123.6msは movement/objectと同じ positive correction target-scanの既存コスト帯、ai-chat #1057/id970
- 境界: これで positive quantity correction lifecycleは intransitive/object/movement/suru全frameで closure。count quantity addition/removal、negative duration suru write/correction、unit conversion、negative count、object negative length/count、objectless やった/編んだ quantity write、object negative adjunct entailment scopeは残る。wrong time/action/adjunctの independent positive writeは意味上共存し得る既存contract。

## 2026-12-18 #1056: objectless suru/drop-wo duration quantity write corruption fix(昨日2時間確認した)

- 問い: suru correction調査の前提として、`昨日2時間確認した` の objectless suru duration writeが truthfully開通しているか。
- 発見: corruptionだった。drop-wo frameの clock groupが `2時間` の先頭 `2時` を時刻として部分captureし、残り `間` を object化して `昨日2時間を確認した` という nonsense memoryを topic `間` に ack裏で書いていた(write-ack lying)。`3時間半` は quantity `3時間`+topic `半`、`30分` は topic `3`+quantity_late `0分` の digit split、漢数字/fullwidthでも同じクラス。さらに object wo-drop input `昨日2時間映画見た` も clock stealで topic `間映画` へ corruptしていた。clock pattern `時(?!間)` の lookaheadは EVENT_CLOCK_TIME_RE に既存だったが drop-wo frameにはなかった。
- 設計: (1) drop-wo clock groupに `時(?!間)` lookaheadを追加するだけでは quantity fragment化した dual-suru steal(topic `確認`+action `確認した` の overlap split不能による backtrack corruption)が残るため、(2) count-first dual-suru guardを拡張し、quantity+topic+quantity_lateの結合が duration quantityだけで構成される場合は action問わず drop-wo candidateを破棄する。real objectが quantity fragmentだけで構成されることはないため安全で、suru noun(`確認`/`予約`/`練習`/`注文` 等)はsuru frameが正しくreparseし、non-suru objectless(`2時間編んだ`/`2時間やった`)はcorruptionではなくhonest fallbackになる。
- 検証: game1056 fixture(deepcopy isolation。確認/予約/練習/注文/映画は fixed stem lexicon nounで static grep 0にできない既存例外、#1036と同じクラス)。duration全notation(ASCII/kanji/fullwidth/時間半/30分)write、exact/cross-notation/bare query/recall、polite、half/minutes digit-split guard、pseudo-topic非生成、non-suru honest fallback、object wo-drop repair(`昨日2時間映画見た`→`昨日映画を2時間見た`)、clock/length/count non-regressionを pin。event suite 1657 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm)は write avg 4.0-5.4ms、bare query avg 12-13ms。exact quantity queryは avg 63ms(variance大)でintransitive/object control(13-16ms)より高いが、このtruthful query surface自体が今回新設でcorruption時代のbaselineは存在せずCPU実用範囲、ai-chat #1056/id969
- 境界: suru durationの correction lifecycle(both-quantity replacement、addition/removal)は未開通で `いや、3時間確認した` は truthful independent write(duplicate)のまま。negative duration suru write/correction、objectless やった/編んだ の quantity write、unit conversion、negative countは残る。

## 2026-12-18 #1055: movement positive quantity addition/removal(いや、2時間測光所に行った / いや、測光所に行った)

- 問い: #1054残件だった movement positive targetへの quantity addition/removalを開けられるか。bare movement positive (`昨日測光所に行った`) への correction (`いや、2時間測光所に行った`) は元memoryを残して timeless duplicateを作り、quantity movement positive (`昨日2時間測光所に行った`) への bare correction (`いや、測光所に行った`) も duplicateになっていた。
- 発見: movement positive correctionは #1038/#1041で both sides quantity限定だった。movement eventでは quantityが action prefixの先頭に置かれ、`movement_event_action_parts` の `parts[0]` に quantity+adjunctが混在するため、#1053と同じ `split_event_quantity_prefix` で quantity/adjunct/bare残留を分ければ objectより単純に addition/removalへ拡張できた。
- 設計: correction contextの positive movementに限り、bare positiveへの quantity追加を target refinement、quantity positiveからの quantity省略を target broadeningとして扱う。explicit movement input(に/へ particleまたは ni-drop)と destination topic一致を要求し、same action/time/adjunctの single-date positive targetだけを `quantity_corrected_movement_event` で replacementする。target time/adjunct/clockを保ち、quantity familyは duration/length(`ACTION_QUANTITY_CORRECTION_FULL_RE`)に限定する。count、malformed numeral、wrong time/destination/action/particle/adjunct、future targetは開けない。objectless input (`いや、2時間行った`/`いや、行った`) は movement frameを持たないため object #1054の objectless inheritanceとは非対称に independent writeのまま、canonical after-particle input (`測光所に2時間行った`) も movement frame外で残る。
- 検証: game1055 fixture(deepcopy isolation。測光所/灯台岬は insertion前 grep 0)。explicit/ni-drop/polite input、duration/length addition/removal、explicit same-time、kanji/fullwidth/30分、adjunct drop/same/wrong、clock preservation、replacement後の bare/exact/cross-notation query/recallを pin。wrong time/destination/action/particle、future target、count、malformedは non-mutation/fallbackを pin。event suite 1656 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 4.5ms/query avg 15.6ms。addition avg 36.7msで noncontrol avg 36.5msと同程度。removal avg 123.6msは既存 both-quantity replacement control avg 123.9msと同程度で、bare-form positive correction経路の既存コスト dominant、ai-chat #1055/id968
- 境界: suru/count quantity addition/removal、unit conversion、negative count、object negative length/count、suru negative duration write/correction、object negative adjunct entailment scopeは残る。objectless movement inputの target inheritance、canonical after-particle movement quantity inputは残る。wrong time/destination/action/particleの independent positive writeは意味上共存し得る既存contract。

## 2026-12-18 #1054: object positive quantity addition/removal(いや、2時間見た / いや、見た)

- 問い: #1026残件だった object positive targetへの quantity addition/removalを開けられるか。bare object positive (`昨日長編映画を見た`) への correction (`いや、2時間長編映画を見た` / `いや、2時間見た`) は元memoryを残して timeless duplicateを作り、quantity object positive (`昨日長編映画を2時間見た`) への bare correction (`いや、長編映画を見た` / `いや、見た`) も duplicate/cross-topic writeになっていた。
- 発見: object full-action correctionは #1026で both sides quantity限定だった。objectless inputは topic `見` の独立writeになり、explicit object inputは同じobject topicへ timeless duplicateを足していた。object eventでは quantityが action slot (`parts[1]`) に入る一方、adjunct/clockは object prefixまたは `parts[0]` に残るため、#1053の intransitive constructorより既存 `quantity_corrected_object_event` の方が surface preservationに合う。
- 設計: correction contextの positive objectに限り、bare positiveへの quantity追加を target refinement、quantity positiveからの quantity省略を target broadeningとして扱う。objectless inputは discourse targetの object topicを引き継ぎ、explicit object inputは topic一致を要求する。same action/time/adjunctの single-date positive targetだけを replacementし、target time/object prefix/adjunct/clockを保つ。quantity familyは #1026と同じ replacement-supported object duration/length/counterに限定し、count、malformed numeral、wrong time/object/action/adjunct、future targetは開けない。both sides quantityの既存 replacementは変えない。
- 検証: game1054 fixture(deepcopy isolation。長編映画/梱包紐は insertion前 grep 0)。explicit/pre-object/canonical/objectless input、duration/length/counter addition/removal、polite input、explicit same-time、kanji/fullwidth/30分、adjunct drop/same/canonical、clock preservation、replacement後の bare/exact/cross-notation query/recallを pin。wrong time/object/action/adjunct、future target、count、malformedは non-mutation/fallbackを pin。event suite 1655 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 7-10ms/query avg 12-15ms。addition avg 35.8-36.5msで explicit addition control avg 34.7-35.7ms・既存replacement control avg 28.5-29.8msと同程度。bare removal avg 123.5-127.9msだが、bare-form wrong-time control 131.8ms・intransitive bare control 133.5msも同程度で、replacement自体より bare-form correction経路の既存コストが dominant、ai-chat #1054/id967
- 境界: movement/suru/count quantity addition/removal、unit conversion、negative count、object negative length/count、suru negative duration write/correction、object negative adjunct entailment scopeは残る。wrong action/object/timeの independent positive writeは意味上共存し得る既存contract。removal入力は #1053と同じく contrastiveなdetail correctionとして扱う。

## 2026-12-18 #1053: intransitive positive quantity addition/removal(いや、2時間笑った / いや、笑った)

- 問い: #1023残件だった input quantityなし/target quantityなしの positive intransitive correctionを開けられるか。bare positive (`昨日笑った`) への full quantity correction (`いや、2時間笑った`) は元memoryを残したまま timeless `2時間笑った` を追加し、quantity positive (`昨日2時間笑った`) への bare correction (`いや、笑った`) も元memoryと timeless `笑った` が残る duplicate corruption になっていた。
- 発見: positive full-action correctionは both sides quantityを要求し、addition/removalを設計上除外していた。`母と2時間` のような quantity付きprefixは既存 splitterで adjunct+quantityへ分解できるが、`母と`/`10時に` だけのprefixは actionなしなので particle終端でも bare residual扱いだった。そのため addition/removalで target adjunct/clockを保つ道がなかった。
- 設計: correction contextの positive intransitiveに限り、bare positiveへの duration/length quantity追加を target refinement、quantity positiveからの quantity省略を target broadeningとして扱う。same topic/action/time/adjunctの single-date positive targetだけを replacementし、target time/adjunct/clockを保って input action surfaceを使う。prefix専用splitterでは particle終端residualを adjunctとみなす。count quantity、malformed numeral、wrong time/action/adjunct、future target、object/movement/suruは開けない。both sides quantityの既存 replacementは変えない。
- 検証: game1053 fixture(deepcopy isolation。笑いは insertion前 grep 0。泳ぎは length-natural な fixed-stem exception)。duration/length addition/removal、polite input、explicit same-time、kanji/fullwidth/30分、adjunct drop/same、clock preservation、replacement後の bare/exact/cross-notation query/recallを pin。wrong time/action/adjunct、future target、count、malformedは non-mutation/fallbackを pin。event suite 1654 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 8-9ms/query avg 15-24ms。target addition avg 42.3-44.1ms、removal avg 33.1-40.2msで、既存 quantity replacement control avg 35.8-37.8msと同程度、ai-chat #1053/id966
- 境界: object/movement/suru/count quantity addition/removal、unit conversion、negative count、object negative length/count、suru negative duration write/correction、object negative adjunct entailment scopeは残る。removal入力 (`いや、笑った`) は polarity denialでも読めるが、positive targetへの `いや` 付き入力なので contrastiveなdetail correctionとして扱う。count target/inputは occurrence-count専用設計へ残し、今回は replacementしない。

## 2026-12-18 #1052: no-quantity explicit positive inverse(いや、無声映画を見た)

- 問い: object negative duration memory (`昨日2時間無声映画を見なかった`) への explicit positive inverse (`いや、無声映画を見た`) が、negative memoryを残したまま timeless positive writeを追加する duplicate corruption になっていた。objectless `いや、見た` は既に retraction replacementへ開いているのに、explicit object formだけ narrow quantity scopeに阻まれているのか。
- 発見: `positive_inverse_correction` は explicit object inputを `positive_correction_negative_candidate` へ渡すが、object branchの `correction_action_matches` が negative action側の duration quantityと positive action側の quantity欠落を raw mismatchとして拒否していた。そのため candidateが解決せず、`positive_correction_fallback_write` の設計どおり independent positive writeが積み上がっていた。inverse adjunct matcherには「correction-prefix positive assertionは narrower negativeを retractできる」という既存設計があり、quantityだけが例外的に残っていた。
- 設計: correction contextの positive inverseに限り、object negative duration targetへの no-quantity positive inputを duration省略の retractionとして認める。target quantityは引き継がず、inputが言った bare positive factへ置き換える。query/write plain matcherでは引き続き positive bareと duration negativeを同一矛盾扱いしない。same object/actionと adjunct制約だけを見て、wrong object/action/adjunct/timeや future targetは targetを消さない。quantity付きpositive inverseは #1050 の exact quantity replacement、objectless bare inverseは従来経路に残す。
- 検証: game1052 fixture(deepcopy isolation。無声映画は insertion前 grep 0)。explicit positive inverse、polite input、explicit same-time、kanji/fullwidth/30分/polite negative target、replacement後 exact positive query/recallと old-negative non-echo、adjunct drop/same/canonical、clock drop、wrong time/object/action/adjunct non-mutation、future target non-mutation、quantity positive inverse/objectless inverse/bare negative inverse controlを pin。direct matcherでは inverse correctionだけ quantity省略を許し、plain matcherでは拒否することを pin。event suite 1653 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 6-7ms/query avg 12-14ms。target explicit inverseは repeated 3xで avg 125.8-144.3msで、objectless inverse control avg 126.8-136.0ms・quantity inverse control avg 141.2-146.5msと同程度。no-quantity inverse経路はもともと重く、新規悪化差は見えない。host noiseでtarget max 229.6ms/control max 247.8msを観測、ai-chat #1052/id964
- 境界: object negative length/count、negative count、suru negative duration write/correction、quantity addition/removal、unit conversion、object negative adjunct entailment scopeは残る。wrong adjunct/object/action/timeの independent positive writeは意味上共存し得るため今回も残すが、correction prefixの contrastive意味までは解釈していない。clockは objectless inverseと同じく保持しない。

## 2026-12-18 #1051: positive object polarity+quantity simultaneous correction(昨日2時間短篇映画を見た→いや、3時間短篇映画を見なかった)

- 問い: #1050残件だった positive object targetへの polarity+quantity simultaneous correction (`昨日2時間短篇映画を見た`→`いや、3時間短篇映画を見なかった`) を、positive memoryを残したまま fallback するのでなく quantity+polarity replacement として開通できるか。
- 発見: negative correction inputは #1049/#1050で parse可能で、negative target側の object duration correctionもあった。しかし positive object target側は intransitive/movement用 helperだけで、object eventの quantityが action slot (`parts[1]`) に入る shapeを認識しなかった。same quantityの polarity-only correctionと bare quantity retune (`いや、3時間だけ`→positiveのまま quantity置換) は既存経路で開通していた。
- 設計: positive object duration targetを #1050の object quantity partsから認識し、same topic(explicit object入力のみ)/time/action pair(polarity cross-match)/adjunct制約と duration unit class一致を要求する。replacement surfaceは targetの time/object prefix/adjunctを保ち、input quantityと input negative action surfaceを使う。objectless入力は topic未指定の correction inputとして扱い、explicit object入力は同じtopicだけを許す。input adjunct省略は削除ではなく target adjunct保存。quantityが変わる simultaneous correctionだけをこの経路で扱い、same quantityは既存 generic negative correction、bare `だけ`は polarityを変えない既存positive quantity retuneに残す。cross-type、count、malformed numeral、time mismatch、wrong object/action/adjunct、quantity addition、future plan targetは開けない。
- 検証: game1051 fixture(deepcopy isolation。短篇映画は insertion前 grep 0)。explicit/objectless/canonical correction、corrected exact negative query/positive contradiction query/recallと old-positive non-echo、explicit same-time、30分、fullwidth notation、polite input/target cross-register、adjunct same/explicit/drop、clock+adjunct preservation、topic `は`を pin。wrong time/object/action/adjunct、length/count cross-type、malformed numeral、quantity addition、future targetは non-mutation fallbackを pin。same-quantity negative correctionと bare positive quantity retuneは既存closure維持。#1050/#1049の positive target different-quantity negative correction fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1652 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 6-7ms/query avg 12-17ms。target simultaneous correctionは repeated 3xで avg 56.8-59.2ms (object negative-negative control avg 45.3-47.3ms、intransitive simultaneous control avg 44.9-47.0ms)。host noiseでmax 203.0msを観測、ai-chat #1051/id963
- 境界: quantity addition/removal、object negative length/count、negative count、suru negative duration write/correction、unit conversion、timeless negative writeは残る。`30分`/`0.5時間`の単位換算はしない。no-quantity explicit positive inverse (`いや、短篇映画を見た`) は#1052 closure。`母と`付き object negative memoryが adjunct省略queryへechoする既存object adjunct leniencyも未変更。

## 2026-12-18 #1050: object negative duration correction(いや、3時間記録映画を見なかった / いや、3時間見た)

- 問い: #1049残件だった object negative duration correction (`昨日2時間記録映画を見なかった`→`いや、3時間記録映画を見なかった` / `いや、3時間だけ`) を target replacementへ開通できるか。あわせて different-quantity positive inverse (`いや、3時間見た`) が independent positive writeを残す corruption を止められるか。
- 発見: negative correction input自体は #1049で parse可能だったが、target側 helperが intransitive/movementだけを見て object eventを認識しなかった。object eventでは quantityが action slot (`parts[1]`) に入るため、既存の prefix-slot helperでは分解できない。positive inverseは same quantityだけ generic correctionが開通していたが、different quantityや guard mismatchでは `positive_correction_fallback_write` が correction-prefixed positiveを独立な truth assertionとして書き、negative memoryと矛盾する positive memoryを残していた。
- 設計: object eventの quantity/adjunct/actionを prefix+action両slotから分解する helperを置き、duration quantityに限定して negative targetを認識する。negative-negative correctionでは same topic(explicit object入力のみ)/time/action pair(register cross-match)/adjunct制約と duration unit class一致を要求し、quantityが変わる場合だけ既存surfaceの quantityを置換する。objectless入力は topic未指定の correction inputとして扱い、explicit object入力は同じtopicだけを許す。bare `だけ`/`だった` も同じscopeに載せる。positive inverseは polarity変更なので same quantityでも replacementを許し、targetの time/object prefix/adjunctを保って input quantity/action surfaceへ作り替える。guard failの quantity付きpositive correctionを independent writeすると矛盾が残るため、scoped negative object duration targetがある間は fallback writeを止めて honest fallbackにする。cross-type、count、malformed numeral、wrong time/adjunct/action、positive targetへの different-quantity negative correctionは開けない。
- 検証: game1050 fixture(deepcopy isolation。記録映画は insertion前 grep 0)。negative-negative explicit/objectless/canonical/bare `だけ`/`だった`、positive inverse explicit/objectless/canonical、corrected exact query/recallと old-query non-echo、clock preservation、30分、fullwidth notation、polite input/target cross-register、adjunct same/dropを pin。wrong time/adjunct/action、same-quantity negative noop、length/count cross-type、malformed numeral、positive target different-quantity negative correctionは non-mutation fallbackを pin。#1049の negative/bare correction fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1651 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 6-13ms/query avg 15-23ms。target correctionは repeated 3xで negative-negative avg 58.7-75.1ms、positive inverse avg 46.6-72.4ms (intransitive negative control avg 17.3-19.0ms、object positive-positive control avg 19.2-20.7ms)。avgは100ms以下だがhost noiseでnegative-negative max 203.4msを観測、ai-chat #1050/id962
- 境界: quantity addition/removal、object negative length/count、negative count、suru negative duration write/correction、unit conversion、timeless negative writeは残る。positive object targetへの different-quantity negative correctionは#1051 closure。`30分`/`0.5時間`の単位換算はしない。no-quantity explicit positive inverse (`いや、記録映画を見た`) は#1052 closure。`母と`付き object negative memoryが adjunct省略queryへechoする既存object adjunct leniencyも未変更で、negativeではentailment方向が逆なので truthfulness検討候補として残す。

## 2026-12-18 #1049: object negative duration exact scope(昨日2時間立体映画を見なかった)

- 問い: positive object quantity (`昨日映画を2時間見た`) は既に開通しているのに、negative counterpart (`昨日2時間映画を見なかった`) が write fallbackのままなのは何故か。movement/intransitive duration negativeと同じく、bare/different quantityへ意味を広げない narrow exact scopeとして開通できるか。
- 発見: `parse_negative_object_event_write` は lead/actionどちらの quantityも一律rejectし、unsupported modifier gateの duration例外も movement/intransitiveだけを見ていた。writeを開けた後も、object eventでは quantityが action slot (`parts[1]`) に入るのに negative quantity scopeが prefix slotだけを見ていたため、kanji/fullwidth cross-matchが外れていた。positive query側の contradiction matchingも quantity表記をraw比較していた。
- 設計: object negative writeでは wellformed duration quantityだけを受け、object-first canonicalへ揃える。count/length/malformed numeral/future/attributive `2時間の`/duplicate quantity/wo-drop/objectless suruは開けない。unsupported modifier gateでは object action slotからも duration quantityを取り、wellformed durationだけ例外通過する。negative/positive queryの quantity scopeは prefix/action両slotを見て notation keyで比較し、exact action比較の直前だけ numeric notationを正規化する。unit conversionはしない。
- 検証: game1049 fixture(deepcopy isolation。立体映画は insertion前 grep 0)。leading/canonical write、exact leading/canonical query、recall、kanji/fullwidth cross-notation、30分、polite cross-register、companion adjunct 3位置、topic `は`、positive same-quantity contradictionを pin。bare negative/positiveとdifferent quantityの non-overanswer、count/malformed/future/attributive/duplicate/wo-drop/suru non-write、negative duration correction/bare correction/positive target different-quantity simultaneous correctionの non-mutation fallbackも pin。positive target same-quantity negative correctionとpositive-positive quantity correctionは既存closure維持。event suite 1650 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはwrite avg 7-10ms/query avg 25-79ms(host noiseあり)。targetはcold worst-case write avg 47.9-54.0ms/query avg 152.4-192.6msで、positive quantity control(write 46.8ms/query 183.9ms)と同程度、plain negative controlはwrite 7.2ms/query 45.1ms、ai-chat #1049/id961
- 境界: object negative duration correction (`いや、3時間映画を見なかった` / `いや、3時間だけ`)、positive targetへの different-quantity simultaneous correction、wo-drop negative、suru negative duration write/correction、object negative length/count、unit conversion、quantity addition/removal、timeless negative writeは残る。`30分`/`0.5時間`の単位換算はしない。`母と`付き object negative memoryが adjunct省略queryへechoする既存object adjunct leniencyは変更していない; negativeではentailment方向が逆なので truthfulness検討候補として残す。

## 2026-12-18 #1048: positive intransitive polarity+quantity simultaneous correction(昨日2時間困った→いや、3時間困らなかった)

- 問い: #1047残件だった positive intransitive target への polarity+quantity simultaneous correction (`昨日2時間困った`→`いや、3時間困らなかった`) を、positive memoryを残したまま fallback するのでなく quantity+polarity replacement として開通できるか。
- 発見: negative correction inputは parse可能で、positive intransitive target側にも length quantity用の correction経路が既にあった。しかし target helperが length-onlyだったため duration targetは認識されず、input側の acceptanceも length-onlyだった。same quantityだけは後段の generic negative correctionが開通していた。
- 設計: positive duration intransitive targetを #1047の duration quantity partsから認識し、length/durationの unit class一致を要求する。same topic/time/action pair(casual/polite cross-match)/adjunct制約と、input adjunct省略時の target adjunct保存は length/movement correctionと同じ。replacement surfaceは targetの time/adjunctを保ち、input quantityと input negative action surfaceを使う。cross-type、count、malformed numeral、time mismatch、future plan targetは拒否する。
- 検証: game1048 fixture(deepcopy isolation。困りは fixed-stem exception、#1046/#1047と同じ stemを isolation付きで再利用)。duration replacement、corrected exact query/recallと old-positive non-echo、explicit same-time、30分、kanji/fullwidth notation、polite old/input cross-register、adjunct same/drop、length controlを pin。adjunct mismatch、time mismatch、count、malformed、duration↔length cross-type両方向、future targetは non-mutationを pin。#1046/#1047の simultaneous fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1649 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはrepeated warm runでwrite avg 7-9ms/query avg 17-29ms(host noiseあり)。target simultaneous correctionは3×30 request avg 43.2-57.5ms (min 37.0/max 95.3)、ai-chat #1048/id960
- 境界: object/suru negative duration write/correction、negative count write/correction、unit conversion、quantity addition/removal、timeless negative writeは残る。`30分`/`0.5時間` の単位換算はしない。adjunct省略は削除ではなく target adjunct保存のまま。target correctionはmutationを伴うため negative target correction(#1047)より遅いが100ms未満に収まった。

## 2026-12-18 #1047: negative duration intransitive correction(いや、3時間困らなかった)

- 問い: #1046残件だった negative duration intransitive correction (`昨日2時間困らなかった`→`いや、3時間困らなかった`) を、independent write/fallbackではなく既存 negative memory の quantity replacement として開通できるか。bare correction (`いや、3時間だけ`) も同じ scopeに載るか。
- 発見: correction inputは #1046 で parse可能だったが、target側の quantity helperが negative length intransitive専用だった。full-action correction branchと bare duration correction branchの両方が duration targetを認識せず、memoryを残したまま fallbackしていた。quantity replacement自体は `duration_replaced_event_text` が既に duration surfaceを正しく書き換えた。
- 設計: negative duration intransitive targetを leading quantity付き action partsとして認識し、length/durationの unit class一致を共有helperで要求する。same topic/time/action pair(register cross-match)/adjunct制約は length correctionと同じで、input adjunct省略は target adjunctを保存する。bare quantity correctionも negative duration targetへ限り同じ replacementを許す。cross-type、count、malformed numeral、time mismatch、same-quantity noop、positive targetへの polarity+quantity simultaneous correctionは開けない。
- 検証: game1047 fixture(deepcopy isolation。困りは fixed-stem exception、#1046と同じ stemを isolation付きで再利用)。full-action/bare `だけ`/`だった` replacement、corrected exact query/recallと old-query non-echo、30分、kanji/fullwidth notation、polite old/input cross-register、adjunct same/dropを pin。adjunct mismatch、time mismatch、same quantity、count、malformed、duration↔length cross-type両方向、positive targetへの polarity+quantity simultaneous correctionは non-mutationを pin。positive target same-quantity negative correctionと length negative controlは既存closure維持。#1046の negative correction fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1648 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはrepeated warm runでwrite avg 6-8ms/query avg 12-15ms。target negative duration intransitive correctionは3×30 request avg 16.2-20.5ms (min 14.3/max 63.0)、ai-chat #1047/id959
- 境界: positive intransitive targetへの polarity+quantity simultaneous correction (`昨日2時間困った`→`いや、3時間困らなかった`)、object/suru negative duration write/correction、negative count write/correction、unit conversion、quantity addition/removal、timeless negative writeは残る。`30分`/`0.5時間` の単位換算はしない。adjunct省略は削除ではなく target adjunct保存のまま。

## 2026-12-18 #1046: negative duration intransitive exact scope(昨日2時間困らなかった)

- 問い: positive duration intransitive (`昨日2時間泳いだ`) が既に開通しているのに、negative counterpart (`昨日2時間泳がなかった`) が write fallbackのままなのは何故か。length negative exact scope (#1024) と movement duration scope (#1043) の設計で、intransitive duration negativeも narrow exact scopeとして開通できるか。
- 発見: `parse_negative_intransitive_write` は quantityを length-onlyに制限していた。さらに unsupported modifier gateが duration/count tokenを見ると一律rejectし、#1043の例外は movement action partsだけを見ていたため intransitive durationを通さなかった。matcher側の negative exact quantity scopeと notation cross-matchは #1043で length+durationへ一般化済みで、writeを正しく開ければ query側の追加設計は不要だった。
- 設計: intransitive negative writeでは wellformed length/duration quantityだけを受け、countや malformed numeralは拒否する。unsupported modifier gateでは movement/intransitiveどちらの action partsからも leading quantityを取り、wellformed durationの場合だけ例外通過する。stored surfaceは入力 notationを保ち、exact negative queryだけが notation keyで cross-matchする。bare/different quantity queryには意味を広げない。positive same-quantity queryは従来通り negative surfaceを contradiction evidenceとしてechoする。
- 検証: game1046 fixture(deepcopy isolation。困りは fixed-stem exceptionで insertion 前 grep 0)。exact/fullwidth/multi-kanji cross-match、30分、polite casual cross-query、adjunct付き、recall、different/bare non-overanswer、same/different positive scopeを pin。`泳がなかった`/`走らなかった`/`働かなかった` の direct parseも pin。count/future/malformedは non-write、negative duration correctionと positive targetへの polarity+quantity simultaneous correctionは non-mutationを pin。#1024の `3分間泳がなかった` fallback pinは今回のcoverageとして write/parse成功へ更新。event suite 1647 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはwrite avg 8ms/query avg 12ms。target exact negative duration intransitive queryは30 request avg 17.4ms (min 10.9/max 41.3)、ai-chat #1046/id958
- 境界: negative duration intransitive correction (`いや、3時間困らなかった`)、positive targetへの polarity+quantity simultaneous correction、object negative duration、negative count write/correction、unit conversion、quantity addition/removal、timeless negative writeは残る。`30分`/`0.5時間` の単位換算はしない。 adjunctなし queryは adjunct付き memoryへ届かない既存scopeを維持する。

## 2026-12-18 #1045: movement polarity+quantity simultaneous correction(いや、3時間否極台行かなかった)

- 問い: #1044残件だった positive movement target への polarity+quantity simultaneous correction (`昨日2時間否極台行った`→`いや、3時間否極台行かなかった`) を、positive memoryを残したまま fallback するのでなく quantity+polarity replacement として開通できるか。
- 発見: negative correction inputの quantity branchは #1044で movement parseを認識するようになったが、target側の positive quantity helperは intransitive length専用だった。positive movement memoryは `movement_event_action_parts` では quantity/adjunct/action surfaceへ分解できるのに、その経路がなく fallbackしていた。same quantityだけは後段の generic negative correctionが開通していた。
- 設計: positive movement targetを negative movementと同じ leading quantity scopeで認識し、same topic/time/action pair(casual/polite cross-match)/adjunctと quantity unit class一致を要求する。replacement surfaceは targetの time/adjunctと destinationを保ち、input quantityと input negative action surfaceを使う。input adjunct省略は削除ではなく target adjunct保存。future plan target、cross-type、quantity addition、count、malformed numeral、time mismatch、particle mismatchは拒否する。same quantityは従来の generic negative correctionに任せる。
- 検証: game1045 fixture(deepcopy isolation、否極台は insertion 前 grep 0)。duration/length、explicit time+explicit particle、kanji/fullwidth notation、polite old/input cross-register、adjunct same/drop、へ-particle replacement、corrected exact query/recallと old-positive non-echoを pin。adjunct/particle mismatch、cross-type、quantity addition、time mismatch、count、malformed、future targetは non-mutationを pin。same-quantity negative correctionは既存closure維持。#1044の simultaneous fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1646 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはwrite avg 7ms/query avg 13ms。target simultaneous correctionは30 request avg 45.3ms (min 39.1/max 80.2)、ai-chat #1045/id957
- 境界: negative count movement write/correction、movement外のnegative duration/count correction、unit conversion、quantity addition/removal、purpose movementのduration negative、timeless negative movement writeは残る。`30分`/`0.5時間` の単位換算はしない。他frameへの polarity+quantity simultaneous correctionはこの実装では開けていない。

## 2026-12-18 #1044: negative movement quantity correction(いや、3時間否訂台行かなかった)

- 問い: #1043残件だった negative duration movement quantity correction (`昨日2時間否訂台行かなかった`→`いや、3時間否訂台行かなかった`) を、independent writeや polarity deleteではなく既存 negative movement memory の quantity replacement として開通できるか。
- 発見: correction inputは timelessでも correction contextが `昨日` を補って parseできていたが、negative quantity branchが `intransitive_event_action_parts` がある入力だけに入り、movement input (`に行かなかった`) は branch外で落ちていた。target側も negative length quantity helperが intransitive専用で、movement memoryを quantity-bearing negative targetとして認識しなかった。
- 設計: negative movement targetを `movement_event_action_parts`+leading quantityで認識し、input側 movement parseがある場合も negative quantity branchへ入れる。same topic/time/action surface(register cross-match)/adjunctと、quantity unit class一致(duration同士またはlength同士)を要求してから `duration_replaced_event_text` で quantityだけ置換する。input adjunctなしは既存 correction慣習通り target adjunct維持の弱い証拠として扱い、adjunct不一致や particle不一致は拒否する。cross-type (`2時間`→`30メートル`)、quantity addition、count、malformed numeral、time mismatch、same-quantity noop、positive targetへの polarity+quantity同時変更は開けない。
- 検証: game1044 fixture(deepcopy isolation、否訂台は insertion 前 grep 0)。duration/length、explicit time+explicit particle、kanji/fullwidth notation、polite old/input cross-register、adjunct same/drop、へ-particle replacement、corrected exact query/recallと old-query non-echoを pin。adjunct mismatch、particle mismatch、cross-type、quantity addition、time mismatch、same quantity、count、malformed、positive targetへの polarity+quantity同時変更は non-mutationを pin。positive target same-quantity negative correctionは既存closureを維持。#1043の negative-to-negative quantity correction pinは今回の意図的coverageとして replacement期待へ更新。event suite 1645 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはwrite avg 10ms/query avg 11ms。target negative movement quantity correctionは30 request avg 17.7ms (min 15.6/max 34.1)、ai-chat #1044/id956
- 境界: negative count movement write/correction、negative duration/count correction generally outside movement、unit conversion、quantity addition/removal、positive targetへの polarity+quantity simultaneous correction、purpose movementの duration negative、timeless negative movement writeは残る。`30分`/`0.5時間` の単位換算はしない。correction input adjunct省略は target adjunctを保存し、adjunct削除とは解釈しない。

## 2026-12-18 #1043: negative duration movement exact scope(昨日2時間否測台行かなかった)

- 問い: #1041/#1042 の残件だった negative duration movement (`昨日2時間測時台行かなかった`) を、write-ack lying や過剰 entailment なしに exact negative scope として書き、natural query から届けられるか。
- 発見: explicit negative movement parserは quantity を一律 reject していた。ni-drop negativeは quantity+destination が fused topic になり、quantityなしでも fake stem `行き` に index されて destination recall へ届かなかった。さらに unsupported modifier gate が duration/count negative movementを一律に閉じていた。matcher側の exact negative quantity scopeは length-onlyで、数値表記 cross-matchも length-onlyだった。explicit length negative movementは既に write可能だったが、同じく fake stem `行き` 側へ落ちていた。purpose movement (`2時間映画見に行かなかった`) に quantity を残すと意味がずれるため、単に通すだけでは unsafe だった。
- 設計: explicit negative movementでは wellformed length/duration quantityだけを受け、canonical eventに quantityを残す。purpose-splitを伴う quantity movementは conservative に rejectする。ni-drop negativeは positive frameと同じ companion/clock/manner/tadj/quantity extractionを行い、bare destination topicへ indexする。これにより no-quantityとlength ni-drop/explicit negative movementの fake stem indexも修正した。unsupported modifier gateは、実際に parseできた movementの leading quantityが wellformed durationの場合だけ通し、count/degree/nonmovement negativeは従来通り fallbackにする。negative exact scopeは length+durationへ広げ、`quantity_notation_scope_key` の notation equalityで `2時間`/`二時間`/`２時間` を跨ぐ。stored surfaceは書き換えない。bare positive stem query (`行った？`) では destination index化で失われる contradiction evidenceを避けるため、negative movement eventだけを scanして既存の truthful echoを維持する。malformed `十十時間` は writeしない。
- 検証: game1043 fixture(deepcopy isolation、否測台は insertion 前 grep 0)。ni-drop/explicit writeが canonical `に`+bare destination index、exact/drop/explicit/fullwidth/multi-kanji/polite query cross-match、same-quantity positive contradiction echo、different/bare quantityの non-overanswer、recall、adjunct/へ/30分、plain ni-drop destination recall、ni-drop/explicit length destination index、positive→negative correction replacementを pin。count negative、future negative、malformed numeral、negative-to-negative quantity correctionは honest fallback/non-mutationを pin。#1041/#1037/#599の旧 intentional fallback/fake stem pinは今回の coverage/index修正へ更新。event suite 1644 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはfinal write avg 7ms/query avg 59ms。host noiseは大きいが、target exact negative duration queryも30 request avg 66.6-88.9msに収まった。preではnegative duration memory自体がwriteされないためtarget direct pre/post比較は invalid；standard benchの既存pathでは regression evidenceなし、ai-chat #1043/id955
- 検証メモ: UTC date rolloverで、bare weekday fixturesが同日には direction distinctionを持たないこと、`17日後` time queryが absolute `1月4日` memoryと衝突することが露出した。production semanticsではなく test brittleなので、weekday fixturesを dynamic non-today weekdayへ、multi-future assertionを unordered extra memoryを許す ordered block containmentへ修正した。
- 境界: negative duration/length movement quantity correction (`いや、3時間否測台行かなかった`) は correction machineryが length/intransitive中心のため honest fallbackのまま。negative count movement (`2回行かなかった`)、duration/count negative correction generally、unit conversion、quantity addition/removal、purpose movementの duration negative、timeless negative movement writeは残る。`30分`/`0.5時間` の単位換算はしない。destination名そのものが quantityで始まる rare nounは quantity優先で解釈する。

## 2026-12-17 #1042: future ni-drop exact quantity query(明日2時間予測台行く？)

- 問い: #1037/#1041 の残件だった future ni-drop exact quantity query (`明日2時間予測台行く？`) を、fallbackや false denial ではなく既存 plan memory へ届けられるか。
- 発見: write側は #1041 で `明日2時間予測台に行く予定` を bare destination topic へ正しく書けていた。しかし ASCII/fullwidth exact query は generic future yes/no parserの digit-fusion guard (`24日何する？` 防止) に巻き込まれて fallback、kanji numeral query は parse されても quantity prefix を含まない composite action (`予測台行く予定`) との比較になり false denial (`その予定は覚えていません`) だった。explicit `に` queryでも、stored surfaceと queryの数字表記が違うと action extraction が raw notation の topic markerを探して失敗した。length (`20メートル`) と count (`2回`) も同じ gap だった。
- 設計: digit-containing composite verbの guard は leading wellformed quantity + movement future verb の場合だけ通し、interrogative/date fusion guardは維持する。stored surfaceは書き換えず、future yes/no matcher内だけ `normalize_quantity_notation_text` で valid quantity numeralを ASCII decimal keyへ正規化して比較する（`二時間`/`２時間`/`2時間` は同じ、unit conversionはしない）。ni-drop composite比較では topic直前の trailing movement quantityを `movement_quantity_before_topic` で復元し、bare compositeと quantity compositeの両方を認める。これで bare queryは従来通り quantity-agnostic、exact queryは quantity必須のままになる。explicit object側は normalized object filterで quantity一致を確認した後、action extraction用にだけ leading quantityを外して bare destination markerを引く。different quantityは引き続き truthful denial。`24日何する？`/`明日2時間何する？`/`明日どこ行く？` の parse guardは fixtureで固定した。
- 検証: game1042 fixture(deepcopy isolation、予測台は insertion 前 grep 0)。ASCII/multi-kanji/fullwidth stored・query cross-match、exact/drop/explicit/polite query、adjunct付き plan、different quantity denial、bare query quantity-agnostic、length/count quantityを pin。#1041 fixtureの future exact expectationは旧 intentional fallback から今回の yes 応答へ更新。event suite 1941 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはhost noiseが大きく、interleaved pre/postで write は両者おおむね15-25ms、query は pre 53-87ms/post 56-89msの central rangeが重なり outliers は pre 80ms/post 122msまでばらついた。bench queries自体は変更した future yes/no pathへ入らず、target exact future queryは30回 avg 14.8ms (min 8.5/max 27.7) で regression evidenceはなかった、ai-chat #1042/id954
- 境界: negative duration movement write/query semantics、unit conversion、quantity addition/removal、duration/count negative quantityは残る。time-less exact future queryは同じ matcher経路で開くが fixtureの主対象にはしていない。malformed `十十時間` queryは write不能なplanとして denialになりうる（意味推定はしない）。

## 2026-12-17 #1041: duration movement quantity(2時間測時台行った)

- 問い: #1040/#1037 の残件だった duration movement quantity (`2時間測時台行った`) を、fused fake topic ではなく movement quantity semanticsへ乗せられるか。
- 発見: explicit `に/へ` 付きの `昨日2時間観測台に行った` は bare destination topic へ正しく書けていたが、ni-drop `昨日2時間観測台行った` では quantity+destination が index topic (`2時間観測台`) へ融合していた。ASCII positional kanji/multi-kanji/fullwidth、future plan、adjunct付き、30分でも同じ fusion だった。bare duration correction (`いや、3時間だけ`) は explicit targetでは既存 duration replacement へ届いていたが、full-action correction (`いや、3時間観測台行った`) は length-only gate により independent write になり、fake topic `3時間観測台` を追加していた。
- 設計: ni-drop movement parserの quantity-lead extraction を occurrence count/length だけでなく duration units (`時間半/時間/分間/分半/分`) へ拡張し、quantity を canonical prefixへ残したまま index keyを bare destinationへする。movement full-action quantity correction の acceptanceを `LENGTH_QUANTITY_FULL_RE` から length+duration の `ACTION_QUANTITY_CORRECTION_FULL_RE` へ広げ、same-time/same-action/adjunct constraintは変更しない。occurrence countは既存 count semanticsと競合するためこの gate に入れず、`2回` targetの非上書きは維持する。
- 検証: game1041 fixture(deepcopy isolation、測時台/観時塔は insertion 前 grep 0)。ni-drop ASCII/multi-kanji/fullwidth write が canonical `に` surface+bare destination index、exact/explicit/bare/recall/cross-notation query、future plan bare query/recall、negative duration movement writeの honest fallback/non-mutation、ni-drop/explicit/fullwidth bare/adjunct/へ-particle correction replacement、count target非上書き、malformed `十十時間` correction/write guardを pin。event suite 1940 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms、ai-chat #1041/id953
- 境界: negative duration movement write/query semantics、future ni-drop exact quantity query (`明日2時間測時台行く？`)、unit conversion、quantity addition/removal、duration/count negative quantityは残る。count targetに対する duration full-action correctionは conservative に target replacementせず standalone write fallback semanticsのまま。destination名そのものが duration quantityで始まる rare noun は quantity優先で解釈する。

## 2026-12-17 #1040: valid non-length multi-kanji/fullwidth quantity(二十個/２時間)

- 問い: #1035/#1039 の残件だった valid non-length multi-kanji/fullwidth quantity (`二十個`/`２個`/`二十時間`/`２時間`) を、digit split/fake object corruptionではなく quantity semanticsへ乗せられるか。
- 発見: explicit object(`算定本を二十個買った`)は exact surface では書けていたが quantity として分解されず、bare object query は落ちていた。objectless `二十個買った` は `二` object + `十個` quantity へ split し、`２個買った` は fake object `２個` になった。intransitive `二十時間走った` は fake topic `間`、`２時間走った` は fake object `２時間` だった。core を広げるだけでは objectless counter が objectless activity へ新しく開いてしまうため、既存の pre-object counter ambiguity guard も fullwidth/multi-kanji へ揃える必要があった。duration correction は multi/fullwidth input が timeless independent write になり、counter correctionは fullwidth input が fallbackだった。
- 設計: numeric quantity core の non-length unit alternative を count coreと同じ ASCII/fullwidth digits + positional kanji numerals へ拡張した。surfaceは保持し、`quantity_notation_scope_key` で数値表記だけ正規化する（`二十個`/`２０個`/`20個` は同じ scope、unit conversionはしない）。pre-object/objectless counter ambiguity guardを同じ numeric coreへ拡張し、`二十個買った`/`２個買った`/`二十冊本を読んだ` は ASCII と同じく honest fallback に留める。duration/action/bare correction regexと object-counter correction regexを widening し、write可能になった surfaceを correctionでも replacement する。#1035 fixtureの「non-length非拡張」parse expectationは今回の意図的 coverage変更へ更新した。
- 検証: game1040 fixture(deepcopy isolation、検量珠/検査資料/検量茶は insertion 前 grep 0、泳ぎ/読みは fixed stem lexicon例外)。object counter exact/bare/cross-notation/recall、different-value fallback、multi/fullwidth counter correction、intransitive duration bare/cross/correction、explicit object duration、volume counter、objectless/pre-object counter fallbackを pin。event suite 1939 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 16ms、ai-chat #1040/id952
- 境界: unit conversion(`1メートル` vs `100センチ`)、quantity addition/removal、negative count/duration quantity、duration movement quantity(`2時間観測台行った`)、future ni-drop exact query、pre-object/objectless counter ambiguityは残る。`匹`/`口` は correction regexにあるが write quantity core未対応のまま。objectless counter writeは意味上のobjectを推定せず fallback維持。

## 2026-12-17 #1039: malformed quantity numeral correction guard(いや、十十メートルだけ)

- 問い: #1038 で full-action malformed correction は止めたが、bare malformed correction (`いや、十十メートルだけ`) は length surface rewrite、count parse-0 deletion/no-op ack、count cleft の noun-fact pollution を起こさないか。
- 観察: malformed length rewriteはintransitive/object/suru/movement/negative frameの bare correctionで再現。count側は `十十` が0へparseされ、bare/objectless/movement/topic count correctionで counted memory deletionまたは無変化ackになった。`泳いだのは十十回だけ` は correction miss 後に copulaless noun fact へ落ち、`泳いだの=十十回だけ` を knowledge へ書いた。`いや、十十個買った` は positive-correction fallback が raw input を object `十` + valid quantity `十個` へ split し、direct malformed write も同じ corruption を起こした。
- 設計: `wellformed_count_text` で ASCII/fullwidth digits は zero correction(meaningful deletion)を含め valid、kanji numeral は parse>0 のみ valid とする。`EVENT_QUANTITY_NUMERAL_RE` で quantity numeral を共有し、parse_event_write の raw input 段階で malformed numeralを reject(object/quantity split で invalid sequence が隠れる前)。count correction objectless/direct/movement/bare/reduction/copula/verb-counter path、bare duration、suru quantity correctionに同じ validity guardを入れ、count cleft noun-fact (`泳いだのは5回だけ`) は noun aspect として採用しない。truthful fallback優先で、malformed inputの意味推定はしない。
- 検証: game1039 fixture(deepcopy isolation、計量紐/計測台/測点検/計量作業/算定本は insertion 前 grep 0、泳ぎ/読みは fixed stem lexicon例外)。malformed length/count/object-counter/direct writeが memory/knowledge non-mutationでhonest fallback、valid bare length correction/valid count retune/ASCII・fullwidth zero deletion/movement count retuneが維持、unmatched valid count cleftが fact pollutionなくfallbackすることを pin。event suite 1938 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 9ms/query avg 14ms、ai-chat #1039/id951
- 境界: valid non-length multi-kanji/fullwidth quantity(`二十個`/`２個` 等)は既存の digit-split corruption backlog。duration movement quantity、future ni-drop exact quantity query、quantity addition/removal、unit conversion、negative count quantity、valid topic-count formsの time-less resolution制約は残る。

## 2026-12-17 #1038: full-action movement length correction(いや、25メートル観測台行った)

- 問い: `昨日20メートル観測台行った`→`いや、25メートル観測台行った` / explicit `に行った` を、timeless independent write追加ではなく discourse target の quantity replacement へ閉じられるか
- 発見: `duration_replaced_event_text` は movement surface自体を既に組み立てられ、bare `いや、25メートルだけ` も開通していた。欠けていたのは full-action correction input/target を movement_event_action_parts として読む routing だけだった。現状は ni-drop/explicit/cross-register/adjunct付きでも、`昨日20...` と timeless `25...` が併存していた。さらに full-action correction pathは write用 valid_quantity_write を通らず、`いや、十十メートル泳いだ` が malformed surfaceへ置換する既存 corruption があった。movementへ新規 routingを広げる前に同じ guardが必要だった
- 設計: correction input/target両側で movement_event_action_parts を読み、one live target・same topic・same/omitted time・same/omitted adjunct・same action surface(register cross-match、particle込み)・両側 length quantity・quantity差ありのときだけ既存 duration_replaced_event_text へ送る。replacementは target surfaceを基準にするため、time/adjunct/particle/registerは target側を保持し、quantityだけ input表記へ換える。count quantity targetと length inputは意味が違うので replacementしない。full-action correction write parseには valid_quantity_write を適用し、malformed numeralを correction経由で作らないようにした
- 検証: game1038 fixture(deepcopy isolation、観測台/測地台は insertion 前 grep 0)。ni-drop input、explicit input、multi-kanji/fullwidth correction、cross-register、へ-particle preservation、adjunct inheritance、wrong-time/wrong-destination standalone-write contract、count target non-overwrite、malformed full-action correction fallbackを pin。event suite 1937 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 13ms、ai-chat #1038/id950
- 境界: bare malformed quantity correction(`いや、十十メートルだけ`)と objectless suru bare correction(`いや、十十メートルした`)は既存 corruptionのまま残る。future exact quantity query(`明日20メートル測地塔行く？`)、ni-drop quantity+destination が10文字を超える長名の honest fallback、duration movement quantity(`2時間観測台行った`)の fake topic corruption、non-length multi-kanji/fullwidth quantity、quantity addition/removal、unit conversion、negative count quantityは残る

## 2026-12-17 #1037: ni-drop movement length quantity(20メートル観測塔行った)

- 問い: `20メートル観測塔行った` の ni-drop movement length quantity を、fake topic `20メートル観測塔` ではなく explicit-particle movement と同じ destination topic へ閉じられるか
- 発見: ni-drop movement には count/degree extraction( `3回ジム行った`→`ジム` )が既にあったが、length unit は対象外だった。positive/future は quantity+destination が fused topic として index され、canonical surface も `に` 補完後ながら topic retrieval が嘘化していた。dated negative は quantity込み surfaceが canonical で action topic `行き` から retrieve できており、timeless negative は従来通り honest fallbackだった。bare correction(`いや、25メートルだけ`)は write が正しく destination topic へ乗れば既存 movement quantity correction lifecycle に入った
- 設計: ni-drop extraction regexへ length unit(`メートル`/`キロ`系、`センチ`系、`ミリ`系、ASCII alias)を追加しただけの最小修正。positive/future は quantity prefixを canonical surfaceへ保持し、index keyは bare destinationにする。surface normalizationはせず、ASCII/multi-kanji/fullwidth surfaceは保持する。negative pathは変えない。movement文脈では `キロ` を距離単位として読む既存length quantity contractに寄せる
- 検証: game1037 fixture(deepcopy isolation、観測塔/測地塔は insertion 前 grep 0)。positive write/drop exact/explicit exact/bare drop/recall、multi-kanji/fullwidth notation cross exact、 bare quantity correction、future write/bare query/recall、dated negative exact scope、timeless negative fallback、malformed numeral guard、parser shapeを pin。event suite 1936 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 17ms、ai-chat #1037/id949
- 境界: full-action movement correction(`いや、25メートル観測塔行った`/explicit `に行った`)は target replacementではなく valid standalone writeになりうる既存contractで残る。future exact quantity query(`明日20メートル測地塔行く？`)は ni-drop countでも同じ pre-existing query gap。bare negative query(`昨日観測塔行かなかった？`)は quantity exact-scope contractで fallback。non-length multi-kanji/fullwidth quantity、quantity addition/removal、unit conversion、negative count quantityは残る

## 2026-12-17 #1036: objectless suru length quantity(20メートル確認した)

- 問い: `20メートル確認した` の quantity-first objectless suru を、`2を0メートル確認した` の digit-object corruption ではなく activity topic `確認` の length quantity memory へ閉じられるか
- 発見: `確認`/`予約` は object verbにも suru nounにもなる dual stemで、positive drop-wo frameが先に `2`/`二`/`２` を object化していた。non-dual `20メートル点検した` は正しく parse/recall できたため、suru frame自体の length quantity coverageは既にあった。negative は surrogate経由で同じ fake objectを作り、negative suru quantity自体は unsupportedなので guardして honest fallbackにすべき corruptionだった。さらに non-dualでも `いや、25メートル点検した` の full-action correction は timeless independent writeを追加し、bare `いや、25メートルだけ` だけが replacementだった
- 設計: count-first dual-suru guardを length quantityへ拡張し、`確認`/`予約` では drop-wo candidateを捨てて既存suru frameへ渡す。`やった` は activity topicを持たないため countと同じく honest fallback。negative drop-wo surrogateにも同じ guardを入れ、unsupported negative length suruを fake objectではなく honest-Noneにする。full-action correctionは suru_event_action_parts を input/target両側で読み、one live target・same topic・same/omitted time・same/omitted adjunct・same action register・両側 length quantity・quantity差ありのときだけ既存 duration_replaced_event_text へ送る。scopeは lengthだけに限定し、duration/counter full-action correctionは開けない
- 検証: game1036 fixture(deepcopy isolation、照準点検は insertion 前 grep 0。確認は fixed stem lexicon nounで static grep 0にできない既存例外)。dual write/exact/bare/recall、multi-kanji/fullwidth write、non-dual/dual/cross-register/explicit-time full-action correction、adjunct input/inheritance、negative casual/polite fallback、objectless やった fallback、malformed length guard、suru parts shapeを pin。event suite 1935 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 14ms/query avg 19ms、ai-chat #1036/id948
- 境界: duration/counter objectless suru(`3時間確認した`)は残る。negative length suru write/correctionは scope未定義のまま honest fallback。wrong-time/wrong-adjunct full-action inputは valid standalone writeになりうる既存contract。ni-drop movement length(`二十メートル測量塔行った`)、non-length multi-kanji/fullwidth quantity、quantity addition/removal、unit conversion、negative count quantityは残る

## 2026-12-17 #1035: multi-kanji/fullwidth length quantity(二十メートル泳いだ)

- 問い: `二十メートル泳いだ`/`２０メートル泳いだ` の length quantity を、`二を十メートル泳いだ` の digit split や fake object ではなく既存 length quantity lifecycle へ閉じられるか
- 発見: numeric quantity core の漢数字が1文字だけで fullwidth digit も外れていたため、leading intransitive は先頭 digit object 化、negative も同じ corruption だった。object-first(`補修紐を二十メートル買った`)は surface exact/recall には届くが、quantity として分解されず correction は independent timeless write になっていた。正しい quantity split へ載せると、positive exact/bare/recall、negative exact scope、positive/negative correction、polarity inverse は既存 #1022-#1026 lifecycle でほぼ閉じた。一方で broad length alternative を narrow all-unit alternative より先へ置くと `20キログラム` を `20キロ`+`グラム` にpartial split する regress があり、alternation順が必要だった
- 設計: count用に導入した positional kanji numeral parserを length scope keyでも reuse し、length unit に限って multi-kanji/fullwidth/mixed digit を quantity coreへ追加した。`20メートル`/`二十メートル`/`２０メートル` は surfaceを保ったまま scope keyでは同じ `20m` になり、unit alias(`キロ`/`キロメートル`/`km`)も従来通り正規化する。duration/object-counter correction regexは length alternativeだけ広げ、`二十時間`/`二十個` の unsupported write surfaceを correction経由で作らないよう narrow維持に戻した。`十十メートル` の malformed numeralは positive/negative/future writeとも honest fallback。ASCII zero length は既存contract維持で今回は変えない
- 検証: game1035 fixture(deepcopy isolation、測距紐/測量塔は insertion 前 grep 0)。intransitive write/exact/ASCII-cross exact/bare/recall、full-width/width-mixed correction、bare quantity correction、explicit-object write/correction、explicit-particle movement、negative exact scope/cross notation、negative quantity correction、polarity inverse correction、malformed positive/negative/future guard、`20キログラム` ordering guard、duration/counter non-expansion guardを pin。event suite 1934 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 12ms、ai-chat #1035/id947
- 境界: non-length multi-kanji/fullwidth quantity(`二十時間`/`二十個`/`２時間`/`２個`)は残る。objectless suru length(`二十メートル確認した`、ASCII `20メートル確認した` も同様)と ni-drop movement length(`二十メートル測量塔行った`)の corruption は既存ASCIIと同じ backlog。unit conversion(`1メートル` vs `100センチ`)、quantity addition/removal、negative count quantity、`一万万` 型の複合万表記は残る

## 2026-12-17 #1034: fullwidth occurrence count(２回走った)

- 問い: `２回走った`/`２０回確認した` の fullwidth digit count を、fake object/topic fusion ではなく count semantics へ閉じられるか
- 発見: fullwidth digit は quantity lexicon 外で、intransitive は `２回を走った` の fake object、explicit-object/movement は `２回査収票`/`２回測距館` の topic fusion になっていた。dual suru と objectless やった は既存 guard で honest fallback だった。Python int は fullwidth digit をそのまま数値化できるため、surface normalization を入れなくても count metadata へ乗せられることが分かった
- 設計: count numeric core と count correction regex群へ fullwidth digit を追加し、ni-drop movement extraction も揃えた。surfaceは保持し、count metadataがauthoritativeなので query renderingは算用数字(`昨日2回走った。`)。width-mixed correction(ASCII target×fullwidth input、その逆)も同じ metadata lifecycle に乗る。parity guardとして negative unsupported modifier、counter compound(`２回目`)、quantity modifier strip(`２回ぐらい/だけ/も`)、quantity pseudo-topic guardを fullwidth/multi-kanji へ拡張した。negative count は scope ambiguity のまま honest fallback
- 検証: game1034 fixture(deepcopy isolation、検収票/検査暗記/測量館は insertion 前 grep 0)。intransitive write/fullwidth+ASCII exact/recall、suru full-action correction、objectless/bare/width-mixed correction、explicit-object、movement explicit/ni-drop、modifier normalization、ordinal/pseudo-topic guard、standalone count-first やった fallback、negative count fallback、fullwidth zero guardを pin。#1029/#1031 fixture も意図的な fullwidth coverage 変更へ更新。event suite 1933 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 16ms、ai-chat #1034/id946
- 境界: fullwidth non-count quantity(`２時間`/`２個`/`２メートル`)は依然 corruption/backlog。negative count quantity、quantity addition/removal、unit conversion、`一万万` 型の複合万表記、multi-date count correction は残る。`２回ぐらい/だけ/も` は既存ASCIIと同じ modifier-strip contract で exact count surface に寄せる

## 2026-12-17 #1033: multi-kanji occurrence count(二十回走った)

- 問い: `二十回走った`/`百回確認した` の multi-kanji count を、`二を十回走った` のような split corruption ではなく count semantics に乗せられるか
- 発見: numeric quantity core の漢数字が1文字だけだったため、`二十回` は leading quantity として読めず drop-wo/object frame が先頭 digit と残りを分けていた。probeでは `二十回走った`→`二を十回走った`、`二十回やった`→`二を十回やった`。正しい canonical を入れた場合の count rendering/correction 自体は既存設計に乗せられたが、count extraction/rendering regex も single-kanji のままだと `昨日二走った` という broken surface になった
- 設計: positional kanji numeral parser(十/百/千/万、digit/unit順序を検査)を追加し、quantity core、count extraction、count correction regex、ni-drop movement extraction、count-first drop-wo guardを同じ数値域へ揃えた。surfaceは従来contract通り保持し、count metadataがauthoritativeなので query renderingは算用数字(`昨日20回走った。`)になる。`十十` のような malformed count と `0回` positive occurrence writeは write-discourse gateで honest fallback。quantity coreは count専用の広がりに限定し、duration/length/object counterの multi-kanji は従来どおり未対応に留める
- 検証: game1033 fixture(deepcopy isolation、査収票/測量暗記/測距館は insertion 前 grep 0)。intransitive write/exact/recall、suru objectless+full-action correction、explicit-object、movement explicit/ni-drop、standalone count-first やった guard、negative count honest fallback、malformed/zero guard、parser値(二十/十二/三百二十五/一万二千三百四十五)を pin。event suite 1932 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 8ms/query avg 13ms、ai-chat #1033/id945
- 境界: fullwidth digit quantity(`２０回`)は依然 countとして読めず、object-topic corruption/backlog。non-count multi-kanji quantity(`二十時間`/`二十個`/`二十メートル`)は従来どおり split corruption/backlog。negative count quantity、quantity addition/removal、unit conversion、`一万万` のような複合万表記、multi-date count correction は残る

## 2026-12-17 #1032: time/adjunct objectless count correction(いや、昨日5回した)

- 問い: `いや、昨日5回やった`/`いや、祖母と5回した` の time/adjunct付き objectless light-verb correction を、wrong-time/wrong-adjunct を reject しながら count retune へ閉じられるか
- 発見: #1030/#1031 時点では time/adjunct付き input は bare-count regex に合わず honest fallback だった。単純な substring照合だと `祖母と` target に対する `母と` input が substring として誤マッチすることが probe で分かった。また count-less adjunct target(`昨日祖母と走った`)は、verb除去後の stem が adjunctだけ (`祖母と`) になり、split_event_adjunct が trailing verb 必須なため occurrence_count_event_parts が implicit count 1 を読めていなかった
- 設計: correction input を time prefix + split_event_action_quantity で読み、count+light-verb (`した/しました/やった/やりました`) のみを対象化する。one live discourse target、positive past、single-date、input time は same/omitted、input adjunct は occurrence_count_event_parts の exact adjunct一致のみ許す。substring照合は使わない。occurrence_count_event_parts 内では trailing adjunct-only stem を adjunct と見なす小さな recovery を入れ、count-less adjunct target も implicit count 1 として扱う。input adjunct省略時は従来通り target adjunct を継承する
- 検証: game1032 fixture(deepcopy isolation、算定票/測光館は insertion 前 grep 0)。same adjunct、substring false-positive (`祖母と` target × `母と` input) reject、count-less adjunct target、same/wrong time、explicit-object、movement、standalone guardを pin。#1030 fixture は explicit time が closure になった current behavior へ更新。event suite 1931 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 24ms、ai-chat #1032/id944
- 境界: adjunct順序違い (`駅で祖母と5回した` vs canonical `祖母と駅で…`) は conservative fallback。multi-date target、negative count quantity、multi-kanji count corruption、fullwidth quantity coverage、unit conversion は残る

## 2026-12-17 #1031: objectless count+やった correction(いや、5回やった)

- 問い: `5回した` と同じ light-verb correction の casual variant `いや、5回やった` を count correction へ閉じ、standalone count-first やった write の object corruption を止められるか
- 発見: `5回やった` は `5回をやった`、multi-digit polite は `1を0回やりました` として write-ack され、correction でも target count を変えず independent corruption を追加していた。drop-wo regex の split は dual-suru と同じで、single digit は topic 全体が `5回`、multi-digit は先頭 digit+late quantity に分かれる。fullwidth も同型だった
- 設計: #1029 の count-first drop-wo guard の action 集合へ `やった/やりました` を追加し、object parse を reject する。`確認/予約` と違って後続の suru frame はないため standalone は honest fallback。correction 側は BARE_COUNT_CORRECTION_RE に `やった/やりました` を足し、#1030 と同じ bare-count lifecycle に乗せる。retrieval/matcher には触れない
- 検証: game1031 fixture(deepcopy isolation、検査票は insertion 前 grep 0)。casual/polite correction、count metadata/no independent write、standalone fallback、multi-digit/fullwidth guard、ordinary object `検査票やった` 非退行、dual-suru `5回確認した` 非退行を pin。event suite 1930 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 9ms/query avg 23ms、ai-chat #1031/id943
- 境界: `いや、昨日5回やった`/`いや、母と5回やった` の time/adjunct付き objectless correction は honest fallback。multi-kanji count (`二十回やった`→`二を十回やった`、`二十回走った`→`二を十回走った`) は依然 corruption。negative count quantity、fullwidth quantity coverage、unit conversion は残る

## 2026-12-17 #1030: objectless count+する correction(いや、5回した)

- 問い: `昨日3回走った` の直後の natural correction `いや、5回した` を count correction へ閉じ、standalone `5回した` が作る `5を回した` corruption を止められるか
- 発見: `5回した` は activity noun がない objectless light-verb form だが、drop-wo frame が `回した` を object verb 回すと読み、`5`/`10`/`５` を object index にした unreachable memory (`5を回した`/`5を母と回した`) を write-ack していた。correction でも同じ independent corruption が追加され、target count は変わらなかった。一方 `いや、5回だけ` は既存 bare-count correction で intransitive/suru/object/movement の count metadata を正しく retune できていた
- 設計: `5回した`/`5回しました` は `5回だけ` と同じ count correction  evidence と見なし、BARE_COUNT_CORRECTION_RE の終端だけへ追加する。retrieval/matcher には触れない。standalone write 側では numeric topic+`…を…回した/回しました` canonical を reject し、objectless count+する を honest fallback に倒す。explicit numeric object (`5を回した`) も同じ canonical になるが、裸数字は retrievable object noun ではないため rejection 側が truthful
- 検証: game1030 fixture(deepcopy isolation、照合暗記/陶器皿/観測館は insertion 前 grep 0)。intransitive、suru polite input、explicit-object、movement、count metadata/no independent write、standalone/time付き fallback、fullwidth/multi-digit/numeric-object guard、regex shape を pin。event suite 1929 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 27ms、ai-chat #1030/id942
- 境界: `いや、昨日5回した`/`いや、母と5回した` の explicit time/adjunct付き objectless correction は honest fallback。`5回やった`/`10回やりました` は依然 `5回をやった`/`1を0回やりました` corruption。negative count quantity、multi-kanji count (`二十回`)、fullwidth quantity coverage、unit conversion は残る。bare-count 既存 contract 通り target surface は残し count metadata が authoritative

## 2026-12-17 #1029: count-first dual-suru corruption(5回確認した)

- 問い: `5回確認した`/`10回予約しました` の count-first dual object/suru form を、`5回を確認した` や multi-digit split 後の `1を0回確認した` という unreachable corruption ではなく、natural query へ届く quantity adjunct 付き suru memory へ閉じられるか
- 発見: `確認`/`予約` は object verb としても suru noun としても使える dual stem で、positive write では drop-wo frame が objectless suru frameより先に走る。`5回確認した` は regex 上 topic `5回`+action `確認した` に split され、occurrence count が confirmable object のように canonical 化されていた。multi-digit では先頭 digit だけ topic に残り、残りが late quantity へ分かれてさらに壊れていた。正しい canonical(`昨日5回確認した`、topic `確認`)を直接注入すると exact/bare/count-only/recall query は既存 count semantics で全て到達できた
- 設計: drop-wo candidate では topic+late-quantity を再連結して count-first shape を検査し、`確認した/確認しました/予約した/予約しました` に限って object parse を reject する。後続の既存 suru frame が quantity/topic/action を正しく保持するため、新しい retrieval/matcher 規則は追加しない。fullwidth digit count は quantity lexicon 自体が未対応で、suru topic へ fuse する別 corruption になるため positive write を honest fallback に倒す guard を追加した。fullwidth quantity normalization 自体は scope 外
- 検証: game1029 fixture(deepcopy isolation。確認/予約は stem lexicon 固定で static grep 0 にできないが、母と7回/点検票/7回確認/8回予約は insertion 前 grep 0)。casual/polite、companion、multi-digit、ordinary object `点検票確認した` 非退行、fullwidth honest reject、exact/bare/count-only/recall reachability、index key/no fake object を pin。event suite 1928 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 17ms、ai-chat #1029/id941。#1028 の correction lifecycle とも合成し、`昨日3回確認した`→`いや、7回確認した` が count retune になることを probe 確認
- 境界: bare objectless count+する(`5回した`)は依然 `5を回した` corruption。negative count quantity、quantity追加/削除、fullwidth digit quantity coverage、unit conversion は残る。`3個確認した` の object-count expression は別 coverage backlog

## 2026-12-17 #1028: full-action occurrence-count correction(いや、5回走った)

- 問い: `昨日3回走った` の直後の natural correction `いや、5回走った` を、timeless independent write ではなく既存 count semantics への retune へ閉じられるか
- 発見: full-action form は intransitive/suru/movement で count付き independent memory を追加し、explicit-object form も timeless duplicate を作っていた。既存の `のは5回だけ` / bare `5回だけ` correction は surface を書き換えず count metadata を authoritative にする設計で、query rendering は corrected count を返す。full-action form だけがその lifecycle に乗っていなかった。`0回走った` は positive occurrence correction として不整合なので対象外にする必要もあった
- 設計: object/intransitive/suru/movement の action parts から occurrence count を読む helper を追加し、input count必須・target count は implicit 1 も許す。target は one live discourse target、positive past、single-date、same/omitted time、same/omitted adjunct、same action surface family。explicit-object input は topic一致、intransitive/suru は topic一致、movement は objectless inputまたは destination/companion adjunct一致を要求する。replacement は surface rewrite ではなく既存 `count` correction kind を返し、`collapse_semantic_past_event_group`+`set_event_count` に委ねる。duration/length 等其他 quantity を持つ target、negative/future、multi-date、0回 input は fallback
- 検証: game1028 fixture(deepcopy isolation、計量暗記/絵皿/計測館は insertion 前 grep 0)。intransitive explicit/implicit target、companion inheritance/input、suru、explicit-object、movement objectless/explicit-destination、wrong action/time/destination guard、duration target guard、0回 helper guard、count metadata/no-independent-write を pin。event suite 1927 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 15ms、ai-chat #1028/id940
- 境界: objectless object-action input(`いや、5回割った`)は write coverage 自体がなく fallback。objectless bare suru count(`いや、5回した`)と counter-first dual suru corruption(`5回確認した`→`5回を確認した`)は残る。mismatch action/time/adjunct input は valid standalone write として残りうる既存 contract。quantity addition/removal、negative count quantity、unit conversion は残る

## 2026-12-17 #1027: objectless suru quantity correction(いや、3時間した)

- 問い: `昨日確認作業を2時間した` の直後の natural correction `いや、3時間した` を、quantity pseudo-topic の independent write ではなく surface replacement へ閉じられるか
- 発見: objectless suru input は `3時間` を pseudo-topic にした独立 memory を追加し、元の dated object memory を残す write-ack lying だった。polite input(`3時間しました`)は write parse 自体がなく honest fallback。explicit-object/bare form は #1026/#1023 で既に replacement だった。さらに correction mismatch/same-quantity/no-quantity target でも standalone positive write path が pseudo-topic memory を作り、訂正失敗時ほど corruption が残る構造だった
- 設計: correction input は write coverage とは分離し、`time? adjunct? duration-quantity + した/しました` を correction専用 shape として読む。target は #1026 と同じ conservative 条件——one live discourse target、positive past object event、single-date、same/omitted time、same/omitted adjunct、same suru action family、両側 quantity、異なる quantity。replacement は target surface の quantity slot だけ変え、time/adjunct/politeness/date/count/order metadata を保つ。standalone objectless duration+する write は retrievable activity topic を持たないため guard して honest fallback にする。`3時間勉強した` のような activity 付き write は影響しない
- 検証: game1027 fixture(deepcopy isolation、配線確認/点検作業は insertion 前 grep 0)。casual/polite correction、explicit-time、adjunct inheritance/input adjunct、adjunct mismatch/wrong-time/same-quantity/no-quantity target fallback、standalone write guard、old query removal、parse/helper shape を pin。event suite 1926 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 16ms、ai-chat #1027/id939
- 境界: quantity addition/removal(`昨日泳いだ`→`いや、25メートル泳いだ`、逆方向)、count occurrence correction(`3回走った`→`5回走った`)、negative object/suru quantity、multi-date/ambiguous target、mismatch action/time supersede、unit conversion は残る。objectless duration+する の standalone write coverage は topicless semantics のため開けない

## 2026-12-17 #1026: object full-action quantity correction(いや、3メートル買った)

- 問い: `昨日補修紐を2メートル買った` の直後の natural correction `いや、3メートル買った` / `いや、補修紐を3メートル買った` を、timeless independent write ではなく surface replacement へ閉じられるか
- 発見: bare `いや、3メートルだけ` は #1023 で既に replacement だったが、full-action objectless form は intransitive topic `買い` として independent write され、explicit-object form は同 topic へ timeless duplicate されていた。いずれも元の dated memory が残り、新量 query へ答えられない write-ack lying だった。movement quantity(`検査場まで2時間歩いた`)は intransitive frame の adjunct として既に #1023 path で replacement でき、残る objectless suru(`いや、3時間した`)は quantity を pseudo-topic 化して独立 write する別 corruption だった
- 設計: object event target に対しても #1023 の conservative quantity replacement を使う。one live discourse target、positive past、single-date、same/omitted time、same/omitted adjunct、same action surface family、both sides replacement-supported quantity、異なる quantity のときだけ quantity slot を書き換える。objectless input は discourse target の object topic を引き継ぎ、explicit-object input は topic一致を要求する。replacement helper は既存 `duration_replaced_event_text` を reuse し、object counter/length/duration unit family を広げない。wrong action は fallback、wrong time/adjunct mismatch の supersede は既存 contract 通り未対応
- 検証: game1026 fixture(deepcopy isolation、補修用紐/結束紐/補強テープは insertion 前 grep 0)。objectless/explicit-object length correction、old query removal、adjunct inheritance/input adjunct、explicit-object counter correction(`2個`→`3個`)、wrong-action guard、parse/helper shape を pin。event suite 1925 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 8ms/query avg 18ms、ai-chat #1026/id938
- 境界: objectless suru full-action correction(`いや、3時間した`)、negative object quantity write/correction、quantity addition/removal、mismatch action/time supersede、count occurrence correction、unit conversion は残る。movement quantity correction は intransitive frame で既存 closure を fixture外 probeで確認したが新規 fixture は追加しない

## 2026-12-17 #1025: negative length-quantity correction(いや、50メートル泳がなかった)

- 問い: #1024 で exact memory 化した negative length quantity の natural correction(`いや、50メートル泳がなかった`/`いや、50メートルだけ`)を、timeless duplicate や stale memory なしに replacement へ閉じられるか
- 発見: full negative correction は timeless negative write が closed なので parse できず honest fallback、bare correction は negative target を明示除外していた。さらに polarity+quantity simultaneous correction(`昨日25メートル泳がなかった`→`いや、50メートル泳いだ`)は ack しながら timeless positive を追加し、元の negative を残す write-ack lying だった。逆方向(positive→negative quantity mismatch)は honest fallbackだった
- 設計: correction context では time-less negative input を target-date inheritance 専用の synthetic probe で structural parse する。timeless negative write coverage 自体は広げない。one live discourse target、same topic、same action family、same/omitted time、same/omitted adjunct、single-date target、both sides length quantity のときだけ quantity slot を replacement し、target の time/adjunct/date/count/order metadata を保つ。bare length correction も同じ target 条件で surface replacement にする。explicit `いや` は user retraction なので、polarity と quantity が同時に変わる positive↔negative correction も同じ conservative 条件で whole-surface replacement にする。same-quantity negative-negative no-op、wrong action/time/adjunct、duration/count input は fallback
- 検証: game1025 fixture(deepcopy isolation)。full/bare negative-negative correction、old query removal、adjunct inheritance/mismatch guard、wrong action/time/duration/same-quantity guard、negative→positive と positive→negative の polarity+quantity replacement、m/unit notation、helper shape を pin。event suite 1626 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU repeat write avg 6ms/query avg 12ms(初回 query noise 25ms)、ai-chat #1025/id937
- 境界: duration/count negative write/correction、negative potential、object/movement/suru negative quantity、quantity addition/removal、mismatch action/time supersede、multi-date/ambiguous target、unit conversion は残る。negative quantity memory の narrow scope(#1024)は変更しない

## 2026-12-17 #1024: negative length-quantity exact scope(25メートル泳がなかった)

- 問い: `昨日25メートル泳がなかった` が wrong key `25メートル泳` / fake object `2キロを走らなかった` に write-ack lying する corruption を、negative scope を誤拡大せず閉じられるか
- 発見: negative intransitive parser は quantity を全面的に reject していたが、reject 後も broad frames が surface を拾っていた。`泳が` は existence-negative が verb fragment を noun と誤認し、`走ら` は drop-wo negative surrogate が length quantity を object と誤認した。単に matcher 側で quantity strip すると `25メートル泳がなかった`(25m未達)を bare `泳がなかった`(全く泳がなかった)へ誤拡大する。実装中には degree adjunct `とても疲れて` が quantity splitter 上は quantity に見えるため narrow guard へ混入する regression を event suite が捉え、length unit 限定へ修正した
- 設計: intransitive negative の length quantity に限定し、exact surface を verb-stem topic へ保存する。`25メートル泳がなかった` は exact claim であり、bare/別量 negative/positive query には使わない。同量 positive/negative query では contradiction/evidence として stored exact surface を echo する。`m/メートル`,`km/キロ` 等は notation variant として scope key だけ normalize し、`100cm=1m` の conversion はしない。existence-negative guard を quantity+ぐ-stem と companion/place 融合へ広げ、drop-wo/object steal より先に negative intransitive へ届ける。duration/count negative と negative potential は従来通り honest fallback。明示 correction は user retraction として positive replacement へ既存 lifecycle を使う
- 検証: game1024 fixture(deepcopy isolation)。`25メートル泳がなかった` exact/polite/timeless/wrong-time/unit notation、base/mismatch positive/negative fallback、same-quantity positive contradiction echo、same-quantity positive correction lifecycle、`2キロ走らなかった` fake-object regression、companion exact/adjunct-missing guard、duration/potential fallback、parse/index shape を pin。event suite 1625 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 15ms、ai-chat #1024/id936
- 境界: duration/count negative(`3分間/2回泳がなかった`)、negative potential、object/movement/suru negative quantity、negative quantity correction(`いや、50メートル泳がなかった`)、unit conversion は残る。quantity negative は exact surface memory で、bare activity 否定への entailment は入れない

## 2026-12-17 #1023: positive-to-positive quantity correction(いや、50メートル泳いだ)

- 問い: `昨日25メートル泳いだ` の直後に `いや、50メートル泳いだ` / `いや、50メートルだけ` と言う自然な quantity correction を、timeless duplicate を作らず surface replacement へ閉じられるか
- 発見: full-action form は correction target に一致せず positive-correction fallback で timeless `50メートル泳いだ` を追加し、元の `昨日25メートル泳いだ` と二重共存していた。bare form は length unit が correction unit 未登録で honest fallback。さらに length unit を generic quantity correction へ入れると `cm/センチ/キロ` が measurement correction(`身長170cm`/`体重58kg`)と unit collision し、specific measurement handler を generic handler より先へ置く precedence 調整が必要だった。probe では negative quantity(`昨日25メートル泳がなかった`)が wrong key `25メートル泳` に書かれ bare negative query へ届かない既存 corruption も再確認したが、negative polarity scope は本件外
- 設計: bare surface-quantity replacement の unit family を length へ拡張し、object/intransitive 等の既存 replacement helper を reuse する。full-action form は conservative な intransitive 限定 correction として追加する——one live discourse target、same topic、same action surface family、same/omitted time、same/omitted adjunct、both sides numeric duration/length quantity、single-date target のときだけ quantity slot を replacement し、time/count/date/order metadata を引き継ぐ。input quantityなし/target quantityなし/multi-date/negative/future は fallback contract に残す。measurement-specific correctionは generic quantity replacementより前へ移し、`171cmだった` が measurement eventを壊さないことを pin する
- 検証: game1023 fixture(deepcopy isolation、補修紐/身長は insertion 前 grep 0)。full timeless/explicit-time correction、bare `だけ/だった` correction、m unit、adjunct inheritance(`母と`維持)、potential surface維持(`泳げた`)、duration correction(`3分間`→`1時間`)、object length counter(`補修紐を2メートル買った`→`3メートル`)、measurement precedence(`身長170cm`→`171cm`)を index state と query echo で pin。event suite 1624 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 8ms/query avg 15ms(repeat query 12-15ms、初回noiseあり)、ai-chat #1023/id935
- 境界: full-action quantity correction は intransitive のみ。object/movement/suru の full-action form、quantity addition/removal、mismatch action/time の supersede、`3回走った` count correction、negative quantity write/correction、unit conversion は残る。negative quantity wrong-key corruptionは次候補の corruption backlog

## 2026-12-17 #1022: length quantity units(25メートル泳いだ)

- 問い: #1021 probe で見えた `m/メートル` quantity gap を閉じられるか。単位未登録のままでは `昨日25メートル泳いだ` が object `25メートルを泳いだ` という corruption canonical で write-ack lying していた
- 発見: `EVENT_NUMERIC_QUANTITY_CORE` は `キロメートル/キロ/km` を持つ一方、`メートル/m/センチ系/mm` を欠いていた。そのため `25メートル泳いだ`/`25メートル走った` は intransitive quantity frame に乗らず、drop-wo object frame が numeric length noun を object として steal していた。`100センチ走った` も同型。`歩いた` は drop-wo lexicon 外なので honest fallback だった。positive-to-positive quantity correction(`昨日25メートル泳いだ`→`いや、50メートル泳いだ`)は unit 登録後も既存の quantity correction 設計外で、timeless な独立 memory `50メートル泳いだ` を追加する残件が見えた
- 設計: `EVENT_NUMERIC_QUANTITY_CORE` に length unit family(`メートル/センチメートル/ミリメートル/センチ/m/cm/mm`)を追加し、既存 quantity frame へ乗せる。新しい意味論や unit conversion は入れない——surface memory なので `25m` query は normalize せず既存 loose surface matching で `25メートル` memory を echo する。quantity mismatch query は既存 contract 通り否定せず stored exact surface を返し、ユーザーが mismatch を見られる形にする
- 検証: game1022 fixture(deepcopy isolation)。`25メートル泳いだ` exact/m-variant/bare/timeless/wrong-time/mismatch echo、`25メートル泳げた` potential interaction、`100センチ走った` exact/cm-variant/bare、`2キロメートル歩いた` regression、index canonical corruption 非発生、parse shape を pin。event suite 1623 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU benchmark は noisy だが representative run write avg 8ms/query avg 15ms、baseline worktree との repeated range は overlap、ai-chat #1022/id934
- 境界: unit conversion/`100cm`↔`1m` の等価 normalize、quantity mismatch の明示 yes/no semantics、positive-to-positive quantity correction、movement quantity全般の意味位置は残る。`3mm動いた` は `動いた` activity coverage 外なので本件では開けない

## 2026-12-17 #1021: short potential positive write coverage(見れた/泳げた)

- 問い: #533 で potential positive query matching は採用済みなのに、日常 register の write(`映画見れた`/`泳げた`)が honest-None のまま残る非対称を、passive/ spontaneous ambiguity を増やさず閉じられるか
- 発見: explicit `昨日映画を見れた` は broad object frameで既に write でき、plain `見た？` query も既存 `potential_base_action` で reach できた。欠けていたのは wo-drop object(`映画見れた`)と objectless/activity(`泳げた`/`走れた`)の write surface。full `見られた/食べられた` は passive reading、`取れた` は spontaneous/intransitive reading、`入れた` は plain transitive と衝突するため broad potential coverage は unsafe。`25メートル泳げた` は `メートル/m` が quantity lexicon 未登録という別 gap で落ちた
- 設計: ら抜き/godan-e short potential positive に限定して write lexicon を拡張する。object-capable verbs(見/買/食べ/飲/読/書/作/聞/聴/送)は wo-drop object frame、objectless activities(それら+寝/泳/走/遊/話)は intransitive frame に登録し、stored surface は potential form のまま exact echo する。plain query reach は central matcher の existing `potential_base_action` に任せ、parser では plain form へ書き換えない。negative potential は polarity scope が別問題なので、drop-wo negative surrogate の自動導出を explicit gate で止め、`見れなかった/泳げなかった` は honest fallback のままにする。`取れた/入れた` と full `られる` forms は exclusion
- 検証: game1021 fixture(天体写真/観察記録——insertion 前 grep 0)。wo-drop object exact/cross-register/plain/timeless/wrong-time/correction lifecycle、`書けた` object、泳ぎ objectless exact/cross-register/plain/negative no-write/correction lifecycle、`3キロ泳げた` quantity leniency、polite `走れました` cross-register/plain query、negative potential no-write/no-state を pin。event suite 1622 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 12ms、ai-chat #1021/id933
- 境界: negative potential、full `られる` potential/passive ambiguity、`取れた/入れた` lexical ambiguity、movement potential without destination は未開通。`m/メートル` quantity unit は別 backlog。positive `見れた` の ability-state vs episodic-achievement ambiguity は #533 の design commitment に従い episodic echo する

## 2026-12-17 #1020: intransitive manner te-ki scope(泳いでこなかった/泳いでくる)

- 問い: #1019 境界に残した `泳いで` 系 te-ki negative/future を、object te-ki と同じ exact-scope contract で objectless activity に拡張できるか
- 発見: `泳いでこなかった`/`明日泳いでくる` は write が全落ちしていた。さらに深刻な副作用として、unsupported polite negative `泳いできませんでした`/`遊んできませんでした` が objectless suru frame で place `泳いで`+topic `きませんで`+action `した` に split され、nonsense key `きませんで` に verbatim surface を書いていた。`読んできませんでした` は negative drop-wo surrogate が bare compound verb を object `読`+`みました` に steal し、`昨日読を読んできませんでした` という corruption canonical を書いていた。どちらも write-ack lying class
- 設計: motion manner の closed triad(走って/歩いて/泳いで)だけ exact compound negative/future に追加。negative polarity mapの positive side は write-frame reparse surrogate に限定し、plain activity positive query からは contradiction evidence として使わない。明示 correction はユーザー撤回として開通、無印 polarity conflict auto-resolution では positive core activity と coexist。future は exact compound surface として登録し、plain `泳ぐ/走る` query とは分ける。cancellation nominal は object movement と同じ bare `の` を intransitive でも受理。unsupported objectless non-motion negative について、negative drop-wo surrogate の bare compound steal(`読`+`みました`)と suru negative-fragment steal(`きませんで`+`した`)を reject し honest fallback にする
- 検証: game1020 fixture(deepcopy isolation)。泳ぎ negative exact/cross-register/base guard/wrong-time/correction lifecycle、走り polite negative、歩き positive coexistence、future exact/cross-register/base guard/wrong-time/cancellation/repeat cancellation、`読んできませんでした` no-write corruption pin。event suite 1621 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 12ms、ai-chat #1020/id932
- 境界: `読んできませんでした` 等の objectless non-motion te-ki negative は exact semantics 未設計で honest fallback。positive exact `泳いできた？` は #1018 collapse で plain `泳いだ？` と区別できない。motion manner は走って/歩いて/泳いで の closed triadのみ

## 2026-12-17 #1019: te-ki negative/future scope(買ってきませんでした/読んでくる)

- 問い: #1018 で positive te-ki を core past へ畳んだ残件として、negative/future の compound surface を write-ack lying なく扱えるか
- 発見: explicit negative は generic object frame で exact surface 保存できたが、wo-drop negative は honest-None。さらに plain positive query(`買った？`)が `買ってきませんでした` を contradiction evidence として echo していたが、`買ってきませんでした` は exact compound negationであって plain `買わなかった` ではない。future も explicit は exact 保存できる一方 wo-drop は落ち、`読んでくる` 系は `で` が adjunct splitter に食われて stored plan に exact query が届かなかった。polite/casual cross-register も `買って` 系だけで `読んで/泳いで` 系が欠けていた
- 設計: negative は closed te-stem lexicon(EVENT_DROP_WO_TENEG_TE)に対応する core validated pair から compound negative action を derive し、surface は exact `買ってきませんでした`/`買ってこなかった` のまま保存する。positive surrogate は structural reparse 専用で semantic collapse ではない。positive query path では general object te-ki negative を plain positive contradiction から外し、base positive/negative は honest-None にする。明示 correction(`いや、買った`)はユーザーによる撤回なので positive core event へ置き換える。無印の polarity conflict auto-resolution では exact compound negative と plain positive を共存させる。future は core object verb の closed te-stemへ `てきます/てくる` を追加し exact errand plan として保存、plain future query とは分ける。voiced te-form(`んで/いで`)について、negative splitter・future object extraction・polite/casual cross-register変換を治した
- 検証: game1019 fixture(保存瓶/漢和辞典/伝票/雑穀米/昆虫図鑑——insertion 前 grep 0)。wo-drop negative exact/cross-register/timeless/wrong-time、base positive/negative fallback、positive correction lifecycle、plain positive との strict coexistence、future exact/cross-register/timeless/wrong-time/base guard、cancellation/repeat cancellationを pin。event suite 1620 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 10ms、ai-chat #1019/id931
- 境界: plain `買う/買います` への future entailment は入れない。positive exact `買ってきた？` は #1018 の collapse で plain `買った？` と区別できない。`泳いで` は closed te-stem lexicon外なので te-ki negative/future coverage 対象外。negative surface が示す compound scope 自体の意味分解はしない

## 2026-12-17 #1018: godan te-ki polite normalization(買ってきました)

- 問い: `買ってきました` 等の godan te-ki polite が wrong-form canonical(`買っました`)や unreachable exact memory になっている backlog を閉じられるか
- 発見: ichidan/simple te(`食べてきました`)は generic `てきました→ました` で正しく畳まれるが、godan sound-change は dictionary-final consonant が te-form から一意に復元できない。`買ってきました` は `買っました` に壊れ、wo-drop では write 自体が落ちる。`読んできました` は normalize されず exact surface 保存、`泳いできました` は wo-drop で `泳い+できました` の pseudo-potential に corruption していた。casual 側も `んできた` はあったが voiced ぐ-te `泳いできた` だけ generic てきた rule から漏れていた
- 設計: godan sound-change te-ki polite は morphological ambiguity を避け、正しい polite ではなく unambiguous casual past へ畳む(`買って→買った`、`読んで→読んだ`、`書いて→書いた`、`泳いで→泳いだ`、`話して→話した`)。register は失うが event polarity/time/object は保ち、existing cross-register matcher が plain polite/casual query へ橋渡しする。`行ってきました` は movement-owned round-trip なので除外、`入って/帰って/持ってきました` の既存 special case は維持。casual `いできた→いだ` を足し、exact polite query が generic `ました→た` reverse 経路でも同じ canonical へ届くようにした
- 検証: game1018 fixture(晴雨傘/防水布/古書/手順書/用水路/薄焼き煎餅——insertion 前 grep 0)。explicit/wo-drop、exact/polite/casual/timeless query、ぐ-te casual exact、ichidan regression、positive→negative correction、`持って/入って/行ってきました` special/round-trip parse を pin。event suite 1619 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 13ms
- 境界: te-ki negative/future(`買ってきませんでした`/`買ってきます`)は scope が異なるため対象外。come-back directional nuance は従来 contract 通り残さない。`話した？` のような object/activity noun ambiguity は別 backlog

## 2026-12-17 #1017: object ばかり fusion(映画ばかり見た)

- 問い: `昨日映画ばかり見た` が topic `映画ばかり` に融合し、base query から到達しない write-ack lying backlog を閉じられるか
- 発見: past wo-drop frame は `だけ/のみ/こそ` 系の focus particle slot を持つが `ばかり/ばっかり/ばっか` がなく、topic へ融合していた。`ばっかり` だけは wrapper の index-only strip が偶然効く半開きで、canonical surface と query matching は不整合だった。negative `映画ばかり見なかった` は「映画を見なかった」ではなく exclusivity 否定なので、同じ canonical へ落とすと意味が強くなりすぎる。quantity approximation(`3個ばかり`)は既存の counter+ばかり strip が先に効くため衝突しない
- 設計: wo-drop past/future/future-query/nominal-cancel regex の focus marker へ `ばっかり/ばかり/ばっか` を追加。positive/future canonical は既存 `だけ` contract と同じく焦点副詞を落とし、弱い existential event/plan(`映画を見た`/`見る予定`)だけを保存する。negative write は marker 付きを従来通り reject し、`映画を見なかった` への意味転換を避ける。cancellation では marker を topic から分離するため `映画ばかり見るのやめた` が既存 plan delete へ乗る
- 検証: game1017 fixture(干物/蒸留酒/焙煎豆/化石/標本/星座図/古地図/鉱石——insertion 前 grep 0)。casual/polite positive、ばっかり/ばっか variant、future exact/base/timeless/cross-register query が canonical echo。`ばかり` negative write は fallback+index 非生成、future cancellation/repeat cancellation、quantity approximation `3個ばかり` は count canonical維持、positive→negative correction lifecycleを pin
- 検証: event suite 1618 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 11ms
- 境界: exclusivity/restriction 意味自体は残さない既存 focus-particle contract で、`映画ばかり見た？` への回答は weak existential echo に留まる。explicit `映画ばかりを見た` の非標準 particle 順、negative の意味保存、`Vてばかり` habitual は対象外

## 2026-12-17 #1016: transport 来 orthographic variants(連れて来た/持って来る)

- 問い: `連れて来た`/`持って来た` の漢字表記が、既存ひらがな auxiliary surface(`連れてきた`/`持ってくる`)と別 memory として分かれ、wo-drop では write 自体が落ちる表記揺れを閉じられるか
- 発見: explicit `を` 付き past は generic object parser が漢字 surface のまま保存するため write-ack はあるが、ひらがな query と canonical が一致しない分断 memory だった。wo-drop positive/negative/future は lexicon 未登録で honest-None。漢字 `来` は negative/future で stem が変わる(`来なかった→こなかった`、`来る→くる`)ため単純文字置換では不正。さらに future yes/no parser は normalize_event_text を通らないので、write が正規化されていても orthographic query 側だけ generic fused parse へ落ちる gap があった
- 設計: transport compound 限定の orthography normalizer を追加し、`連れて/持って(+行って)+来` の ending ごとに正しいくる系 surface へ写す(`来た→きた`、`来ました→きました`、`来なかった→こなかった`、`来ませんでした→きませんでした`、`来る→くる`、`来ます→きます`)。normalize は positive te-ki collapse より前に置くため、simple te-come positive は既存 contract 通り core `連れた/持った` へ畳み、round-trip `行って来た` は exact round-trip を保つ。future yes/no parser でも同じ narrow normalizer だけを適用し、full normalization の副作用は入れない
- 検証: game1016 fixture(幼鳥/雛鳥/子鹿/若犬/仔鹿/子羊/子馬/保温袋/救急袋/防寒帽/非常灯/乾燥食/仔山羊——insertion 前 grep 0)。simple/round-trip positive、negative、polite negative、future、cross-orthographic exact/timeless/polite query が canonical echo。`持って来ました` は core `持ちました`、round-trip correction `いや、連れて行って来なかった` は standard negative canonical、future orthographic cancellation `行って来るのやめた` は exact plan delete を pin
- 検証: event suite 1617 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms
- 境界: standalone movement `行って来た` と一般 object verb の `買って来た` 系は対象外。simple positive te-come が core event へ畳まれるのは既存 contract で、directional nuance は残さない。`連れて来たい` 等の desire/complex form は orthography normalize されても parser coverage は従来通り

## 2026-12-17 #1015: future wo-drop transport plan(明日双子連れて行ってくる)

- 問い: #1013/#1014 で past/negative transport は開いたが、未来 plan の wo-drop transport(`明日双子連れて行ってくる`/`明日傘持って行ってきます`)が honest-None のまま残る問題を閉じられるか
- 発見: write 側は drop-wo future lexicon 未登録だけで開いたが、query 側に2つの構造 gap があった。generic future yes/no parser は wo-drop object を verb へ融合させたまま effective length 11 で切るため、`弁当箱持って行ってきますか？`(12 chars)だけ parse 不能だった。さらに wo-drop nominal cancellation(`明日双子連れて行ってくるのやめた`)は topic/action boundary を lexicon 無しに決められず、plan が残ったまま honest fallback になっていた。probe では write regex を query へ流用すると疑問符なし write statement まで query parse し、`はい。` が `その予定は覚えていません。` へ反転する重大 regression も踏んだ
- 設計: `連れて/持って` の simple/round-trip future forms を drop-wo future lexicon へ追加し、write canonical を `XをVる予定` / polite surface へ揃える。query は write regex ではなく疑問符必須の dedicated strict regexで topic/action boundary を lexicon longest-first に決める——これにより長 object+compound action でも object filter 付き exact-action matching へ乗る。cancellation は同じ lexicon boundary を使う nominal-cancel regex を追加し、`XをVるのやめた` だけでなく particleless `XVるのやめた` でも exact plan delete へ到達させる。transport masu compounds は purpose stem ではないので `PURPOSE_MASU_STEMS` 導出から `て` 含有 action を除外し、`連れて行きに行く` 系の false stem 化を防ぐ
- 検証: game1015 fixture(幼児/保護児/寝袋/防寒着/幼犬/防寒具/子牛/保存食/影絵芝居——insertion 前 grep 0)。casual/polite simple/round-trip write が exact/timeless/cross-register query へ echo。wrong time は honest denial、疑問符なし write statement が query parse されないことを pin。explicit cancellation 後の rewrite、particleless cancellation、repeat cancellation fallback、garbage key 非生成を index state で pin。一般 object plan の `影絵芝居見るのやめた` も closure
- 検証: event suite 1616 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 11ms
- 境界: `連れて来た`/`持って来た` 表記揺れ、他動詞の godan te-ki polite normalization は residual。round-trip future から base `連れて行く` への entailment は exact-action contract 外。adjunct/同伴者付き future query の意味論、cancellation の曖昧複数候補解決は対象外

## 2026-12-17 #1014: 持って transport variants(持って行く/持ってくる/持って行ってくる)

- 問い: #1013 residual の `持って` transport variants——explicit/wo-drop の positive/negative、simple/round-trip te-come を連れて系と同じ truthfulness で開けるか
- 発見: explicit positive `傘を持って行った` は broad object parser で既に通るが、`連れて行く` と同じ pseudo topic `行き` への二重 index corruption があった。negative `持って行かなかった` は mixed-polarity chain guard に遮断されていた。simple/round-trip negative は explicit object なら既存 parser で通った。一方 `持ってきました` は positive te-ki collapse が impossible `持っました` を生成し、そのまま canonical へ保存される latent corruption だった。wo-drop は lexicon 未登録で全落ちし、base `傘持ちませんでした` は proper negative parse がないため positive fallback に steal され、nonsense topic `傘持ちませんで` を返していた
- 設計: transport compound chain recognition を `連れて` から `持って` へ拡張し、mixed-polarity guard exemption と `行き` stem 非index化を共有する。`持ってきました` は positive te-ki collapse contract の core polite `持ちました` へ targeted normalization する。drop-wo lexicon に base `持った/持ちました`、transport/simple/round-trip positive forms を追加し、#1013 の irregular `てき→てこなかった` derivation を reuse する。病院-ending destination fusion guard も `持って` transport へ拡張する
- 検証: game1014 fixture(雨傘/折り畳み傘/水筒/弁当箱/工具箱/救急箱/懐中電灯/携帯扇風機/保温瓶/防災袋/非常食/お守り/星図——insertion 前 grep 0)。explicit/wo-drop casual/polite positive/negative write が canonical memory へ乗り、exact/timeless/cross-register query へ echo。simple positive te-ki は core `持った/持ちました` echo、negative は exact surface 維持。round-trip positive は base positive query への stronger-memory entailment echo、round-trip/simple negative の base query は honest fallback。base negative `保温瓶持ちませんでした` は nonsense topic ではなく exact canonical になることを pin。bare positive correction、round-trip negative inverse correction、simple te-come negative→positive correction(core `持った` collapse)、`行き` index 非混入、`猫病院持って行った` reject を pin
- 検証: event suite 1615 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms
- 境界: 他 godan っ-te object verb の polite te-ki normalization(`買ってきました` 等)は closed targeted forms 外。未来 wo-drop transport plan、`持って来た` 表記揺れ、transportable-object animacy の一般分類は residual。`送って行く`/`運んで行く` 等の他 transport verbs は未展開

## 2026-12-17 #1013: wo-drop/fused transport negative(子供連れて行かなかった/連れて行ってこなかった)

- 問い: #1011/#1012 で explicit を-marked transport は開いたが、日常 register の wo-drop/fused `子供連れて行かなかった`/`子供連れて行ってこなかった` が honest-None のまま残る問題を閉じられるか
- 発見: negative drop-wo parser は surrogate 方式で汎用だった。欠けていたのは transport positive forms の drop-wo lexicon 登録だけで、`連れて行かなかった` は正規 godan、`連れて行ってこなかった`/`連れてこなかった` は final 来る の irregular negative derivation が必要だった。simple positive `連れてきた` は既存 positive te-ki collapse contract で core `連れた` に畳まれる。lexicon 追加だけでは #592 の `猫病院連れて行った` fusion が正しい action segmentation で復活し、旧 te-ending guard を bypass する regression になることも probe で確認した
- 設計: drop-wo lexicon に base `連れた/連れました`、transport `連れて行った/行きました`、simple/round-trip te-come positive forms を追加。negative derivation では stem-final `てき` を `てこなかった` へ irregular 変換し、unsupported `きなかった` を生成しない。`猫病院` のような病院-ending topic は wo-drop transport では destination-fusion として reject し、explicit `猫病院を連れて行った` assertion は従来どおり受け取る。negative scope は exact に保ち、`連れて行ってこなかった` から base `連れて行かなかった`/`連れなかった` へは reduction しない
- 検証: game1013 fixture(養子/弟子/老人/病人/子猫/子犬/幼猫/老猫/後輩/娘/仔猫——insertion 前 grep 0)。wo-drop casual/polite positive/negative write が canonical を-marked memory へ乗り、exact/timeless/cross-register query へ echo。round-trip positive は base positive query への stronger-memory entailment echo、round-trip/simple negative の base query は honest fallback。wrong time は fallback。bare positive correction、round-trip negative inverse correction、simple te-come negative→positive correction(core `連れた` collapse)を index state で pin。#592 `猫病院連れて行った` positive/negative reject も pin
- 検証: event suite 1614 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 15ms
- 境界: `持って行く/持ってくる` transport variants、未来 wo-drop transport plan(`明日双子連れて行ってくる`)、`連れて来た` 表記揺れは residual。transportable-object animacy は病院-ending destination fusion の closed guardのみで、一般 semantic classification は導入していない

## 2026-12-17 #1012: compound round-trip transport coverage と particleless nominal cancellation

- 問い: #1010/#1011 residual の `連れて行ってこなかった` compound round-trip transport が本当に未開通かを確認し、残る破綻を閉じられるか
- 発見: explicit object 形は既に generic object parser/matcher でほぼ開通していた——`連れて行ってきた`/`連れて行ってきました`/`連れて行ってこなかった`/`連れて行ってきませんでした` の write、exact/timeless/cross-register query、correction lifecycle が既存 coverage だった。#1010 の「positive frame 自体がない」は誤評価。ただし future plan `明日双子を連れて行ってくる` に対する口語 cancellation `やっぱり明日双子を連れて行ってくるのやめた` だけが残っていた。cancel regex が `のを`/`のは` だけを見るため particleless `のやめた` を逃し、しかも write guard が `のを`/`ことを` だけだったため nonsense topic `やっぱり明日双子` へ write-ack lying していた
- 設計: round-trip transport coverage は fixture で pin し、実装変更は cancellation に限定。EVENT_PLAN_CANCEL_RE の nominalizer に bare `の` を追加し、`XをVるのやめた` を通常の plan cancellation として解決する。write guard 側にも bare `の` cessation/cancellation を追加し、対象 plan がない入力は honest fallback に留めて garbage write を防ぐ。base negative query(`連れて行かなかった？`)は negative scope ambiguity があるため round-trip negative へ reduction しない
- 検証: game1012 fixture(双子/園児/仔犬/迷子/患者/乳児/愛猫/腹話術/野外劇——insertion 前 grep 0)。positive/negative casual/polite round-trip transport が exact/timeless/cross-register query へ echo。positive base query `連れて行った？` は stronger round-trip positive memory へ entailment echo、negative base query は honest fallback。wrong time は honest fallback。bare/full positive correction と negative inverse correctionを index state で pin。future round-trip plan と一般 object plan の `のやめた` cancellation は memory 削除後に `その予定は覚えていません`、repeat cancellation は fallback、garbage key 非生成を pin。既存 `のをやめた` も regression pin
- 検証: event suite 1613 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 10ms
- 境界: wo-drop/fused transport(`子供連れて行ってこなかった`)、`持って行ってこなかった`、`連れて来なかった` 表記揺れは residual。particleless cancellation は `XをVるのやめた` の object frameのみで、movement/suru/intransitive nominal cancel の bare の化は未展開

## 2026-12-17 #1011: transport negative movement(連れて行かなかった/連れてこなかった)

- 問い: `子供を連れて行かなかった`/`連れて行きませんでした` が honest-None で、既存の `連れてこなかった` 系と非対称な問題を閉じられるか
- 発見: `連れてこなかった` は negative object parser で既に write/query 可能だった。`連れて行かなかった` は parser 自体も通るのに、先立つ mixed-polarity te-chain guard が `連れて`+`行かなかった` を `見て寝なかった` と同じ mixed chain と誤認して遮断していた。さらに positive を含む `連れて行く` compound が pseudo intransitive topic `行き` へも二重 index され、別 object memory まで exact query へ混線 echo する latent corruption を probe で踏んだ。duplicate index がある状態では correction lifecycle も正しく解決しなかった
- 設計: `連れて`+行く の closed past/negative forms を single transport compound として扱う。mixed-polarity chain guard だけはこの compound を exempt し、event_compound_topics でも `行き` stem への chain index を作らない。objectless `行った？` への entailment は exact-action contract 上設けず、transport event は object key にだけ残す
- 検証: game1011 fixture(盲導犬/保護猫/飼い犬/甥/姪/老犬——insertion 前 grep 0)。casual/polite write が exact/timeless/cross-register query へ echo。`連れてこなかった` も exact/polite cross/timeless で regression pin。wrong time と base action(`連れなかった`)は honest fallback、positive query への negative contradiction echo は維持。bare/full positive correction と negative inverse correction の index replacement を pin。`映画を見て寝なかった` は引き続き reject、`行き` key に transport event が混入しないことも pin
- 検証: event suite 1612 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 11ms
- 境界: wo-drop transport negative(`子供連れて行かなかった`)、compound round-trip(`連れて行ってこなかった`)、`持って行かなかった`/`連れて来なかった` 表記揺れは residual。一般 te-chain entailment を objectless movement query へ戻す設計は採用していない

## 2026-12-17 #1010: directional te-come negative movement(入って/帰って/出てこなかった)

- 問い: #1009 residual の movement te-come negative——`部屋に入ってこなかった`/`家に帰ってこなかった`/`部屋から出てこなかった` が honest-None のまま残る問題を閉じられるか
- 発見: negative surrogate に3動詞の polarity pair がないだけで、movement write/query 構造自体は reuse できた。ただし correction lifecycle probe で normalization の latent bug を踏んだ——positive directional te-ki は core positive へ畳む設計だが、godan っ-te polite の `入ってきました`/`帰ってきました` を単純 suffix replacement すると impossible `入っました`/`帰っました` になり、full correction `いや、入ってきました` が honest fallback へ落ちていた
- 設計: movement negative lexicon に `入ってこなかった`/`帰ってこなかった`/`出てこなかった` と polite pair を追加。positive surrogate は canonical core(`入った`/`帰った`/`出た`)でよい——positive directional te-ki は既存 contract で core event へ畳む一方、negative surface は exact に保存し、plain negative(`入らなかった`)とは混同しない。normalization では入/帰の polite te-ki だけ先に正しい masu stem(`入りました`/`帰りました`)へ畳み、full correction と positive write を core canonical へ載せる
- 検証: game1010 fixture(北坑道/山荘/地下倉庫/西坑道/東坑道/湖畔荘/地下書庫——exact-string pin で collision 回避)。casual/polite write が exact/timeless/cross-register query へ echo。wrong time、plain negative、wrong particle(に/から)は honest fallback。positive query への negative contradiction echo は維持。bare/full correction の双方向 polarity replacement を index state で pin——full positive correction は directional nuance を落とした core canonical(`入りました`)を保存する
- 検証: event suite 1611 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 15ms
- 境界: `連れて行ってこなかった` は positive frame 自体がなく、連れて行く/連れてくる transport negative は object schema を要するため不採用(negative result)。一般 object verb の godan te-ki polite normalization(`買ってきました`)は今回の movement closed forms 外。`持ってこなかった`/`連れてこなかった` の fused transport coverage は residual

## 2026-12-17 #1009: fused negative round-trip purpose movement(映画見に行ってこなかった)

- 問い: `昨日映画見に行ってこなかった` が fused write では honest-None で、explicit `映画を見に行ってこなかった` だけ generic negative object frame に受理される非対称を閉じられるか
- 発見: parser gap は2点だけだった。negative movement surrogate が `行ってこなかった`/`行ってきませんでした` の polarity pair を持たず、fused write を positive movement surrogate へ戻せない。さらに cross-register negative matcher は direct/godan negative だけを導出し、te-くる の irregular negative `行ってこなかった`↔`行ってきませんでした` を同一 surface とみなせなかった。#1007/#1008 の purpose split/correction preservation は mapping 追加だけでそのまま効いた
- 設計: movement negative lexicon に `行ってこなかった`→`行ってきた`、`行ってきませんでした`→`行ってきました` を追加。negative surface matcher には masu stem が `てき` で終わる場合の `てこなかった` equivalence を追加——これは movement 専用 lexicon ではなく te-くる negative の一般形なので object round-trip negative にも正しく効く
- 検証: game1009 fixture(螺鈿鏡/蒔絵硯/蛇目傘立て/象牙印/銀蒔絵/錫制杯/黒柿盆——exact-string pin で collision 回避)。casual/polite fused write が full/fused/timeless/cross-register query へ echo。wrong time/action、plain negative(`行かなかった`)、base action(`見なかった`)は exact-action contract で honest fallback。positive query への negative contradiction echo は維持。bare/full correction の双方向 polarity replacement は `を行ってきた` corruption や stale negative を作らないことを index state で pin
- 検証: event suite 1610 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 11ms/query avg 17ms
- 境界: 他 movement round-trip negative(`入ってこなかった`/`連れて行ってこなかった`)の movement-frame/fused coverage は残る——explicit object 版の一部は generic negative object frame に既に受理される。compound purpose stem、closed guard 外 lexical ambiguity、external adjunct 付き correction は #1007/#1008 と同じ境界

## 2026-12-17 #1008: negative purpose-form movement(映画見に行かなかった)

- 問い: #1007 residual の negative fused purpose——`昨日映画見に行かなかった` が affirmative と違って topic `映画見` のまま残り、explicit object query と canonical が揃わない問題を閉じられるか
- 発見: negative query は probe を write frame へ再 parse する設計だったため、negative movement write 側を split すれば query 側も同じ canonical へ自動的に揃った。ただし lifecycle probe で latent corruption も見つかった——object action splitter が purpose `見に` を adjunct 扱いするため、bare correction `いや、行った` が ungrammatical `Xを行った` を作り、full correction `いや、見に行った` は particle guard で correction と認識されず objectless `見に行った` の新規 write へ落ちて negative memory が残っていた
- 設計: negative movement write にも #1007 と同じ stem lexicon/activity guard を適用し、`映画を見に行かなかった` canonical へ揃える。correction では object adjunct の末尾が purpose stem+`に` で action が movement past/negative の場合だけ、その prefix を inverse action へ保存する。full purpose correction(`見に行った`/`見に行かなかった`)は closed shape として particle guard の例外にし、matching では重複する purpose prefix を剥がして tail verb を比較する
- 検証: game1008 fixture(砕氷船/製氷皿/立ち飲み/磨刀石/金箔紙/漆塗椀/紫檀箱——exact-string pin で collision 回避)。casual/polite write が fused/full/timeless/cross-register query へ echo、wrong time/action/base action は honest fallback、positive query への negative contradiction echo は既存 semantics を維持。`立ち飲み` lexical guard、correction `いや、行った`/`いや、行かなかった` と full `いや、見に行った`/`いや、見に行かなかった` が ungrammatical `を行った` を作らず polarity replacement することを pin
- 検証: event suite 1609 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 11ms/query avg 19ms
- 境界: fused negative round-trip(`映画見に行ってこなかった`)は write coverage 自体がまだ honest-None(explicit `を` 版は generic negative object frame で受理)。compound stem、closed guard 外の activity ambiguity、external adjunct 付き correction は対象外。correction の bare tail `行った` は文脈上の polarity inverse として purpose を保存するが、目的を変える correction を推論するわけではない

## 2026-12-17 #1007: wo-drop purpose-form object fusion(映画見に行く)

- 問い: `明日映画見に行く` が topic `映画見` に融合し、object-purpose の自然な query から到達しない write-ack lying backlog を開通できるか
- 発見: write 側だけでなく query 側にも2つの欠落があった。future yes/no parser は verb 内の `に` を受理できず `映画を見に行く？` を parse できない。さらに retrieval の adjunct splitter は `見に行く予定` の `見に` を場所/同伴 adjunct と誤読し、bare action `行く予定` へ潰していた。round-trip polite `見に行ってきます` も generic masu→dictionary 変換では正しい `見に行ってくる` を生成できなかった
- 設計: 既存の casual object future lexicon から masu stem を導出し、movement topic の末尾と longest-first で照合——`映画見`+`に行く` を `映画を見に行く` へ canonicalize する。split は explicit `に` movement に限定し、activity/time/place noun guard(`お花見`/`お使い`/`見送り`/`家飲み`/`夏休み` 等)では従来の movement noun を維持する。query parser は同じ boundary rule を使い、retrieval では verb-internal purpose `に` を adjunct から復元して exact action equivalence へ渡す。`Vてきます`→`Vてくる` の round-trip candidate も補強
- 検証: game1007 fixture(白磁皿/黒釉皿/硯箱/藍染反物/家飲み/夏休み——exact-string pin で collision 回避)。fused/full/timeless/polite future query、casual write→polite round-trip query、polite write→casual inverse、past fused/full query が canonical echo。base action(`見る？`/plain `見に行く？`)は exact-action contract で denial。`家飲み`/`夏休み`/`お使い`/`星見` guard、interrogative guard を pin。game721 は旧来の nonsense canonical expectation(`映画見`)を truthful split 側へ更新
- 検証: event suite 1608 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 16ms
- 境界: affirmative movement frame のみで、negative purpose(`映画見に行かなかった`)は従来の unsplit boundary。stem coverage は casual object future lexicon由来なので `見直しに行く` 等の compound stem は対象外。activity noun と object-purpose は表面レベルでは不可分なため closed guard 以外の lexical false-positive/negative は残る。`Vてきる`/`Vてく` のような invalid candidate は round-trip stem では生成しないが、通常 stem の invalid candidate 問題は既存 contract

## 2026-12-17 #1006: excess-form plain entailment(飲みすぎた→飲んだ？)

- 問い: backlog だった excess-form plain query leniency——`昨日ビール飲みすぎた` memory が `昨日ビール飲んだ？` に到達しない問題を、compound overreach なしに開通できるか
- 発見: write/composite frame は既に excess event を正しく canonicalize し、exact excess query も到達していた。欠けていたのは retrieval の entailment だけ。一方 plain memory は excess を含意しないため、既存の symmetric surface normalization に excess reduction を入れると逆方向 overreach(`飲んだ` memory が `飲みすぎた？` に答える)になる
- 設計: stored action のみを reduce する directional matcher。excess suffix(`すぎた/過ぎた/すぎました/過ぎました`)を剥がした masu stem から plain/polite past candidates を形態的に生成する——ichidan/suru系は `stem+た`、godan は既存 euphony mapping、ra-row godan は `り`→`った`。候補集合なので曖昧な stem を1つに決め打ちしない。invalid candidate は write-validated query surfaceと一致しないため harmless。object/date/quantity filter は通常通り先に適用
- 検証: game1006 fixture(柚子茶/焼き芋——exact-string pin で collision 回避)。full/wo-drop/polite plain query が verbatim excess memory を echo、wrong action は honest fallback、plain memory は excess queryに答えない direction guard、objectless `寝すぎた`→`寝た？` も開通。helper は 飲み/食べ/寝/働き/走り/やり/話し/残業し/使い/見 を pin。event suite 1607 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 14ms
- 境界: simple past/polite past query に対する stored excess のみ。progressive/potential query から excess memory への aspect entailment、te-chain 内部の excess、excess query に対する plain memoryの逆方向は対象外(逆方向は意味的に不正)

## 2026-12-17 #1005: strict-future/past query routing(明日飲んだ？)

- 問い: #1004 で可視化された tense-mismatch routing——`明日収穫祭あった？` が past copula memory を echo するのを止められるか
- 発見: structured positive parser 自体は write parser の future/past reject を通じて正しく `None` を返していた。しかし routing が2段で reject を無効化していた——(1) `parse_temporal_experience_query` が先頭時間を strip してから casual query parser へ委譲、(2) casual parser の generic fallback が indexed topic を抽出して unfiltered enumeration に落ちる。結果として「parse不能な未対応形」の救済路が「意味的に reject された形」まで救済し、stored date が query time と矛盾する memory を echo していた
- 設計: strict-future lead + past terminal を検出する shared predicate を追加し、時間 strip の前と generic casual parse の前の両方で即時 `None` にする。reject を sticky にするだけで retrieval matcher や write coverage は変更しない。`今日` と bare weekday は past-tense direction を持ち得るため対象外。`明日用の/明日の` は adnominal use なので guard しない
- 検証: game1005 fixture(焙じ茶/干し柿——exact-string pin で collision 回避)。wo/full、wo-drop、polite、っけ、negative mismatch が all honest fallback、valid past positive/negative query は verbatim echo、helper は かな/読んだ/泳いだ terminal と nonpast/今日/weekday/past guard-negative を pin。event suite 1606 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 10ms
- 境界: leading strict-future + explicit past terminal のみ。`来年` は existing future-time classifier が日付化できず strict-future 扱いしない residual。逆方向(`昨日Xを見る？`)は future-plan query routing 側の別問題。`明日用のX` を purpose semantics として書く coverage は依然未対応で、guard を外してもその意味の exact retrieval はできない

## 2026-12-17 #1004: copula-event existence recall(収穫祭あった？)

- 問い: probe backlog だった copula-past event の existence-query cross-frame echo——`昨日忘年会だった` memory が `忘年会あった？` から到達しない問題を小さく開通できるか
- 発見: routing が逆転していた。が付き `収穫祭があった？` は parse に失敗して topic unfiltered enumeration に落ちるため accidental に copula memory を echo できた。一方 casual な が-drop `収穫祭あった？` は正しく `Xがあった` query へ canonicalize されるため、strict matcher が copula memory を除去し honest fallback になっていた。parse が上手くいく方が false denial になる構造
- 設計: write/index を増やさず parts-less matcher に semantic bridge を追加——query canonical が exact `Xがあった/ありました`、stored surface が bare episodic copula `Xだった/でした` のときだけ同一 occurrence/presence と見なす。echo は stored copula surface verbatim、date verification は通常通り stored metadata を使う。negative existence や一般 copula query routing には触れない
- 検証: game1004 fixture(収穫祭/餅つき会——exact-string pin で collision 回避)、timed が-drop/が-full/timeless query が `昨日収穫祭だった。` を echo、wrong-time は honest fallback、同 topic の object action memory(`餅つき会を確認した`)が existence query に overfire しない。direct parse assertion は drop query の canonical `昨日収穫祭があった` と timed/timeless flag を pin
- 検証: event suite 1605 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 13ms
- 境界: exact bare copula のみ——cost/clock/adj/eval を含む copula surface は対象外。`明日Xあった？` のような tense mismatch は parse reject 後に topic unfiltered enumeration へ落ちる pre-existing routing gap で、past copula を echo し得る(今回非悪化、backlog)。が付き existence query が parse されず unfiltered echo になる構造自体、および positive query に対する negative existence contradiction echo の非対称も central routing backlog

## 2026-12-17 #1003: exact casual inverse future(彫る？/行ってくる？)

- 問い: #1002 residual の inverse casual(`彫る？`)が stem substring で polite compound memory(`彫り直します`)へ overreach する問題を、ni-drop/wo-drop query を壊さずに exact 化できるか
- 発見(negative iteration): naive に exact 化すると game632/665/675/893/975 が regression した。`ピクニック行く？` や `算盤買う？` は parse 上 object+verb に分かれず fused verb になり、旧 stem substring は accidental な boundary resolver として load-bearing だった。つまり旧挙動は overreach と必要 coverage の両方を同じ mechanism で起こしていた
- 設計: dictionary form から polite candidate を形態的に逆生成する——godan endings は deterministic、語尾 `る` は ichidan/godan-ru 両候補、`Xする`/`くる/来る`、ra-row honorifics(`なさる`→`なさいます` 等)は closed irregular。照合は依然 exact stored surface のみ。fused query は事前に object boundary を決めず、memory index の topic+action composite(`算盤`+`買う予定`)と exact 比較する——#1001 の suru split composition を一般化した形。movement/recipient の exact action extraction は `を` だけでなく `に/へ` も見る。fused existence(`ミーティングある？`)は特定 action の yes/no ではなく plan existence なので従来の broad existence semantics を保存
- 検証: game1003 fixture(琥珀板/藍染布/紫草根/金継工房/白樺皮——exact-string pin で collision 回避)、`彫る？` が `彫り直します` に overfire しない、`彫り直す？`/`編む？`/`比べる？` の exact inverse、`行ってくる？`→`行ってきます`、ni-drop fused `金継工房行ってくる？`、wo-drop fused `白樺皮編む？` が canonical echo。直接 form assertions は bare hiragana `くる`→`きます` と `なさる`→`なさいます` も pin
- 検証: event suite 1604 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 12ms
- 境界: base/compound surface は exact-action contract では別 plan(`行く` と `行ってくる`、`編む` と `編み直す`)——自然言語上の entailment を推論しない限界は残る。composite は fused casual coverage のための memory-backed exact 照合だが、valid compound verb と object+action composition が文字列上完全一致する場合(例: 実在 compound `見直す` と `見`+`直す`)は原理的に区別できない。非標準 polite surface をユーザーが書いた場合は generated candidate に exact match し得る

## 2026-12-17 #1002: generalized polite future(編みますか/比べますか)

- 問い: #1001 residual の non-shi unlexiconed verbs(`編みますか`)を、また lexicon を増やさずに開通できるか。explicit-？形では既に false denial(`編む予定` memory に `編みます？` が「覚えていません」)が出ていた
- 発見: #1000 の lexicon-validated map は初期 safety gate としては有効だったが、retrieval が既に exact candidate surfaces なら lexicon は不要——polite masu 形から取り得る dictionary forms を両方生成し、実際に stored された exact surface だけに到達すれば、unknown verb の stem substring より危険が小さい
- 設計: `Xます` から ichidan 候補 `Xる` と godan 候補(い/き/ぎ/ち/に/び/み/り→う/く/ぐ/つ/ぬ/ぶ/む/る)を生成する。両 valid な稀な ambiguity(例: written-only `降ります` の `降りる/降る`)は object/time context と stored exact surface で分かれ、片方しか書かれていなければその surface だけへ到達する。`します/あります/います/やります` standalone は vague/existence contract を守って reject。shi stem の `確認しる` 型は現代標準語では成立しないため direct candidate を作らず、#1001 の `Xする/Xす` だけを見る
- 検証: game1002 fixture(葛布/柘植板/野草茶——exact-string pin で collision 回避)、godan `編む`→`編みますか`、ichidan `比べる`→`比べますか`、exact polite `彫ります`、compound guard `編み直しますか` が base `編む` memory に overfire せず、write 後は exact echo、wrong action honest denial 完通。#998/#1000/#1001 fixture は `編みますか` supported へ expectation 更新
- 検証: event suite 1603 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms
- 境界: inverse casual query(`彫る？`)の非suru側は既存 stem fallback を残しており、polite compound memory への overreach は別 backlog。irregular honorifics(`おっしゃいます`→`おっしゃる` 等)の casual memory 逆変換は未対応だが exact polite memory には到達する。非標準 surface(例: `編みる`)をユーザーが書いた場合は candidate exact match し得る——write が受け入れた surface の echo なので破壊的 corruption ではないが、standard-form validation は別問題

## 2026-12-17 #1001: suru/godan-shi polite future(確認しますか/見直しますか)

- 問い: #1000 scope 外だった suru compounds(`確認しますか`)を、arbitrary noun lexicon なしで開通できるか
- 発見: closed noun lexicon は write 側が open suru frame を既に受け入れている以上、未登録 noun で必ず write-ack lying を残す。一方 `Xします` は noun+suru(`確認します`→`確認する`)と godan-shi(`見直します`→`見直す`)に structural ambiguity があるため、単一 reverse map では危険
- 設計: stem substring や noun lexicon ではなく、full exact candidate surfaces だけを照合する——polite query では `Xする予定`/`Xす予定` の両候補を exact action として見て、実際にその surface で書かれた memory だけに到達する。casual inverse(`確認する？`)は valid verb `Xする` の polite が常に `Xします` なので deterministic に逆引きする
- object-marked suru split(`製図をする`)は object action だけでは `する` になるため、objectless query の action が noun を供給するときだけ topic+action composite でも比較する。generic `資料をする` が勝手に別動詞化するわけではなく、query 側が `資料します/資料する` と明示した場合だけの exact composition
- 境界: non-shi で lexicon pair のない verbs(`編みます`)の terminal-か形は honest fallback 維持。非標準 surface そのものをユーザーが書いた場合(例: `見直する`)は候補衝突を原理的に区別できないが、照合は stored exact surface に限定される。habitual 読みは既存 contract
- 検証: game1001 fixture(装丁/発注/同人誌/見積書/型紙/製図)、casual/polite objectless・object-marked の双方向、godan-shi `型紙を見直す`→`見直しますか`、object-marked split `製図をする`→`製図しますか/製図する？`、wrong action/object honest denial 完通。#1000 fixture は supported になった `確認しますか`/`思い出しますか` の expectation を更新
- 検証: event suite 1602 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 17ms

## 2026-12-17 #1000: non-movement polite future yes/no(見ますか/働きますか)

- 問い: #998 residual の non-movement polite future(`映画を見ますか`)を、uncontrolled stemming なしで開通できるか
- 設計: future/activity lexicon が既に対として持つ forms から polite→casual reverse map を導出し、exactly-one-candidate のものだけ採用(non-movement 38 verbs、movement 込み 52)。terminal `ますか` は full parsed verb が map にあるときだけ疑問形へ正規化するので、compound suffix(`思い出します` の末尾 `出します`)で誤開通しない
- retrieval: object query は canonical event を object+`を` で切り、quantity/adjunct を剥がした action で exact equivalence(polite surface または casual+`予定`)を見る。objectless query は existential だが、object event でも exact action を復元して比較するため `形見を思い出す` memory が `出しますか` に overfire しない
- 境界: suru compounds(`確認しますか`)と lexicon 未登録 verbs(`編みますか`/`思い出しますか`)の terminal-か形は honest fallback 維持。habitual 読みは casual nonpast と同じ既存 ambiguous contract。objectless existential は stored object surface をそのまま echo する
- 検証: game1000 fixture(羊毛布/岩塩/形見/版画紙——exact-string pin で collision 回避)、casual write→polite query、polite write→polite/casual query、objectless intransitive、wrong action/object honest denial、compound guard 完通。#998 fixture は `映画を見ますか` が supported になったため negative example を unmapped `編みますか` へ更新。`走る` fixture は後続 cancellation assertion と topic collision したため `働く` へ変更(validation hardening)
- 検証: event suite 1601 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 26ms

## 2026-12-17 #999: negative polite terminal か(見ませんでしたか)

- 問い: #993 residual の negative polite(`見ませんでしたか`)が本当に morphology 未対応なのか
- 発見: morphology と cross-register matching は既に開通していた——`見ませんでした？` は casual negative memory へ echo し、godan inverse(`読みませんでした`↔`読まなかった`)も完通。欠落は terminal `か` without `？` の routing だけで、negative branch が literal `？` を要求していたため question marker 付きの自然形ほど honest fallback になっていた
- 修正: polite negative terminal `ませんでしたか` を interrogative-only marker として `ませんでした？` 相当へ正規化——parse_experience の branch gate 前と parse_negative_casual_event_query の両方に適用。casual `なかったか` は recollection/self-talk ambiguity で scope 外
- 検証: game999 fixture(英字新聞/木彫人形——exact-string pin で collision 回避)、casual write→polite terminal-か query、explicit-time、polite write→casual inverse、wrong verb honest fallback 完通
- 検証: event suite 1600 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 13ms

## 2026-12-17 #998: polite future movement yes/no(行きますか/行ってきますか)

- 問い: `明日図書館に行きますか` が honest-None、`行きます？` が casual canonical plan(`行く予定`)を false denial する register 不整合を safe slice で開通できるか(#993 residual / #997 後の直近残件)
- 設計: movement future に限定した closed-form query normalization——terminal `ますか`/`ますか？` を `ます？` へ正規化し、retrieval は stem substring ではなく exact-action equivalence(polite surface または casual+`予定`)で照合。objectless query で `実行する` のような無関係 plan に overfire しないことを probe 確認
- 境界: non-movement polite future(`映画を見ますか`)は stemming ambiguity が残るため scope 外で honest-None 維持。negative polite(`見ませんでしたか`)は別 slice。habitual 読みは casual nonpast と同じ既存の ambiguous contract を継承
- 検証: game998 fixture(陶芸房/骨董市/蕎麦打ち場/農産物直売所——exact-string pin で collision 回避)、casual write→polite query、polite write→polite query、round-trip 両方向が完通。wrong action/object は honest denial、non-movement polite は parse reject
- 検証: event suite 1599 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 13ms

## 2026-12-17 #997: round-trip future movement(行ってくる/行ってきます)

- 問い: `午後は買い物行ってくる` 系の round-trip future が write されない #996 backlog を開通できるか
- 設計: movement future lexicon に `行ってくる`/`行ってきます` を追加するだけ——canonical は既存 contract に従い casual は `行ってくる予定`、polite は verbatim `行ってきます`。ni-drop frame・intransitive-object corruption guard・casual/polite dedup key を同じ lexicon extension に追随させた。query は既存 future yes/no stem scan、cancel は既存 `行かない` negative movement path がそのまま効く
- 境界: bare `行ってきます` departure greeting は topic 不在で従来通り write しない。即時 departure state tracking(外出中/帰宅済み)は design-level deferred のまま。exact polite future yes/no(`行ってきますか`)は #993 記載の future-polite query backlog に残る
- 検証: game997 fixture(乾物屋/木工房——exact-string pin で collision 回避)、write→casual yes/no/experience/polite dedup/cancel/ni-drop echo 完通、非記憶 destination は honest dead-end。`午後は木工房行ってくる` も `今日...予定` に parse されることを probe 確認
- 検証: event suite 1598 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms。game728 は bare 土曜が crowded test date に解決され availability count compression で date-dependent false になっていたため explicit rare date へ pin(validation hardening、production semantics 不変)

## 2026-12-16 #996: noun-list object retrieval(卵と牛乳とパン買った)

- 問い: shopping list write `卵と牛乳とパン買った` が fused topic `卵と牛乳とパン` に index され `卵買った？` が dead-end する write-ack lying(chaos round2 発見)を開通できるか
- 設計: 2 halves の composition——(1)compound indexing は te-chain と同じ design で1 surface を各 と-element に key(2+と chains のみ——single と は companion-ambiguous、companion-led chain は split しない conservative gate)、(2)matcher は stored object を queried element に reduce して比較——echo は verbatim list surface を返すので truthful(place-adjunct leniency と同じ design)
- chaos round2 の残り発見(backlog): (1)`いや、来なくなった` cancel ack するのに旧 plan echo 残存——contradictory-plan supersede の design-level 既知件の実害確認、(2)`あとトイレットペーパーも` fragmentary shopping addition は discourse 依存で深い、(3)`午後は買い物行ってくる` 行ってくる future 未対応
- 検証: game996 fixture(蒟蒻/豆苗/柿——exact-string pin で collision 回避)、`卵買った？`→`卵と牛乳とパンを買った。` truthful echo、非要素は honest dead-end。suite/battery 無退行

## 2026-12-16 #995: medial contrastive connective chain(んだけど)

- 問い: `昨日映画見たんだけどめっちゃ良かった` の medial けど chain が両 clause 喪失する問題を開通できるか(#994 chaos 副次発見の closure)
- 設計: けど chain は完結 clause 同士の接続なので 。！ と同じ boundary で split——既存の sentence-split eval attachment(#984)がそのまま impression clause を event clause に compose する。新規ロジックほぼゼロで既存機構の composition のみ——最も lazy な正しい解
- 境界: sentence-initial だけど は接続詞で empty part filter で無害、trailing-only は single-write strip(#994)が所有。eval attachment は object-write topic にのみ効く(suru-activity noun `漆芸した` は eval subject として compose できず bare eval parse に堕落——既存の eval frame 制約で本件 scope 外)
- 検証: game995 fixture(組紐)、`昨日組紐見たんだけどめっちゃ良かった`→event+eval の2 write compose、どうだった query で eval echo。suite/battery 無退行

## 2026-12-16 #994: chaos write-loss batch(ack prefix + trailing けど)

- 問い: realistic multi-turn chaos probe(greeting/correction/casual plan 混合)で何が壊れるか
- 発見(corruption): `うんさっき買った` → topic `うんさっき` 融合 + nonsense canonical `うんさっきを買った` の write-ack lying。acknowledgment prefix の融合クラス
- 発見(coverage loss): `明日歯医者なんだけどさ` の trailing connective で plan write が silent 全落ち——実運用の casual plan 報告は trailing けど が常套で発見頻度高
- 修正: ack strip は time word 直前のみ(bare `うん買った` は ambiguous で honest-None 化、topic うん corruption も同時遮断)、trailing けど/んだけど/なんだけど/けれど は discourse softening で前置 statement は完結しているので strip+reparse。`なんだけど` は `んだけど` の前に置かないと な が残る ordering 注意
- chaos 副次発見(backlog): (1)`AんだけどB` medial chain(`昨日映画見たんだけどめっちゃ良かった`)は両 clause とも content で全落ち——split 設計級、(2)`歯医者3時だった` clock-spec copula plan 未対応、(3)companion infix copula plan(`明日友人とランチ`)全落ち、(4)greeting+write multi-sentence(`おはよう。今日は洗濯した`)は unparseable fragment が multi を殺す
- 検証: game994 fixture(接骨院/雀荘)、e2e echo 完通。suite/battery 無退行

## 2026-12-16 #993: polite past queries(見ましたか)

- 問い: `映画を見ましたか` の polite past query を開通できるか——#992 で feasibility を確認した design 級の safe slice
- 設計: reverse map は stemming ではなく action lexicon 自身の pairing から導出(447 pairs)——exactly-one-candidate rule で wrong-form 生成を構造的に排除し、godan irregular(行きました→行った)も lexicon に pair があれば拾う。unmapped verb(編みました/彫りました等 lexicon に pair のないもの)は honest-None 維持——wrong-form query の risk を取らない
- gate: terminal か/？ 必須——bare polite statement(`昨日映画を見ました`)は write shape であり write frames が所有するので一切触らない
- 適用点: parse_positive_casual_event_query の normalization chain(っけ strip 直後)——query 終端 fuzz と同じく既存 strip 群と同 layer
- 検証: game993 fixture(革細工/作った——盆栽は既使用で干渉 risk のため差替)、e2e で `盆栽を植えましたか`→echo 完通、write shape 無変更。suite/battery 無退行
- 残件: negative polite(`見ませんでしたか`)は negative query path 未対応——別 slice。habitual/future polite(行きますか)は stem→dictionary form の別問題で未着手

## 2026-12-16 #992: polite existence queries(ありますか)

- 問い: formal register(ですか/ますか)が query 側でどの程度 dead-end か
- probe 発見: `明日出張がありますか`/`映画を見ましたか` 全落ち——write 側は polite 対応済み(count suite が 見ました で書いている)のに query 側は casual のみという systematic な register 不整合。polite register は assistant 相手の自然形で最大級の coverage gap
- 修正(safe slice): ありますか は verb-free copula morphology で godan ambiguity がない——`(?:は)?ありますか` を `ある？` に collapse し existence/plan yes/no を開通。topic-final は も同じ strip で処理
- design-level backlog: 一般 polite verb collapse(`見ましたか`→`見た？`)——feasibility 調査済み: polite_godan_past_forms が逆行変換を生成(行き→行った、読み→読んだ)し、候補を action lexicon membership で validate すれば central collapse は可能。ただし central query normalization への介入は regression risk が高く専用 experiment 級。unpaired 182/254 は lexicon pairing の粗さを示す
- negative 記録: count inflation 疑い(`1 write で 2回 応答`)は probe artifact——EXPERIENCE_INDEX_PATH 未設定で default index が複数 probe run 間で共有され repetition counting(documented design)が作動していただけ。実 bug ではない
- 検証: game992 fixture(防災訓練)、interrogative guard(`明日何かありますか`→listing path)両立。suite/battery 無退行

## 2026-12-16 #991: casual plan-existence query endings(っけ/よね)

- 問い: `明日出張あるっけ`/`明日出張あるよね` の casual majority register が plan 存在 query で dead-end になるか
- probe 発見: `明日出張ある？` は正しく echo するのに っけ/よね 付きは fallback dead-end。past-experience query 側は っけ対応済みで plan-existence 側だけ未対応だった register 不整合
- 原因: parse_existence_yesno_query の strict regex が `がある...？` 直終端のみ受理。っけ/よね は interrogative marker であり write content になりえないため正規化が安全
- 修正: query 先頭で `(?:っけ|よね)(?:か)?[?？]?$` を `？` に collapse + bare-copula shape の が optional 化。timeless `出張あるっけ` は過去/未来 ambiguity で honest-None 維持(timed のみ開通——existing behavior parity)
- 検証: game991 fixture(避難訓練/送別会)、e2e で `明日出張あるっけ`→`はい。明日出張がある。`、nonexistent plan は honest denial。suite/battery 無退行
- 教訓: casual register coverage は write 側と query 側で別々に閉じる必要がある——past path に っけ対応があっても plan-existence path は独立。suffix fuzz を query 終端 particle にも適用すると同種 gap が見つかる
- regression 記録: 初回実装で が を optional 化した際 `明日何か予定ある？` 系の day-listing query を shadow(8 pins 退行、suite が検出)——topic guard に interrogative 含有拒否を追加し両立。query parser の緩和は interrogative shadow が常套退行なので guard 同時適用が必須

## 2026-12-16 #909: が-full existence leading-adjunct extraction

chaos probe で発見: `昨日授業で漢字のテストがあった` が topic `授業で漢字のテスト` に
place adjunct を融合させる write-ack corruption——`テストあった？` で到達不能。
が-drop frame には既に extraction があったのに が-full frame にはなかった不整合。
同じ extraction を mirror——index key は bare noun、adjunct は surface に保持。
副次発見: bare が-drop query(`Xあった？`)が adjunct-bearing surface にマッチしない
matcher-level leniency gap——means-adjunct leniency と同族の design-level として
backlog に記載(fixture は supported shape で検証)。

## 2026-12-16 #908: 急に/突然 lead-adverb fusion 修正

chaos probe で発見: `昨日急に雨が降った` が topic `急に雨` に adverb を融合させる
write-ack corruption。lead-adverb strip(EVENT_LEAD_ADVERB_RE)に 急に/突然 を追加——
いきなり/とりあえず等と同じ確立 contract(nuance 喪失、inversion なし、surface からは
落ちる)。attributive `突然の` は既存の (?!の|した) guard で保護。game843 pin は
pre-strip 時代の surface 期待を更新(strip 後の動作が正しい)。tradeoff メモ:
`突然変異` のような noun-compound は rare で、頻度は `突然雨` 系が圧倒的。

## 2026-12-16 #907: bare-weekday redate past-collapse 修正

chaos probe で発見した重大 corruption: `来週火曜に歯医者の予約` → `やっぱり水曜に
変わった` で、forward weekday 解決が this-week inclusive なため水曜当日では
**今日(12/16)に plan が移動**——echo は nonsense date を報告、新旧両方の日の
listing が空になる write-ack lying+wrong-date corruption だった。future plan の
redate は future date でのみ coherent——bare weekday は future になるまで週単位で
bump(`今日に変わった` が today の正しい形)。explicit date は deliberate なので
対象外。検証: `来週火曜→水曜` が正しく翌週水曜(12/23)に、no-bump ケース
(`金曜→木曜` = 明日)は従来通り。

## 2026-12-16 #967: na-eval copula steal corruption 修正
- chaos probe で severe lying-class 発見: `昨日温泉最高だった` が fused key `温泉最高` に index され write-ack lying——さらに correction `いや、ぬるかった` が content rewrite しても key が `温泉最高` のまま残り `温泉どうだった？` に **memory 存在下で「経験はまだ覚えていません」の false denial**。copula frame(だった fullmatch)が topic_eval より先に match し non-greedy backtracking が adjective stem を topic に飲み込む構造。cost/clockrange と同じ re-split を copula 内に——na-eval stem(最高/微妙/静か/綺麗/きれい/無事)で noun 側を canonical validation して分離。canonical verbatim で wh-eval scan も開通
## 2026-12-16 #985: intensifier-prefixed eval + 最悪だった stem

#984 probe で2件発見: (1)`超美味しかった` が intensifier を garbage pseudo-topic `超`
として capture し write-ack lying——intensifier は degree noise で referent ではない。
standalone は honest-None に戻し compound の attach が strip して処理、(2)`最悪だった`
が na-eval stem re-split list(最高/微妙/静か…)に未登録で copula frame に横取りされ
topic `映画は最悪` corruption——最高だった の自然な negative pair。

運用メモ: guard を既存 if/elif chain に独立した if として挿入し chain を破壊——
person-experiencer guard 発火時に topic_eval=None のまま後続 elif が crash し suite
500 で検出。chain 内挿入は構造を必ず確認する。

## 2026-12-16 #990: quantity-suffix fusion systematic batch

#989 の suffix fuzz を系統化し modifier class を一括開拓: `30分程度走った` は inversion
nonsense `程度を30分走った`、`30分余り` も同型 inversion。近く/も/きっかり/あまり/
ぴったり/弱 は garbage topic 融合。いずれも write-ack lying——quantity prefix 必須の
strip なので sentence-adverb あまり/も は無傷。`5分ぐらいしか寝てない` negative は
honest-None(coverage marginal)。

教訓: modifier strip は class として fuzz すると inversion/fusion が一括で見つかる——
単発 probe より suffix 列×quantity prefix の systematic 列挙が効率的。

unit 側の fuzz でも 円/リットル/グラム 欠落と漢数字 百千万 欠落を検出し同じ strip に追加——
`千円以上使った` の money fusion も解消。

## 2026-12-16 #989: quantity-modifier fusion strip

`昨日1時間以上勉強した`/`昨日5分だけ昼寝した` が modifier を融合し garbage topic
`以上勉強`/`だけ昼寝` に index(write-ack lying)——approximative strip は
ぐらい/くらい/ばかり/ほど のみ認識していた。以上/だけ/未満 を同じ nuance-loss
contract で strip に追加。

時刻表現 probe は総じて強い: range(`9時から5時まで`)/午後 clock/半/approximate は
pass——quantity modifier のみ発見。

## 2026-12-16 #988: bare monthless date resolution

`25日に歯医者行く` が honest 全落ち——月なし bare N日 は EVENT_TIME_PATTERN 未対応
だった。bare weekday と同じ direction-dependent contract で月を推論: future は
next occurrence(当日以降なら今月、過ぎていれば来月)、past は most recent。
canonical は `M月N日` に resolve するため いつ/recall query は既存機構のまま到達。
に-marked のみ対象——unmarked `3日` は duration 曖昧で除外。年末/年始 rollover 処理あり。

probe 飽和の確認: household/food/health/work/seasonal/fact/query/multi-sentence/casual
register 全領域で write→echo がほぼ pass し、corruption 級の新規発見は #987 で一段落。
narrative comma-chain(`映画見て、カレー食べて、カラオケ行った`)と hiragana-mixed
(`えいが見た`)は honest-None の coverage 残件——design 級として backlog 維持。

## 2026-12-16 #987: uncertainty-marker fact pollution

fact path probe で発見: `好きな食べ物はカレーかな` が value `カレーかな` として store
され(marker が surface に融合し `カレーかなです` と echo)+既存 value に append——
uncertainty を fact として主張する truthfulness violation。かも/と思う/はず/らしいは
既に reject 済みで terminal かな/かしら だけ漏れていた。end-anchor で かなしい/かなり
mid-word を保護。

運用メモ: fixture の fact topic は event noun と異なり値が accumulate するため既存
fixture との衝突が致命的——`好きな飲み物` はほうじ茶→緑茶 correction chain で既使用。
topic 衝突は echo pin で false 確定するため count 0 topic を使う(今回は汁物)。

副次確認: casual sentence-enders(わ/の/んだ)は全て開通済み、関西 `見とった`/`見たで`・
volitional 裸形 `見よ` は honest-None(coverage marginal)。fact correction `いや、やっぱりX`
は honest-None(coverage)。

## 2026-12-16 #986: casual indefinite pronoun plan query(misleading denial)

query-side probe で発見: `明日なんかある？` が yes/no plan parser に intercept され
fake verb `なんかある` で scan——plan 存在下で schedule denial を返す misleading
denial lying-class。`明日何かある？` は interrogative exclusion で正しく listing に
流れるが casual hiragana blend `なんか`/`なにか` は exclusion 未登録だった。
exclusion に追加し listing path へ。

query-side は総じて強い: `おととい`/`の予定ある？`/`最近`/`この前`/`誰と` 全 pass。
`今週予定ある？` が past event まで echo するのは week-scope listing の半開き、
`X以外に何した？` exception query は coverage 外(honest)——いずれも marginal。

## 2026-12-16 #984: multi-sentence eval attachment(#982 completion)

#982 の multi-split は ship されたが flagship case `昨日映画見た！面白かった！` は
dead のままだった——objectless eval(面白かった/美味しかった/最高だった)は単体では
referent 不明で意図的に honest-None(楽しかった/寒かった等の self-state 系のみ単体
受理)で、all-or-nothing split が valid な event clause まで巻き添え discard していた。
#982 fixture は single-sentence trailing bang のみ test していてこの gap を見逃した
(fixture 設計の教訓: 開通対象の flagship 形を必ず e2e pin する)。

修正: multi-split 内で bare eval clause(EVAL_ADJ_WRITE_LEXICON fullmatch)の parse
失敗時、前 clause の topic への は-eval として attach——compound 内では referent が
自明なので objectless eval の ambiguity 根拠が消える。`昨日松茸取った！美味しかった！`
が event+eval の2件として index され query/echo に到達。

副次発見(backlog 追加済み): arrangement write semantics(`明日美容院予約入れた` の
composite topic 融合+plan inversion)は design-level。

## 2026-12-16 #983: leading reason-clause strip(causal corruption 根治)

chaos probe で二重 corruption 発見: `昨日疲れてたから昼寝した` が garbage fused key
`たから昼寝` に index(write-ack lying)、`昨日暇だったから映画見た` が canonical
`映画を暇だったから見た` に inversion。line 3597 comment は causal chain を
supported としていたが実態は corrupt だった。

修正: parse_event_write wrapper で leading reason clause strip——`から` が
copula/adjective/past 語尾(だった/でした/かった/てた/た/し)に続く場合のみ reason
用法と判定し core event のみ残す。source-movement から(友達から/駅から)と extent
からは語尾条件で無傷。reason の喪失は degree adverb と同じ nuance-loss contract。

副次確認: `9時ごろ` approximate clock、`全然寝れなかった` negative potential、
`XてからY` chain、`Xことに気づいた` discovery は全て honest-None(coverage gap、
corruption ではない)——urgency 低く backlog 行き不要と判断。

## 2026-12-16 #982: casual multi-sentence/noise robustness(bang-split + elongation)

chaos probe で corruption 発見: `昨日映画見た！楽しかった！` が sentence boundary を
融合し garbage topic `映画見た！` に index(write-ack lying)——splitter は `。` のみ
認識し single-parse は融合形を受理していた。`昨日映画見たー` の trailing elongation
も honest 全落ち。

修正: (1)split を `[。！]` に拡張、(2)single-parse は mid-string bang を reject
(multi-sentence は常に multi path の管轄——融合 garbage への堕落を構造的に遮断)、
(3)TRAILING_NOISE に `(?<=[ただ])ー+` 追加——casual vowel stretch は past 語尾後のみ
strip し legit terminal ー noun(カレー/コーヒー)は無傷。

運用メモ: fixture pin 設計ミス(`ー` を key に含む legit topic カレー等で false 確定)
を suite 前に検出修正——pin の negative assertion は既存 fixture 資産との衝突を
必ず確認する必要がある。

## 2026-12-16 #981: occurrence verb batch(動物 incident/spill)

(#979/#980 は probe 発見の label として backlog にのみ登場し ship 無し——plan
where-query/over-echo は共に design-level。次 ship 番号は #981)

`犬が吐いた`/`猫が鳴いた`/`水が漏れた`/`味噌汁こぼれた`/`お風呂溢れた` が honest 全落ち
——吠えた/鳴ったは登録済みだが動物 incident(吐いた/鳴いた——鳴くは鳴ると別動詞)と
spill/leak 動詞が未登録だった。strictly intransitive change-of-state として既存 entry と
同 class。transitive こぼした は object frame が別途処理で無影響を確認。

residual: `Xを変えた`(猫砂/電球/予約)は transitive change verb で object frame の
verb lexicon 拡張が必要な別件。`猫にワクチン打ってもらった` benefactive は design-level。

## 2026-12-16 #978: scoped-time clock change 開通

`明日3時に会議がある` 記録後の `明日の会議は4時に変わった` が honest 全落ちで stale
clock が echo され続けていた——bare `会議は4時に変わった`/#898 `それ10時に変わった`
は動くのに dominant explicit form の leading time+の prefix が topic group のマッチを
破壊していた。prefix は scope filter として strip し、候補 scan を named day に narrow
——mismatch(その日に plan 無し)は wrong-day rewrite ではなく honest 維持。

residual: place change(`明日の飲み会は新宿に変わった`)は rewrite 対象 slot が clock
ではなく place adjunct で別構造——design-level。`早まった` 系の方向のみ表現は
意味論的に新時刻不明で coverage 対象外。plan where-query(`明日どこで飲み会行く？`)
も honest gap として別件 documented。

## 2026-12-16 #977: postponement without new date 開通(stale-plan lying class)

chaos probe で発見: bare time-only redate `明後日に延期になった` は既存 coverage で
動くのに、topic-explicit passive `明日飲み会は延期になった` と active voice
`明日歯医者延期した` は honest 全落ちで stale plan が echo され続けていた。

実装: parse_event_cancellation に postpone pattern。新日付不明の延期は「この日付は
もう真ではない」ため dated occurrence の削除が truthful approximation——known-new-date
case は upstream の redate が cover。構造 gate は direct cancel(#974)と同じで、
topic 配下に future plan が無ければ honest fallthrough。純粋 time word のみの入力
(`明日延期になった` topic 無し)は event identity が無いため honest 維持。

residual: 新日付付き topic-explicit redate(`明日飲み会は明後日に延期になった`)は
未対応——time-only 形との coverage 非対称として documented。

## 2026-12-16 #975: bare negative-decision cancel write-adjacency disambiguation

#974 検証中の chaos 再現で発見: multi-plan crowded context(複数の stem-sharing 行く plan
存在下)で `やっぱり行かないことにした` が honest 全落ち——bare_stem_cancel_events の
exactly-one gate が ambiguity を検出するが、直前に書いた plan は会話的に唯一の
referent。bare-muri(#913)/bare correction(#899)と同じ write-adjacency recency
principle を bare_stem_cancel_events にも適用——exactly-one gate は disconnected
memory 間の ambiguity のためであり、会話の最も顕著な referent を無視するものではない。

驚きの副次発見: bare negative-decision の machinery 自体は既存だった(nominal_negative
+ EVENT_NEGATIVE_CANCEL_RE + bare_stem path)——単plan context では動作していた。
gap は multi-plan disambiguation のみだった。#974 residual 記述は不正確だったため訂正。

## 2026-12-16 #974: direct plan-cancellation 開通(stale-plan lying class)

chaos probe で severe 発見: `明日会議がある` 記録後の `明日会議なくなった`、
`明日美容院に行く` 記録後の `明日美容院キャンセルした` が共に honest 全落ちで
stale plan が echo され続けていた——ユーザーがキャンセルを報告しているのに
システムが予定を確認し続ける write-ack lying class。日常 cancellation 語彙の
最直接形で、既存 coverage は `行くのをやめた` nominalized 形のみだった。

実装: parse_event_cancellation に direct cancel pattern。`なくなった` は両義
(`お金なくなった` = 使い果たし)なので gate は構造的——topic 配下に future plan が
存在するときのみ発火し、該当 plan が無ければ cancellation ではなかったとして
honest fallthrough(corruption リスクなし)。time word 不一致時は unscoped への
fallback で wrong-plan mis-cancel するリスクがあったため不一致なら honest に tighten。

residual 訂正(#975 で判明): `やっぱり行かないことにした` の machinery は既存で
単plan context では動作していた——gap は multi-plan write-adjacency disambiguation
のみで #975 で closure。topic-explicit 形も同じ経路で動作。

## 2026-12-16 #973: write-side negative eval corruption 根治 + flip-flop chain

#972 で発見した pre-existing corruption の根治: `昨日映画は面白くなかった` → object frame
の を-insertion で canonical `映画を面白くなかった` nonsense(negative adjective を動詞と
誤認)。correction path(#972)が verbatim negative-eval memory を生成し query 側は問題なく
echo していたため write 対応は consistency 上も正しい——negative form を write lexicon に
含め sensation guard も対称拡張(particle-less `頭痛くなかった` は従来通り reject)。

**flip-flop chain 修正**: bare-adj correction の negativity guard が eval adjective 自体の
否定形を event negative と誤認し、`面白くなかった` 記録後の `いや、面白かった` 逆方向
correction を阻挡していた——negative-form eval は polarity attribute であって negative
event ではない。negativity test 前に eval adjective を strip して判定。

残件の検証訂正: `いや、やっぱりつまらなかった` の infix 形は CORRECTION_PREFIX_RE の
repeated opener で正常に strip され動作する——初回検証での失敗は write→query→correction
の write-adjacency 断絶(#968 documented design-level)が原因で infix ではなかった。

## 2026-12-16 #972: negative eval correction 開通(#959 documented residual closure)

`昨日映画は面白かった` + `いや、面白くなかった` が honest 全落ちで stale positive eval が
echo され続けていた——#959 bare adjective correction の documented residual。
negative form は i-adj から機械派生(かった→くなかった、`なかった` 含有語は除外——
excess derivation #969 と同じ filter)し **correction-path 限定** の separate constant
EVAL_ADJ_CORRECTION_LEXICON に。write-side negative eval は symptom-negative との
ambiguity で design-level 維持(write lexicon には混入しない構造)。

pre-existing 発見: write-side negative eval は honest-None ですらなく **corruption** だった
——`昨日映画は面白くなかった` → object frame の を-insertion で canonical
`昨日映画を面白くなかった` nonsense。`面白くなかった` を動詞と誤認する構造。
guard/honest 化または negative eval write 正式対応は design-level として backlog 記載。

eval correction coverage: positive→positive(#959)/positive→na-adj(#967系)/
positive→negative(本件)/positive→excess(#969)で主要方向を網羅。

## 2026-12-16 #971: 朝方 composite time fusion 修正(write-ack lying corruption)

`今朝方目が覚めた` → time regex が `今朝` を greedy 消費し residue の `方` が topic に
融合——index key `方目` の garbage(write-ack lying corruption)。`昨日朝方起きた` も同型。
`朝方`(あさがた=早朝)は日常語彙として頻出する複合時間語。

**修正**: EVENT_TIME_WORDS に composite entries(`昨日朝方`/`今朝方`/`明日朝方`/`朝方`)を
prefix より前に挿入——regex alternation は first-match order なので順序で解決。
day_offset は daypart strip を追加し composite の日付を leading day word から解決
(`昨日朝方`→昨日)。surface は composite 保持で echo も verbatim。

`夕方` composite(`昨日夕方散歩した`)は既存 daypart 基盤(の-form daypart adjunct)と
衝突し parse 全落ち——朝方のようには開通せず。scope から外し documented residual。
standalone `夕方散歩した` は従来通り parse 可能。

residual: `今日方` 等の nonsense input も day_offset で 0 を返すが、EVENT_TIME_WORDS に
無い語なので write 経路には到達しない無害設計。`昼過ぎ` composite は day_offset のみ
対応(time word 未登録——頻度低)。

## 2026-12-16 #970: colloquial family companion fusion corruption 修正
- chaos probe で発見: `嫁と買い物行った` が fused key `嫁と買い物` に、`旦那と出かけた` が canonical `旦那とに出かけた`(と+に particle collision nonsense)に write-ack lying。companion lexicon は 夫/妻 登録済みだが dominant colloquial register(嫁/旦那/親父/義母/義父/奥さん/主人等)が欠落——家族 companion は日常最高頻度域。positional extraction なので追加は安全
- ai-chat #970/id888

## 2026-12-16 #969: excess-eval write coverage 開通
- `昨日ケーキ甘すぎた`/`昨日会議長すぎた`/`昨日人多すぎた` が全て honest-None——日常 self-log の高頻度形。excess form は i-adj lemma から機械派生(かった→すぎた)し EVAL_ADJ_WRITE_LEXICON として write/correction 両経路で共用(drift 防止)。sensation overlap(痛すぎた/重すぎた等)は particle-less で guard 維持——ep-form(`荷物は重すぎた`)は開通。correction `いや、甘かった` も完通。residual: na-adj excess(微妙すぎた)は未派生、`ちょうどよかった` は lexicon 外
- ai-chat #969/id887

## 2026-12-16 #968: SM bridge write tracking —— negative result(revert)
- real-flow write→query→correction が honest 全落ちする問題を調査——intervening question が DISCOURSE_SM_PREV を上書きし single-message bridge が死ぬ構造不整合を特定。2案を実装し両方 battery が退行検出: (1)naive skip は SM_PREV が bare-answer binding chain に必須で7件退行、(2)write 専用 tracking 分離は bare-correction block が specialized correction path(negative-completion positive correction 等)より先に fire するようになり correction routing を hijack(intj_iya/game823 残存)。routing 全体の再設計なしには安全に入らない design-level と判断し全 revert——negative result として記録。write→query→correction chain は multi-message scan 経由では完動するため実害は single-message client 限定。eval write/correction 自体(#958/#959/#967)は standalone で完動
- ai-chat #968/id886
- ai-chat #967/id885 #968/id886

## 2026-12-16 #966: manner-adverb ni-drop corruption 修正(root fix)
- `ぴったり間に合った`/`ギリギリ間に合った`/`なんとか間に合った` が leading adverb を ni-drop place noun と誤認し canonical `ぴったりに間に合った` が adverb 自身の key に index される write-ack lying——#965 すぐと同じ systematic class。pure manner adverb(ぴったり/ばっちり/ギリギリ/ぎりぎり/なんとか/どうにか/すぐ)を canonical_event_topic で exact-reject——全 frame に効く root fix。strip 方式は copula 文脈(`サイズぴったりだった`)で semantic drift を起こし得るため不採用——honest-None beats corrupted memory の原則。legit `電車に間に合った` は不変。manner 保存の write coverage は design-level backlog
- ai-chat #966/id884

## 2026-12-16 #965: mid-position/leading すぐ corruption 修正
- `昨日すぐ帰った` が ni-drop place noun `すぐ` と誤認され canonical `昨日すぐに帰った` が adverb 自身の key に index される write-ack lying(grammatical `すぐに` form も同じ corruption)。もう/ずっとと同じ documented strip contract——immediacy nuance は失われるが inversion はしない。string-start(`すぐ行った`)も leading variant で cover。初回実装で すぐり(gooseberry)の語中 strip corruption を検出し `(?!り)` guard で両立。副次: chaos947(future wh-clock)と chaos941(compound-negative echo)の documented backlog が後続 batch で既解決と検証——handover から除去
- ai-chat #965/id883

## 2026-12-16 #964: causal-connective infix corruption 修正
- chaos probe で発見: `だから牛乳買った` が canonical `牛乳をだから買った`(接続詞が manner adjunct infix 化した非文法)に corrupt、`だからこそ勉強した` は fused key `こそ勉強` で write-ack lying。だから/だからこそ/それなら は それで/そして と同じ discourse connective で event content ではない——leading strip に追加。canonical は文法的な `牛乳を買った` に
- ai-chat #964/id882

## 2026-12-16 #963: polarity-adjective false negative 修正
- chaos probe flip-flop chain で発見: eval lemma `つまらなかった`/`よくなかった`/`無事ではなかった` は positive-polarity の評価状態なのに negative-suffix heuristic で negative event 判定され、correction(`いや、面白かった`)が全て honest fallback になっていた(write は済むのに correction 不能の半開き)。lexicalized eval ending を event_is_negative で exempt——verb negative(見なかった等)の判定は不変。`いや、やっぱりX` flip-flop chain 完通確認
- ai-chat #963/id881

## 2026-12-16 #962: ほど approximation fusion corruption 修正
- `昨日2時間ほど勉強した` が fused key `ほど勉強` に index され write-ack lying。ほどは ぐらい/くらい/ばかり と同じ quantity-approximation class で strip 済み箇所の alternation に追加のみ(#785-era と同じ documented semantics: approximation marker は canonical から落ち duration は surface に残る)
- ai-chat #962/id880

## 2026-12-16 #961: み-noun negative corruption 修正
- `昨日休みなかった` が object `休`+verb `見なかった`("didn't see the rest"!!)と misparse され nonsense canonical `昨日休をみなかった` で write-ack lying。lexical み-noun(休み/痛み/望み/頼み/恵み/悩み/営み等)では object+見る reading が成立し得ないため negative-drop parse を reject し、existence-negative drop lexicon に 休み/お休み を追加して dominant reading `休みがなかった` を開通。legit `映画みなかった` は維持。痛み/楽しみ等 existence lexicon 外は honest-None(correct over corruption)
- ai-chat #961/id879

## 2026-12-16 #960: clock-range copula fusion corruption 修正
- `昨日3時から5時まで会議だった` が fused key `3時から5時まで会議` に index され write-ack lying(topic query 全落ち)。cost-split(#957)と同構造で copula topic 先頭の clock range を strip——canonical は verbatim で range は echo に残る。exact echo/wh-query/day listing から到達確認。residual: bare contraction query(`昨日予算審議だった？`——time-range infix 無し形)は scan leniency の matcher 級 backlog(#888 と同 class)。`朝方`複合時間語(`今朝方目が覚めた`→topic `方目` fusion)は design 級 residual——朝方は lexical compound 保護済みだが `X朝+方` の greedy 消費が残る
- ai-chat #960/id878

## 2026-12-16 #959: bare adjective correction 開通
- `昨日映画面白かった`+`いや、つまらなかった` が honest 全落ちで stale eval が echo され続けていた——#958 で eval write が日常化したため correction は必須 pair。bare clock/amount(#943/#901)と同じ slot-rewrite 構造: write-adjacent event の eval adjective を exactly-one rewrite。lexicon は EVAL_ADJ_LEXICON として共通化し topic_eval frame との drift を構造的に防止。同一 adjective は no-op、non-eval event は untouched(honest)。residual: eval の negative-form correction(`いや、面白くなかった`)は lexicon 外——honest 維持
- ai-chat #959/id877

## 2026-12-16 #958: particle-less topic eval 開通
- `昨日映画面白かった`/`昨日ランチ高かった`——最も自然な casual self-log 形が全落ち honest-None だった(は/が/も 付きは既存)。元の は必須は bare self-state との boundary 曖昧性 guard だったが、adj lexicon は closed で boundary は機械的に確定する——topic の1文字最低保障で bare self-state(`昨日疲れた`)は従来通り別 frame に落ちる。companion-experiencer/degree-adverb guard はそのまま適用。併せて bare wh-eval query(`映画どうだった？` の は 無し形——pre-existing の query-side gap、が-write ですら到達不能だった)も optional particle に拡張——write coverage は direct yes/no+は-form+bare-form wh-query の3経路で到達可能。absent memory は honest denial 維持
- 初回実装の退行9件を battery が検出し根治: particle-less のままでは symptom intransitive(`頭痛かった`——body-part+sensation contraction)と degree-adverb self-state(`昨日ちょっと疲れた`——adverb fragment が garbage topic 化)を steal。particle-less では canonical noun validation+sensation adjective 除外の二重 guard——ep-form は explicit boundary で不要。food eval 形容詞(辛い/苦い/甘い等)は維持
- ai-chat #958/id876

## 2026-12-16 #957: copula cost fusion 根治
- `昨日ランチ1000円だった`/`映画2000円だった` が fused key `ランチ1000円` に index される write-ack lying——円 amount は surface content で topic identity ではない。っぱなし continuative と同じ strip 構造で index key は裸 noun、canonical verbatim。#901 bare amount correction との composition で write→correct→echo が完動(`ランチ1000円`→`いや、1200円だった`→`ランチ1200円だった` echo)。pure amount guard(`3000円だった` 単体)と ppanashi strip は無退行
- ai-chat #957/id875

## 2026-12-16 #956: consecutive-correction adjacency 開通
- correction flip-flop chain(`いや、4時だった`→`いや、やっぱり3時だった`)の2件目が silent 全落ちしていた——successful correction は memory を replace するため元 write text が index に残らず翌 turn の adjacency scan が全滅。corrected event はユーザーの live correction target なので1 turn 限定で bridge(chained correction は毎回 re-arm、write/query は通常 scan が支配)。documented design「consecutive second corrections fail honest」を supersede——flip-flop は実運用の自然形で silent failure は user confusion 源。object/clock 両 flip-flop chain 完動確認
- ai-chat #956/id874

## 2026-12-16 #955: 何も te-negative corruption 根治
- `昨日何も食べてない` が drop-wo frame に流れ canonical `何を食べてない`(も脱落+を挿入の question-like nonsense memory)に corruption——negative-indefinite frame は なかった/ませんでした のみで te-negative completion 未対応だった。verbatim storage に completion endings 拡張——no-inference contract はそのまま(negative polarity indefinite 同 class)
- residual: `何か飲んだ？` query は未カバー(meal 特別扱いの 食べた query のみ開通——verb generic な indefinite negative recall は design-level)
- ai-chat #955/id873

## 2026-12-16 #954: correction-through-noise 開通(user-listed gap closure)
- user-listed `correction中noise` closure: write と correction の間に noise interjection(`へー`/`なるほど`)が1つ挟まるだけで全 bare correction が silent 全落ちしていた——multi-message scan は non-write non-question で break、single-message bridge は noise turn で SM_PREV 上書きの二重構造。pure noise interjection 確定リスト(へー/ふーん/なるほど/そうなんだ/そっか/うん/はい等 exact-match)は memory operation を持たないので skip 扱いに統一——companion/count correction とも noise 越しで完動確認。unparseable statement は従来通り break(暧昧性回避)
- ai-chat #954/id872

## 2026-12-16 #953: verb-suffixed companion contrastive correction
- chaos probe で severe double corruption 発見: `いや、母じゃなくて父と見た` が #900 copula contrastive(だった/だ/です 必須)に乗らず write path に堕落——phantom fragment event `父と見た` が stem key `見` に index され stale `母と` memory も残存。negated noun+と companion slot rewrite で根治(exactly-one candidate、write-adjacent 優先)。`映画を父と見た` echo まで完動。residual: いや 無し bare contrastive(`母じゃなくて父と見た`)は legitimate statement との両義で意図的に write 扱い——fragment write の objectless companion+verb は marginal input として documented
- ai-chat #953/id871

## 2026-12-16 #952: manner query `どうやって` fusion+misleading 根治
- `昨日どうやって実家行った？` が garbage topic `どうやって実家` に fusion し memory 存在下で `どうやって実家の経験はまだ覚えていません` の二重 broken——sibling shape `何で実家行った？` は interrogative-lead strip で正しく echo していた。strip alternation に `どうやって` 追加の一行修正で truthful echo(`昨日電車で実家に行った。`)に。user-listed backlog `どうやって` coverage closure
- ai-chat #952/id870

## 2026-12-16 #950: bare recipient correction meaning-inversion 根治
- chaos probe で発見(#948 と同クラス): `田中さんにメール送った`+`いや、佐藤さんだった` が object-replace に載り nonsense `佐藤さんを田中さんに送った`——transfer/communication verb(送る/あげる/渡す/電話/伝える/返す/教える/配る)の recipient に-slot rewrite に。person noun(honorific suffix/EVENT_COMPANION_WORDS)+verb lookahead で movement destination との衝突を回避。`メールを佐藤さんに送った` correct rewrite 確認
- ai-chat #950/id869

## 2026-12-16 #951: ni-drop means+destination fusion 根治
- chaos probe で write-ack lying class 発見: `電車で実家行った`/`バスで渋谷行った` の means+destination ni-drop が fused key `電車で実家`/`バスで渋谷` に index され destination query から全く到達不能——ni-drop frame の manner lexicon が `歩いて/走って/泳いで/自転車で` の4語のみで transport means が topic に融合していた。transport means(電車/バス/タクシー/車/徒歩/新幹線/飛行機/地下鉄/バイク)を manner slot に拡張——canonical `電車で実家に行った` は文法的で index key は destination 本体。#949 の means correction と組で write→correct→echo が完動。`車で` clipping 回避のため長い alternative を先に配置
- ai-chat #951/id868

## 2026-12-16 #949: bare correction slot routing(companion/means/destination)
- adversarial chaos probe で severe 3件発見——bare correction noun が true slot に届かず: (1)companion `母と映画見た`+`いや、父だった`→nonsense `父を母と見た`(object inversion、#948 と同クラス)、(2)means `電車で行った`+`いや、バスだった`→phantom write `バスだった`、(3)destination `渋谷行った`+`いや、新宿だった`→phantom write `新宿だった`。companion/transport/place noun を と/で/に adjunct slot に route(#948 の verified-swap と同構造)。destination は topic 自体が vacate するため token_rewrite rekeying を explicit key 付きで適用——`新宿行った？` echo/`渋谷行った？` correct denial まで完動確認
- residual(次候補): copula cost fusion `ランチ1000円だった`→fused key `ランチ1000円` は correction rewrite は動くが stale key で query 不能——write-side fusion として別件
- ai-chat #949/id867

## 2026-12-16 #948: bare place correction meaning-inversion 根治
- adversarial chaos probe で severe 発見: `渋谷で映画見た`+`いや、新宿だった` が object-replace path に載り memory を `新宿を渋谷で見た`(映画が都市になる nonsense inversion)に rewrite——negated form(`じゃなくて`)には verified place-swap が既存だが bare form は未対応だった。target event が で-place adjunct を持ち correction noun が place-like(place suffix/主要地名 lexicon)なら支配的読みの place rewrite に。object correction(カレー→ラーメン)は無退行確認。residual: lexicon 外の地名は object-replace 継続(documented)
- ai-chat #948/id866

## 2026-12-16 #947: copula_state quantity-topic phantom memory 根治
- adversarial chaos probe で severe 発見: crowded memory(複数 discourse event)下で bare count correction `いや、3杯だった` が target 不定(documented design backlog)なのに standalone write に堕落——`昨日3杯だった` が topic `3杯` の phantom nonsense memory として store され ack `はい`——false-ack lying+phantom memory の二重 corruption(uncrowded では正しく correction するため潜伏)。pure quantity topic を copula_state で reject——correction は honest fallback に(user に失敗が見える)、phantom memory は消滅。adjacent correction の正動作は無退行を probe 確認。crowded correction targeting 自体は design-level backlog 継続
- ai-chat #947/id865

## 2026-12-16 #946: verb-suffixed clock query misleading denial 根治
- chaos probe で発見: `明日7時に起きる` 記録下で `明日何時に起きる？`/`何時に起きる？` が `その予定は覚えていません`——plan は存在し yes/no query は正しく echo する misleading denial lying class。parse_clock_query が topic-form(`Xは何時？`)のみ理解し verb-form は全経路 fallback していた。verb body を write frame で topic 導出し既存 scan/clock 抽出 consumer に接続——timeless は dummy-time retry で方向非依存に。backlog 記載の design-level 項目が実は query 側1点修正で閉じた
- 副次 closure: occurrence wh-clock(`昨日何時にミーティングあった？`)の chaos946 不整合も同じ経路で開通——`昨日何時に映画見た？` 等 object verb 形も完動
- ai-chat #946/id864

## 2026-12-16 #945: suru_future leading-も fusion corruption
- `明日も掃除する`/`明日も在宅勤務する` が fused key `も掃除`/`も在宅勤務` に index され plain query 到達不能(write-ack lying)。time-additive も の drift——suru noun は も始まりが存在しないので strip 安全(past frame の place-adjacent と同構造)。`明日もジム行く` 等 movement 系は honest-None(coverage gap、lying なし)
- ai-chat #945/id863

## 2026-12-16 #944: existence が-drop clock fusion corruption
- chaos probe で発見: `昨日9時にミーティングあった` が fused key `9時にミーティング` に index され topic query 到達不能(write-ack lying)——さらに clock correction 後も stale fused key が残存し memory が事実上消失。clock を surface prefix に抽出し index key は bare noun に(surface 文字列は同一で truthful)。`9時から`/`頃` variant も同時修正
- ai-chat #944/id862

## 2026-12-16 #942: `んー` hesitation filler correction block
- `んー、いや、3杯だった` が filler 未登録で correction 認識自体に失敗——`えっと、いや` は動くのに inconsistent(user-listed correction noise 残件)。correction-input strip 2箇所 + uso gate に んー 追加
- ai-chat #942/id860

## 2026-12-16 #943: bare clock correction
- `いや、4時だった`——#901 bare amount と同形状なのに未実装で correction 全落ち(stale clock memory 残存)。write-adjacent event の exactly-one clock rewrite で #901 と同構造に実装。chaos probe で `あ、いや、4時だった` filler 複合形も開通確認
- ai-chat #943/id861

## 2026-12-16 #941: timed cost query misleading denial
- chaos probe で発見: `昨日いくら使った？`——当日 cost 以外の memory がある状況で cost filter が空になると `昨日の経験はまだ覚えていません`(全経験なしの誤読——misleading denial)。filter 適用時は cost 特化 denial `X日に使ったお金はまだ覚えていません` に。#926 comment が意図を記述していたが実装が未完だった latent gap。stateless(query shape 再判定)で実装
- ai-chat #941/id859

## 2026-12-16 #940: 呑/飲 orthographic variant unification
- `ビール呑んだ` write→`ビール飲んだ？` query が surface exact mismatch で fallback——#937 で lexicon 開通したが script 統一が無く cross-script recall miss(観/見 と同じ lying-class)。godan-mu 語尾の lookahead で 呑→飲 統一(呑気等の compound は語尾に該当しないので無影響)
- ai-chat #940/id858

## 2026-12-16 #939: implicit clock correction lying-class
- chaos probe で write-ack lying 確定: `昨日9時に退社した` 記録後の `いや、10時に退社した` が correction pipeline 未認識で phantom NEW write(implicit-today binding)に堕落——元 memory 残存+wrong-date 重複の二重 corruption。index 実体検証で `{退社: [昨日9時に退社した, 今日10時に退社した]}` を確認。exactly-one same-topic same-verb different-clock match で token_rewrite する修正——対象不在時は従来通り(documented residual)。`それX時に変わった`(#898)/`X時じゃなくてY時`(#900)に続く clock correction 3 shape 目の closure
- ai-chat #939/id857

## 2026-12-16 #938: 出かける steal corruption
- 全 `X出かけた`(`渋谷出かけた`/`友達出かけた`)→topic `X出`+canonical `X出をかけた` nonsense corruption——`かけた` が drop-wo object verb で object frame が ni-drop movement frame より先に steal。topic-final 出+かけた は object 構文として非成立( `渋谷出` は名詞でない)なので reject し ni-drop に委譲——`渋谷に出かけた` 正解。`電話かけた`(legit object)は無影響
- ai-chat #938/id856

## 2026-12-16 #937: variant-kanji verb lexicon batch
- `ビール呑んだ`/`タバコ吸った`/`プレゼント贈った` が全落ち——観た/食った は登録済みなのに呑/吸/贈 が5箇所の lexicon 未登録。飲酒/喫煙/贈答は self-log 高頻度。観と同じパターンで全サイト登録
- ai-chat #937/id855

## 2026-12-16 #936: daypart-compound time nouns guard
- `昼前に出かけた`→topic `前`+canonical `今日前に出かけた` nonsense corruption、——daypart strip が time-noun compound の先頭 morpheme を食う。#783 guard lexicon に 昼前/昼過ぎ/明け方/夕暮れ/日暮れ を追加し corruption→honest-None 化(truthfulness contract——full time-noun coverage は design-level backlog)。なお `明け方目が覚めた` の topic fusion は symptom frame の direct capture で別機構——canonical verbatim・scan 到達可能なので indexing 不完全のみで corruption ではないと切り分け
- ai-chat #936/id854

## 2026-12-16 #935: person-subject arrival inversion corruption
- bare `母来た`/`友達来た`/`母帰った`→canonical `母に来た` の direction-inversion nonsense corruption——ni-drop movement frame が一律に-insertionするが person-destination の 来た/帰った は日本語として非成立(人には「着かない」——`母のところに`なら別)。person topic の dominant reading は subject arrival のみ。place topics(`東京来た`/`実家帰った`)はに-destination が正しいので現行維持。EVENT_COMPANION_CORE で person 判定し が-arrival canonical に修正
- 既知の trade-off(documented): bare person+来た query の empty-memory 応答が movement-path denial(`Xの経験はまだ覚えていません`)から generic honest fallback に degrade——canonical が truthfulness 正しい が-arrival になったため movement query shape から外れる。object-event query(`映画見た？` empty)と同じ挙動で honest は維持。game900 pin は non-reporting 判定に更新(lying 防御の核心は保持)。query-side person-arrival denial 復元は design-level backlog
- ai-chat #935/id853

## 2026-12-16 #934: work-shift suru-noun corruption
- `早出した`/`遅出した`→topic `早`+canonical `早を出した` nonsense corruption——`出した` が transitive object verb のため object frame が generic suru-noun frame より先に steal(残業は 出 を含まないので正しく parse されていた)。早出/遅出は勤務ログの標準形。dedicated micro-frame で topic=早出/遅出、canonical verbatim
- ai-chat #934/id852

## 2026-12-16 #933: left-on continuative index corruption
- `テレビつけっぱなしだった`/`鍵開けっぱなしだった` が non-word index key `テレビつけっぱなし` に corruption——canonical は verbatim で正しいのに index key が verb stem+っぱなし 融合で経験 query から到達不能。copula_state frame で continuative suffix strip(つけ/開け/出し/消し/置き 等 explicit list)で real noun に index。消し忘れ系と並ぶ household 失敗ログの高頻度形
- ai-chat #933/id851

## 2026-12-16 #932: missed-transport compound corruption
- `電車乗り遅れた`/`バス乗り遅れた`/`終電乗り遅れた` が全て topic `電車乗り`+canonical `電車乗りが遅れた` nonsense corruption——`遅れた` が occurrence verb lexicon にあり(バス遅れた=遅延は legit)、乗り遅れる compound が未登録だったため occurrence regex が backtrack。通勤通学の失敗ログ最高頻度形。dedicated frame で topic=vehicle、canonical `Xに乗り遅れた` に修正。bare `乗り遅れた` は verb-stem topic で既存 bare intransitive 設計に整合
- ai-chat #932/id850

## 2026-12-16 #931: te-shimau completive collapse
- `食べてしまった`/`なくしてしまった`/`寝坊してしまった` が全落ち——completive(後悔/完了 register)は self-log 最高頻度なのに未扱い。`てしまった`→`ちゃった`/`でしまった`→`じゃった` の段階的 collapse で既存 contraction rule に乗せる設計(nuance loss は ちゃった と同じ documented contract——event fact は保持)。`でしまいました` は godan 縮約が形態的に不透明なので非対応(honest-None 維持)。なお `全部`/`半分` を #927 guard に足す実験は game828 退行(`半分が残ってない` は legit subject)で検出され revert——noun-capable quantity は guard 対象外という設計境界を確認
- ai-chat #931/id849

## 2026-12-16 #930: X-忘れる stem gap corruption
- `宿題やり忘れた`→topic `宿題やり`+verb `忘れた` の stem-fusion nonsense corruption(#3767 comment documented class——composite alternation に やり忘れた が無いので standalone object frame が stem を topic に融合)。やり/見/聞き/読み/持ち/取り を補完。canonical は `昨日宿題をやり忘れた`——既存登録形と同じ妙味: `鍵忘れた` は object(忘物)、`宿題やり忘れた` は compound(実行忘れ)で semantics が違うが両方正しく parse。生産的クラスのため未登録 stem は残るが高頻度形は制圧
- ai-chat #930/id848

## 2026-12-16 #929: completion compounds X-きった batch
- `ケーキ食べきった`/`本読みきった`/`映画見きった` が全落ち——食べ残した/食べかけた は登録済みなのに completion(食べきる系は self-log 最高頻度の auxiliary compound: 読了/完食/視聴完了)が未登録だった。食べ/飲み/読み/見/書き/やり/使い +きった/きりました/切った/切りました を composite alternation に追加
- ai-chat #929/id847

## 2026-12-16 #928: object excess variants batch
- `スマホ見すぎた`/`本読みすぎた`/`音楽聞きすぎた` が全落ち——composite verb alternation に やりすぎた はあるのに 見/読み/聞き/書き の excess forms が未登録(screen-time/reading は最高頻度 self-log shape)。+masu/過ぎ kanji variants も。objectless 側は #927 で開通済み
- ai-chat #928/id846

## 2026-12-16 #927: composite frame time-as-topic skip-not-reject + quantity-object guard
- probe(すぎる compound family)で `昨日食べすぎた` が全落ちする coverage hole を発見し、rejection instrumentation(return None 全 tagging)で原因特定: composite frame regex の optional time group が time=None/topic=`昨日`/verb=`食べすぎた` に lazy backtrack し、time-as-topic guard が **hard return None**——downstream の intransitive frame(excess verb 登録済み)に届く前に殺していた。occurrence frame は同じ状況で `occurrence = None` skip に `#598 regression ent582` の documented pattern があり、composite 側が未整合だった。skip 化で objectless compound+time が開通(食べ/飲み+買い/使い/残業し stem 拡張)
- 併せて **quantity-word object corruption** を修正: `昨日すこし食べすぎた` が degree adverb を object 分割し `すこしを食べすぎた` nonsense canonical で ack していた(write-ack lying)——quantity word は object noun になりえないので canonical_event_topic central guard
- 調査過程で確認: time+subject(`昨日妻が食べすぎた`)・bare(`食べすぎた`)・object(`昨日ケーキ食べすぎた`)は従来通り正しく、subjectless+time のみが死んでいた
- ai-chat #927/id845

## 2026-12-16 #926: timed bare cost query closure
- #925 の timed variant backlog を即 closure: `昨日いくら使った？` は time word を通常解決し consumer で cost-bearing surface に post-filter(unfiltered listing は over-answer、empty filtering は existing memory denial——どちらも避ける)。`昨日3000円使った`+`昨日映画見た` 下で `昨日いくら使った？`→cost のみ、`昨日何した？`→全件の使い分けを確認。bare/timed 両形で cost query coverage 完結
- ai-chat #926/id844

## 2026-12-16 #925: bare cost query scan-all + sentinel leak fix
- `いくら使った？`/`何円かかった？`(objectless cost query)は topic 必須の cost regex で表現できず misleading denial に落ちていた——objectless は全 cost memory が回答になる scan-all 意味論で、surface が amount+date を verbatim 保持するので enumeration が truthful。scan_all_movement sentinel を mirror して開通(`昨日3000円使った`+`一昨日コーヒーに500円使った`→両方正しく列挙)
- 副次修正: **scan-all sentinel leak(pre-existing)**——空 scan 時の denial が `__scan_all_movement__の経験はまだ覚えていません` と internal literal を user に leak していた latent bug。両 sentinel で category-named honest denial に
- timed bare variant(`昨日いくら使った？`)は date-filtered cost scan が必要で backlog 継続
- ai-chat #925/id843

## 2026-12-16 #923: time-subject fact corruption guard
- chaos probe で severe lying class を発見: `日曜は美容院` が event/plan path で honest-None なのに **fact path が nonsense fact `日曜=美容院` として store**し、`日曜は美容院ある？` に corrupted fact 経由で `はい。美容院です。` の confabulated confirmation——memory が存在しないのに肯定する最悪クラス。time word/weekday subject は attribute fact を持ちえないので fact path で reject(`明日は休み` 等の valid time-state write は event path upstream で claim されるため無影響)。place-noun plan coverage 自体は design-level backlog(`日曜は病院` は parse されるのに `美容院` は拒否の inconsistent coverage——noun discrimination 要設計)
- ai-chat #923/id841

## 2026-12-16 #924: すごい/凄い/ひどい attributive strip
- `昨日すごい雨が降った`/`昨日すごい人だった` が topic `すごい雨`/`すごい人` に fusion(write-ack lying)——#866/#920 class を最高頻度 intensifier adjective に拡張
- ai-chat #924/id842

## 2026-12-16 #921: uncertain/frequency lead guard wo-drop completion
- `昨日たぶん風邪ひいた`/`昨日よく映画見た` が を-scoped guard をすり抜けて fusion corruption(topic `たぶん風邪`/`よく映画`——confidently wrong memory は guard の存在理由そのもの)。rejection は pinned design intent(uncertain_event_rejected/frequency_leads_rejected)なので guard を を非依存に拡張し honest-None 化。`昨日よく寝た` は既に None で無影響
- ai-chat #921/id839

## 2026-12-16 #922: mid-position やっぱり strip
- `昨日やっぱり映画見た` が topic `やっぱり映画` に fusion(write-ack lying)——ついに/もう/ずっと と同じ mid-position adverb corruption class。string-start の correction/cancel opener(`やっぱり水曜に変えた`)は preceding-char requirement で untouched。emphasis nuance loss のみ inversion なしの documented contract
- ai-chat #922/id840

## 2026-12-16 #919: 呼ぶ verb family lexicon
- `昨日タクシー呼んだ`/`タクシー呼んだ？` が全落ち——呼ぶ が lexicon 未登録(taxi/doctor/cleaning の high-frequency self-log verb)。読む mirror で5テーブル登録、write/query/negative completion(`まだクリーニング呼んでない`→echo)全開通
- ai-chat #919/id837

## 2026-12-16 #920: na-adjective attributive strip
- `便利なアプリ見つけた` が topic `便利なアプリ` に index され `アプリ見つけた？` から到達不能の write-ack lying——#866 i-adj fix の na-adj 版残件。便利な/綺麗な/大切な 等 high-frequency na-adj 19個を strip(canonical は full object 保持で nuance 温存、containment check で真の attributive のみ)
- ai-chat #920/id838

## 2026-12-16 #918: continuing-state write — negative result(revert)
- handover frontier 2.5 の継続 state(`一昨日から風邪をひいている`/`昨日から熱がある`)に着手。write frame 自体は開通した( closed shape set: illness-catch/symptom continuation、surface verbatim+start date 保持)が、**query 側で active lying を検出し原則通り revert**: `熱が出た？` が memory `昨日から熱がある` に対し `昨日「から熱がある」という予定でした` の完全 garbage echo——recall path が time-prefix 構造を前提としており、mid-surface の から を含む surface を fragment 化する。`熱ある？` では正しく echo されるため memory 自体は到達可能だが、garbage echo は denial より悪い
- 診断メモ: (1)existence/symptom frame は past-time+present-state の組合せを `return None` で hard-reject するため継続 frame は impl preamble 配置が必要、(2)symptom frame は `昨日から熱があった` を topic `から熱` に corrupt する **pre-existing corruption**(revert した main でも再現—— honest-None 化か frame 統合が必要)、(3)から-containing surface に対する recall path の fragment echo は他の から-surface(`Xから来た` 系)でも理論上起きうる——要検証 backlog
- 再挑戦の指針: write frame+surface reorder(`熱が昨日からある` 型に canonical し time-strip 前提を壊さない)か recall path の から-tolerance 修正とセットで。単独 write 開通は lying-class 原則で不可
- **salvage 修正 shipped**: pre-existing の から-fusion corruption(`昨日から熱があった`→topic `から熱`/`から腰` の write-ack lying)を guard で honest-None 化——canonical_event_topic central+symptom/existence frame local の3箇所(bypass 構造のため central だけでは効かない)。event suite 1522 keys false 0(game918 追加)
- ai-chat #918/id836

## 2026-12-16 #917: eval adjective round 2 + eval-frame leading-place extraction
- coverage census(18 scenario)で 12/18 echo——残りの内 write-side ギャップは eval lexicon のみ: 長かった/安かった/高かった/多かった/少なかった/近かった/遠かった/早かった/遅かった/広かった/狭かった/汚かった/綺麗だった を追加(duration/price/distance/size——self-log eval の第二群)
- **eval-frame leading-place extraction**: `スーパーで卵が安かった` が place を topic に融合(`スーパーで卵`)し bare-noun query が denial する write-ack lying——#909 existence-frame と同じ adjunct extraction を eval frame にも適用。single-char head(卵)でも strip されるよう rest は 1+——medial-で topic は eval context では place reading が支配的なため許容
- census 残件(honest/design-level): `頭痛どうだった？` eval reachability(symptom noun 干渉)、`いくら引き出した？` cost-query variant、`実家電話した？` ni-drop query reachability、te-clause 複文(痛くて我慢できなかった)
- 検証: event suite 1521 keys false 0(game917 追加)。ai-chat #917/id835

## 2026-12-16 #916: evaluative-adjective batch(感覚・味覚・温度)
- eval lexicon が感情・品質形容詞のみで、self-log の evaluative report を支配する感覚系が全落ち——`部屋が寒かった`/`湯がぬるかった`/`靴がきつかった`/`料理が辛かった` 等。温度(寒い/暑い/熱い/ぬるい/暖かい/涼しい)・触感(重い/軽い/きつい/緩い)・味覚(痛い/かゆい/苦い/辛い/甘い/酸っぱい/塩辛い)・環境(うるさい/静か/暗い/明るい)を一括追加。`痛かった` は symptom frame と重複するが topic 抽出が同形で一貫
- corruption fuzz 12 ケースで **11/12 が truthful surface**——object/occurrence frame の corruption はほぼ枯渇。残りは compound-noun head retrieval(`風呂の湯`→`湯` query 不到達)等の design-level
- 検証: event suite 1520 keys false 0(game916 追加: 加湿器がうるさかった eval wh-query echo)。ai-chat #916/id834

## 2026-12-16 #915: season/first-time attributive strip + matcher leniency
- chaos probe 発見: `今年初めての雪が降った` が write-ack lying——occurrence(symptom)frame が attributive 全体 `今年初めての雪` で index し bare-noun query `雪降った？` が denial。2点修正: (1)write-side——symptom frame は canonical_event_topic を bypass していたため frame 内で attributive strip を local 適用(surface は verbatim 保持)、(2)query-side——matcher に attributive strip 比較経路を追加(place-adjunct leniency と同設計、echo は verbatim で truthful)
- 副次修正: fixture 作成時の blanket sed が game844 pin(`霜が降りた` 正規形)を誤って書き換えていたのを検出・revert——pin は元来 verbatim 期待で正しかった
- 検証: event suite 1519 keys false 0(game915 追加)。ai-chat #915/id833
- 設計メモ: symptom frame の canonical_event_topic bypass は他の guard も効かない構造問題——full routing は regression risk あり設計級。attributive/quantifier leniency の一般化は means-adjunct leniency redesign と統合すべき backlog

## 2026-12-16 #914: interval-adjunct reorder corruption 修正
- chaos probe 発見: `昨日10年ぶりに映画を見た` が canonical `ぶりに映画を10年見た` の完全 nonsense——object frame が duration `10年` を quantity として動詞に隣接させ `ぶりに` を object に融合。write-ack lying(query 不到達+garbage echo)の corruption class。pre-object の interval adjunct を object 後ろに並べ替える normalization で修正——日本語 adjunct は動詞前で自由に並べ替わるため意味保存で、object-first の実績 path に収束。副次改善: `久しぶりに` が surface 全喪失(strip)だったのが保持されるように
- 検証: event suite 1518 keys false 0(game914 追加: surface 保持+object query echo)。`10年ぶりに実家に帰った`(intransitive)は元々正しく無影響。ai-chat #914/id832
- probe 所見メモ: `3時に病院に着いた` は memory 正確だが `病院行った？` で不到達(arrival≠going の variant mismatch——honest 側)、`何時に着いた？` clock-query は coverage。`BBQを家族でした` の adjunct 並びは意味回復可能だが非文法的——canonical 生成の adjunct ordering 改善は設計級

## 2026-12-16 #913: bare-muri cancel write-adjacency disambiguation
- chaos probe 発見: `明日歯医者の予約` 直後の `やっぱり行けなくなった` が、memory に複数 future plan があると exactly-one gate で全落ち——bare scan は会話の最も顕著な referent(直前 write)を無視していた。write-adjacency 優先を追加(#899 bare correction の recency 原則と同型)し、直前に書いた plan のみ cancel、無関係 plan は生存。single-plan path は無退行
- 検証: event suite 1517 keys false 0(game913 追加: 玉ねぎ plan 生存+車検 plan 消去)。ai-chat #913/id831
- probe 所見メモ: `10年ぶりに会った` frequency adjunct は honest-None(coverage)、to-並列 object の前半要素(`玉ねぎと豚肉を買う` の玉ねぎ query)は plan-denial misleading——design-level として backlog 継続

## 2026-12-16 #912: objectless wait activity 開通
- `昨日病院で2時間待った` が全落ち——待つは self-log で objectless 用法が支配的(30分待った/病院で待った)なのに activity lexicon に未登録で、歩く/走るだけが parse していた lexical blind spot。past/progressive/te/negative 各 dict に歩きと同列で登録。object-transitive `バスを待った` は object frame 済みで無影響
- 検証: write→`昨日待った？`/`昨日何した？` truthful echo、duration/place/progressive/past-negative 全形 parse。先週+negative は week-range の既存制約で honest-None(設計通り)。event suite 1516 keys false 0(game912 追加)。ai-chat #912/id830
- probe 所見: `待たなかった？` query が positive memory を echo する wrong-polarity echo は歩く等でも同じ挙動の pre-existing systemic パターン——cross-frame polarity echo 再設計として backlog 行き(今回の regression ではない)

## 2026-12-16 #910/#911: measure-fusion guard、te-fragment guard、relative-day redate
- #910 measure-fusion guard: `ベンチプレス60kg上がった` が occurrence frame に topic=`ベンチプレス60kg` で入り write-ack lying。measure(kg/g/点/cm/m/歳/倍)終わりの topic を honest-None 化。併せて te-fragment guard——`昨日転んで膝を怪我した` が topic=`んで膝` の fragment canonical になる corruption を `んで` 始まり topic の拒否で遮断(連鎖 te-chain の設計級 coverage は残る)
- #911 relative-day redate: `明日荷物が届く予定`+`やっぱり明後日に変わった` が全落ち。原因は time pattern が particle 込みで `明後日に` を捕捉し、time_target_date が weekday+には対応するが relative-day+に は None を返す不整合。parse_postponement で trailing に strip。曜日 redate は元々動いていた latent gap
- 検証: event suite 1515 bool keys false 0(game910 measure/te guard・game911 redate 追加)、correction 202/count 115/weekmonth 22 false 0、realworld 82/82、crowding 20/20+7/7、reliability ALL PASSED、scaling 49/49。ai-chat #910/id828 #911/id829
- probe backlog 追加: 全然寝れなかった(potential-negative sleep)、X時間待った(duration object)、朝見つかった(subjectless occurrence の意味論的限界——honest だが standalone 無意味)

## 2026-12-16 #906: object-quantity count correction 開通

chaos probe で発見: `牛乳を買った` → `いや、2本買った`/`いや、2本だった` が全て
honest-None——counter は object でない(quantity guard)という否定設計だけがあり、
shopping log の数訂正 lifecycle が死んでいた。write 側は既に counted canonical
(`牛乳を2本買った`)を store するので、correction を同じ surface に収束させる設計:
を の後に count を insert、既存 infix count があれば replace。

調査で判明した構造問題: BARE_DURATION_CORRECTION_RE が意図的に volume counter
(杯/個)を含むため copula 形は duration frame が先に掴み、target gate 失敗で None を
返して後続を全て殺していた。duration replacement は既存 count の置換しかできない
ため、object counter 形(copula/verb-form)を duration frame より前に配置——
を-event は新 path が insert/replace 両対応で処理し、非 を-event は decline して
duration path に落ちる既存動作を維持。verb-form は動詞が event の action suffix と
一致する時のみ受理(不一致は別 event——corruption 防止のため honest-None)。

event suite 1510 bool keys false 0(game906 追加)、correction false 0、count false 0、
realworld 82/82、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #905: person-count companion correction+kanji 親族 lexicon

chaos probe で発見2件:

1. **`いや、一人だった` companion-count correction corruption**(user-listed backlog 残件):
   `昨日友達と映画を見た` に対する人数訂正が object_replace path に横取りされ、
   object `映画` を `一人` に書き換える完全な meaning-inversion corruption——
   全 query から到達不能になっていた。人数は object ではなく companion 主張なので
   companion adjunct(`Xと`)を `X人で` に書き換える専用 path を追加。companion adjunct
   がない event では conservative に honest-None(挿入は解釈を invent するため)。
   quantity_object guard にも `人` を追加し二重防御。

2. **leading companion fusion の lexicon 不整合**: EVENT_COMPANION_WORDS に いとこ は
   あったが漢字 series(従兄/従弟/従姉/従妹/義兄等)がなく、`昨日従兄と毛糸を編んだ` が
   topic `従兄と毛糸` に融合する write-ack corruption。lexicon 拡張で根治——
   canonical reorder(`昨日毛糸を従兄と編んだ`)が正しく発動。

event suite 1509 bool keys false 0(game905 追加)、correction false 0、count false 0、
realworld 82/82、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #904: bare weekday write 開通(normalization 層の に 挿入)+weekday-compound 設計転換

chaos probe で `土曜実家に帰る`/`土曜映画を見た` の bare weekday write が
corruption/honest-None だと発見。全 frame(object/movement/intransitive/existence)は
weekday+に を既に tense-directed に解決するのに、bare 形だけが topic 融合
(`土曜実家`——write-ack corruption、どの query からも到達不能)か全落ちだった。
piecemeal に各 frame を拡張する代わりに normalization 層で に を挿入し、
全 frame を実証済みの経路に収束させる設計を採用。particle followers
(に/は/が/を/も/の)は既処理 shape なので untouched。

副次修正2件:
1. が-drop existence frame の tense-directed override が bare weekday のみで
   weekday+に を認識しなかった latent bug(#896 導入時の見落とし、normalization で
   surface 化)——fullmatch を `(?:に)?` 拡張
2. parse_time_query の bare-weekday interrogative rewrite の lookahead が
   particle 非含有を検査せず、に 挿入後の `金曜にディナーの予定ある？` を
   `金曜はにディナー…` に corrupt していた——negative lookahead で tightening

**weekday-compound 設計転換(documented supersession)**: `金曜日限定ランチを食べた` の
compound topic 保存は #332 時代の明示的設計契約だったが、 inversion を採用。
根拠は誤読の非対称性: time-reading の誤りは意味的に真に近い(金曜日限定ランチは
実際に金曜に食べる——object label が多少ずれるだけ)のに対し、compound-reading の
誤りは write-ack corruption(`土曜実家` への融合で memory 全体が到達不能)。
頻度も error-asymmetry も time-reading を支持。`土曜市に行った` すら
`12月12日市に行った` と近真 canonical になることを確認。fixture pin を
`compound_weekday_time_reading` に rename し新 contract を明文化。

event suite 1508 bool keys false 0(game904+pin 更新)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #903: bare 週末 write widening——negative result(意図的設計との衝突で revert)

chaos probe で `週末実家に帰る`/`週末映画見る` の honest-None を発見し、
resolve_bare_weekend の lookahead を拡張して開通させたが、suite が意図的設計 pin
2件(`bare_weekend_rejected`/`holiday_weekend_still_rejected`)を検出。調査すると
明示的 rationale 付きの設計判断だった: bare `週末映画を見た` は time frame と
compound object(`週末旅行`等)の区別がつかないため conservative reject(#183 時代に
確立、#559 でも再確認)。tense-directed 解決は技術的には正しく動いたが、曖昧性の
トレードオフは設計の根幹に関わるため revert。覆すには compound-object 曖昧性を
解く設計(週末-compound lexicon や object frame 優先順位)が必要——design-level
backlog として記録。教訓: `_rejected`/`still_rejected` 命名の pin は設計契約書であり、
rationale を research-log で確認してから触る。

validation: revert 後 event suite 1507 bool keys false 0(変更なし確認)。

## 2026-12-16 #902: honorific recipient corruption 根治

chaos probe で発見: `田中さんにメール送った` が nonsense canonical `さんにメールを田中送った`
に corrupt——write-ack された上に echo 自体が garbage でどの query からも到達不能な
二重 corruption。root cause は `_refuse_trailing_hiragana_place` の peel heuristic:
おにぎり型 fragment 検出のための trailing hiragana+particle peel が、敬称を人名の
一部ではなく fragment と誤認していた(`さんに`/`くんに`/`ちゃんに` が全て該当)。
敬称+particle は peel しない guard を追加——`田中に` は従来通り動いていたため
敬称付き人名のみが壊れていた、まさに日常会話の支配的 register。

event suite 1507 bool keys false 0(game902 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #901: bare amount correction + yen object-replace corruption 根治

chaos probe で corruption class 発見: `昨日ガス代払った`→`いや、3000円だった` が
object-replace で `昨日3000円を払った` に書き換え——支払い memory 自体が消える
meaning-inversion corruption。円-amount は object になりえないという構造的事実。

2点修正:
1. bare amount correction branch——cost-bearing event(払った/買った/かかった)には
   amount insert(`ガス代を3000円払った`)、既存 amount あれば rewrite。exactly-one+
   adjacency gate
2. object-replace guard に円-amount 追加——non-cost event では insert 不可でも
   object-replace に落ちて corruption する経路を根本遮断(honest-None へ)

event suite 1506 bool keys false 0(game901 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #900: subject/clock contrastive correction + rekey lying 根治

`いや、母じゃなくて父だった`/`いや、7時じゃなくて8時だった` —— object 以外の位置の
`XじゃなくてYだった` correction は全て honest-None で stale memory が残っていた。
surface-token rewrite を実装: subject-position(negated+が)と clock-shaped token のみ
発火し、object は既存 machinery に譲る gate 設計。exactly-one candidate scan+
write-adjacency 優先。date-shaped token(`15日`)は stale metadata になるため除外。

実装で2つの構造的問題を根治:
1. **rekey lying** —— correction で key token 自体が消えると(`母`→`父`)、event は旧 key に
   残り `父来た？` が `父の経験はまだ覚えていません` と denial する write-ack lying。
   token_rewrite kind で replace 後に rekey。落とし穴: topic_for_event(new_event) は
   replacement 後の index scan で旧 bucket を返すため repl token を直接渡す必要があった
2. **fixture verb collision** —— fixture の clock target に `起き` を使い既存 pin の
   negative topic bucket を汚染(#894 教訓の再確認、出発に変更)

event suite 1505 bool keys false 0(game900 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #899: bare clock/redate correction の recency disambiguation

chaos probe で発見: 複数 future plan 存在下の bare correction(`やっぱ10時に変わった`)は
exactly-one ambiguity gate で全て honest-None になっていたが、自然会話では直前に書いた
plan を指す。write-adjacent event が candidates に含まれるとき優先する bridging を追加
(#892 の anaphora bridge と同じ構造)。past event が adjacent の場合は postponable filter で
自動的に除外され ambiguity gate が維持される。game898 pin は旧 ambiguity 契約を
検証していたため新契約(adjacent 対象化+非 adjacent 無変更)に更新——pin の前提が
設計変更で obsolete になる例。

event suite 1504 bool keys false 0(game899 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #898: clock-change correction(`それ10時に変わった`)

postpone/change regex に clock alternative を追加し新 kind `clockchange` 導入——
date prefix は保持したまま clock slot のみ書き換え(clock 非含有なら挿入)、
date metadata は verbatim 継承。`それ` 裸形は particle 不在で topic capture が
外れていたため strip prefix に追加。exactly-one ambiguity gate は redate と共有——
cumulative suite で bare form が gate 発動したのは設計通りの crowding 挙動で、
fixture は topic-explicit form(`商談は10時に変わった`)を pin(crowding-robust lesson 再確認)。

event suite 1503 bool keys false 0(game898 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #897: copula-plan yes/no reachability 3点修正

`明日9時にミーティング` write 後 `ミーティングある？` が denial だった write-ack lying class の根治:
1. **fused-verb ある strip** —— future yes/no の verb `Xある` は copula-plan surface(ある を含まない)に
   決して match しない。len>=4 の fused 形のみ ある を剥がして noun match(分かる/かかる 等の
   真の -aru 動詞は温存)
2. **clock-bearing copula event_is_future** —— `9時にミーティング` は clock adjunct が enum
   fullmatch を妨げ future scan 全般から不可視だった。clock strip で開通
3. **bare weekday timed query** —— `金曜飲み会ある？`/`がある？` が time pattern 不在で
   parse 不能。existence/future yes/no 両 parser に weekday alternative 追加(write 側 #896 と対称)

event suite 1502 bool keys false 0(game897 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #896: bare weekday existence 双方向 + が-drop frame の latent 方向 bug 根治

`金曜飲み会ある`/`金曜飲み会あった` —— tense-directed 解決(ある→forward/あった→backward)。
が-full/が-drop 両 frame に bare weekday alternative を追加し direction を verb form 駆動に。
副次で **latent 方向 bug 根治**: が-drop frame の canonical_time_word が future flag を
無視していたため、particle 付き weekday でも future existence(`金曜に飲み会ある`)が
backward に解決されていた——未来の予定が先週の日付で記録される wrong-memory。
fixture pin は動的解決(game729b lesson——固定日付 pin は週跨ぎで壊れる)。
途中で suite 並行実行 race で 307 false の偽退行——clean 再実行で false 0 を確認、
race rule は suite 同士にも適用される教訓。

event suite 1501 bool keys false 0(game896 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #895: copula-plan lexicon 拡張 + clock copula plan

`明日はミーティング`/`明日9時にミーティング` が honest-None —— schedule-noun enum が
カタカナ/複合イベント語彙を欠いていたのと frame に clock slot が無かったのが原因。
enum 3 site(write/parse/query)を同期拡張(ミーティング/セミナー/イベント/ライブ/コンサート/
試合/パーティー/デート/食事会/合コン)+clock optional group 追加。clock は copula_rest の
自然な包含で canonical に入る追加手術不要の設計。`明日は在宅` 等の既存形状は無退行。
backlog: contradictory-plan supersede(在宅 plan 後の出社することになった)、bare weekday
existence plan(金曜飲み会ある)。

event suite 1500 bool keys false 0(game895 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #894: cross-topic suru completion supersede

`会議室予約しなきゃ` の後に `予約した` と書くと obligation が残り続けた —— same-topic
supersede(#891)は object 一致を要求するが、compound object+suru obligation では suru noun
自体が verb family で object は qualifier に過ぎない。objectless suru completion は全
topic を scan し stem==completion_topic+し に一致する obligation を exactly-one gate で
履行済みに。複数の同 stem obligation(会議室+レストラン予約)は曖昧なので両方残る
conservative 設計。fixture 衝突(確認 vs negative_objectless_suru pin)は suite が検出、
提出に変更。coverage limitation: stem list 未登録の compound(毛糸注文等)は topic 融合で
cross supersede 対象外。

event suite 1499 bool keys false 0(game894 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #893: casual wo-drop object future + bare weekday 双方向 + truncation mojibake 根治

`明日牛乳買う`/`明日は仕事休む` —— written register(`明日牛乳を買う`)は開通していたのに
casual wo-drop は全落ちだった。shopping/chore plan の支配的 register で coverage gap の
大物。core verb 12 family の辞書形/ます形のみ scope を絞り、を-marked frame と同じ
canonical 構築(辞書形+予定、ます形保持)で mirror。bare weekday も双方向で開通——
`金曜映画見る` は forward、`金曜映画見た` は backward に tense-directed 解決。後者は
garbage topic `金曜映画` に corrupt していたのも根治。も-ending guard で additive-も
(`明日映画も見る`)と noun 保護(`明日もも食べる` documented rejection)を両立——初回
suite が mofuture 退行を検出し修正。

副次修正: **truncation mojibake 根治**——deterministic reply の token cap が BPE 境界で
マルチバイト文字を分割し `算盤を�` を返していた。crowded plan listing で実発生を確認。
backoff decode + newline 境界 cut で修正。

event suite 1498 bool keys false 0(game893 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #892: single-message write-adjacency bridge + pronoun passive cancel + bare quantity correction

**systemic 修正**: write-adjacency は frame scan(同一 request 内の history)でのみ設定されて
いたため、history-less client(実運用の main 形態)では write-adjacent に依存する全
anaphora が死んでいた——`それはやめた`/`それはキャンセルになった`/`それは美味しかった`/
companion correction 全て fallback し plan は生存し eval は記録されなかった。#776/#769 は
parse-level pin で green だったが実 flow では不動だった latent な検出困難型。frame-adjacency
bridge と同じ設計(DISCOURSE_SM_PREV による直前 turn のみ・write だった時のみ)で橋渡し。
介入 query で adjacency が正しく切れることを負例 pin で確認。

副次修正2件:
- pronoun passive cancellation(`それはキャンセルになった`/`あれは中止だ`)——wa_cancel frame
  に active-cancel と同じ pronoun resolution を追加
- bare quantity correction(`いや、3パックだった`)——object_replace に横取りされ
  `3パックを1パック買った` の nonsense corruption になっていた。counter verification で
  event_rewrite 化+object_replace に quantity guard

初回 suite で game769/819 退行を検出——adjacency path に recency path 既存の negative
guard が無く `いや、飲んだ` が object replacement 化する設計逸脱を修正(設計文書通り
negative target は positive-inverse reading のみ)。game769 pin は adjacency cleared で
negative pin を評価する正当更新。

event suite 1497 bool keys false 0、correction false 0、count false 0、realworld FAIL 0、
crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #890/#891: obligation interrogative + completion supersede + listing mojibake 根治

#890: `何しなきゃ？`/`なにかしなきゃ？` の直接 interrogative listing——obligation 存在下で
「知りません」を返していた denial-in-presence。`やることある？` 系と同じ scan を開通。

#891: **completion supersede**——設計級 backlog の大物を closure。`報告書書かなきゃ` の後に
`報告書を書いた` と書くと pending obligation が履行済みになり listing/echo から消える。
安全 core は verb-family check: object 一致だけでは overfire する(`卵を見た` は `卵買わなきゃ`
を clear してはいけない)ため、godan a-row stem の root 抽出(書か→書)+動詞先頭一致で
同族動詞のみマッチ。conservative exactly-one gate。negative/future/desire/obligation 自身の
write では発火しない。初回 battery で全 regression 無退行——hook は全 positive write に
乗るが gate が強く副作用ゼロ。

副次修正: **listing mojibake 根治**——crowded memory で obligation listing が max_tokens
hard-truncate されマルチバイト文字の途中で切断(`確�`)する実 defect を発見。件数+最新5件の
圧縮形(既存 listing と同じ shape)に。desire listing も同じ欠陥を持っていたので一併修正。
game862 pin は header 行寛容に正当更新。

event suite 1496 bool keys false 0(game890/891 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #889: object-quantity correction 開通

`いや、卵は2パックだった` —— repetition-count correction(`のは2回`)とは別系統の
object-quantity correction。counter が stored surface 内の書換対象 quantity を
特定する。chaos probe で `卵1パック買った` 後の自然な訂正が fallback だったのを
発見。conservative exactly-one gate: counter 不一致・memory 不存在・counter-less
event は全て honest fall-through(memory を触らない)。flip-flop chain(2パック→
3パック)と cross-counter(リットル系)も完動確認。event_rewrite kind 既存機構に
乗るため application 層の新規コード不要。

event suite 1494 bool keys false 0(game889 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #888: cost-amount fusion corruption 修正

`交通費1000円かかった` → topic `交通費1000円` 融合(write-ack lying)。amount は
purpose noun の一部になり得ない構造的前提——pre-verb quantity infix への split
(`交通費が1000円かかった`)は文法的・意味保存。bare `1000円かかった` は legacy
amount-as-topic を維持(purpose は非数字開始必須——数字 split で `10`+`00円` の
nonsense regression が出たのを fixture 前 probe で検出し修正)。

**正直な残件(backlog)**: bare contraction query(`会費かかった？`)は amount 含有
cost memory に到達しない——scan 経路が amount-infix 寛容性を持たない matcher 級の
問題。`会費いくらかかった？`/`会費の経験は？`/`会費がかかった？` は全て到達する
ため user-visible 影響は限定的だが、bare contraction が最も自然な casual query で
あることは認識している。matcher 層の調査は深く(query parser が複数経路に分岐し
intransitive parts 検証を通らない)、timebox で backlog 送り。

negative result/限定: bare 万(`家賃8万払った` の円なし金額)は融合のまま——money
machinery 全体が円-terminated 前提で、広範な変更リスクに対し register 限定の収穫が
見合わず backlog。`月8万円払った`→`月を8万円払った` nonsense は rate 表現の設計級。

event suite 1493 bool keys false 0(game888 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #887: item-counter/measure-unit fusion corruption class 根治

`卵1パック買った` → topic `卵1パック`、`水2L買った` → `水2L`、
`ガソリン20リットル入れた` → `ガソリン20リットル` —— shopping log 最高頻度域の
write-ack lying class。numeric quantity core が duration/distance counter のみ
だったのを item counter(個/本/冊/枚/パック/丁/袋/曲/つ/種類/人前)+measure unit
(グラム/リットル/単位記号)に拡張——extraction は pre-action 移動
(`卵を1パック買った`)で文法的・意味保存。

**guard 設計の精緻化**: counter compound 曖昧性(`二つ星`/`3本勝負`)は counter-first
order にのみ存在する——object-first(`リンゴ3個`)は counter が object に後置する
場合常にその object の quantity で曖昧性が構造的に存在しない。従来の blanket
rejection を counter-first(時間詞 prefix 含む)限定に絞り、object-first は
extraction へ。game787 pin は extraction 未実装時代の conservative rejection を
固定していたため正当更新(extraction は厳密な上位互換)——pin コメントに理由記録。

**scan-side 整合**: split_event_action_quantity の hardcoded counter list が
リットル/グラム等を知らず、`牛乳を2リットル買った` が plain yes/no query から
到達不能だった(write-ack lying の scan 半分)——shared core 参照に一元化。
write/read 両側で同じ counter 集合を使う構造に。

event suite 1492 bool keys false 0(game887 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #886: temporal-period noun object corruption 修正 + きっちり

bare `月末払った`/`月初払った`/`年度末払った`/`月末使った` → canonical `月末を払った`
(月末を支払う不可能日本語)—— write-ack lying。temporal-period noun は transitive
verb の object になり得ない構造的前提で guard、に-form(`月末に払った`)と compound
(`月末の支払い`)は影響なし。bare 形は casual time usage で frame が未 resolve なので
honest-None が truthful floor(full coverage は time resolution 拡張の設計級)。
きっちり を movable manner-adverb core に追加(速くと同じ class)。

event suite 1491 bool keys false 0(game886 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #885: lead manner-adverb corruption class 修正

`速く牛乳買った` → topic `速く牛乳` 融合、`速く泳いだ` → canonical `速くを泳いだ`
不可能日本語、`急いで牛乳買った` → `いで牛乳を急買った` 完全 nonsense(place
pattern が で終わりの manner adverb を場所として横取り)——全て write-ack lying。
修正は2点: (1)速く/そっと/こっそり/急いで を movable lead-adverb core に追加——
manner-infix canonical(`牛乳を速く買った`)は manner を content として保持する
早く/ゆっくり と同じ treatment、(2)place pattern に 急いで の lookahead——
legitimate place が 急いで で始まることはない構造的前提。

調査で判明した構造: に終わりの manner adverb(真剣に/丁寧に/慎重に/適当に)は既存
機構で正しく manner-infix 化されていた。り終わり残件(きっちり等)と te-form
manner(慌てて)は coverage gap(honest-None)で backlog。

event suite 1490 bool keys false 0(game885 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #884: movement trailing とか/だけ corruption 修正

`コンビニとか行った`/`コンビニだけ行った` —— index fusion(`コンビニとか`)に留まらず
canonical が `コンビニとかに行った` と非文法化し query substring scan も全滅の
二重 broken(end-to-end write-ack lying)。movement canonical は normalization target
(に insertion/time canonicalization)なので focus particle drop は emphasis-adverb
contract と同じ nuance-loss 扱いで正当。ni-marked/ni-drop/negative surrogate の
3 frame 全てに適用。とか/だけは legitimate place noun の語尾に存在しない構造的前提、
も は くも/もも 等の実在 noun があるため除外。

negative result/限定: object frame の `牛乳とか買った` は frame が reject して
honest-None(coverage gap、corruption ではない)——object frame particle 拡張は
別途検討。wrapper trailing strip にも とか/だけ を追加済み(verbatim surface frame
用の belt)。

event suite 1489 bool keys false 0(game884 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #883: te-oku obligation contraction collapse

`買っとかなきゃ`/`掃除しとかなきゃ`/`連絡しとかなきゃ` —— ておか の縮約形は casual
obligation の最頻出 register なのに全て honest-None だった(backlog 記載済み)。
core obligation は plain nakya と同一なので plain negative stem への collapse は
意味保存。godan 縮約は形態的に不透明(機械的 stem 復元不可)のため explicit table、
suru 複合は table 後に しとか→し の generic collapse(話しとか→話さの正しい解決)。
obligation ending への lookahead で scope 限定し名詞保護。volitional `Xっとこ` は
意味が異なり scope 外。

event suite 1488 bool keys false 0(game883 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #882: 中-deadline collapse

`今週中にX`/`今日中X` は deadline marker で `Xまでに` と同義——frame が扱える
形への collapse は意味保存(nuance-loss ではない)。collapse 無しでは bare `今週中X`
が corruption(topic `中X` —— write-ack lying)し に-forms は honest-None 落ちだった。
(今日|今週|今月|今年|明日)中(に)? → までに の normalization collapse で修正。

event suite 1487 bool keys false 0(game882 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #881: occasion/conditional adjunct fusion 修正

`有給で沖縄行きたい`/`暇なときX`/`給料出たらX` —— occasion/conditional adjunct が
topic に融合し write-ack lying。固定形は enum strip、open-ended な たら-conditional
系列は guarded regex(`^[^...]{2,12}?(?:ったら|たら)` + canonical-containment、prefix
最小長で たらい 等の noun を保護——fixture pin で検証)。leading いつか は normalization
strip(vague-future noise)。topic noun は conditional clause を含まない構造的前提が
安全根拠。

event suite 1486 bool keys false 0(game881 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #880: trailing-の fragment + キャンセルし stem

`歯医者の予約しなきゃ` —— stem matching で object tail に possessive の が残留し topic
`歯医者の` に corruption(leading-の #869 の mirror class、有効な名詞は bare の で終わら
ない)。trailing strip で根治。`予約キャンセルしなきゃ` は未登録 stem で object 融合
——キャンセルし を nakya stems に追加(alternation は し より前で longer-first)。

event suite 1485 bool keys false 0(game880 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

副次発見(次号): conditional/occasion adjunct fusion——`有給でX`/`暇なときX`/`お金貯ま
ったらX`/`給料出たらX` が全て topic fusion corruption。たら-conditional は open-ended
なので enum 側(有給/暇なとき等)を先行、regex 拡張は risk 検証後。

## 2026-12-16 #879: cancel-form adjunct strip

`もう牛乳なんかいらなくなった` —— cancel obj が `牛乳なんか` に capture され memory
surface `牛乳買わなきゃ` の substring に非一致——cancel silent miss で stale obligation
が echo し続ける(user は cancel したつもりになる lying-adjacent)。strip_cancel_obj
helper で 5つの cancel handler(loss/obloss/iraloss/desire-iranai/release)に trailing
suffix+leading intensifier strip を適用——write-side と同じ particle 処理。

chaos multi-turn probe で additive-も write/listing/adjunct-cancel が全て正しく動くこと、
及び documented design-level の completion supersede(`卵はもう買った` 後も obligation
echo が残る)が実運用で user-visible であることを live 確認——verb-family matching が
必要な設計級で deferred 判断は妥当(object-only だと `卵見た` で overfire する)。

event suite 1484 bool keys false 0(game879 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #878: recall-opener fusion 修正

`そうだ牛乳買わなきゃ`/`そういやX`/`思い出したX` —— 想起 opener(話し手が今思い出した
ことを示す discourse opener、義務報告の最高頻度 casual path)が topic に融合し
write-ack lying。wrapper leading strip 拡張、surface verbatim。end-to-end で fusion
修正後の write が natural query・listing query 双方から到達可能なことを確認。

event suite 1483 bool keys false 0(game878 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

backlog 追加: `買うんだった` recall-realization form(honest-None、意味は recall であり
新規義務ではない——design 判断要)、cancel form 内の adjunct(`牛乳なんかいらなくなった`
は substring match 不発で cancel miss——honest-None だが user は cancel したつもりに
なる risk あり)、`危ないX` opener、並列 object の multi-index(設計級)。

## 2026-12-16 #877: he-particle desire/nakya + ヤバい intensifier

`沖縄へ行きたい`/`歯医者へ行かなきゃ` —— particle alternation に へ が無く honest-None
(に は通るのに同じ目的地 marker の へ が落ちる asymmetric coverage)。alternation 拡張、
surface verbatim。`ヤバいX買わなきゃ`/`やばX行きたい` は intensifier fusion corruption
—— leading strip 拡張。

event suite 1482 bool keys false 0(game877 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

副次発見(次号): recall-opener fusion——`そうだX`/`そういやX`/`思い出したX` が全て
topic fusion corruption(高頻度 opener)。purpose-compound `牛乳買いに行った` は `花見に
行った` と同型で noun/stem boundary が人間でも ambiguous——truthfulness-first で
strip せず honest limitation として documented。

## 2026-12-16 #876: focus-particle + temporal-adverb fusion 修正

`牛乳ぐらい買わなきゃ`/`Xこそ`/`Xすら`/`Xさえ`/`Xしか`/`あとでX`/`今度X` —— focus
particle と temporal adjunct が topic に融合し write-ack lying。wrapper strip 拡張
( trailing: くらい/ぐらい/こそ/すら/さえ/しか、leading: あとで/今度)、surface verbatim。
ぐらい quantity-approximation pin 群は無退行( trailing strip は canonical-containment
check 付きで noun-topic にのみ発火)。

event suite 1481 bool keys false 0(game876 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

backlog 追加: purpose-compound(`牛乳買いに行った`→topic `牛乳買い`)は compound noun
boundary の設計級、`なんか食べたい` objectless stem fragment、`すっかり忘れた` nonsense
canonical、`ヤバい` intensifier、へ-particle desire/nakya gap、`買うんだった` recall form。

## 2026-12-16 #875: trailing suffix-particle fusion 修正

`沖縄なんか行きたい`/`牛乳ばっかり買わなきゃ`/`Xなんて`/`Xなど` —— diminisher/limitative
接尾 particle が topic に融合(`沖縄なんか`/`牛乳ばっかり`)し desire/obligation/negative
全 frame で write-ack lying。#874 の wrapper trailing strip に拡張追加(ばっかり>ばっか
の longest-first)、surface verbatim、index key のみ净化。

event suite 1480 bool keys false 0(game875 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

副次発見(次号 batch): focus particle(くらい/ぐらい/こそ/すら/さえ/しか)も同じ fusion、
temporal adverb `あとでX`/`今度X` も leading fusion(`あとで牛乳` topic)。
`なんか食べたい` は objectless で stem fragment topic `食べ` に corruption——guard 要検討。
`沖縄へ行きたい`(へ particle)は honest-None coverage gap。

## 2026-12-16 #874: emphasis-intensifier corruption 根治(index-strip 方式)

`めちゃ沖縄行きたい`/`ぜひ`/`すっごい`/leading `絶対`/mid-position `沖縄マジ行きたい`/
`昨日ほんと映画見た` —— 強調・程度副詞が frame-internal strip の届かない全 position で
topic に融合し write-ack lying corruption(`めちゃ沖縄`/`ほんと牛乳`/`ほんと映画`)。
**初回実装は normalization global strip で degree-adverb pin 2件を退行**——`すごく疲れた`
等の degree adverb は canonical surface に preserve するのが意図的設計(程度は event の
semantic content)であり、echo pin `絶対石灯籠買わなきゃ。` も surface verbatim を期待。
battery が検出し方針転換: wrapper post-process で index key のみ strip、surface は
verbatim 保持——#867 i-adjective strip と同じ pattern で全 frame に一度に効く。
mid-position 末尾融合(`沖縄マジ`/`沖縄ほんと`)も trailing strip で対応。bare すごい は
evaluative adjective なので対象外。

event suite 1479 bool keys false 0(game874 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

副次発見(次号): trailing なんか fusion(`沖縄なんか行きたい`→topic `沖縄なんか`)。
bare future wo-drop/ni-drop(`明日牛乳買う`/`週末実家帰る`)は movement/wo-marked だけが
開通している asymmetric gap——設計級として backlog。

## 2026-12-16 #873: nakucha collapse + nacchatta loss 拡張

`歯医者行かなくちゃ`/`行かなくっちゃ` —— なきゃと同じ義務 morpheme(双方 なくてはならない
の contraction)だが全て honest-None。#870 と同じ collapse 方式で sentence-final
`なくっ?ちゃ`→`なきゃ` に正規化——scan 一貫性を propagation なしで確保、surface は
正規形に統一。`なくなっちゃった` は loss form の てしまった contraction( regret nuance、
nuance-loss no inversion)——3つの loss cancel(desire/obligation/iranai)を拡張。
corruption guard は影響なし(`なっちゃった` は がなくなった にマッチしない構造)。

event suite 1478 bool keys false 0(game873 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

副次発見(次号): 強調副詞の大規模 corruption クラス——`めちゃX行きたい`/`すっごい`/
`ぜひ`/`ほんと`/`絶対`(leading)/mid-position `Xほんと行きたい` が全て write-ack lying
corruption。normalization global strip で修正へ。

## 2026-12-16 #872: iranai loss cancel(`Xいらなくなった`)

`もう牛乳いらなくなった` —— "no longer need X" が disappearance frame に喰われ nonsense
topic `牛乳いら`+canonical `牛乳いらがなくなった` に corruption(write-ack lying)。cancel
は desire/obligation 両 surface をまたぐ(いらない は wish type agnostic)、exactly-one
gate。memory 無き write path は fragment guard(いら stem 追加)で honest-None 化。
net-zero fixture(game872)。

event suite 1477 bool keys false 0(game872 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #871: global final-particle strip(よね epistemic guard 付き)

`まだ映画見てないよ` が topic `まだ映画` に corruption(write-ack lying)——trailing よ
が negative frame の surface-match を阻害し、lesser frame が まだ を残したまま capture。
また desire/obligation は `たいよ` は通り `たいね` が落ちる inconsistent coverage だった。
よ/ね/わ/ぞ/ぜ/の を normalization で global strip(past frame は元々内部で落としていた
ので behavior 不変、negative/desire/obligation が修正される)。繰り返し適用で `見たのね`
も完全 collapse。**初回実装は `昨日パリに行ったよね` write-block pin を破壊**——よね は
確認質問(tag question)で declarative ではなく、strip すると質問から memory を捏造する
inversion class。よね guard で両立。`んだよね` も同意要求の気配があるため strip 対象から
除外(保守側 honest-None)。`行くな` prohibition 保護のため な は global strip しない。

event suite 1476 bool keys false 0(game871 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

副次発見(次号): `牛乳いらなくなった` が topic `牛乳いら`+canonical `牛乳いらがなくなった`
nonsense に corruption——いらない loss form の cancel 未実装+fragment guard 漏れ。

## 2026-12-16 #870: explanatory/final particle normalization

`沖縄行きたいんだ`/`牛乳買わなきゃいけない`/`牛乳買わなきゃな` —— casual majority register
が全て honest-None。normalization 層で collapse: `なきゃいけない`→`なきゃ`(同一義務
morpheme+強調、scan は surface ending に key するので collapse が propagation 不要の
一貫性を保つ)、trailing んだ/んです/んだけど/んだよね と なきゃ/ないと後の final な
を strip(いずれも discourse particle、nuance loss no inversion の documented contract)。
surface は正規形に統一され listing/cancel scan との整合が構造的に保たれる。

event suite 1475 bool keys false 0(game870 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

副次発見(次号): `まだ映画見てないよ` は trailing よ が frame match を阻害し topic
`まだ映画` に corruption(write-ack lying)——final particle strip の global 化で修正へ。

## 2026-12-16 #869: leading-の topic corruption 修正

`先週の洗濯まだしてない`/`昨日の宿題まだやってない` —— time word 消費後の attributive
linker の が object に糊付きし topic `の洗濯`/`の宿題` に corruption(natural query
から到達不能、write-ack lying class)。wrapper post-process で leading の を strip
(canonical-containment check 付き)。**初回実装は `のり` を破壊し suite が検出**——
「の で始まる有効な名詞は無い」は誤りで のり/のど/のれん は実在(特に のり は suite
pin 済みの高頻度語)。valid noun exception list で両立。全 query variant(`洗濯してない？`/
`まだ洗濯してない？`/`洗濯まだしてない？`)で echo 確認。

event suite 1474 bool keys false 0(game869 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #868: te-kara sequencing adjunct fusion 修正

`スーパー寄ってから帰らなきゃ`/`提灯見てから帰りたい` —— capture された object 全体が
sequencing adjunct clause で topic `スーパー寄ってから` に fusion する write-ack lying
class(past frame は `薬飲んでから寝た`→topic 寝 と正しく処理する経路があり desire/nakya
固有の穴)。adjunct は task の object ではあり得ないので stem topic fallback に落とす
(surface verbatim で truthfulness 保持、`帰らなきゃ？` で echo、listing にも載る)。

probe 並行発見(backlog): `先週の洗濯まだしてない`→topic `の洗濯` corruption(time+のX
pattern、の-leading topic は有効な日本語名詞でない——wrapper strip で次号対応)、
`たいんだ`/`たいんだけど`/`なきゃいけない`/`買わなきゃな` 等の explanatory-のだ/
final particle 系は全て honest-None(coverage 残件、高頻度 casual)。

event suite 1473 bool keys false 0(game868 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #867: i-adjective attributive key strip(past-object frame 根治)

#866 で発見した構造問題の根治: `昨日新しい靴買った` は ack するのに `靴買った？` が
honest fallback——yes/no oracle が index key で query を segment するため、query に
adjective を含まない限り memory は不可視だった(write-ack lying class)。retrieval 側には
recall path 限定の suffix-matching が既存だったが、全 query path に効く write-side key
strip を選択: parse wrapper の post-process で topic から leading i-adjective を剥がす
(canonical は full object 保持——の-phrase head indexing と同じ設計 shape)。
canonical-containment check で真の attributive use に限定。query 側も同じ wrapper を
通るため対称性は自動的。`新しい靴買った？`/`靴買った？` 両方で full surface echo。

movement に-frame 等の他 object 系 frame にも wrapper 経由で自動適用。suite+battery
無退行は central post-process の安全性を裏付け。残 fusion 観測(次号): `XてからYなきゃ`
adjunct(topic `スーパー寄ってから`)、past frame の てから は一部正しく処理済み
(`薬飲んでから寝た`→topic 寝)で desire/nakya 固有の穴。

event suite 1472 bool keys false 0(game867 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #866: companion/attributive fusion 修正(desire/nakya)

desire/nakya object capture が全 pre-object adjunct の fusion bucket だった systematic
write-ack lying class: `友達と沖縄行きたい`→topic `友達と沖縄`、`新しい靴買いたい`→topic
`新しい靴`、`一人で映画見たい`→topic `一人で映画` —— 全て自然 query から到達不能なのに
write は ack。companion enum(友達/家族/みんな/一人/親族/同僚…)+i-adjective enum(新しい/
古い/小さい/大きい/美味しい…)strip を両 frame に追加。連鎖 adjunct(`友達と新しい靴`)
も正しく剥がれる。objectless+companion(`友達と行きたい`)は stem fallback。

**同一 corruption が past-event object frame にも確認**(次号候補): `昨日新しい靴買った`
は ack するのに `靴買った？` が honest fallback——ただし past 側は retrieval layer に
modifier suffix-matching 設計が既存(recall path は開通)で、yes/no casual path との
不整合という構造。write-side key derivation を剥がすか retrieval を広げるかは設計判断
が必要で大きめ。`みんなでカラオケ行った`→topic `みんなでカラオケ` は oracle head
matching で開通している不整合も観測。

event suite 1471 bool keys false 0(game866 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #865: trailing-particle fusion 修正 + `まず` strip

`牛乳とか買わなきゃ`/`牛乳だけ買いたい`/`牛乳も買いたい` —— object charset が とか/だけ/も
を除外しないため suffix が topic に fusion(past-event frame は既に正しく strip 済みで
desire/nakya 固有の穴)。両 frame に trailing strip を追加し、sequencing adverb `まず`
も leading strip に。surface verbatim で nuance 保持。

chaos probe 並行発見(次号の大物): **desire/nakya object capture が全 pre-object adjunct
の fusion bucket**——companion(`友達とX`/`みんなでX`/`一人でX`/`家族とX`)と i-adjective
attributive(`新しいX`/`小さいX`/`美味しいX`)が全て topic fusion する systematic write-ack
lying class。 enumeration ベースの strip を次号で。他: `XてからYなきゃ` adjunct fusion、
`先週の洗濯まだしてない`→topic `の洗濯` corruption、畳ま lexicon gap、と-並列 object
(design-level 既知)。

event suite 1470 bool keys false 0(game865 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #864: colloquial intensifier fusion 修正

`超沖縄行きたい`/`めっちゃ牛乳買わなきゃ` —— 口語 intensifier が strip 無しで topic `超沖縄`/
`めっちゃ牛乳` に fusion する write-ack lying class。desire/nakya 両 frame の adverb strip
に追加。`マジで`/`マジ` は upstream strip 済み(surface 自体が rewrite される——nuance
loss の documented contract 内)、`ほんとに` は に で object capture が止まり honest-None
(安全側)。surface verbatim で truthfulness 保持。

chaos probe 並行発見(次号): **trailing-particle fusion**——`牛乳とか買わなきゃ`/`牛乳だけ
買いたい`/`牛乳も買いたい` が topic `牛乳とか`/`牛乳だけ`/`牛乳も` に fusion(past event
frame は正しく strip 済みで desire/nakya 固有の穴)。`まず` sequencing adverb も同型。
`今日中に`/`今週中に` deadline は honest-None(coverage 残件)。

event suite 1469 bool keys false 0(game864 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #863: obligation loss(`X買わなくなった`)根治

desire loss(#861)と parallel の三重 broken: (1)disappearance frame が `牛乳買わがなくなった`
nonsense canonical+topic `牛乳買わ` に corrupt、(2)cancel 不発、(3)stale obligation echo 継続。
obloss cancel(nakya negative stems、opener 対応、obligation surface のみ exactly-one gate)+
negative-stem fragment guard(食べ/寝/起き/し family は noun-final 可能性で guard 対象外——
no-memory 時の residual corruption あり得るが rare pathological input、documented)。
interaction 検証: 同 verb 2件の obligation 存在下でも object match は exactly-one を保ち
他方を温存(卵/牛乳、寿司/パスタ)、legit disappearance(`メモがなくなった`)無影響。

chaos probe 並行発見(次号): **`超沖縄行きたい`/`めっちゃ沖縄行きたい`→topic `超沖縄`/
`めっちゃ沖縄` fusion corruption**——colloquial intensifier が strip 無し。`マジで`/`マジ`
は upstream strip 済み、`ほんとに` は に で honest-None(安全側)。

event suite 1468 bool keys false 0(game863 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #862: desire stem-specific/obligation listing query 開通

`食べたいものある？`/`行きたいところある？` は generic inventory(`やりたいことある？`)が
開通済みでも stem-specific 形——会話ではより自然——は plan-listing denial `その予定は
覚えていません` に落ち、matching wish が memory にあっても misleading denial だった。
`やることある？`/`やらなきゃいけないことある？` 等の obligation inventory も nakya
surface を scan する経路が皆無で dead-end。両方を unknown_reply fallback chain に追加
(all_desire_items 既存 infrastructure 再利用、obligation は同形 scan を新設)。
empty case は noun 一致の honest 形(`行きたいところはまだ覚えていません`)。
over-answer 許容: `買わなきゃいけないものある？` は loose な総称用法が普通なので
全 obligation を返す(narrow 解釈は稀)。

fixture 事故の記録: python heredoc triple-quote 経由の編集で `.split("
")` の escape が
実 newline に崩壊し test file が構文破壊——suite json は stale で気付きにくい。fixture
code では chr(10) pattern を使う(memory_server.py と同じ)。compile() check を編集後に追加。

event suite 1467 bool keys false 0(game862 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #861: desire loss(`X行きたくなくなった`)三重 broken 根治

「行きたくなくなった」は desire 喪失の最も自然な形だが三重に broken だった:
(1)occurrence disappearance frame が `沖縄行きたくがなくなった` nonsense canonical+topic
`沖縄行きたく` に corrupt、(2)cancel が効かず、(3)stale desire が echo し続ける。
parse_event_cancellation に loss_cancel を追加(opener 対応、desire surface のみ
exactly-one gate——obligation は `たい` で終わらないので混ざらない)し、cancel が届かない
形(no candidate/bare objectless `行きたくなくなった`)は write-side の たく-fragment
guard で honest-None 化。`メモがなくなった` 等の legit disappearance は無影響を pin で固定。

chaos probe 並行発見(backlog): obligation listing query(`やることある？`/`買わなきゃ
いけないものある？`)が obligation 存在下で到達不能、desire stem-specific listing
(`食べたいものある？`)——`やりたいことある？` generic は既存開通済みで infrastructure
(all_desire_items)はある。次号で両方対応予定。

event suite 1466 bool keys false 0(game861 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #860: obligation emphasis-adverb fusion 修正

nakya frame に desire frame(#853/#855/#856)の adverb strip 相当が無く、`絶対牛乳買わなきゃ`
が topic `絶対牛乳` に fusion する write-ack lying class(自分の verbatim query `牛乳買わなきゃ？`
から到達不能なのに write は ack)。emphasis/manner adverb strip を追加(絶対に/絶対/本当に/必ず
+ desire と同じ manner/opening 群)。副次効果: `早く寝なきゃ` は従来 起き/寝 guard で honest-None
だったが、strip で object が消えるため guard を通り topic 寝+verbatim surface で正しく保存
されるように。`絶対にX` の に-attach 形は object charset が に を含められない構造制約で
honest-None 維持(安全側)。surface は常に verbatim で truthfulness 保持。

event suite 1465 bool keys false 0(game860 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #859: deadline obligation(`明日までにXなきゃ`)開通 + までfusion corruption 修正

`明日までにレポート出さなきゃ` は honest fallback、`明日まで数珠返さなきゃ` は worse——
deadline marker `まで` が object capture に呑まれ topic `まで数珠` の non-word fusion
corruption(write-ack lying class: 自分の verbatim query から到達不能)。nakya/desire 両
frame の time group が `(?:までに|まで)?` を consume するように修正。surface verbatim
保持、deadline は時間推論には未使用(9999 sort のまま——deadline-aware sort は設計級)。
1回目の battery は evalenv.sh 未 source で CHECKPOINT が width96 fallback し scaling
失敗——手順ミスで再実行、正環境では全 green。

chaos probe の並行発見(backlog 記録、次号対応):
- nakya frame に adverb strip 無し——`絶対牛乳買わなきゃ`→topic `絶対牛乳` fusion(#853 desire と同型)
- **`X行きたくなくなった` 三重 broken**——なくなった frame が `沖縄行きたくがなくなった`
  garbage canonical+topic `沖縄行きたく` に corrupt、cancel 効かず stale desire echo 継続
- **`食べたいものある？`→`その予定は覚えていません`**——desire 存在下で misleading denial
- `温泉行くのはやめた`/bare `やっぱり行きたくない` desire cancel 未到達(coverage)
- past desire `行きたかった`(honest-None=安全側)

event suite 1464 bool keys false 0(game859 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #858: obligation release cancel(`やっぱりXなくていい`)

obligation lifecycle gap の1つを閉鎖。`やっぱり牛乳買わなくていい`/`もう歯医者行かなくていい`
は明示的な release 語彙で、発話された時点で obligation memory は stale——しかし従来は
honest fallback で memory が残り `牛乳買わなきゃ？` に echo し続けた。negative stem を
nakya write frame に揃えた cancel frame を追加し、候補は obligation surface(なきゃ/ないと
終わり)のみの exactly-one-candidate gate で削除。desire は release されない(確認済み:
`沖縄行かなくていい` は honest fallback で `沖縄行きたい` 温存——conservative 正しい)。
fixture は release で memory が net-zero になる self-cleaning 設計。

残件backlog: completion supersede(`卵買った` で `卵買わなきゃ` が閉じない——ambiguity
ある inference で設計級)、`Xっとかなきゃ` contraction(casual 高頻度、godan te-oku 縮約の
形態素解析が必要)、**`明日までレポート出さなきゃ`→topic `までレポート` fusion corruption**
(deadline まで/までに が time group に無い——#859で対応)。

event suite 1463 bool keys false 0(game858 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #857: obligation yes/no query reachability(`牛乳買わなきゃ？`)+cap-robust pin 修正

chaos probe 発見。#852 desire と同じ write-ack lying class が obligation にも存在:nakya frame は
pending task を verbatim index するがその verbatim query `牛乳買わなきゃ？` を受ける query shape
が無く `牛乳買わなきゃについてはまだ知りません` の denial を返していた。同じ reparse+echo 設計
(query body を write frame に reparse し topic の obligation surface のみ echo)で開通。

副次修正: game857 fixture 追加で `all_plan_order_ok` が無退行に false 化——原因は fixture の
cumulative memory 増加が MAX_EVENTS_PER_RESPONSE cap を発動し answer が tail-slice 化して
40/41日後 entry が本文から落ちることで、ordering 自体は正しかった(timeless obligation は
9999 sort で tail を埋める——test fixture line 1399 の警告 comment 通りの既知制約)。pin を
answer 文字列から `all_future_plan_items()` rows 直接検証に変更——cap 非依存で ordering
semantics を直接検証するより本質的な pin に恒久修正。

残件backlog(obligation lifecycle、全て probe 確認済み): completion supersede 無し
(`卵買った` 後も `卵買わなきゃ` が残り stale echo)、release cancel `Xなくていい` 未対応、
`宿題やめた` が obligation cancel として効かず event 化。multi-clause correction
`いや、逃してない、ギリギリ間に合った` は compound で設計級。

event suite 1462 bool keys false 0(game857 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #856: desire coverage batch(が-marked object+godan stem lexicon+frequency fusion)

chaos probe 発見3件の一括修正:

1. **が-marked desire `寿司が食べたい`** — desire の object marker として が はむしろ正規形で
   超高頻度なのに particle alternation が を/に のみで全落ちだった。write/cancel 両 frame に が
   追加。agent-が(`母が行きたい`)は verbatim surface が truthful を保つので受容(第一人称
   self-log では object-が が支配的)。
2. **godan stem lexicon 拡張** — 走り/書き/作り/乗り/泊まり/撮り/歌い。suru-noun は bare し
   stem 経由で既に開通済みと確認(`練習したい`→topic 練習)。
3. **frequency-word fusion corruption** — `毎朝走りたい` が EVENT_TIME_PATTERN 非対象の
   frequency 語を object capture で食い topic `毎朝` に。時間表現は wish の topic 足り得ず
   自然 query 到達不能——adverb/opener と同じ strip 構造で修正。

event suite 1461 bool keys false 0(game856 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #855: desire opener fusion corruption 修正(`やっぱり温泉行きたい`→topic `やっぱり温泉`)

chaos probe 発見。cancel path は upstream で reconsideration opener(やっぱり/やっぱ/やはり)を
strip するが positive desire write frame は strip せず、reconsideration 後の restated wish が
non-word key `やっぱり温泉` に index され verbatim query からも到達不能だった。#853 の
adverb strip と同じ構造で opener strip を追加。surface verbatim 保持で echo truthful
(`簪買いたい？`→`やっぱり簪買いたい。`)。なお probe で `温泉行きたくない` が memory を
消す挙動を疑ったが、あれは desire retraction cancel frame の意図的設計(negative wish は
pending wish 自体の取消)と確認——ack/delete ともに正しい。

残件backlog: contrastive correction `やっぱり沖縄じゃなくて北海道に行きたい` で旧 desire が
残り両方 echo される——inline contrastive strip の comment 明記通り全 event 共通の設計級
supersede gap(desire 固有ではない)。`寿司が食べたい` が-marked desire と走り/書き等の
stem lexicon 不足は #856 で対応。

event suite 1460 bool keys false 0(game855 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #854: casual-query manner adjunct strip(`映画一人で見た？` garbage topic+misleading denial 二重 broken)

user-listed backlog の大物。`映画一人で見た？` が objectless write reparse で adjunct を
segment できず verb-fragment topic `見` を抽出し `見の経験はまだ覚えていません` の
garbage denial+misleading を返していた——memory `映画を友達と渋谷で見た` 存在下で。
positive/negative 両 casual query preprocessing に manner adjunct strip
([数]人で/みんなで/みんなと/家族で/一人っきりで/独りで)を追加し、query を既知 good の
plain form に収束させる。echo は companion surface を保持するので strip で情報は失れない
(question-word/hedge strip と同じ documented design)。mid(`映画一人で見た？`)・
leading(`一人で映画見た？`)・を-form(`映画を一人で見た？`——adjunct mismatch で
honest fallback だったのも strip で matcher 通過)・negative(`掃除一人でしてない？`)
全形で truthful echo に。残りの bare-verb objectless(`一人で見た？`——topic 無し query)は
stem-query 設計級 backlog のまま。

event suite 1459 bool keys false 0(game854 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #853: desire manner-adverb fusion corruption 修正(`早く寝たい`→topic `早く`)

desire frame の object capture が leading manner adverb を呑み込み、`早く寝たい`→topic `早く`、
`ゆっくり食べたい`→topic `ゆっくり` の non-word index key になっていた corruption——どの自然な
query(`寝たい？`)からも到達不能な死んだ記憶。adverb strip(ちゃんと/しっかり/ゆっくり/たくさん/
いっぱい/早く/速く/もっと/ずっと/よく)で object から除去し、空になれば stem を topic に。
verbatim surface は保持されるので echo は truthful(`泳ぎたい？`→`早く泳ぎたい。`)。
adverb 残留 vs strip の非対称性: adverb 入り topic は非単語で必ず到達不能、strip は正しいか
わずかにずれるだけなので strip が strictly better。

event suite 1458 bool keys false 0(game853 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-16 #852: desire yes/no query reachability(`沖縄行きたい？`)+ date-dependent fixture 2件修正

desire write(`沖縄行きたい`)は object/stem topic で verbatim index されるが、その verbatim
query 形であるはずの `沖縄行きたい？` を受け付ける query shape が存在せず、記憶が自分自身の
verbatim query からすら到達不能だった——write は ack するのに読めない write-ack lying class。
unknown_reply fallback chain に desire yes/no query 分岐を追加: query body(`?`除去)を
write frame に reparse して同一 topic 導出を再利用し、topic の desire surface(たい終わり)のみ
verbatim echo。非 desire event は混ぜない(無関係な過去 event で wish query に答えると misleading)。
echo は `沖縄行きたい。` truthful、未記憶の `金平糖買いたい？` は honest fallback。

副次修正2件(どちらも #852 の regression ではなく日付跨ぎで発現した pre-existing fixture 問題、
clean main で再現確認済み):

1. game729b date-dependent pin——bare-N日 month inference は future 方向(`day >= today`→今月、
   否则来月)なのに pin が `12月15日`/`12月29日` 固定で、12/16 に日付が跨いだ瞬間に false 化。
   システム動作は正しい(fixture が日付依存で壊れた)ので期待値を動的計算に修正。
2. weekmonth certificate month pins——`先月証明書を書いた？` は範囲外 memory のみ存在時に
   #847 以降 honest generic fallback を返すのが truthful なのに、pin が #847 が意図的に除去した
   misleading denial(`証明書の経験はまだ覚えていません`——memory は存在する)を期待していた。
   pin 正当更新: honest 形(覚えていません系 or generic fallback)を受け入れ write echo は拒否。
   将来の scoped denial 実装とも両立する形。なお weekmonth fixture は他にも曜日依存の
   `3日前` pin を含み date-fragile——抜本的な動的化は backlog。

event suite 1457 bool keys false 0(game852 追加)、correction false 0、count false 0、
realworld FAIL 0、crowding 20/20+7/7、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-15 #851: connection negative completion(`まだWi-Fi繋がってない`/`ネット繋がってない`)

接続トラブルは家庭 self-log の最高頻度カテゴリだが、positive `繋がった` と negative-positive
map 項目(`繋がらなかった`→`繋がった`、game590 由来)が既存なのに occurrence frame の
verb alternation だけ te-negative 形を持たず write が全て honest-None だった。alternation
に `繋がってない|繋がっていない` を追加するだけで write/query/cross-polarity echo が generic
mechanism で完通(`Wi-Fi繋がった？`→`Wi-Fiが繋がってない。` truthful echo)。

残件backlog: bare correction `いや、繋がった` は static piece(strip/match/parse)は全て
検証済みなのに discourse target scan が拾わず fire しない——dynamic scan 級の問題。
また `映画一人で見た？` 型の mid-adjunct casual query が topic `見`(動詞 fragment)を
抽出し `見の経験はまだ覚えていません` の garbage denial+misleading 二重 broken——
query parser の設計級問題として記録。mixed-polarity memory(negative+positive 併存)の
echo は両方 verbatim で truthful だが supersede semantics は従来の設計級 backlog。

event suite 1456 bool keys false 0、correction false 0、count false 0、realworld FAIL 0、
crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。
## 2026-12-15 #850: composite frame leading place extraction(`ATMでお金引き出した` place fusion corruption)

backlog probe で発見: `ATMでお金引き出した`/`コンビニでお金引き出した` が topic
`ATMでお金` に place を融合し canonical `ATMでお金を引き出した`(ATM-money の nonsense)
になっていた。composite verb frame(引き出す/こぼす/返品/読み返す/間違える/忘れる系)には
place group が無く、wo-drop object frame・occurrence frame は既に extraction 済みだった
のに composite だけ残っていた構造的欠落。を-marked `ATMでお金を引き出した` は object
frame が正しく処理するため wo-drop casual 形だけが corrupt だった。

修正: occurrence frame と同じ post-extraction——topic 先頭の `Xで` を place として剥がし
canonical `topicをplaceでverb` へ。place-less 入力無影響、canonical は adjunct を verbatim
保持するので echo は truthful。

event suite 1455 bool keys false 0、correction false 0、count false 0、realworld FAIL 0、
crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。
## 2026-12-15 #849: comma-less opener fusion corruption 修正(`いや映画見た`→topic `いや映画`)

#848 の scope 調査中に発見: comma 無しの `いや映画見た`/`うそ映画見た` が opener を object に
融合し topic `いや映画`・canonical `いや映画を見た` の nonsense memory になっていた
(echo がユーザーの発話を偽る corruption)。is_correction は comma 無しでも True を返すのに
write path の original-parse が先に成功するため fusion が store されていた。

修正: canonical_event_topic guard——`いや|うそ|うっそ|嘘` で始まる topic を reject
(これらの interjection で始まる名詞は存在しない)。reject により correction-prefix
fallback path が opener を strip して正しく parse(`映画を見た`)。**`違う` は意図的に除外**——
`違う映画を見た` の 違う は実形容詞で fused topic は truthful。巻き添えで `嘘をついた`
(content use)が reject されたのは battery ではなく suite の game830 pin が検出——
topic 完全一致は除外して修正。crowded memory では discourse-adjacent correction scan が
comma-less input を dynamic capture し得る(comma あり bare correction と同じ interaction
クラス——設計級 backlog)。isolated end-to-end は probe で検証済み。

event suite 1454 bool keys false 0、correction false 0、count false 0、realworld FAIL 0、
crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。
## 2026-12-15 #848: inverted-ack lying class 根治——correction opener 付き write が store するのに failure ack を返していた構造

chaos probe(work シナリオ)で発見: `いや、ちょっと怒られた` が honest fallback
(`すみません…答えられません`)を返しながら memory には `怒られた` が store されていた。
ユーザーは「記録されていない」と信じるが後の query では echo される——ack と memory の
不整合は inverted-ack lying class。scope は広い: `いや、映画見た`/`違う、X`/`うそ、X`/
`やっぱり、X` 等 correction opener(CORRECTION_PREFIX_RE)付きの positive write 全般。

机制: store は positive-correction fallback path(#624)が strip 後の content を parse して
実行するが、ack/fallback を決める2つの gate(inverted-fallback 判定と ack_intent)は
prefix 付きの original content を test するため parse 失敗→「未知の input」と误判。
結果として memory は書かれるのに response は failure fallback になっていた。

修正: positive_correction_fallback_write helper 化——store path と両 gate が同一の
認識を共有。negative-form remainder(`いや、行ってない`)は correction pipeline の管轄で
従来通り(target 無しなら fallback+非store で一貫)、parse 不能 input も fallback+非store で
一貫。実際に correction target がある input は pipeline が先に処理するため無影響。

event suite 1453 bool keys false 0、correction false 0、count false 0、realworld FAIL 0、
crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。
## 2026-12-15 #847: filtered-to-empty misleading denial の根治(verb/time/subject filter で候補が空になった時の過大 denial)

chaos probe(health シナリオ)で発見: `昨日熱が出た` が記憶にある状態で `熱下がった？` と
聞くと `熱の経験はまだ覚えていません` と返していた。index に 熱 の記憶は存在するのに
verb mismatch(出た≠下がった)で filter が候補を空にし、denial message が「その topic の
記憶が全く無い」と偽っていた——misleading denial の構造的クラス。同じ構造が time-mismatch
(`126日前に送った？` で記憶は125日前)、subject-mismatch(`彼の旅行の経験は？`)、
polarity filter(existence correction 後)でも発火していた。

修正: filter 開始前に index hit の有無を記録し、filtered-to-empty の時は topic 固有の
denial を出さず honest fallback(「上手く答えられません」)へ。真に index が空の場合のみ
従来の denial message。denial は「記憶が全く無い」場合に限り真であり、filter で消えた
場合は常に過大主張だったため、fallback は全ケースで真理性が同等以上(情報量は減るが
偽りは無くなる——truthfulness-first の原則通り)。

pin 12件を正当更新(#660/#845 と同じパターン——corruption-era pin が旧 misleading 挙動を
固定していた): casual_action/woless read、time_wrong 系4件、missing_subject_topic、
game733 wrongday、game815 polarity 2件、game820 frame_today、negative_cross_time_mismatch。
いずれも index 内に記憶が存在するのに「経験はまだ覚えていません」と偽っていたケース。
理想的には scoped denial(`読んだ経験は無い`)や actual-date echo が望ましいが設計級——
backlog に記録。

event suite 1452 bool keys false 0、correction false 0、count false 0、realworld FAIL 0、
crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。
## 2026-12-15 #846: objectless payment 払い開通(高頻度 self-log 動詞の欠落)

`払った`/`現金で払った`/`コンビニで払った` が全て honest-None だった——支払いは最高頻度の
self-log 動詞の一つだが OBJECTLESS_ACTIVITY_VERBS に未登録だった。object-explicit 形
(`千円払った`/`電気代払った`)は dedicated parse が別に存在しており、objectless 側だけが
抜けていた。実装: OBJECTLESS_ACTIVITY_VERBS に `払い` 登録(past/polite/plain/negative 6形)。
means/place adjunct(`現金で`/`カードで`/`PayPayで`/`コンビニで`)は買い/食べと同じ機構で
自動的に preserve されることを確認。te-negative は stem→te テーブル
EVENT_INTRANSITIVE_TENEGATIVE_TE に `払い: 払って` が必要で、`払ってない`/`まだ払ってない`
(negative completion)まで開通。`払わなかった`→None は objectless 動詞全体の design
(`買わなかった`/`食べなかった` も同様)で一致。event suite 1451 bool keys false 0、
correction false 0、count false 0、realworld FAIL 0、crowding FAIL 0、weekmonth false 0、
reliability ALL PASSED、scaling 49/49。
## 2026-12-15 #845: leading また strip + duration-adverb topic guard

adverb fuzz で発見した corruption 2件: (1)**leading また が strip されず topic 融合**——`また買った`→`またを買った` nonsense。lead-adverb strip に追加(またたび/またぎ noun prefix は lookahead guard)——repetition nuance は落ちるが core event は真実保持(もう一度/初めて と同じ design)。mid-position `昨日また映画を見た` も正 parse 可能になったため corruption 時代の reject pin を正当更新(#660 と同じ pin 更新パターン)。(2)**duration+adverb の movement destination 融合**——`10分早く着いた`→canonical `10分早くに着いた` nonsense+garbage index。canonical_event_topic で duration expression を reject(honest-None)——duration は place たりえない。legit duration usage(`30分歩いた`/`3時間寝た`)と movement(`東京着いた`)は無影響。検証: event suite 1450 bool keys false 0(+2)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。write-side corruption の probe 収穫は逓減——query 到達性は compound/passive 全開通を確認。次候補: payment means-adjunct(`現金で払った` honest-None gap、高頻度)、`電話出た`/`出られなかった`。

## 2026-12-15 #844: passive/occurrence lexicon batch + 霜降りた corruption

lexicon 級の残件を一括: (1)**`霜降りた` corruption**——weather frame が 降った/降りました を持つが casual 降りた が無く drop-wo で impossible transitive `霜を降りた` に corrupt していた——weather verb list に 降りた 追加で occurrence 正開通。(2)**object-passive theft report**——`財布盗まれた`/`自転車盗まれた` を occurrence frame に追加(発送された/返金された の先例)——`財布が盗まれた` canonical で正開通。(3)experiencer passive 追加(からかわれた/ばかにされた/笑われた/盗まれた bare+`友達にからかわれた` agentful)。(4)nature occurrence 追加(日が暮れた/日が昇った/雪解けた/川凍った/星見えた)。検証: event suite 1448 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。次候補(probe 発見済み corruption): `また買い忘れた`→`またを買い忘れた` nonsense、`10分早く着いた`→topic 融合+`10分早くに着いた` nonsense。`霜が降りた` particle-marked は honest-None(非 corruption、weather frame に particle group 無し——backlog)。

## 2026-12-15 #843: X-出す outburst compounds + suru-frame subject-steal guard

最後の大きな compound corruption class: 出した は登録頻度の高い simple transitive のため outburst compound が **語順 inversion つきで corrupt**——`急に泣き出した`→`泣きを急に出した` nonsense、`子供が泣き出した`→`泣きを子供が出した`(particle-marked subject ですら corrupt——始める batch より深刻)。intransitive 登録(泣き/笑い/降り/怒り/吠え/動き/走り+出した、咲き/散り+始めた)で objectless/particle-marked subject 正開通(`子供が泣き出した`→topic `泣き` canonical 保持)。調査で **suru frame にも subject-steal が必要と判明**: particle-less subject input(`雨降り出した`)が suru topic `雨降り出`+`した` として canonical は真実保持だが index key が garbage になる stealth corruption——drop-wo と同じ suffix guard を suru にも追加し honest-None 化。legit suru(`掃除した`/`練習した`)と object form(`本取り出した`)は無影響。検証: event suite 1447 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。backlog: compound memory の correction(`いや、見間違えなかった` は honest-None——設計級)、passive lexicon 追加(盗まれた/からかわれた/ばかにされた/笑われた)、occurrence 追加(暮れた/昇った/解けた/凍った/見えた)、`霜降りた`→`霜を降りた` impossible transitive corruption。

## 2026-12-15 #842: X-始める/X-かけ inchoative compound batch + subject-steal guard

同じ stem-split corruption class の高頻度残件: `映画見始めた`→`映画見を始めた`、`本読みかけた`→`本読みをかけた` nonsense。transitive stems(見/読み/弾き/書き/食べ/飲み/話し/歌い/作り/使い+始める、言い/やり/食べ/読み/書き/飲み/作り+かけ)を3サイト登録で正開通。**intransitive stems(泣き/走り/働き/降り)は別機構が必要と判明**——wo-drop frame に登録すると subject input が不可能 canonical(`雨を降り始めた`)に corrupt するため、すぎ excess forms と同じ EVENT_INTRANSITIVE_ACTION_TOPICS 登録で objectless intransitive として正開通(`泣き始めた`→topic `泣き` canonical `泣き始めた`、particle-marked subject `子供が泣き始めた` も開通)。加えて **subject-steal guard** を drop-wo frame に追加: particle-less subject input(`雨降り始めた`/`子供泣き始めた`)を drop-wo が compound 内部で split する steal を、surface が登録 intransitive compound(始める/すぎ family)で終わり nonempty prefix を持つ場合に reject——honest-None 化。bare objectless(`見始めた`/`食べかけた`)は従来通り concatenation guard で honest-None。検証: event suite 1446 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。次候補: X-出す outburst(`笑い出した`→`笑いを出した`+語順 inversion)、咲き始め subject-steal、盗まれた passive gap。

## 2026-12-15 #841: X-間違える/逃す/直す compound batch + composite frame concatenation guard

probe で発見した stem-split corruption class: tail verb(間違えた/逃した/直した)が登録 simple action のため未登録 compound が不可能 canonical に corrupt——`見間違えた`→`見を間違えた`、`話聞き逃した`→`話聞きを逃した`、`布団干し直した`→`布団干しを直した`。間違える family10動詞(聞き/見/書き/言い/読み/飲み/押し/送り/取り/数え)+逃す2動詞(聞き/言い)+直す3動詞(干し/洗い/買い)を3サイト(DROP_WO_ACTIONS/COMPOSITE tuple/composite regex)に登録し object form を正開通(`人見間違えた`→`人を見間違えた`)。**composite frame にも exact concatenation guard を追加**——従来 family は tail が未登録 verb だったため bare objectless が composite に到達しなかったが、間違えた/逃した/直したは composite alternation に bare tail があるため lazy topic が stem+tail に backtrack しえた(`見`+`間違えた`)。guard で honest-None 化。legit simple verb(`道間違えた`/`宿題やり直した`)は無影響。検証: event suite 1445 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。副次確認: desire(`沖縄行きたい`)は plan/past query とも正しく denial で lying-class ではない——ただし write-ack に対し retrieval 不可の asymmetry あり(backlog)。次候補: X-始める/X-かけ inchoative compound(同 class、高頻度)。

## 2026-12-15 #840: daypart+まで complement corruption — honest rejection

probe で発見した corruption class: `朝まで起きてた`→canonical `今日まで起きてた` nonsense(bare-daypart conversion が complement の 朝/深夜/夕方/夜中/昼 を frame-setting と誤認して 今日 に変換——clock `3時まで` は正常だったため daypart 固有)。`夜中まで` は regex backtracking で 夜 だけ食われ `今日中まで` と二重に corrupt。修正は2段: (1)alternation を `夜(?!中)` にして backtracking 遮断、(2)daypart+まで を **explicit honest rejection** 化。date-bind による full coverage も検討したが write frame に daypart-complement group が無く( timeless 保存では stem-matching negative query 全てに noise echo が混入する別 corruption を suite が検出——intrans_negative_polite/negative_cross_intrans exact 退行)、frame 拡張は設計級と判断して安全側に倒した。frame-setting daypart(`朝起きてた`→`今日起きてた`)と clock complement(`3時まで起きてた`)は無変更。coverage 損失は backlog に明記。検証: event suite 1444 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-15 #839: X-損なう compound batch + になる-frame concatenation guard

fail-to-do compound 未登録で **になる frame が hijack** していた larger corruption class: `パン買い損なった`→topic `パン買い損`+`なった`→canonical `パン買い損になった` nonsense。買い/見/聞き/話し/かけ/取り/落とし/乗り/言い/書き/送り+損なった系11動詞と 焼きすぎ/沸かしすぎ/茹ですぎ(すぎ族の残り)を composite frame に登録し object form を正開通(`パンを買い損なった`)。bare objectless は drop-wo guard の対象外だったため **になる frame にも同じ exact concatenation guard を適用**——topic+verb が登録 action と一致すれば segmentation artifact として reject( legit `寒くなった`/`先生になった` は topic+なった が動詞形に一致しないため無影響——ゼロ偽陽性の構造)。query 安全性: exact-only echo、`チケット買った？` は truthful denial(買えていない)。検証: event suite 1443 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。副次発見: `朝まで起きてた`→`今日まで起きてた` nonsense(bare daypart conversion が まで complement を食う——#840 候補、clock `3時まで` は正常)。

## 2026-12-15 #838: X-忘れる compound batch

未登録の forget-to-do compound が stem+忘れた に分割され意味 inversion していた(`電気消し忘れた`→`電気消しを忘れた`——忘れそこなった行為が消しという物を忘れたに化ける)。消し/閉め/締め/かけ/止め/入れ/差し/切り/言い/書き/送り/払い/返し/置き+忘れた系を composite frame に登録(買い忘れ/出し忘れ/炊き忘れの既存パターンと同じ3サイト)。bare objectless は concatenation guard で honest-None。query 安全性確認済み: `パン買い忘れた` memory は `パン買った？` に echo しない(first-char match でも compound action は exact recall のみ)——denial は truthful(買えていない)。te-negative は稀なので登録しない(開くと suru-hijack 境界が複雑化)。検証: event suite 1442 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。次: X-損なう が `X損になった` nonsense 化する larger corruption class(#839)。

## 2026-12-15 #837: meal-noun object topicalization corruption 修正

`昼飯は食べた`/`夕飯はまだ食べてない` が objectless `食べた`/`食べてない` に corruption——meal-noun+は/に の frame strip(#808 meal-spend 対応で導入)が eat-verb でも無条件で noun を消去し、到達不能な objectless memory になっていた(`昼飯食べた？` が denial する user-visible breakage)。remainder が `食べ` で始まる場合は particle-drop rewrite(`昼飯は食べた`→`昼飯食べた` として object parse)に変更し、frame-setting(`昼飯はカレーを食べた`/`昼飯は納豆だった`)は従来通り strip。`昼飯は納豆だった` は変更前から honest-None(昼飯 copula 未対応——退行なし)。検証: event suite 1441 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。副次発見: X-忘れる compound 未登録 cluster(`消し忘れた`→`消しを忘れた` 意味 inversion)——#838 候補。

## 2026-12-15 #836: うっそ correction opener + correction ordering 根治

`うっそ、見てない`/`うっそー、見てない` が correction opener として受理されなかった gap——調査で2件の構造 bug を発見根治。(1)**correction ordering の silent corruption**: bare negative correction(`見てない`→normalize で`見なかった`)が timeless objectless scan を先に実行し、crowded memory 下で discourse 隣接の object event ではなく無関係の objectless stem-topic memory(`50日前見た`)を書き換えていた——ack は `はい` で corruption は invisible。bare_negative_correction(discourse target)を timeless scan より先に移動し、objectless scan は fallback に。(2)**is_correction gate の marker 不整合**: uso_gate が `嘘|うそ` のみで `うっそ` を弾いていた——correction opener の認識が prefix regex と不一致だった。`うっそー|うっそ` を longest-first で両方に追加。なお probe 過程で `ごめん嘘`/`うそうそ` は既に開通済みと判明(反復 strip+uso_gate 経由)——backlog 記載は誤りだった。検証: event suite 1440 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。cumulative suite が ordering bug を検出した実例(61日前 fixture が crowded 環境でのみ fail)。

## 2026-12-15 #835: 切らす lexical batch + te-chain 誤記訂正

`トイレットペーパー切らしてた` が topic `トイレットペーパー切ら` に融合する corruption——切らすが object lexicon に未登録だった。positive(切らした/切らしました)+te-table(切らして)+chain/progressive table(ACTIVITY_TE_ACTIONS)に登録し、simple past/progressive casual(切らしてた)/te-negative completion(まだ牛乳切らしてない)全開通。full-form progressive wo-drop(切らしていた)と present(切らしてる)は全動詞共通の honest-None boundary と確認し設計内。**#834 の誤記訂正**: backlog に corruption と記載した bare te-chain stem-topic(`買ってきた`→topic `買い`)は OBJECTLESS_ACTIVITY_VERBS の意図的設計(objectless transitive は object 不明のまま stem topic で記憶)と判明——corruption ではない。`間に合った` 裸が None なのも ni-target 不明の objectless 設計で正しい。chaos probe 副次発見(marginal、backlog): `乗り換え失敗した` の topic `乗り換え失敗` は verbatim 保持で実害薄、movement-lead chain(`スーパー寄って卵買った`)は未対応、`うっそ`/`ごめん嘘` correction variant 未開通(`嘘嘘`は反復 strip で開通済み)、bare progressive stem-split(`切らしてた`→topic `切ら`)は micro。検証: event suite 1439 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。

## 2026-12-15 #834: compound batch 3(transitive 繰り返す/抜く/見届ける系 + occurrence 仕上がる/出来上がる系)+ particle-internal bare correction 修正

transitive compound batch: 繰り返した/引き抜いた/やり抜いた/耐え抜いた/追い抜いた/書き抜いた/読み抜いた/見届けた/追い越した/振り返った + te-form を drop-wo/suru 両 frame に登録(#832 concatenation guard が裸入力を遮断)。occurrence frame に intransitive compound 登録: 立ち上がる/浮き上がる/舞い上がる/持ち上がる/駆け上がる/這い上がる/積み上がる/組み上がる/出来上がる/仕上がる/立ち直る/終わる系5動詞——tail verb(上がった/直った)より前に longest-first 手動配置し OCCURRENCE_COMPOUND_GUARD_SET で裸入力の再分割を遮断(`仕事仕上がった`→`仕事が仕上がった` 開通、`出来上がった` 裸は honest-None)。**bare correction の latent バグ修正**: gate regex の charset が が/に/を を除外するため verb-internal particle 複合動詞(`仕上がった`/`立ち上がった`/`間に合った`——`いや、間に合った` も従来全落ちの latent)が correction として受理されなかった。occurrence 登録済み compound の closed list で開通し `まだ仕事仕上がってない`→`いや、仕上がった`→`仕事が仕上がった。` loop 完通。検証: event suite 1438 bool keys false 0(+1)、correction 202/count 115 false 0、realworld/crowding FAIL 0、weekmonth false 0、reliability ALL PASSED、scaling 49/49。probe 副次発見(backlog): bare objectless te-chain は stem-as-topic garbage 化(`買ってきた`→topic `買い`/`見てきた`→topic `見`——object 付き `パン買ってきた` は正常)。`切らす` lexical gap。negative occurrence 内の place adjunct(`ネットで届いてない`)は correction の first-char action match を破壊する interaction。

## 2026-12-15 #833: compound batch 2(取り出す/差し入れる/受け渡す/換える/込む/上げる family)

#832 の probe 継続で残存 steal を全数洗い出し: tail が既登録の複合動詞は全て corrupt していた(財布取り出した→財布取りを出した、書類差し入れた→書類差しを入れた、荷物受け渡した→荷物受けを渡した、布切り取った→布切りを取った、等18動詞)。corruption class の残り(取り出す/吐き出す/運び出す/持ち出す/掘り出す/追い出す/貸し出す/差し入れる/取り入れる/受け渡す/引き渡す/打ち消す/切り取る/読み取る/聞き取る/書き取る/仕切り直す/塗り直す/取り戻す)と、tail 未登録で pure gain の coverage class(換える系9動詞——乗り換える/着替える/言い換える/入れ替える/切り替える/塗り替える/履き替える/張り替える/作り替える、込む系6動詞、上げる系4動詞+仕上げる+思いつく)を一括登録。te-negative も全対応。追いつくは ni-particle(`バスに追いつく`)のため意図的除外——object frame だと `を追いついた` impossible canonical になる。書類 fixture は cumulative-suite rule 違反(既存 fixture の plan memory と衝突)で1度 fail——membership 断言に修正。

validation: event suite 1437 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #832: compound-verb steal batch + concatenation guard

probe で systematic corruption cluster 発見: 連用形+tail 複合動詞(思い出す/やり直す/見直す/取り消す/受け取る/差し出す/受け入れる/切り捨てる/食べ残す 等)が wrong boundary で分割され nonsense object+verb memory に corrupt(`思い出した`→`思いを出した`——`思い`は名词として存在せず impossible)。tail 動詞(出した/直した/残した/入れた/消した/捨てた 等)が drop-wo list に登録されている限り production class で、compound 側の登録がなければ全て steal される構造。

修正は2層: (1)compound verb の登録——regex は longest-first sort 済みなので object 付き input(`宿題やり直した`/`座席取り消した`)は正しい segmentation が自動で勝つ。(2)bare objectless input(`思い出した`)は regex backtracking で tail action が steal し続けるため exact concatenation guard を drop-wo/suru 両 frame に追加——topic+action の連結が登録動詞と一致する=input 全体が objectless compound=object parse は segmentation artifact。構造上 false positive ゼロ(object 付き input の連結が動詞と一致することはない)。suru guard は compound-only set に限定——`練習した`/`変更してない` のような legit suru 名詞兼 object 動詞との衝突を回避(初回実装は `練習した` regression を起こし probe で検出)。composite frame(#810 系)の動詞も guard set に包含し bare `読み返した` 等を reject。

併せて開通: 乾かす/残す/壊すの positive+te-negative(suru-hijack 解消)、申し込む/届ける/履く/着るの object 開通、取り消し/受け取り/食べ残し loop。`思い出した` 等 bare objectless は honest-None(object 不明の episodic memory は保持しない設計と整合)。`電車乗ってない` は ni-particle 動詞で意図的除外継続。残件: 取り出す/差し入れる/受け渡す/切り取る 等の同クラス compound(#833 batch)、追いつく等 ni-particle compound。

validation: event suite 1436 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #831: te-negative table batch(入れて/断って/捨てて)

probe で negative-completion query の asymmetric coverage 発見: を-form `予約を入れてない？` は positive memory を truthful echo するのに wo-drop `予約入れてない？` は honest fallback——write 側も `まだ予約入れてない` が honest-None。positive(入れた/断った/捨てた)は全て parse 済みで te-form のみ欠けていた。table 追加で write/query/correction loop は generic mechanism で無改変開通(bare `いや、入れた` supersede 含む)。`乗って` は ni-particle 動詞(電車に乗る)のため意図的除外——drop-wo object frame に入れると `を乗ってない` impossible canonical になる。残件: 申し込む(positive 自体未対応——複合動詞登録が必要)。

validation: event suite 1435 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #830: うそ correction opener

probe で発見: `うそ、直した`/`嘘、直した` が correction にならず honest fallback——`いや、うそ、直した` は動くのに裸の `うそ、X` が全落ちする inconsistent coverage。根因は二段の interaction: leading interjection strip が先に `うそ、`を除去し、残った bare rest(`直した`)が CORRECTION_PREFIX_RE の marker 要件を満たさず correction pipeline を素通り。修正は marker 側への一本化: CORRECTION_PREFIX_RE に 嘘|うそ を追加し leading strip からは除去(mid-position filler strip `、嘘、`は維持——既に marker 済みの correction 内では noise)。`嘘ついた`/`嘘をついた` の content use は is_correction gate の lookahead で既に遮断済みで無影響。bare `嘘` delete(#635)と `えっと、嘘`(#636)は regress なし。副次開通: negative direction(`うそ、行ってない`——positive memory の negative correction)と chained polarity flip-flop(往復 correction chain 完動確認)。variants `うっそ`/`嘘嘘`/`ごめん嘘` は honest fallback のまま(marginal、backlog)。

validation: event suite 1434 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #829: compound verb 売り切れる corruption

probe で corruption 発見: `パン売り切れた` が lazy topic backtrack で `パン売りが切れた` nonsense canonical に corrupt(売り切れる は単一の複合動詞で、subject は商品)。#722 見つけると同じ複合動詞クラスの occurrence 版。verb list に 売り切れた/売り切れました/売り切れてない/売り切れていない を追加——lazy topic は最短一致なので正しい segmentation(パン+売り切れた)が常に勝ち、topic+売り segmentation は bare `売り切れた` のような subjectless input でのみ現れる。後者は guard(売り/品 suffix + bare 切れ verb——実在名詞組合せなし)で honest-None 化。`品切れた` も同クラス corruption だったため同じ guard で遮断。`息切れた`(息が切れた=valid)と `電球切れた`/`紐切れた` は影響なし。te-negative completion(`まだチケット売り切れてない`)も同時開通し query/correction loop 完通(bare `いや、売り切れた` で supersede)。

validation: event suite 1433 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #828: suru-hijack guard + occurrence batch 3

negative-state probe で latent corruption を発見: `ゴミ出してない`/`パソコン直してない`/`洗濯物干してない` が suru-negative frame に stem-concatenation topic(`ゴミ出`/`パソコン直`)で hijack され、object negative として到達不能な memory になっていた。根因: negative pipeline の gate が `してない` ending を全捕捉する一方、object te-negative は positive drop-wo frame(te table が EVENT_DROP_WO_ACTIONS に畳み込まれる)依存で、`X<し-stem>してない` は suru frame が先に掴む。`料理焦がしてない` は topic charset が が を除外するため偶然逃れていただけで、干しては te table 既存入りで同じ hijack にかかっていた長期潜伏型。guard 実装: parse_negative_suru_write で drop-wo frame が te-negative action で match する入力を reject し positive frame に委譲——object negative は正しく `ゴミを出してない` に canonicalize され、legitimate suru negative(`勉強してない`)は影響なし。併せて:

- drop-wo te table し-stem 補完: 出して/直して/焦がして/倒して/回して/見逃して(正規化は normalize 経由で両側に効く)
- occurrence te-negative batch 3: `まだ雨上がってない`/`まだ泡消えてない`/`まだ納期間に合ってない`/`まだ半分残ってない`(上がる/消える/間に合う/残る——いずれも strictly intransitive)

query/correction loop 確認: `パソコン直した？`→`パソコンを直してない。` truthful echo、bare `いや、直した` で supersede。`売り切れた`→`売りが切れた` 複合動詞 corruption(#722 見つけると同クラス)は次実験の候補。

validation: event suite 1432 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #827: non-completion batch 2

#825/#826 同クラスの残件: 既存 positive occurrence verb の te-negative completion 拡張——`まだ頭痛治まってない`/`まだお金貯まってない`/`まだ財布見つかってない`/`まだ件決まってない`。positive/te-negative 直る 新規(`パソコン直った`/`まだパソコン直ってない`——transitive 直す とは形が別で衝突なし、`パソコン直した` は従来通り object frame)。drop-wo lexicon に 済ませる 追加(`支払い済ませた`/`まだ支払い済ませてない`——explicit を とは canonical 統一)。query/correction loop は generic mechanism で無改変開通(bare `いや、見つかった`/explicit `いや、腹痛治まった` で supersede)。吹くは 笛を吹く(transitive)との両義で occurrence に入れると `笛吹いた` が corrupt するため設計級 backlog(#826 の引くと同じ両義パターン)。

validation: event suite 1431 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #826: cessation completion batch + 引く hijack guard

#825 probe の残件を拡張: cessation 系 change-of-state verb(止む/止まる/下がる/片付く)の te-negative completion が未開通で、止むは positive 自体も未登録だった。occurrence verb list に positive `止んだ/止みました` と te-negative forms(止んでない/止まってない/下がってない/片付いてない + ていない variants)を追加し、simple-present negative completion map(#821/#822)にも `止まらない→止まってない`/`止まない→止んでない`/`下がらない→下がってない` を拡張——`まだ雨止まらない`/`まだ熱下がらない` が canonical te-negative に寄る。

併せて2件の構造修正:

1. **strip_aspect の鼻音便 blind spot(lying-class latent bug)**: cross-polarity stem matching の aspect strip が `た` 終わりしか剥がせず、godan 鼻音便の過去形(`止んだ`/`死んだ`/`飲んだ`——`だ` 終わり)が stem に reduce されなかった。`風止んだ？` positive query が `風が止んでない` memory を denial していた。#816 開通動詞(届いた/終わった等)が全て `た` 終わりだったため潜伏していた。strip set に `だ` を追加——simple-past negative(`なかった`)は strip 対象外なので polarity 安全性は不変
2. **symptom-subsidence transitive hijack guard**: `痛み引いた`/`熱引いた`/`腫れ引いた` が drop-wo frame で `痛みを引いた` impossible canonical に corrupt していた lying-class。引くは 風邪を引く(transitive)と 熱が引く(intransitive subsidence)の両義で、occurrence list への無条件追加では frame ordering(occurrence が drop-wo より先)により `風邪引いた` が横取りされる。full intransitive frame は設計級 backlog、guard で honest-None 化

validation: event suite 1430 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #825: occurrence completion negative extension

negative-state probe の残件: `まだタオル乾いてない`/`まだお湯沸いてない`/`まだ怪我治ってない`/`まだ痛み止め効いてない` が honest-None。#816 の occurrence negative completion が届く/来る/できる/終わる/始まるに限られていたため。乾く/沸く/治る/効くはいずれも strictly intransitive な change-of-state verb で他動詞 reading と衝突しないため同クラスとして安全に開通——occurrence frame verb list に te-negative forms(乾いてない/沸いてない/治ってない/効いてない + ていない variants)を追加し、positive 側の gap(沸いた/沸きました未登録)も補完。leading/infix まだ strip は te-negative ending 一般に効くため `タオルまだ乾いてない` も無改変で開通。query/correction loop は #816/#819/#823 の generic mechanism がそのまま動くことを fixture で確認(positive query が negative completion を truthful echo、bare `いや、乾いた`・explicit `いや、怪我治った` correction で supersede)。同 probe で発見した残件: `熱引いた`/`腫れ引いた`/`痛み引いた` が transitive `熱を引いた` に corrupt する lying-class(引く は 風邪を引く=transitive と 熱が引く=intransitive の両義で frame ordering 衝突——設計級)、`まだ雨止んでない`(止む positive 自体が未登録)、potential completion(`予約取れてない`)は別実験。

validation: event suite 1429 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #824: communication noun class completion

#823 の残件を閉鎖: `通知来た`/`知らせ来た`/`お知らせ来た`/`回答来た`/`返答来た`/`応答来た`/`答え来た`/`お返事来た`/`便り来た` が全て同クラスの movement corruption(`通知に来た` nonsense canonical)だった。INCOMING_COMMUNICATION_CORE に9語を追加し receipt canonical へ統一。alternation は position-0 anchored で sender group は から suffix 必須のため、`お知らせ`/`お返事` と `知らせ`/`返事` の prefix 衝突は起きない。negative completion(`まだ通知来ない`→`通知が来てない`)は #821 path が無改変で動き、cross-frame polarity bridge(#823)が communication core 全体に適用されるため positive query/correction loop もそのまま開通することを fixture で確認。explicit が form(`通知が来た`)も receipt へ migrate——旧 occurrence canonical との migration は #823 と同じ設計。

validation: event suite 1428 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #823: reply-arrival contraction corruption fix

negative-state probe で corruption を発見: `返事来た`/`返信来た` が movement ni-drop に横取りされ `返事に来た`/`返信に来た` という nonsense canonical(実害: truthful な surface が意味 inversion で記憶され、query は到達不能)。`彼女から返事来た` も `彼女から返事に来た` に corrupt。根因は INCOMING_COMMUNICATION_CORE(`電話|メール|LINE|メッセージ|手紙|連絡|チャット`)に `返事`/`返信` が無く、incoming-communication normalization(`X来た`→`Xをもらった` receipt canonical)が適用されないまま ni-drop movement frame に落ちること。#576 で「非対称は既存 design」と記録していたのは誤診で、実態は corruption だった。

対応: core に返事/返信を追加し、`返事来た`→`返事をもらった`、`彼女から返事来た`→`返事を彼女からもらった`、`昨日返事来なかった`→`昨日返事をもらわなかった` に receipt canonical 統一。これで arrival negative completion(#816/#821 の `返信が来てない`)と receipt positive(`返信をもらった`)が異なる canonical frame の polarity pair になったため、2本の bridge を追加:

1. query 側: positive query(`返信来た？`→receipt)が negative completion memory を denial しないよう、implicit recipient の communication topic に限り negative-positive matcher へ転送して truthful echo(`返信が来てない。`)
2. correction 側: `いや、返信来た`/`いや、来た`(bare)が negative completion を supersede するよう negative_positive_correction_match に communication 専用 pair を追加。explicit subject(`連絡を母がもらった`)は implicit recipient と inversion しないため除外。bare correction candidate も `来た` を occurrence(`返事が来た`)ではなく receipt(`返事をもらった`)で生成——初回実装では occurrence candidate が生成され normalize で receipt に変わり parse 検証と不一致で correction が全落ちしていた(event suite が検出)

#816/#821 の `返事`/`返信` canonical migration に伴い game821 の pin 2件(`返事が来た`→`返事をもらった`)を正当更新。#576 の design 記述は誤訳として本文に superseded 注記。`回答来た`/`返答来た` は同クラス corruption が残る(honest-None ではなく movement corruption)が lexicon 拡張は逓減のため backlog。

validation: event suite 1427 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #822: simple-present occurrence completion extension

#821 の残件を拡張: `まだ期末集会終わらない`/`まだ入学説明会始まらない`/`まだ利用手続きできない` が honest-None だった。`終わらない/始まらない` は non-volitional occurrence で leading `まだ` が episodic な "not yet" を明示するため、arrival と同じ closed mapping で canonical te-negative(`期末集会が終わってない`/`入学説明会が始まってない`)へ寄せた。`できない` は `まだ料理できない` のような ability reading と区別できないため、write 側は procedure noun(`手続き`)suffix のみに限定し、`利用手続きができてない` に canonicalize する。query 側は simple-present negative を同じ current non-completion state として closed endings のみ rewrite し、te-form/positive query も negative memory を truthful echo。`いや、できた` の bare correction は既存 occurrence correction matcher が通る一方、bare-verb charset が hiragana `で` を adjunct particle として一律 exclude していたため rejection されていた latent gap を exact `できた/できました` exception で修正。`まだ料理できない` ability reading と `期末集会終わらない`(まだ無し)は honest-None 維持。

validation: event suite 1426 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #821: simple-present arrival negative completion

negative-state backlog probe で `まだ返事来ない`/`まだ商品届かない` が honest-None のまま残っていた。simple-present negative は一般には habitual/future refusal と ambiguity があるが、leading `まだ` は episodic な "not yet" reading を明示する。closed non-volitional arrival verbs(`来ない/来ません`/`届かない/届きません`)に限り canonical te-negative(`返事が来てない`/`贈答品が届いてない`)へ寄せ、write 側は `まだ` 無し・volitional movement(`まだ学校行かない`)を honest-None に保持した。explicit `に` は goal/dative complement で subject inversion になるため rejectし、time word/particle fusion topic も conservative reject。query 側は `返事来ない？`/`贈答品届かない？` を同じ current non-arrival state の確認として closed endings のみ te-negative query に rewriteし、te-form query と positive query(`返事来た？`)の両方が negative memory を truthful echo することを確認。positive correction(`いや、来た`)は #819 の occurrence correction path が無改変で動き、negative query も positive contradiction memory を echo する。

validation: event suite 1425 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #820: meal-compound simple-negative integrity

negative-state backlog probe で `朝ご飯食べなかった`/`夜ご飯食べなかった` が meal noun を持たない `今日ご飯を食べなかった` に collapse し、朝/夜の別 meal negative state が同じ canonical で衝突する corruption を確認。exact meal query は到達不能、positive query も collapsed memory を echo していた。根因は lexical daypart-compound guard が positive/te-negative action のみで simple-negative を認識せず、leading 朝/夜を時間接頭辞として剥がすこと。meal compounds を simple-negative でも compound object として認識し、parse は timeless に保持して discourse date binding を優先した上で、unframed write には bare daypart と同じ implicit-today anchor を wrapper で付ける(`昨日何した？`→`夕食食べなかった` は `昨日夕食を食べなかった`、単発なら `今日…`)。`夕食/夕飯/晩ご飯/晩飯` の欠落も同じ meal-compound クラスとして補完し、`晩ご飯食べた` positive corruption も解消。timeless generic negative(`ご飯食べなかった`)は設計通り honest-None を維持。implicit/discourse date anchor により既存 correction path が無改変で動き、bare/explicit positive correction で contradictory memory を残さないことを確認。

validation: event suite 1424 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #819: negative-completion positive correction

#818 probe で correction integrity の latent bug を発見: `まだご飯食べてない`→`いや、ご飯食べた` / `まだ学校行ってない`→`いや、行った` / `まだ洗濯してない`→`いや、した` が correction にならず、negative completion memory と positive memory が併存した。#816/#818 で開通した occurrence/movement も同じ構造だった。根因は3層: correction matcher が te-negative progressive pair を許可していない、timeless negative completion に date metadata がなく target 解決を拒否する、movement/suru parts・bare candidate generation が te-negative を認識しない。unique timeless candidate に限り date を invent せず supersede するよう修正し、object/movement/suru/occurrence の explicit/bare positive correction を開通。negative query 側も positive contradiction memory を truthful echo する。

validation: event suite 1423 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #818: movement negative-completion

negative-state probe の残件: `まだ学校行ってない`/`まだ家帰ってない` が write できず、object/suru/occurrence negative completion と非対称だった。ni-drop movement frame に `行ってない/行っていない`/`帰ってない/帰っていない` を追加し、canonical に particle を保持(`学校に行ってない`)。negative query・explicit particle query・positive query(`学校行った？`)の全てが negative memory を truthful echo することを確認。objectless `行ってない` は既存 intransitive frame のまま。

validation: event suite 1422 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #817: objectless 出かける corruption fix

#816 probe で高頻度動詞 出かける の systemic corruption を発見: objectless `出かけた`/`昨日出かけた` が drop-wo frame で `出をかけた` impossible canonical になり、`昨日出かけなかった` も `出をかけなかった` に corrupt して false ack されていた。根因は intransitive lexicon に 出かける が無く、より後段の object frame が `出`+`かけた` に分割すること。past/progressive/present progressive/te-negative/future/simple-negative を同じ stem topic `出かけ` に揃え、`出かけた？`/`出かけてない？` の write/query loop に接続。timeless simple negative(`出かけなかった`)は従来設計通り time anchor がなく honest-None。

validation: event suite 1421 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #816: negative-completion occurrence/arrival

negative-state probe で occurrence/arrival/completion の te-negative が未開通と判明: `まだ配達物届いてない`/`まだ返信来てない`/`まだ手続きできてない`/`集会終わってない` が write できず、object/suru negative completion(`ご飯食べてない`)と非対称だった。positive occurrence frame の exact negative-completion pairとして `届いてない`/`来てない`/`できてない`/`終わってない`/`始まってない`(+ていない variants)を追加。あわせて parts-less occurrence memory に対する positive query(`配達物届いた？`)が negative memory を denial する問題を、te-negative に限定した cross-polarity stem matching で修正し truthful echo(`配達物が届いてない。`)へ接続。simple-past negative(`なかった`)は従来通り strip しない。`朝礼終わってない` は leading 朝 daypart compound guard で honest-None のまま( corruption より安全側)。

validation: event suite 1420 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #815: existence polarity correction

#814 probe で correction truthfulness の大きな穴を発見: `在庫なかった`→`いや、在庫あった` は correction として認識されず positive memory が negative と併存し、逆方向(`パンあった`→`いや、なかった`)も positive memory が残っていた。bare form(`いや、あった`/`いや、なかった`)も不可。原因は negative/positive existence が parts-less で、既存 correction matcher が action pair を抽出できないこと、および timeless existence に date metadata がなく correction target 解決を拒否することだった。canonical exact polarity pair(`Xがなかった`↔`Xがあった`)を matcher に追加し、unique timeless candidate に限り target date を invent せず supersede する。explicit/bare 両方向で旧 polarity memory が消え、新 polarity だけが echo される。repeated occurrence や date-bearing event は従来通り ambiguity guard。

validation: event suite 1419 bool keys false 0; correction 202 false 0/count 115 false 0; realworld/crowding failures 0; weekmonth 22 false 0; reliability ALL PASSED; scaling exact 49 total 49。

## 2026-12-15 #814: write-side wo-drop negative existence

#813 の query-side 開通で残った write-side gap を閉じる。`お金なかった`/`時間なかった`/`在庫なかった` は casual な availability/resource negative として高頻度だが、particle 必須のため write は honest-None だった。open morphology は godan negative(`行かなかった`)と衝突するが、availability/resource を表す closed concrete noun list(`商品/在庫/材料/卵/牛乳/パン/水/お金/時間/人手/席`)では衝突しない。同 list のみ canonical が-form(`お金がなかった`)へ開通し、#813 の wo-drop/particle query loop に接続する。`行かなかった` は existence negative 化しない。

validation: event suite 1418 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #813: wo-drop negative existence query

negative-state probe で query-side lying を発見: `在庫がなかった`/`商品がなかった` は explicit particle write で正しく記憶できるのに、natural casual query `在庫なかった？` が honest fallback になり memory を denial していた。open morphology では godan negative(`行かなかった`)と衝突するため write-side を無制限には開けられないが、query 側は memory key oracle で boundary が分かる。indexed topic + `なかった/ありませんでした` の完全一致に限り canonical が-form へ再 parse し、timed query(`昨日材料なかった？`)でも time prefix を保持する。write-side wo-drop negative existence は依然 honest-None(安全側)。

fixture 追加で既存の latent lying も発見: timed negative existence(`昨日材料がなかった` write → `昨日材料がなかった？` query)は explicit-time negative matcher が parts-less surface の date check を全て bypass し、常に denial していた。positive parts-less matcher と同じ stored-date/prefix verification を negative matcher にも実装した。初回実装は objectless action negative(`見なかった`)を existence negative と誤認する退行を event suite が検出したため、oracle は actual negative-existence memory が存在する topic に限定した。

validation: event suite 1417 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #812: commerce object-suru compounds

commerce probe で object+suru concatenation の広い corruption を確認: `商品注文した`/`レビュー投稿した`/`ポイント交換した`/`クーポン利用した` は、explicit を-form が正しく parse できるのに casual concatenation では object+verb noun が融合し、cross-form query で denial する unreachable memory になっていた。`注文した`/`投稿した`/`比較した`/`交換した`/`利用した` を drop-wo action lexicon に追加し、`新商品を注文した`/`商品レビューを投稿した` canonical + object index に統一。`予約注文した` は「予約を注文した」ではなく preorder の compound activity なので object insertion を guard し、従来 surface を維持する。

validation: event suite 1416 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #811: commerce object-passive occurrence

commerce probe で shipping/debit gap を発見: `注文品が発送された`/`通信費が引き落とされた` は occurrence lexicon 外で honest-None、lexicon 追加後も natural particle query(`注文品が発送された？`)は positive oracle の が guard に遮断されていた。これらは existence trap(`食パンがあった？`)と違い undergoer が自明なので、fixed passive verb に限り raw write parse を許可。あわせて oracle fallback は topic 後の が を を と同じ particle として剥がし、短い passive(`商品が発送された？`)も memory-guided segmentation に到達するようにした。`食パンがあった？` の negative-existence guard は変えない。

併せて #809 実装時の patching escape typo(`r""` が control char 化)を修正。#809 battery は green だったが、deterministic parser 経路では `5000円を払った？` を通せていない latent defect だった。#811 fixture が同経路を再検証する。

validation: event suite 1415 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #810: financial composite/lexicon batch

money errand probe で3つの corruption を発見: ひらがな `1000円おろした` は kanji `下ろした` だけの lexicon 外で topic `おろ` に corrupt、`現金引き出した`/`1000円引き出した` は composite register miss で `現金引き`/`1000円引き` topic に corrupt、`商品返品した` も `商品返品` topic に融合していた。`下ろした` のひらがな variant を drop-wo lexicon + cross-script map に追加し、`引き出した`/`返品した`/`振り込んだ` を fixed-string composite frame に登録。write は object boundary を保持し、wo/wo-drop と cross-script query loop が開く。

validation: event suite 1414 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #809: payment money boundary(`ガス代4200円払った`)

payment probe で spend と同型の retrieval inversion + money fusion を発見: `水道代に3800円払った` は surface が正しいのに amount key(`3800円`)へ index され、`ガス代4200円払った`/`4200円ガス代を払った` は amount が object に融合して `ガス代4200円` topic に corrupt していた。payment verb では目的/金額 boundary が自明なので、trailing/leading amount を既存 object surface(`ガス代を4200円払った`)へ正規化し、に-payment も spend-purpose indexing に乗せた。amount-first query(`4200円払った？`/`4200円を払った？`)は purpose-indexed payment を scan し、object surface に金額が後置される形も truthful echo する。`500円玉を拾った` は変化しない。

validation: event suite 1413 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #808: meal-purpose spending(`昼食に1000円使った`)

#807 の目的語 probe で corruption を発見: `昼飯に1000円使った`/`夕食に2000円使った` は meal-time strip が目的語を消し、amount-only memory(`1000円を使った`)になっていた。`昼食に1000円使った`/`朝食に500円使った` は honest-None。しかし `ランチに1000円使った` は既に正しく purpose index されており、meal 系だけ strip と衝突していた。`X食に/は<金額>(を)使った` だけを meal-time frame より先に専用 parse し、`1000円を昼食に使った` canonical + meal purpose index にする。食事時の frame(`昼食にカレーを食べた`)には触れない。cost query(`昼食にいくら使った？`)、exact query、amount-first query 全てが同じ truthful echo に到達。

validation: event suite 1412 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #807: spend-purpose indexing(`コーヒーに500円使った`)

#806 の money probe で write 側の retrieval inversion を発見: `コーヒーに500円使った`/`500円をコーヒーに使った` は surface 的には正しく記憶されるが index key が金額(`500円`)になり、自然な目的語 query `コーヒーにいくら使った？` から到達不能だった。money spend では目的語/場所を retrieval identity として index し、surface は `500円をコーヒーに使った` のまま amount を保持。object frame/wo-drop の両方で同じ canonical/index になる。一文字目的語(`服`)や場所 spending(`本屋で3000円使った`)も対象。

副次構造修正2件: (1) `コーヒーに500円使った？` のような particle-leading exact query は wo-less oracle が topic 後の に/で を「動詞でない」と判断して raw-body parse 自体を skip していた——raw parse を particle guard より前へ移動、(2) purpose indexing により金額 key が消えるため `500円使った？`/`500円を使った？` は amount scan で surface 内の exact amount を探す。cost/exact/amount-first の3方向全てが同じ truthful echo に到達。

validation: event suite 1411 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #806: cost amount query(`いくらで買った？`/`何円使った？`)

money probe で query 側の lying-by-omission を発見: `コーヒーを500円で買った`/`500円のコーヒーを買った` があっても `コーヒーをいくらで買った？` は structured positive filter が cost 付き memory を落として denial、wo-drop form も fake topic になり得た。cost amount query は numeric extraction ではなく topic experience answer へ rewriteし、cost-bearing surface 自体を truthful echo する。対象は `Xを/は/いくらで買った？`、`Xに何円使った？`、`Xはいくらだった？` 系。structured query body も bare topic に戻し、cost で増減しない action filter の false exclusion を防ぐ。回答は purchase/price surface に金額が明示される。

validation: event suite 1410 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #805: measure-quantity count query(`何グラム肉を食べた？`)

#804 と同じ fabrication denial が measure quantity にも残っていた: `何グラム豚肉を食べた？`/`何リットルトマトジュースを飲んだ？` が `何グラム豚肉` などの fake topic で memory 存在下 denial。measure surface 自体が answer を持つため plain experience query へ rewrite。対象はグラム/キログラム/リットル/ミリリットル/ページ/カロリー/キロカロリー/メートル/キロメートル/キロ。object count query には `いくつ` も追加し、`何ページの本を読んだ？` の attributive の形も plain object query へ rewriteする。infix/wo-drop infix も object counter と同じ経路。

validation: event suite 1409 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #804: object-quantity count query(`何個リンゴを食べた？`)

#803 で object count write が開いたことで query 側の lying-by-omission が露出: `何個リンゴを食べた？`/`リンゴを何個食べた？` は count lead を持たず、`何個リンゴ` を topic fabrication して memory 存在下で denial していた。numeric aggregation はまだ unsupported だが、counted canonical surface(`リンゴを3個食べた`)自体が answer を含むため、何回 query と同じ方針で plain experience query へ rewrite。lead/timelead/infix/wo-drop infix を対象化し、対象 counter は個/杯/冊/枚/本/曲/種類。write memory がある時は counted surface を truthful echo、無い時は従来通り honest unknown。

validation: event suite 1408 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #803: attributive object counter normalization(`3個のリンゴを食べた`)

#802 の残件として object counter を probe: `3個のリンゴを食べた`/`2冊の本を読んだ` は既存 guard が pre-object counter fusion を防ぐため全 reject だった。しかし explicit の がある形は counter compound(`二つ星`)と違って object/count boundary が unambiguous で、意味も既存対応済みの postposed counter(`リンゴを3個食べた`)と同じ。そこで の付き attributive object counter だけを postposed canonical へ正規化。対象は冊/個/枚/本/曲/つ/種類/杯。bare pre-object counter(`3個梨を食べた`)は従来通り reject。write は plain query・attributive exact query・postposed exact query・future plan query の全てで同じ truthful echo に到達。companion/place adjunct も既存 canonicalization がそのまま効く。

validation: event suite 1407 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #802: attributive measure head indexing(`100ページの本`/`500円の本`)

#801 の probe 延長で measure-attributive compound の lying-by-omission を確認: `100ページの本を読んだ`/`500円の本を買った` は write 自体は surface 保持で成功するが full phrase(`100ページの本`)が index key になり、plain query `本を読んだ？`/`本を買った？` から到達不能だった。measure+の は object の一部として surface に残し、index topic のみ head noun へ分離。対象はページ/グラム/リットル/メートル系/kg/g/ml/cc/カロリー/円などの measure unitで、object counter(個/枚/本/つ)は既存 guard との衝突を避けて開けない。`1万円のバッグ` も対象。exact query は #801 の query-attributive filter に measure unit を統合し、`100ページの本を読んだ？` が `200ページの本` を over-echo しない。異なる measure の semantic duplicate merge も遮断。plain query は両方を truthful listing。

validation: event suite 1406 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #801: attributive numeric quantity corruption(`2時間の映画を見た`)

probe で大きめの意味 corruption を発見: `2時間の映画を見た`/`5キロの道を歩いた` が leading-quantity normalization と object frame の両方で action-position へ移され、`映画を2時間見た`/`道を5キロ歩いた` に canonical 化されていた。object の duration/length は event duration/distance ではない——これは echo 自体が別主張になる lying-class。numeric quantity+の は attributive object content として action-position move を止め、canonical surface は入力意味を保持(`2時間の映画を見た`)。一方 index topic は head noun(`映画`)へ分離し、plain query `映画を見た？` から到達可能にする。object/suru/object-future の3 frame に適用。`2時間映画を見た`(の無し)と `たくさんの本を読んだ` は従来通り event quantity/degree として正規化。

副次構造修正2件: (1) attributive quantity が違う event(`2時間の映画` vs `3時間の映画`)を semantic duplicate として merge/replace しないよう object identity に含める、(2) exact query(`2時間の映画を見た？`)が別 length の memory まで over-echo しないよう query-attributive filter を追加。plain query は両方を truthful listing、exact query は一致 length のみ echo。count query は数値回答ではなく truthful listing に留まる(documented limitation)。

validation: event suite 1405 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #800: money-amount suru fusion(`500円課金した`)

handover の `時課金 fusion` backlog を probe で再確認: `1時間課金した` は既に正しく topic `課金` で、残っていた実害は金額側——`500円課金した`/`1万円貯金した` が topic `500円課金`/`1万円貯金` に融合し、plain query `課金した？` から到達不能になる lying-by-omission。円量を EVENT_QUANTITY_CORE へ入れると `500円の本` attributive や money-object wo-drop(`500円使った`)へ波及するため採らず、suru topic の先頭 money prefix だけを分離。canonical surface は `500円課金した` のまま保持し、index topic のみ `課金` にする。duration+money 複合(`昨日1時間500円課金した`)、future plan(`明日500円課金する`)、explicit-date bare-day frame(`28日に500円課金する`/inverted)も同じ分離。query reachability確認: plain past query、plan yes/no、day listing で truthful echo。`500円使った`/`500円玉を拾った` の object parse は不変。

validation: event suite 1404 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #799: event-topic occasion frame(`2次会はカラオケに行った`)

handover backlog 閉鎖: `2次会はカラオケに行った` が honest-None——は は contrastive topic だがこの構造では意味は occasion の で(`2次会でカラオケに行った`)に等しい。closed party/gathering nouns(2次会/二次会/3次会/三次会/飲み会/忘年会/新年会/同窓会/打ち上げ/歓迎会/送別会)だけを対象に は→で 正規化。open conversion は real subject(`母は…`)を壊すので採らない。leading time(`昨日飲み会は…`)も保持して変換。query reachability確認: exact query(`2次会はカラオケに行った？`)は query parser が time frame を前置しても同じ正規化で到達、plain query(`カラオケ行った？`)でも truthful echo。cumulative suite では plain query が複数 memory listing になるため exact query は exact、plain query は containment pin。

validation: event suite 1403 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #798: mid-position `ずっと` corruption(progressive)

handover backlog 閉鎖: `レポートずっと書いてた`/`カレーずっと食べてた` が topic `レポートずっと`+nonsense canonical `レポートずっとを書いてた` に corrupt——progressive 併用の duration adverb は日常報告で高頻度。lead strip は documented design で duration loss は主張を弱める方向のみ(truth-preserving)なので、mid-position も同じ contract で strip。`ずっと家にいた` 等の existence-duration は従来通り write-side reject(正直側)。query reachability確認: `修論書いてた？`/`ずっと修論書いてた？`/experience query で同一 echo。

validation: event suite 1402 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #797: bare day-of-month object-suru plan + casual やる(`28日に大掃除やる`)

handover backlog 閉鎖: explicit-date objectless suru plan が全落ち——`28日に大掃除やる`/`大掃除は28日にやる`。`X日に` は duration(`3日間`)と区別できる date anchor、やる は casual suru。bare day は copula-plan と同じ future-direction month inference を helper 化して共有。inverted topic-first も同一 canonical(`12月28日大掃除する予定`)へ正規化。duration-like topic(`2時間やる`)と adjunct fusion(topic 内 と/や/で)は reject。write 開通条件通り query reachability を確認: topic yes/no(`大掃除する？`)、day listing(`28日何する？`)、availability(`28日は空いてる？`)で truthful echo。fixture 教訓再確認: day listing は複数 event で日付 prefix を初件だけ出すため cumulative suite では exact canonical ではなく topic+suffix pin。

validation: event suite 1401 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #796: timeless suru-negative correction ordering(`いや、整理しなかった`)

#795 battery audit で発見: correction suite の `timeless_suru` が false——#778 で timeless suru-negative write を開けた際、`いや、整理しなかった` が negative-write correction path に先に捕捉され target_date None のまま返り、timeless_negative_correction の date inference を bypass していた latent regression。ack は出るが positive memory が残る correction integrity 違反。negative-write path を explicit-time のみに限定し、timeless は専用 path(単一 date inference)へ委譲。`いや、12日前整理しなかった` の explicit 形は同一結果を維持。

validation: event suite 1400 bool keys false 0、correction false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #795: mid-position `もう` corruption(positive completion)

年末 errands chaos probe 発見: `クリスマスプレゼントもう買った`→topic `プレゼントもう`+nonsense canonical `プレゼントもうを買った`。already-completion `もう` は季節行事(プレゼント/準備/支払い)で超高頻度。mid-position completion-adverb strip(#605 系統)に `もう一度|もう` を追加——lead strip と同じ nuance-loss-no-inversion contract。初回 lookahead は godan-mu volitional の活用形 `読もうと思います` まで strip し既存 fixture が検出——`と/かと` 続きを除外し活用の もう を保護。

validation: event suite 1400 bool keys false 0、count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。correction battery は pre-existing の `timeless_suru` failure(#778由来)を検出し #796 で修正——#796 battery で correction false 0 を確認。

## 2026-12-15 #794: verb-less object correction(`いや、マフィンじゃなくてスコーン`)

correction-heavy chaos probe 発見: copula 省略の verb-less 形が全落ち——`XじゃなくてY` で Y が裸名詞。casual correction では copula 省略が普通。negated 検証(negated object が target の object と一致必須)が既に corruption 防止として機能しているため、copula 省略を許容しても安全性は同等。wrong object は reject 確認。

**副次発見(大)**: fixture が暴露——adjacency path(DISCOURSE_WRITE_ADJACENT_EVENT 経由)には negated-object 検証が存在しなかった pre-existing corruption hole。copula 版でも `いや、ドーナツじゃなくてスコーンだった` が マフィン memory を blind replace していた。fallback path(no-adjacency)には検証があったのに adjacency path にだけ無かった latent inconsistency——correction integrity は truthfulness 直結なので両 path で検証を統一。

validation: event suite 1399 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #793: casual evaluative lexicon(微妙/最高/ひどい/やばい)

correction-heavy chaos probe 発見: `味は微妙だった`/`映画は最高だった`——casual evaluative の超高頻度語が lexicon 欠如で全落ち。ep-marked(は/が/も)のみ開通、bare は honest-None 維持。

validation: event suite 1398 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #792: bare-topic infix まだ corruption(negative-completion)

年末 chaos probe 発見: `年賀状まだ書いてない`→topic `年賀状まだ`+nonsense canonical `年賀状まだを書いてない`。既存 infix strip は は/を 後のみで bare-topic infix 未カバー——negative-completion では高頻度の形(`まだXしてない`系)。strip 拡張で canonical 統一。negative-state の実用形として重要——年賀状/大掃除/準備系の「まだやってない」は季節行事で多用。

validation: event suite 1397 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #791: inverted time-copula(`歯医者は明日だ`)

chaos probe(pet care)発見: `猫のワクチン来週だ` 等の topic-first schedule statement が全落ち——copula frame は time-first のみだった。`X(は)+time+(だ/です)?` を time-first canonical に変換して開通(`歯医者は明日だ`→`明日歯医者だ`)。guard: future-time のみ、time-word topic(`明日は明日`)は reject、copula 省略形(`会議は明日`)も対応。

validation: event suite 1396 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。absolute month-day(`私の誕生日は3月15日`)は game728 pin(recurring calendar fact は episodic plan にしない)尊重で除外。

## 2026-12-15 #790: が-drop future existence(`明日会議ある`)

chaos probe(mixed)発見: `来週の金曜に飲み会ある` が全落ち——が-drop は past(あった)のみ対応で future(ある)未対応だった。casual では `明日会議ある？` 系が普通。polarity guard 設計: future time 必須、timeless/past present は habitual/state ambiguity で honest-None、過去形+未来時も reject——past が-drop と対称。

validation: event suite 1395 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #789: arrangement form `Xことになった/ことにした`

chaos probe(social)発見: `明日一緒にランチ行くことになった`——decided-plan の高頻度報告形——が全落ち。formalizer strip で inner plan として parse(`明日歯医者行くことになった`→`明日歯医者に行く予定`)。negative inner(`行かないことになった`)は cancellation signal——そのままだと nonsense topic `行かないこと` に corrupt するのも発見し honest-None 化。

validation: event suite 1394 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #788: の-phrase fusion corruption guard

chaos probe(週末 errands)発見: `歯医者の予約した`→topic `歯医者の`+nonsense canonical `歯医者のを予約した`——`Xの予約` noun-phrase を 予約 で split する fusion。`のを` は valid canonical Japanese に出現しないため wrapper guard で honest-None 化。`夕食の支度をした` 等の legit の-compound(`の`+noun+`を` で連続 `のを` ではない)は無影響。

validation: event suite 1393 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #787: 種類 counter rejection(wo-drop fusion 修正)

#786 probe 副次発見の修正: `薬3種類もらった` が wo-drop path で topic `薬3種類` に fusion し retrieval 不能——他の counter(冊/個/つ等)は rejection 済みで 種類 だけ漏れていた。EVENT_OBJECT_COUNTER_RE に追加で honest-None 化(を-present `薬を3種類もらった` は quantity 正抽出で無影響)。health talk で頻度あり。

validation: event suite 1392 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #786: potential-negative plan collapse `やっぱり行けなくなった`

chaos probe(旅行シナリオ)発見: `行けなくなった`/`できなくなった`——plan 崩壊の最も自然な日本語形——が write path で nonsense canonical `行けがなくなった` に corruption(disappearance frame が potential stem を名詞と誤認)し、cancellation path でも muri variant 未対応+bare-topic scan-all path 自体が欠けていた。3点修正: (1) muri alternation に 行けなくなった/できなくなった 系追加、(2) bare-topic muri の scan-all future-plan path 新設(exactly-one-group gate——複数 plan 時は honest-None)、(3) write-side guard——消失 frame で topic が え-dan hiragana 終わりなら potential-stem fragment と見なし honest-None(財布/くすり等の legit 消失は無影響)。bare `無理になった` も同 path で開通。

validation: event suite 1391 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。probe 副次発見: `薬3種類もらった` の wo-drop counter fusion(topic `薬3種類`——を-present rejection はあるが wo-drop path は未カバー)は minor backlog 記載。

## 2026-12-15 #785: intransitive-object/particle-fusion corruption guard

chaos probe 発見の corruption class: `明日私も寝る`→canonical `明日私を寝る予定`(不可能日本語——寝るは自動詞でをを取らない)、`明日母も来る`→`母もに来る予定`(もに fusion)、`明日の朝は早いからもう寝る`→`早いからをう寝る予定`。調査で past 形 `母も来た`→`母もに来た` も同 corruption を共有する latent と判明——additive-も subject/companion を future/movement frame が object/place に誤 framing する構造。wrapper guard で不可能 canonical を honest-None 化: (1) を+intransitive verb(寝る/来る/行く/帰る/起きる)、(2) もに/もを/もへ particle fusion(もも等の doubled-も noun は lookbehind で保護)。legit 形(明日寝る/母が来た/ももを食べた)無退行。additive-も companion の positive 開通は別途 design-level backlog。

validation: event suite 1390 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #784: intransitive schedule-change `やっぱ火曜に変わった`

chaos probe 発見: `変えた`(能動)は redate 開通済みだが `変わった`(自動——会議側が動いた)は全落ち。schedule talk で頻度同等の形。postponement regex に 変わった/変わりました 追加——time-pattern 直結 fullmatch なので false positive リスク極小。`なった` は `来年になった` 等の state-change 衝突リスクで意図的除外。redate の日付解決は 変えた と完全 parity。

validation: event suite 1389 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #783: daypart-strip guard の particle gap——compound corruption 根治

corruption fuzz で発見: `朝顔が咲いた`→`顔が咲いた` nonsense、`夜行列車に乗った`→`行列車に乗った` nonsense。guard は を/は/も のみで、が/に/で 等の particle-marked compound を素通りしていた。intransitive verb 側も直接結合のみチェックで particle 介在形(`朝顔が咲いた`)を miss。両方修正——compound+任意 particle(をはもがにで)で noun 機能確定、intransitive 動詞の particle 介在形も guard。`朝走った` 等の bare daypart strip は無退行(fixture で pin)。

validation: event suite 1388 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。time-noun compound(昼下がり/夜明け/朝イチ/朝方/夜更け)も同 guard で nonsense corruption 遮断——夕方/夜中/朝夕は既存 pin(honest-None 設計)との衝突で除外。

## 2026-12-15 #782: 無事だった na-adj eval + ダメになった cancellation variant

probe 発見の小物 batch: `手術は無事だった`(health/travel の安堵 eval——na-adj は初)と `それはダメになった`(muri variant)。bare `無事だった` は topic なし honest-None 維持。#781 probe で確定した purpose-movement aspect mismatch(`出しに行った`→`出した？` 到達不能)は matcher が多層分散のため design-level と判断——verbatim 記憶を崩す canonicalization は corruption リスクで不採用、matcher 側の stem-aware 再設計が必要で handover 最優先 backlog に記載。

validation: event suite 1387 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #781: `にした` redate variant

travel planning probe で発見: `やっぱり沖縄は5月にした`——decision 形は casual redate の自然な variant だが verb lexicon に無く honest fallback。postpone regex に した|しました 追加。安全性は不変: newtime は time pattern 必須(`カレーにした` は非 time で不適合——decision 本来義と衝突しない)+exactly-one-future-candidate gate。併せて発見した pre-existing 制限を backlog 記録: range time(来週)の plan は stored_event_dates が空で postponable 判定に乗らない、月のみ表現(5月)は time pattern 外。

validation: event suite 1386 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。end-to-end flow 検証: →redate 適用+明日は空に。

## 2026-12-15 #780: 倒れた occurrence + negative-existence は variant

chaos probe(家族 emergency scenario)で発見: `父が倒れた`——健康 critical domain の collapse verb が occurrence lexicon 欠落。bare `倒れた` は subject 不明で honest-None 維持。併せて `卵はなかった`——contrastive は は core proposition 不変で安全に開通(godan-stem guard 無退行確認)。weekend-family probe では discourse binding が正しく機能することを確認(`帰りに渋滞にはまった`→先週末 inheritance)。残り minor backlog: `いつ帰る？` verb-inverted future when-query、`息子がゾウに大喜びだった` 複合 eval、`あとパンも` bare addition answer。

validation: event suite 1385 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #779: additive-も strip in suru-negative topics

`洗濯もしてない`——positive path は trailing も を strip するが negative surrogate path は regex direct で strip が無く、index key が `洗濯も` に fuse し plain query 到達不能の corruption。trailing-only strip で修正(object-negative は既対応確認)。additive nuance は drop されるが core proposition 保持——positive と同じ precision-drop pattern。

validation: event suite 1384 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #778: suru-negative te-forms(`昼寝してない`)開通——user-listed negative-state gap の suru 半分

chaos probe で発見: object-negative(`宿題をやってない`)は開通済みだが suru-negative(`昼寝してない`/`掃除してない`)は全形 reject——negative-write gate が なかった|ませんでした のみで te-form を通さなかった。3段修正: (1)gate に していない|してない 追加、(2)SURU_NEGATIVE_TO_POSITIVE table 拡張、(3)timeless 許容(invalid time のみ reject——object-negative と同じ leniency)。途中で **daypart-strip corruption 検出**——`昼寝してない`→`今日寝してない`(#696 系統の negative 版——lexical_daypart_compound guard の progressive coverage に negative ending が無かった)——guard 拡張で根治。query loop 検証: `昼寝した？`→negative truthful echo、`昼寝してない？`→echo。`昼寝`/`夜更かし`/`朝寝坊` の compound 保護確認。謝罪なき honest-negative が書けるようになった実運用インパクト大。

validation: event suite 1383 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。`まだ/全然` prefix variant も開通確認。残り minor: `昼寝はしてない` explicit-は topic(surrogate が は を残し suru regex に不適合)。

## 2026-12-15 #777: cancellation variant batch——infix やっぱり + pronoun muri

cancel variant probe で shape 網羅: `それはやっぱりやめた`(infix filler——自然な cancellation の最多形)と `それは無理になった`(muri frame の pronoun topic——time-scoped のみ対応だった)を resolution 開通。両方とも write-adjacent referent+exactly-one-future-candidate gate の安全設計を再利用。habit-quitting/time-scoped 無退行確認。残り minor: `それはダメになった` ダメ variant、`それ行けなくなった` pronoun+negative-movement。

validation: event suite 1382 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #776: pronoun-topic cancellation resolution——`それはやめた` の stale-plan lying 修正

interaction-focused chaos probe で発見: plan write 直後の `それはやめた`——cancellation frame は topic `それ` で candidate lookup し empty→None、write path に fallthrough して object-anaphora resolution(#771)が `歯医者をやめた` を新規 event として store——**plan は残り garbage event が増える二重 corruption(stale-plan lying)**。user-visible impact 大: 予定キャンセルの自然な会話形が全て嘘になる。修正: active_cancel の pronoun topic を write-adjacent referent(scan 存在検証済み)で resolve してから candidate lookup——habit-quitting(`タバコをやめた`)は topic が pronoun ではないため untouched 確認。loop 検証: cancel 後 `明日の予定は？`→空、`歯医者行く？`→absence truthful echo。

validation: event suite 1381 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。併せて `やっぱり日曜に変えた` supersede が flow で正しく redate することを再確認(#773 fix の実運用検証)。`それはやっぱりやめた` filler-infix variant は minor backlog。

## 2026-12-15 #775: よかった/よくなかった eval lexicon

chaos probe round 5(family scenario)で発見: `それはよかった`——最高頻度の evaluative adjective が lexicon に無く honest fallback。relief-exclamation との ambiguity は ep-marked 必須の frame design で既に解消済み(bare `よかった` は topic なしで reject——正しい)。よくなかった/良くなかった/よかった/良かった 追加。併せて probe 発見の backlog 記録: `みんなでXを食べに行った` の purpose-movement+group-manner 複合は canonical は verbatim 正しいが index key に manner 融合——aspect mismatch と合わせて design-level。

validation: event suite 1380 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #774: 混んだ occurrence + companion の人/の方 suffix

chaos probe round 3(出張 scenario)で発見: `新幹線が混んでた`——crowding self-log は日常高頻度だが 混む が occurrence lexicon に無く全形 reject。混んだ/混みました/混んでた/混んでいた 追加(plain subject-が change-of-state——inversion リスクなし)。併せて `取引先の人と会食した`——companion words の の人/の方 productive suffix を開通(organizational relation の自然形)。alternation precedence の罠: `"|".join(WORDS) + suffix` では最終 alternative にしか suffix が効かない——group wrapping 必須。bare `混んだ` は subject 不明のため honest-None 維持確認。

validation: event suite 1379 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #773: supersede past-pollution 修正——実運用会話で `やっぱりXに変えた` が死ぬ潜伏 bug

chaos probe で発見: `今朝ジョギングした` のような当日の過去 event が1件でも memory にあると bare-topic supersede(`やっぱり明後日に変えた`)が全て honest fallback になる。root cause: postponable() の date test が `d >= today` で当日を含み、過去形 occurrence が candidate set に混入——2群になり ambiguity 判定で reject。実運用では予定変更の前に何かしら当日の報告をしているのが普通なので実質 supersede が死んでいた高頻度 latent bug。修正: 過去形 surface(`た|ました` 終わり)は occurrence であり plan ではないため postponable から除外——plan canonical(予定/行く等の未来形)のみが candidate になる。検証: chaos flow で supersede 開通+明後日 echo+明日は空に。

validation: event suite 1378 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。fixture 教訓: experience_index の save/restore は deepcopy 必須——`__counts__`/`__dates__` の nested dict を shallow copy すると restore で破壊し以降の write が全て 500 になる(memory lesson は既存の mutable-state 教訓の拡張)。

## 2026-12-15 #772: additive-も eval(`映画も面白かった`/`それも美味しかった`)開通

multi-turn chaos probe で発見: impression chain の natural な additive particle——`それは美味しかった`→`それも美味しかった`——が ep は|が のみで reject。ep に も を追加し direct write と anaphora resolution 両開通。wh-query loop 確認(`ラーメンはどうだった？`→event+eval 両 echo)。documented limitation: yes/no query の strict-particle matching は も-marked canonical を miss——wh-query では到達する。query 側に も を書く頻度は低く、matcher leniency は設計級のため現状維持。併せて確認: `帰りにラーメン食べた` の timeless canonical は honest な保守動作(frame なし write chain に時間推定しない——正しい)。

battery が degree_adverb pin 退行を検出——`昨日友達ととても疲れた` が topic=`友達ととて` ep=`も` に誤分割される collision(degree adverb とても の断片)。topic endswith(とて/いと/えら) guard で解消——additive-も と degree-も の言語学的区別。

validation: event suite 1377 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49(#773 battery で cumulative 再検証)。

## 2026-12-15 #771: object-position anaphora resolution——`それを食べた` 開通

#769/#770 に続き anaphora 最終 shape: `昨日ケーキを買った`→`それを食べた`——object position の pronoun を write-adjacent referent(scan が memory 存在検証済み)で substitution——index key と canonical 両方を rewrite(`ケーキを食べた`——user の意味をそのまま陳述)。place/topic position(`そこに行った`/`それはやめた`)は参照構造が object substitution と異なり guessing は corruption リスクのため honest-None 維持。loop 全閉結確認: `ケーキ食べた？`→echo、`ケーキの経験は？`→買った+食べた 両 echo。これで anaphora の主要 shape(eval/query/object)は全て閉鎖——残りは `そのX` demonstrative と place-position のみ(design-level backlog)。

validation: event suite 1376 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #770: query-side anaphora resolution——`それはいつ食べたっけ？` 開通

#769 の write 側に続き query 側: `それはいつ食べたっけ？`/`あれはどうだった？` が pronoun topic のまま retrieval に流れ literal miss——user は明確に curry を指しているのに denial する misleading-by-literalism。write 側と同じ verified referent invariant(write-adjacent scan が memory 存在を検証)で resolve する helper を consumption point に適用。referent なしは literal miss のまま(honest)。loop 確認: `それはいつ食べたっけ？`→`昨日カレーを食べた。`。verb mismatch の enumeration leniency(`いつ買ったっけ？` に食べた memory が echo)は anaphora 非依存の既存 enumeration 設計—— documented。これで user-listed utterance-level discourse 残件の anaphora は write/query 両側で中核閉鎖。残り: object/place position の shape-specific resolution(`それを食べた`)と `そのX` demonstrative——backlog。

validation: event suite 1375 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #769: anaphoric eval resolution——user-listed anaphora gap 閉鎖

utterance-level discourse probe で発見: `昨日カレーを食べた` → `それは美味しかった` の multi-turn flow で anaphora eval が topic `それ` に index され到達不能 garbage memory を false ack——user-listed gap の lying-class 本体。修正: topic_eval frame で pronoun topic(それ/あれ/これ/そいつ)を検出したら write-adjacent event(DISCOURSE_WRITE_ADJACENT_EVENT——scan が memory 存在を検証済みの referent)に resolve し canonical を resolved topic で rewrite(`カレーは美味しかった`——user の意味をそのまま陳述)。referent なしは honest-None(false-ack lying は死滅)。query-frame adjacent event は fallback。loop 全閉結確認: `カレー美味しかった？`→echo、`カレーはどうだった？`→event+eval 両 echo。併せて bare answer chain の real flow 完動を確認(user query→bare answer は #593 mechanism で正しく time inheritance)。misattribution リスク: scan は直近 3 user message 以内の memory 存在 event のみ——documented 許容リスク。

validation: event suite 1374 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。なお scope 拡大: probe で object/place position の pronoun(`それを食べた`/`そこに行った`/`あれを見た`)も同じ lying-class と判明し wrapper guard で honest-None 化——eval 以外の shape-specific resolution は今後の backlog。

## 2026-12-15 #768: composite date+daypart——negative result で revert(意図的設計 pin と矛盾)

time expression probe で `昨日の夜映画を見た` が全 shape honest-None と発見し、precision-drop strip(`昨夜`→`昨日` の house pattern に倣う)で開通を実装したが、**battery が既存 pin 6件の退行を検出**——調査すると test に明確なコメント: 「write side stays rejected: 夜空/夜ご飯 compound collision is a deliberate design rejection」。`昨日の夜空を見た` は「夜空を見た」であって「夜に何かを見た」ではない——compound collision は irreducible で、guard list(食|刊|空|…)は productive compound に対して際限がない。過去の設計審議で wholesale rejection が意図的に選択されていた。私の実装は pin 化された設計決定と矛盾するため全面 revert。教訓: honest-None 領域には意図的 rejection の pin がある場合がある——開通実装の前に該当 shape の既存 test pin を grep すべきだった。negative result として正直に記録。

## 2026-12-15 #767: cooking occurrence batch(焦げた/炊けた)

food detail probe で `味噌汁が焦げた`/`ご飯が炊けた` が honest-None——kitchen 失敗/完了は日常 log 高頻度。occurrence lexicon に追加(が default で正しい verb)。

validation: event suite 1373 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #766: ni-complement occurrence verbs(泊まった/はまった)——contraction particle inversion 修正

travel probe で `ホテルに泊まった`/`渋滞にはまった` が honest-None——occurrence lexicon に両者なし。追加したところ particle-less contraction `ホテル泊まった` が `ホテルが泊まった` に canonical 化される lying-class corruption を fixture 段階で検出——泊まる/はまるは に-complement 必須で、が default だと意味 inversion(the hotel stayed??)。既存の per-verb-class mechanism(attainment は に default)を ni-complement class に拡張し修正。contraction/particle 両形で正しい canonical。echo loop 確認: `昨日ホテル泊まった？`→echo。`どこ泊まった？` where-query は scan-all movement が 行った のみ対象のため honest fallback——design-level backlog。

validation: event suite 1372 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #765: parent-community companion batch(ママ友/パパ友/近所の人)+集まった occurrence

social probe で発見: `ママ友とランチした`/`近所の人と話した` が honest-None——companion lexicon は友達/家族系で parent-community 語彙なし。子育て世帯では高頻度。`親戚が集まった`/`家族が集まった` も occurrence lexicon に 集まった なし。両方追加。echo loop 確認: `昨日親戚集まった？`→echo、`ママ友とランチした？`→echo。観測メモ: `昨日誰とランチした？` の who-query scan は当日の companion event を広く enumerate するため無関係 event(親戚が集まった)を混ぜて返す——noise であって lie ではないが retrieval 精度の design-level 課題として記録。

validation: event suite 1371 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #764: symptom condition adjective batch(ひどい/かゆい)

`花粉がひどかった`/`目がかゆかった` が honest-None——花粉症 season の高頻度 symptom。symptom verb に ひどい/ひどかった/かゆい/かゆかった を追加。echo loop 確認: `昨日花粉ひどかった？`→echo、`昨日の花粉はどうだった？`→echo。

validation: event suite 1370 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #763: bare-adj state query reachability——frame-wide latent lying 修正+体調系 condition adjective 開通

health state probe で2件発見: (1) `体調が悪い`/`だるかった` が honest-None——日常健康 state としては超高頻度の coverage gap。(2) さらに深刻: 既存の bare-adj state frame(忙しかった/楽しかった等)は write が adjective 自身を topic として index するのに query parser が全く認識せず、直接確認 `昨日忙しかった？` が memory 存在下で全落ち——frame-wide の latent lying class が長期潜伏していた(write/query が別経路で fixture pin は wh-query 経由のみだったため検出を免れていた)。修正: parse_experience_casual_query に adj confirmation 形を追加——write lexicon を mirror し retrieval matcher が surface 検証するので mismatch は honest unknown を維持。併せて symptom verb に condition adjective(悪い/悪かった/良い/良かった/良くなかった)を追加し `体調が悪い`/`調子が良かった`/`気分が悪かった` 開通、adj_state に だるい/だるかった/眠い 追加。echo loop 検証済み: `昨日忙しかった？`→`昨日忙しかった。`、`昨日だるかった？`→echo。

validation: event suite 1369 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #762: timed eval wh-query——`昨日のXはどうだった？` の garbage topic corruption 修正

eval query probe で発見: time 前置きの eval wh-query `昨日のコンサートはどうだった？` が denial を返す——memory が存在するのに。根因は二重: (1) `parse_experience_casual_query` の bare eval regex が time prefix を topic に吸収(charset が 昨日の を exclusion しない)、(2) `parse_temporal_experience_query` の time-lead strip が attributive の を残し `のコンサート` garbage topic を生成——dispatch chain は temporal を先に評価するためこちらが勝っていた。修正: temporal strip で の も除去 + timed eval regex を bare より前に配置。time prefix を落とすのは unfiltered-enumeration 設計(#738)と同じ——echo surface が自身の date を carry するので truthful。regression check: `昨日はカレーを食べた？`/`昨日カレーを食べた？`/bare eval 全温存。

validation: event suite 1368 bool keys false 0、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #761: composite すぎた batch(歌いすぎた/使いすぎた/やりすぎた+hiragana variants)

`歌いすぎた` が honest-None——composite lexicon は kanji 過ぎ form のみで hiragana すぎ variant なし。歌い/使い/やり+食べすぎ/飲みすぎ hiragana variant を追加。topic 付き form は echo loop 確認。bare `食べすぎた`(objectless)は composite frame の topic 必須設計により未対応——honest-None 維持。

validation: event suite 1367 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #760: i-adjective false-split guard——`暖かかった` corruption 修正

seasonal probe で発見: `昨日は暖かかった` が topic `暖`+verb `かかった` に false split され到達不能 fragment に。adj_state lexicon は 暖かかった/温かかった を持つのに occurrence frame が先に走り かかった が lexicon にあるため横取り——frame-ordering 問題。topic+verb 連結が lexicon i-adjective past の場合は adjective frame に defer。legit `時間がかかった` は温存。冬季の超高頻度語なので実運用インパクト大。

validation: event suite 1366 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #759: trouble-verb occurrence batch(パンクした/故障した/迷った)

accident probe で発見: `自転車がパンクした`/`車が故障した`/`道に迷った` が honest-None——occurrence lexicon 不足。追加し topic query(`自転車パンクした？`)で echo loop 確認。bare stem query は documented limitation(#750/#751 revert 済み)で consistent。

validation: event suite 1365 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #758: volume-counter correction(`いや、3杯だった`)開通——corruption 修正

probe で user-visible corruption 発見: `昨日カレーを2杯食べた`→`いや、3杯だった` で echo が `昨日3杯を2杯食べた` の garbage に。原因は bare counter regex が 回 のみ対応で volume counter(杯/個/枚等)が object-replace に落ちること。duration-replacement machinery を volume counter に一般化——surface-quantity replacement semantics は同じ。`いや、3杯だった`→`昨日カレーを3杯食べた` の truthful correction に。回は occurrence count machinery に残し分離維持。

validation: event suite 1364 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #756/#757: bare event-copula は no-op で revert、time-less where/who query 開通

#756(bare event-copula frame `来週は忘年会`)は実装後に no-op と判明し revert——normalize が time 後の はを strip するため regex が殆ど match せず、`明日は旅行` は既存 frame で既に parse されていた。複雑化を避け除去。

#757: time-less where/who movement query(`どこ行った？`/`誰と行った？`)開通——最も自然な recall shape は time word を落とす。time default は fabrication なので scan-all が唯一の truthful semantics——movement event を全 enumerate(surface が date を保持、supersede dedupe 適用済み)。9日前の美術館 write に `どこ行った？` が正しく echo。

validation: event suite 1363 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #755: copula-plan yes/no query 開通+`Xの日` calendar write

`Xの日` write 追加の過程で pre-existing gap を発見: copula-plan(`Xの予定`)は listing query(#728-729)では開通していたが yes/no query(`金曜ディナーの予定ある？`)は動詞を持たず全て denial だった——#728 以来の lying-by-omission。yes/no parser は動詞要求で到達不能、代わりに day listing が truthful evidence になる interrogative-is-the-answer 設計で parse_time_query に routing。併せて bare weekday insert を の予定形に拡張し `金曜ディナーの予定ある？` も開通。`Xの日`(`明日はゴミの日`/`来週は母の日`)は copula-plan frame に追加——`の日` 限定で evaluative `いい日だった` とは非衝突。

validation: event suite 1362 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #754: occurrence progressive 腐ってた 追加+probe 収穫逓減の記録

`卵が腐ってた` が honest-None(腐ったはあるのに te-form なし)——残ってた/壊れてたと同型なので追加、echo loop 確認。併せて実施した広範 probe の記録: household/errand/communication/quantity/copula 各 domain で write coverage はほぼ完全(10件中8-9件正解、残りは稀有語)。残存は design-level: means-adjunct leniency(parts path で `友達と電話で話した` が `友達と話した？` query に非到達)、`Xの日` copula schedule、compound verb 稀例(盛り上がった)、time+って topicalization query。

validation: event suite bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #753: quantity-approximation corruption cluster 修正

probe で高頻度 corruption cluster 発見: `昨日30分ぐらい走った`→topic `ぐらい`+canonical `昨日ぐらいを30分走った`(語順 inversion+nonsense)、`昨日ちょっとだけ飲んだ`→topic `だけ`。approximation/focus particle が frame grammar を破壊していた。quantity 後の ぐらい/くらい/ばかり と degree-adverb 後の だけを strip——duration は surface に残り episodic memory として lossless。`一人だけ`/`カレーだけ` 等の意味のある だけは温存。

validation: event suite bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #752: bare 午前/午後 daypart strip——fusion corruption 修正

multi-turn probe で発見: `午後買い物に行った` が topic `午後買い物` に fusion し到達不能 garbage memory に。delimiterless strip は 朝/昼/夜/晩/夕方/深夜 のみで 午前/午後/午前中 を欠いていた——昼だけ動く不思議な非対称の正体。strip に追加(長い形を先に、clock lookahead で `午後2時` を保護)。lexical compound(昼寝/夜更かし/夜空)は温存確認。

validation: event suite bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #750/#751: stem query cross-index scan——negative result で revert

probe で発見した lying-class(`食べた？` stem query が object-indexed memory を denial——transitive event は object key に index され stem lookup は常に空)に対し retrieval scan を実装。isolated では正しく動いたが battery が2件退行を検出: crowded memory では echo が day-listing 的に非食事 event まで混入し polarity 制御も崩れた。孤立 matcher は正しいのに dispatch/echo 経路の相互作用で破綻——根本修復には echo 経路の再設計が必要で design-level と判断し revert。stem query が object-indexed memory に到達不能なのは長年の consistent な limitation として backlog に記録(lying-by-omission 級だが全 query で一貫)。battery が機能した実例としても記録。

## 2026-12-15 #749: bare-weekday listing query(`土曜何する？`)開通

multi-turn probe で発見: plan redate 後の `土曜何する？` が fallback し investigate すると listing query 全体が unparseable——EVENT_TIME_PATTERN は裸曜日に particle を要求するが listing query は particle を持たない。weekday resolution は既に direction-aware(future verb→次の曜日、past→直近)なので修正は normalization(は insert)のみ。`土曜何した？`→直近土曜/`土曜何する？`→次の土曜の direction split 確認、redate 済み plan が正しく future listing に echo。

validation: event suite 1358 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #748: person-arrival write(`昨日母が来た`)開通+visitor query

probe で visit memory が全て honest-None と発見——companion guard(#569/#737系)が companion-topic の symptom match を全て null するが、arrival verb では person IS the event topic であり他の frame は companion arrival を parse しない。guard を verb-sensitive に(来た/来ましたは除外)——experiencer indexing(疲れ)は温存。併せて `昨日誰か来た？`/`誰来た？` listing shape を parse_time_query に追加——arrival memory は person-topic event で surface が visitor を verbatim 保持するので day listing が truthful 回答。高頻度の実生活イベント(家族・友人の訪問)で coverage 価値大。

validation: event suite 1357 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #747: named clock-time topic guard 同期——`正午に着いた` corruption 遮断

probe で `正午に着いた` が topic `正午` に capture される corruption を発見——movement frame の inline guard が canonical_event_topic の list を複製していて named clock nouns(正午/未明/真夜中/夜更け/早朝/明け方/夜中)を欠いていた。unreachable で意味の違う memory(corruption class)。guard list を6箇所の重複サイト全てに同期。honest-None 化——clock+arrival の proper support は coverage backlog(#698 と同じ扱い)。重複 list の保守性リスクは顕在——shared constant 化は設計級 refactor として backlog。

validation: event suite 1356 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #746: 夜中に daypart corruption 修正+開通

#745 の probe で発見: bare `夜中に目が覚めた` が garbage topic `中に目`・canonical `今日中に目が覚めた` に corruption していた(lying-class——ack されるが nonsense canonical)。原因は二重: (1) 夜中 が daypart expansion list に無く today 展開されない、(2) normalize の daypart-に strip で alternation に 夜中 が無く、仮にあっても順序問題(regex alternation は ordered——`夜` が先だと 夜中 の 夜 を食い `中に` が残る)。両方修正し `夜中にX` timed/bare 両開通——`夜中にトイレに行った` 等の夜間 self-log 全般。

validation: event suite 1355 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #745: 目が覚めた 開通——symptom frame verb list 拡張

probe で wake-event write が全て honest-None。stem map には 目覚めた が一語で登録されているが自然形は が-marked `目が覚めた`——symptom frame verb list に 覚めた/覚めました を追加し loop 開通(`目が覚めた？` echo 確認)。`夜中に` 等の深夜 adjunct は未対応(honest-None、coverage backlog)。

validation: event suite 1354 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #744: attribute-existence query(`アレルギーある？`)開通

#743 の inverse lookup 後も存在形は broken: `アレルギーある？` は time-less yes/no として parse され category が verb `アレルギーある` に融合、plan-domain denial `その予定は覚えていません` を返していた(lying by frame——health-critical)。yn-miss path に aspect scan を追加し truthful echo。existence yes/no path にも同じ scan を配置(同クラス)。non-aspect query は従来通り。

validation: event suite 1353 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #743: inverse attribute lookup(`アレルギーは何？`)開通——health-critical の design-level 項目

backlog 記載の self-attribute inverse lookup を実装。attribute は person key の aspect として存储(`私`→`卵アレルギー`)されるが、自然な質問は attribute の CATEGORY を名指しする(`アレルギーは何？`)——key に存在せず全て `知りません` denial だった(lying-class、health-critical)。aspect-membership scan を追加——aspect 自体が fact であり verbatim echo は truthful。`Xは？`/`Xは何？` 両形で開通、非存在は honest のまま。preference/fact 系の既存 path は無退行を probe 確認。query-time scan を選択(write-time dual-keying は memory text との desync リスクあり #435 の教訓)。

validation: event suite 1352 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #742: means/manner yes-no movement query(`昨日電車で行った？`)開通

probe で `昨日電車で行った？` が memory 存在下で fabricated-topic denial(lying-class)。`で` は movement destination を mark しない(に/へが担当)ので leading Xで segment は常に means/place adjunct——surface が adjunct を verbatim 保持するので day listing が truthful 回答(何かした？の両読み design と同じ)。`バスで行った？` 等の mismatch query も echo が truthful surface を返すため user は adjunct を確認できる——companion/place design と同じ accepted philosophy。

validation: event suite 1351 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #741: future where/who movement query(`明日どこ行く？`)開通——yes/no parser shadow 修正

probe で `明日どこ行く？`/`明日誰と行く？` が plan 存在下で `その予定は覚えていません` を返す lying-class を発見。根因: parse_future_yesno_plan_query が interrogative-led shape を fake verb `どこ行く` として捕捉し parse_time_query を完全に shadow——interrogative-verb guard が 何/なに のみで どこ/誰/いつ をカバーしていなかった。guard 拡張で time-query path に正しく委譲、plan surface が destination/companion を保持するので enumeration が truthful 回答。q4 副次発見: `明日映画見る？` は plan が `見に行く` composite のため verb mismatch で denial——semantic 近接の設計級(backlog)。

validation: event suite 1350 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #740: general where/who activity query(`どこで遊んだ？`/`誰と遊んだ？`)開通

#739 の movement 限定を一般 activity に拡張。probe で `昨日どこで遊んだ？` が fabricated-topic denial(`遊びの経験はまだ覚えていません`——lying-class)、`誰と遊んだ？` が generic fallback に落ちることを確認。surface は place/companion を verbatim 保持するので day listing が truthful 回答。初回実装は godan 鼻音語幹(`遊んだ` は た でなく だ 終わり)を見落とし match せず——`[ただ]` width で修正。qa cycle で検出できた形で regex 語尾の対称性は要注意。

validation: event suite 1349 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #739: where/who movement query(`昨日どこ行った？`/`誰と行った？`)開通

probe で発見した lying-class: movement memory 存在下で `昨日どこ行った？`/`昨日誰と行った？` が fabricated-topic denial(`行きの経験はまだ覚えていません`)を返していた。interrogative が asked element であり、day listing は truthful な回答(movement surface が destination/companion を verbatim 保持)——verb-object recall と同じ accepted design で unfiltered enumeration にマップ。timed shape のみ(time-less は recent 解釈が曖昧で honest-None 維持)。`どこに/どこか/誰かと` variant も開通。

validation: event suite 1348 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #738: evaluative wh-query(`Xはどうだった？`)開通——design-level 残件の閉鎖

handover で design-level と記録されていた eval query gap を閉鎖。根因の特定過程: parse_experience_casual_query の eval_query branch は topic を正しく抽出し index にも memory は存在するのに denial する——debug instrumentation で positive-action parser が `どうだった` を動詞として query surface `昨日映画をどうだった` を fabricate し matcher が eval memory を filter out していたことを特定(lying-class)。guard 追加で eval-query shape を positive parser から除外——retrieval は topic の events を unfiltered enumeration し canonical echo が eval surface を返す。`映画はどうだった？`/`昨日映画はどうだった？`/`どうでしたか？` 全開通、非存在 topic は honest denial のまま。bare は-less 形(`映画どうだった？`)は segmentation ambiguity で honest-None(documented)。なお eval lexicon を 綺麗だった系に拡張する試みは copula-state frame が先に捕捉して no-op——だった-ending evaluative は frame ordering の設計級(backlog 記載)。

validation: event suite 1347 bool keys false 0、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #737: person-experiencer topic_eval hijack の根治

intrans_third 調査の結論: date 依存に見えた退行の実態は **topic_eval frame が person-experiencer を hijackする latent bug** だった。`母は疲れた` は評価ではなく experiencer レポートで intransitive 設計通り verb stem(`疲れ`)に index されるべきだが、eval lexicon に `疲れた` が含まれ frame ordering(topic_eval が intransitive より先)で全 companion-experiencer memory が stem query から到達不能になっていた(lying-class)。settrace で frame 到達を特定——return は常に topic_eval の `eval_topic` 行で intransitive frame には未到達、main/patch 両方で同一。companion guard 追加で修正——`母は疲れた`→`('疲れ','母が疲れた')`、`映画は疲れた`→評価のまま、両方正しく分岐。なお b734 で green だった理由は結局不明のまま(同じ parse が deterministic に失敗するのになぜ pass したか)——ただし fixture 期待は設計意図と一致しており、本修正で deterministic に pass するようになった。

validation: event suite 1346 bool keys false 0(intrans_third 復活込み)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #736: timed count query の shadow 修正

probe で発見: `昨日何回ジム行った？` が day-listing に化けて全 event を dump——さらに `昨日何回映画見た？`(映画 memory 非存在)にも無関係の event を返す misleading 状態だった。根因: parse_time_query の verb-recall pattern(`昨日何を見たっけ？`用)が `何` 後の `回ジム行っ` を動詞部分として match し count query を shadow。count path は topic-filtered で正しく答えられるのに到達していなかった。`何` 直後の `回` を negative lookahead で除外し count path へ到達——timed count query が topic-filtered echo に、非存在 topic は honest fallback に。verb-recall の day-listing 設計(documented)は非 count query で従来通り。

なお検証過程で intrans_third fixture が b735 で退行したが、parse は変更前後・index 状態にかかわらず同一で fixture 期待と不一致——date-dependent flake の可能性が高く、再実行で因果を切り分けた(詳細は git 履歴)。

validation: event suite 1345 bool keys false 0 は intrans_third 既知問題(下記)を除く、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

**pre-existing known issue(2026-12-15 発見)**: intrans_third fixture(`母は疲れた` → topic `疲れ` 期待)が clean main(#734)でも fail することを確認——#734 battery 実行時は green だったが同日深夜以降 fail に転じた date 依存の問題で、#735/#736 の変更とは無関係(git stash による main 単独検証で因果を切り分け済み)。isolated では parse は常に `('母', '母が疲れた')` を返し fixture 期待 `('疲れ', ...)` と不一致——symptom guard・intransitive regex・normalization は全て単体では正しく動くのに impl では topic `母` になる deep frame-ordering 問題。設計意図(comment 3215)は person-subject experiencer の verb-stem indexing で fixture は正しい——つまりこれは latent code bug であり fixture bug ではない。frame ordering の本格調査は backlog。検証 baseline は「intrans_third 2 key を除く false 0」とする。

## 2026-12-15 #735: が-marked topic evaluation 開通

`駅弁がまずかった` — topic_eval frame の は-requirement は particle-less 境界曖昧性の guard だが、が は topic 境界を明示するため対象外。exclamatory report の自然形。write+query(timeless/は-variant/timed/listing)全形状で echo 確認。cross-particle query(`は`で聞いて`が`の memory)は verbatim surface echo で truthful。なお本変更は #734 の commit に混在していた(battery 開始後の編集——race rule 違反)ため、#735 として fixture 追加+battery を現状態に対して実行し直し検証した。

validation: event suite 1344 bool keys false 0(1595 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #734: bare週末 what-query の resolution

multi-turn leisure probe で発見: `週末何した？` が honest fallback——resolve_bare_weekend の lookahead は粒子(にはの)のみで、最も自然な週末 query 形状(何/なに lead)が対象外だった。range 機構自体は先週末/今週末で実証済みなので lookahead 拡張のみで開通——`週末何した？`→先週末の経験を echo、`週末何する？`→今週末の予定を echo、past/future 方向も既存の suffix 判定で正しく分岐。併せて evaluative query(`Xはどうだった？`)の調査を記録: canonical_user_text rewrite は prompt 層で retrieval 層ではない wrong layer、topic-intent 追加は downstream の action filtering に阻まれ no-op——新規 query type として design-level、撤退して記録。

validation: event suite 1343 bool keys false 0(1594 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

既知の未解決観測: battery の大規模 memory 状態(134 events)では `週末何した？` が range-filter されず全件 enumeration overflow になる挙動を1回観測。isolated 再現(memory 1/9/30/31 events・MEMORY_TODAY 12-15/12-16・relative-frame 混入)では全て正しく range-filter されるため原因未特定——over-inclusive であって lying ではない(列挙内容は全て真の memory)。battery 特有の干渉要因の可能性。再現条件が特定でき次第追う。

## 2026-12-15 #733: timed occurrence yes/no query の systemic lying 修正+見つかった開通

probe で発見: `昨日雨降った` 記憶下で `昨日雨降った？` が denial——timeless なら通るのに timed は全 occurrence 動詞で落ちる systemic class(fixture は timeless しか cover していなかった検出困難な型)。根因: matcher の canonical-surface equality path は `not explicit_time` gate 付き——date verification が parts path 下流にあり、parts を持たない occurrence event は early return でそこに到達しない構造。date verification を helper 化して equality/transitivity-pair/strip_de の3 path に適用。timed query で date 一致すれば echo、wrong-day は正しく denial、timeless も従来通り。併せて `見つかった`(見つけるの対動詞、spontaneous discovery)を occurrence lexicon に追加。

validation: event suite 1342 bool keys false 0(1593 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #732: single-char adj-state event_is_future gate

availability probe で発見: `土曜は暇` は write も storage も正しいのに availability/listing 全系が denial。根因は event_is_future の先頭 regex——topic `[^を]{1,15}?` が最小幅1を要求するため rest が1文字(`暇`)だと action group に何も残らず match 自体が失敗。lexicon には 暇 が登録済みなのに gate で死んでいた latent bug(多文字の 忙しい/空いてる は通るので検出されにくい)。topic を `{0,15}?` に緩めて修正——`土曜は空いてる？`→`はい。12月19日暇。` 開通。

validation: event suite 1341 bool keys false 0(1592 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #731: の予約 variant

appointment には `予定` と同頻度で `予約` を使う(`明日は歯医者の予約`/`25日は美容院の予約`)——copula-plan frame 両方(relative-time/bare-day)に追加。canonical は user の語を verbatim 保持(`の予約`→`の予約`)。plan supersede/cancellation は #730 の機構がそのまま効くことを確認済み(`やっぱり土曜に変えた` で金曜が正しく空き土曜に移動)。

残件(documented): `美容院行くの？` は movement-specific query で copula-plan memory と mismatch——予約は行くことを含意するが memory surface は予約であり semantic inference 層の設計級。`Xの予定ある？` existence yes/no も coverage 外(honest fallback)。

validation: event suite 1340 bool keys false 0(1591 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #730: copula-plan cancellation index key

#728/#729 で開通した copula-plan に cancellation が効かない相互作用 bug を修正: frame の index key が `Xの予定` だったため、cancellation lookup(`映画はやめた` → experience_index.get("映画"))の bare noun key と不一致——write 済み plan が cancel しても残り続ける stale-plan misleading(#629 と同クラス)。index key を bare plan noun に修正し cancellation loop 開通: `土曜は映画の予定` → `やっぱり映画はやめた` → listing が truthful に空に。bare-form `Xはキャンセル`/を-form `Xをキャンセルした` も動作確認。game728/729 の既存 assertion は bare key 期待値に更新。

validation: event suite 1339 bool keys false 0(1590 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49(#729 時点、parser-only 変更)。

## 2026-12-15 #729: bare day-of-month plans — plan/schedule lying 完全解消

#727 調査の残りを全て実装——`24日は彼女とディナーの予定` の write/read 全経路:

1. **write**: copula-plan frame に bare-N日 month inference 追加(`X日はYの予定` shape では date reading が支配的——duration なら `3日間`。plan は future なので当日以降なら今月・過ぎていれば来月)。`24日`→`12月24日` canonical で event storage——fact path 依存を解消
2. **query**: parse_time_query/parse_availability_query に同じ inference(direction は verb suffix で分岐——future form は前方・past form は後方)
3. **lying 根治**: parse_future_yesno_plan_query の garbage-verb guard——verb に digit/何 を含むのは常に fusion garbage(従来は leading-何 のみ guard していて `24日何する` をすり抜け)

開通確認: `24日は何をする？`/`24日何する？`/`24日の予定は？`/`24日は空いてる？`/`24日何かある？` 全て truthful echo——#727 で特定した user-visible lying は全経路で解消。legit yes/no(`歯医者行くの？`)は無影響。

追加(同一 experiment 内): existence frame にも bare-N日(`28日は発表がある`)——が+ある anchor で date reading は unambiguous(duration は が+ある を取らない)。当日 edge 修正(`15日`は来月でなく今日)。validation: event suite 1338 bool keys false 0(1589 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #728: copula-plan frame

#727 の調査を実装に転換: `金曜は彼女とディナーの予定` 等の copula-plan write は generic fact path に落ち、event/plan retrieval 全系から不可視だった(write ack 済みなのに listing も availability も denial——unreachable-memory lying class)。`の予定` suffix は plan の確実な discriminator なので unrestricted-fact swallow リスクなく frame 追加可能。weekday は canonical date(`12月18日`)に正規化され date-driven listing にも載る。`金曜は何をする？`/`金曜の予定は？`/`金曜は空いてる？` 全て echo 開通。fact write(`私の誕生日は3月15日`)は引き続き event frame 外で正しい。

残件: bare `N日` copula-plan(`24日はXの予定`)は duration ambiguity(`3日`=3日間の読みがありうる)で意図的に対象外——fact path 経由で `X日は？` には答えられる状態を維持。`明日はXの予定` は本 frame で開通。

validation: event suite 1336 bool keys false 0(1587 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #727: plan/schedule subsystem 調査(design-level 解析)

listing query 設計作業の調査フェーズで判明した構造:

- `24日は彼女とディナーの予定` の write は parse_event_write ではなく **generic copula/fact path** で storage される(fact key `24日` → value `彼女とディナーの予定`)。`24日は？`/`24日は何？`/verification は全て正しく echo——つまり fact 経路が実質的に plan storage を兼ねている
- availability(`24日は空いてる？`)が正しく動くのもこの storage のおかげだが、イベントとしても index されている形跡があり write 経路は複数の store にまたがっている(要詳細トレース)
- **非対称**: `12月24日は彼女とディナーの予定`(absolute)は write 自体が reject される——bare `N日` のみ受付。`明日はXの予定` も reject。`明日Xに行く予定` は受付(movement future frame)
- **lying 経路の特定**: `24日何する？` は parse_future_yesno_plan_query が verb=`24日何する` という garbage に greedy swallow し、verb filter miss で「その予定は覚えていません」——plan 存在下の denial
- bare `N日` が EVENT_TIME_PATTERN に無いのは duration 単位(`3日`=3日間)との ambiguity が理由で正当——listing query 文脈では ambiguity が無いので query-local な拡張は可能だが、write/read canonicalization の alignment(現在 write は bare 保持、date index 未解決)まで含む設計級

probe 発見の修正候補(優先度順): (a) yes/no plan parser の garbage-verb reject(digit/日/何含有)で lying-denial を honest fallback 化——cheap だが echo にはならない、(b) bare-N日 listing の query-local 解決+events_for_time の date-index 参照——本筋、(c) absolute/compound write 非対称の解消。

このエントリは調査記録——code 変更なし(event suite 1335 keys false 0 は #726 時点で検証済み)。

## 2026-12-15 #726: fact query はどこ？ family

fact vein probe で発見: place-fact(`出身は大阪`/`実家は北海道`)は `は何？`/`は？` では到達できるが自然な `出身はどこ？` は honest fallback——FACT_QUERY_RE に `はいつ？` family はあるが `はどこ？` family が無かった。episodic place query は `どこでXた？` shape で衝突なし。`はどこ？`/`はどこですか？`/`はどこなの？`/`ってどこ？`/`はどこだっけ` 追加で loop 開通。

validation: event suite 1335 bool keys false 0(1586 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #725: ni-drop quantity fusion

repetition probe で発見: `3回ジム行った` → topic `3回ジム` に count 融合——unreachable memory + count query が fused surface を再量化して nonsense doubling(`3回ジムに3回行った`)。existence-drop adjunct extraction と同じ手法で count を canonical prefix に抽出、index key は bare destination。`3回X行った` は self-log で高頻度。server flow で両 query 形 echo 確認(`昨日ジムに3回行った`——自然な語順で doubling なし)。

validation: event suite 1334 bool keys false 0(1585 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #724: occurrence te-chain fusion guard

accident probe で発見: `スマホ落として画面割れた` → topic `スマホ落として画面` で index——canonical は verbatim-truthful だが index key が garbage で natural query 到達不能(unreachable memory behind false ack)。drop-wo frame と同じ medial-te guard を occurrence frame に追加し honest-None 化。multi-event split は design-level 残件。桜咲いた/荷物届いた/電車遅れた等の legitimate occurrence は pin で無退行確認。

validation: event suite 1333 bool keys false 0(1584 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #723: query-side bare interjection strip

query noise probe で発見: `え、映画見た？`/`あれ、…`/`ねえ、…`/`あ、…` が honest fallback——query strip は えっと/えー/あの をカバーするが bare single-char はなし。驚き・躊躇の opener は実対話で常連。comma 必須の alternation branch で拡張——optional だと語頭の え/あ が legitimate noun(映画)を食うため。2箇所の query strip(positive object path/ causal-normalize path)に同一拡張。write/query 両側で interjection coverage が揃った。

validation: event suite 1332 bool keys false 0(1583 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #722: compound-verb つけ resplit

noise probe で発見: `財布見つけた` → topic `財布見`+canonical `財布見をつけた`(nonsense——truth echo corruption)。連用形+つける compound(見つける/寝つける)が drop-wo frame の action lexicon つけた と境界を誤る systemic class。`昨日見つけなかった` 等 negative も surrogate 経由で同じ corruption(`昨日見をつけなかった`)。shared helper `_resplit_tsuke_compound` で positive/negative 両 consumer に stem 移動を適用——`財布を見つけた`/`昨日鍵を見つけなかった` の正しい canonical に。objectless(`見つけた`)は object unknown で honest-None(objectless 設計通り)、`昨日は寝つけなかった` も corruption 解消で honest-None(寝つける objectless intransitive サポートは marginal 残件)。電気つけた 等の legitimate object は pin で無退行確認。

validation: event suite 1331 bool keys false 0(1582 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #721: manner-adverb strip batch

endings probe で発見: `うっかり映画見ちゃった`/`なんとなく映画見た`/`せっかく映画見た`/`わざわざ映画見に行った` が全て topic 融合(unreachable-memory)。全て manner adverb で event-semantics inversion なし——established strip contract で一括追加。`せっかくの` は (?!の|した) guard で保護。`映画見てしまった`(full form)は ちゃった contraction と不整合で honest-None——teしまった normalize は verb-dependent で marginal、documented。`映画見たのよ` 等の語尾も honest-None(marginal)。

validation: event suite 1330 bool keys false 0(1581 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #720: bare まじ strip + epistemic 気がする reject

noise probe で2件発見: (1) `まじ映画見た` → topic `まじ映画` 融合(unreachable-memory)——lead strip は マジで/まじで をカバーするが bare まじ はなし。casual では で なしも普通。boundary lookahead `(?=[一-龥ァ-ン])` で まじめな を保護しつつ strip。(2) `映画見た気がする` → topic `映画見た気`+event memory 化——epistemic uncertainty を fact として記憶する truthfulness 違反。かも/はず/っぽい は既に honest-None なので 気がする を揃えた。epistemic marker の verbatim 記憶+uncertainty semantics は design-level 候補として残る。

validation: event suite 1329 bool keys false 0(1580 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #719: weekday negative movement

negative-state probe で発見: `金曜は飲みに行かなかった` が全て None——negative_write_time が canonicalize してから strict-future check するため、bare weekday が absolute month-day(`金曜は`→`12月11日`)に解決された後 year-inference が possibly-future と誤判定し coherent past negative を circular reject。positive frames は #683 で半分修正済みだったが negative 経路は残っていた(#678 系統の latent bug の最後の枝)。raw word で先に check する順序に修正。`明日は行かなかった`(future+past 不整合)は正しく reject 維持、先週の金曜 compound も開通。

documented gap: bare weekday query(`金曜飲みに行った？`、particle なし)は weekday が topic に融合して denial——write 側も同じ制約なので asymmetric ではないが、casual では particle drop が自然なので coverage 候補。`金曜に`/`金曜は` 付きなら polarity inversion echo が正しく動くことを確認。

validation: event suite 1328 bool keys false 0(1579 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #718: progressive wo-drop

documented gap `部屋探してる` 系の past 側を開通: `資料作ってた`/`本読んでた`——casual は progressive でも を を落とすが progressive frames は explicit-object のみ。chain rewrite と同じ rewrite-with-を+re-parse パターン。te-table 由来の aux 設計ミス(て二重要求)を probe で即検出修正。freq-prefix は exclude(habitual は wo-drop verbatim storage——rewrite すると canonical desync で regression するところだった)。present progressive(`本読んでる`)は wo-ful も None で設計通り asymmetric なし。suru-progressive は te-table に して なしで競合なし確認。

validation: event suite 1327 bool keys false 0(1578 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #717: weekday future availability write

user-listed gap `日曜は空いてる` の残件を閉鎖。query 側は既に動いていたが write 側が死んでいた: `日曜は空いてない`/`土曜は忙しい` が全て None——is_strictly_future_write_time が bare weekday を意図的に False にする設計(past frame guard では tense-directed に past なので正しい)だが、future_adj frame は non-past adjective のみ match するため bare weekday は言語学的に必ず upcoming=future。frame 側で weekday whitelist を追加。date resolution は双方向正しい(日曜 write→12/20 future、日曜…かった→12/13 past)。server flow で loop 確認: `日曜は空いてない` write→`日曜は空いてる？`→`いいえ。12月20日空いてない。`、`土曜は忙しい`→`いいえ。12月19日忙しい。`、予定なし曜日はhonest unknown維持。

validation: event suite 1326 bool keys false 0(1577 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #716: long-vowel place peel corruption

shopping probe で発見: `スーパーで牛乳買った` → topic `ーで牛乳`+canonical `ーで牛乳をスーパ買った`(nonsense——write 成功なのに全 query denial の lying-class)。#646 の hiragana fragmentation peel(`おでん`→おで+ん の根治)が charset `[ぁ-んー]` に長音を含むため `スーパーで` の `ーで` を fragment と誤認。デパート/カフェ/駅ビルは endchar が長音でないので無事だった——長音終わりカタカナ地名全般の systemic corruption。guard「peel segment に真のひらがな必須」で修正。おでん/おにぎりの既存 fragmentation 動作は pin で無退行確認。wo-ful/wo-drop 両経路で発生していた(共有 helper なので一括修正)。

validation: event suite 1325 bool keys false 0(1576 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #715: chain lead-adjunct strip

evening-routine probe で発見: `帰りにケーキ買って帰った`/`帰り道にコンビニ寄った` が honest-None——object frames は per-frame で lead strip するが wo-drop chain pre-frame は un-stripped content で走り、adjunct が chain topic に融合して全体不成立。strip_event_lead_adverb を chain candidate に適用+`帰り道に` を lead lexicon に追加。3 形態(plain/帰りに/帰り道に)で parse 確認。帰りにの nuance 喪失は object frame と同じ truthfulness contract。

validation: event suite 1324 bool keys false 0(1575 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #714: ついでに lead-strip corruption

lead-adjunct probe で発見: `ついでにパン買った` → canonical `パンをでに買った`(nonsense——truth echo なので user-visible corruption)。bare `つい(?!さっき|に)` strip が ついでに の つい のみを食い、`でに` を表面に融合していた。`ついでに` を独立 entry 化+`つい(?!さっき|に|で)` guard で修正。ついに/つい/ついさっき の既存挙動は無退行を pin。

validation: event suite 1323 bool keys false 0(1574 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #713: benefactive chain あげた

family multi-turn probe で発見: `おもちゃ買ってあげた` が honest-None——wo-ful は parse 済みで、#666 の wo-drop chain tail alternation が くれた/もらった のみで あげた/あげました なし。doing-for-others は family self-log で くれた と同頻度。tail alternation に追加し開通。残: `帰りにおもちゃ買ってあげた` の lead-adjunct+chain 複合は honest-None(marginal)。

validation: event suite 1322 bool keys false 0(1573 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #712: existence-drop adjunct extraction

#711 の fuzz で発見: `駅で事故あった`/`仕事終わりに飲み会あった` が place/temporal adjunct を topic に融合して index(`駅で事故`)——echo は truthful だが plain query で到達不能な unreachable-memory(user-visible lying-by-omission)だった。occurrence frame の place-lead と同じ手法で adjunct を canonical prefix に抽出し、index key は bare noun に。`事故があった？` で `昨日駅で事故があった` と echo されることを確認。

documented gap: drop 形 query(`事故あった？`)は依然 miss——raw-body fallback の surface match が adjunct を許容しない。query-side existence 正規化(drop→が-form)は raw-body path が original content を使う構造のため dispatcher 正規化では届かず、handler レベルの rewrite が必要——リスク評価して未着手。

validation: event suite 1321 bool keys false 0(1572 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #711: positive existence が-drop 開通(#599 negative の部分的成功)

#599 は occurrence verbs への あった 追加で negative echo を破壊し revert だったが、今回調査で**構造が変わっていた**ことを発見: positive existence frame(が-full・time 必須)は既に存在し、negative echo も positive query で正しく動いていた。gap は が-drop 形のみ——専用 drop frame を追加し canonical を が-full と同形にすることで matcher 変更不要で開通。これは #599 が指摘した正しい方向(dedicated frame)そのもの。

重要な判明事項: positive existence query は parse_positive_casual_event_query が None を返し、全て raw-body fallback path で処理される——surface ベースの echo は positive memory で正しく動く。guards: 合/当/出-ending topics(巡り合った/助け合ったは複合動詞で existence ではない)、len>=2。

pre-existing edge(今回非依存・backlog): negative memory(`食パンがなかった`)存在下で drop 形 positive query `食パンあった？` は negative echo されない——raw-body fallback の polarity inversion が が-form 依存で、drop query `食パンあった` の inversion は `食パンなかった` となり stored `食パンがなかった` にマッチしない。が-full query `食パンがあった？` は正しく echo される。修正は inversion の drop-tolerant 化。

残 inconsistency(documented): timeless が-full positive(`会議があった`)は time 必須で reject だが、drop timeless(`会議あった`)は episodic 読みで accept——episodic 引数は両者に同等に適用できるが、が-full の緩和は別設計判断として未着手。

sanctioned pin update 2件: game599_atta_unknown_ok(#599 の honest-None pin——意図的な behavior 変更のため正しい parse assertion に更新)、koto_shigoto_ok(同型)。`明日いいことあった` の future rejection は維持。

validation: event suite 1320 bool keys false 0(1571 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #710: wo-drop lexicon batch(止めた/選んだ/詰めた)

coverage census(日常 routine 30 文)の honest-None から小さい batch を消化: 目覚まし止めた/服選んだ/弁当詰めた——wo-ful 形(`服を選んだ`)は既に開通していたので wo-drop lexicon のみの不足。te-neg 込みで追加。続く probe で 辞めた/決めた も同型と判明し追加——ひらがな やめた は lexicon にあったが kanji script はなく cross-script lexicon hole(wo-ful kanji は parse 済み)。

併せて probe した query 確認タグ系(よね/でしょ/かな/んだよね/っけ/じゃん)は全開通——query 側 coverage は深部に到達。`読み始めた` 等の composite-verb+object は `本読みを始めた` に canonical される awkward-but-truthful 状態(意味はほぼ等価——corruption とは言い切れない、documented)。bare `始めた` が stem-topic `始め` に index される latent corruption は単動詞入力の稀少性から low priority。

census の残り honest-None: `乗り遅れた`(composite verb)、`座れた`(potential)/`立ってた`、`家ついた`(ひらがな動詞——着/付/就 ambiguity で skip 確定)、`歯磨きして寝た`(chain 設計級)、`寝つけなかった`(potential negative)、`遅刻しそうだった`(documented)、`満員電車だった`/`残業でへとへと`/`気づいたら朝だった`(state/idiom)。corruption は引き続きゼロ——lexicon 逓減と設計級のみが残る段階。

validation: event suite 1319 bool keys false 0(1570 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #709: daypart-compound corruption guard

multi-turn probe(仕事シナリオ)で発見: `朝会で進捗報告した` → echo `今日会で進捗報告した`、**`朝礼で連絡した` → `今日礼で連絡した`、`朝夕食べた` → topic `夕`+`今日夕を食べた`**——bare-daypart strip が lexicalized compound(朝会/朝礼/朝夕)の先頭文字を time prefix と誤認し date 語に置換する systemic corruption class。#643 昼休みと同族だが今回は置換型で echo 自体が nonsense になる user-visible lying。

根本的には prefix reading(`朝ジョギング`——正当)と compound reading の区別が必要で、regex frame には lexical knowledge がない。truthfulness 優先で wrapper guard: 入力が whitelist compound(朝会/朝礼/朝食/朝刊/朝市/朝夕/朝風呂/昼食/夜食/夜会/夜勤/朝勤)で始まり canonical が compound を保持していない parse を reject——honest-None 化。確認: legit prefix(朝ジョギング/朝散歩)無影響、object frame が正しく処理する `夜食食べた` も無影響。

coverage cost(honest-None のまま): `朝会でXした` 型の place 用法全般。compound-aware な正式対応は設計級——time strip 前に compound mask する方式が候補だが charset 絡みで複雑。

validation: event suite 1318 bool keys false 0(1569 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #708: household wo-drop verbs batch

multi-turn probe(家事シナリオ)で `でも雨降ってきたから取り込んだ` が不通——原因は単純に 取り込んだ の lexicon 不足(causal 複文 `XからY` の分割は別途設計級)。household 動詞を batch probe し 取り込んだ/掃いた/絞った/叩いた を追加(te-neg 込み)。corruption なし。

発見したが見送り: `水やりした` —— や-並列 guard(`AやB` listing fusion 防止)が noun 内部の や に false positive。guard を緩めると listing corruption が復活する trade-off で、whitelist 式の例外は保守コストに見合わず honest-None のまま。頻度も中程度。

残 backlog: causal 複文(`雨降ってきたから取り込んだ`——複文分割は設計級)、no-anaphora(`新しいの買ってきた`——discourse 級)。

validation: event suite 1317 bool keys false 0(1568 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #707: あとで connective strip corruption 修正

multi-turn probe( social/future シナリオ)で発見: future-plan 会話で `あとでスーパー寄る` が **`明日でスーパーに寄る予定` という nonsense canonical で topic `でスーパー` に index** される user-visible corruption。原因: DISCOURSE_TIME_CONNECTIVE_RE の bare あと に で/から/は の lookahead guard がなく、`あと` だけ剥がれて粒子 `で` が残る。interjection strip 側(1385)には既に guard があった——片側だけの修正漏れ。guard 追加で honest-None に。connective 用法(`あと映画見る`)は生存確認。

併せて修正: **query-side ごはん→ご飯 正規化**——#706 の write-side 修正で記憶は正しく index されるようになったが、ひらがな query `朝ごはん食べた？` は内部 は で query-frame charset を破断し write-reparse fallback に届かず honest-None だった(kanji query は echo——script で応答が変わる inconsistent coverage)。positive/negative 両 dispatcher の先頭で正規化。fixture は save/restore 方式(朝ご飯は既存 fixture で使用中——live mutable list なので list()/dict() copy で capture)。

残 backlog: bare future movement(`スーパー寄る` time なし)、`あとで` の relative-future time word としての正式対応(現状 honest-None)。

validation: event suite 1316 bool keys false 0(1567 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #706: occurrence mid-position adverb strip + 残った lexicon

probe(回復シナリオ)で発見: `風邪やっと治った` が topic `風邪やっと` に融合 corruption——lead adverb strip(#546等)は文字列先頭のみカバーし、topic 後の mid-position は素通しだった。occurrence frame consumer で topic 末尾の やっと/ようやく/ついに/遂に/結局 を strip。bare-adverb objectless 入力(`やっと治った`)は strip で空になり honest-None 維持。併せて 残った/残りました/残ってた/残っていた を occurrence lexicon に追加(`シチュー残った`/`仕事残ってた` 開通)。

続けて probe した object/intransitive frame でも同型を確認し、global mid-position strip(やっと/ようやく/ついに/遂に/結局、先頭以外)を `_parse_event_write_impl` の入力正規化に追加——`レポートついに書いた` が garbage stem-topic `書き` に index される user-visible corruption を修正し、`カレーやっと食べた` 等の object frame honest-None gap も同時に開通。adverb drop は lead strip と同じ truthfulness contract(nuance 喪失・意味 inversion なし)。実装注意: re.sub の replacement に `""` を使うと octal escape で chr(1) に化ける——`r"\g<1>"` を使う。

併せて発見し修正: `昼ごはん食べなかった` が topic `ご` canonical `今日ごをん食べなかった` に corrupt——ひらがな ごはん の は が**全 frame の** topic charset を破断する systemic 問題で、`ごはんを食べた` すら honest-None だった(超高頻度語が全経路で死んでいた)。write 入力正規化で ごはん→ご飯(観→見と同じ contract——意味同一の script variant、query も同じ write canonicalization を通るので kanji surface で会合)。食べた/炊いた/残った/negative/copula 全経路開通。echo は kanji script になる trade-off あり。

残 backlog: `残ってる`/`咳残ってる` の present-progressive state(occurrence frame は past のみ)、`風邪ひいてた` object-verb episodic progressive(documented 設計級)。

validation: event suite 1314 bool keys false 0(1565 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #705: cooking wo-drop verbs + す-verb suru-fusion corruption 修正

multi-turn probe(在宅勤務シナリオ)で発見: `卵蒸した` が topic `卵蒸` の nonsense canonical で記憶される corruption——**未収録の す-動詞 wo-drop 入力が suru frame に落ちて融合する systemic class**。object+す-verb は casual 日本語で高頻度(蒸した/沸した/乾した/浸した 等は無数にありうる)で、lexicon 追加は whack-a-mole だが現実解。cooking batch(茹でた/蒸した/炒めた/煮た/揚げた/浸した+te-neg)を追加し `勉強した`/`料理した` の genuine suru compound は無影響を確認。

構造的残件: 他の未収録 す-verb(乾した/沸した/漬した 等)では同じ corruption が再発しうる。suru frame に「noun が既知の suru 名詞でなければ reject」する guard は legitimate novel compound を壊す trade-off があり未実装——設計級。漸進的には probe で見つかるたび lexicon 追加が現実的。

同 probe で判明した残 gap(honest-None): `風邪ひいてた`(object-verb episodic progressive——documented backlog)、`咳残ってる`/`残った`(occurrence lexicon)、`昨日やっと治った`(やっと adverb+objectless occurrence)。

validation: event suite 1313 bool keys false 0(1564 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #704: cross-script noun 正規化(user-visible lying 修正)

#703 で判明した backlog を即消化: `おなかすいた` write 成功なのに漢字 query `お腹すいた？` が denial する user-visible lying。transitivity_normalized_flat に noun script 正規化(のど→喉・おなか→お腹)を追加——両側が deterministic に kanji 正規化されるため same-script 比較は不変で、collision はもともと同一イベントの文字列同士のみ。身体部位名詞は script が揺れる高頻度領域。

設計メモ: #596 の動詞正規化は write 時 canonical への変換だったが、noun は echo の verbatim 性を保つため matcher 側で正規化——write surface はユーザーの script を保持する。

validation: event suite 1312 bool keys false 0(1563 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #703: のど渇いた contraction variants

probe 発見: symptom contraction table に `喉渇いた` はあるが `のど渇いた`(ひらがな topic 形)がなく inconsistent coverage hole——両者は等しく一般的。`のど渇いた`/`のどが渇いた`/`のどが乾いた`/`喉が渇いた` を追加し same-script loop 閉結。

判明した backlog: cross-script noun 正規化——`喉渇いた？`(漢字 query)が `のど渇いた` 記憶にマッチしない。#596 の動詞正規化は noun script をカバーしない。matcher の flat 比較で noun の script 正規化を行う設計が必要(お腹/おなか、喉/のど、胸/むね 等)。

validation: event suite 1311 bool keys false 0(1562 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #702: temporal-nominal adjunct + movement 開通

#701 backlog の中で最高頻度: `仕事終わりにジム行った`/`学校の帰りにカラオケ寄った`——ni-drop frame の topic charset が に を跨げず honest-None だった。manner group と同じ機構で temporal-nominal adjunct group(`X上がり/終わり/帰り+に`)を追加し canonical surface に verbatim 含有。object 系 frame は place chain が既に adjunct を吸収していた(#701)ため movement のみの gap だった。

残 backlog: te-form+すぐ(`起きてすぐ水飲んだ`)、`X前に`+intransitive(`朝ごはん前に走った`)、`のど渇いた` contraction。

validation: event suite 1310 bool keys false 0(1561 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #701: temporal-nominal adjunct は peel しない(風呂上がりに corruption)

probe 発見: `風呂上がりにビール飲んだ` → topic `がりにビール` + surface `がりにビールを風呂上飲んだ` の **severe corruption**(ack は返るが記憶は nonsense)。#688 の hiragana-place peel が temporal nominal `上がりに` を noun fragment と誤認し語を引き裂いていた。drop-wo regex 自体は正しく parse していたため canonicalization 段の corruption として検出が遅れた型。

修正: peel に temporal-nominal exemption(`上がりに/終わりに/帰りに/前に/後に` 終わりの place は剥がさない)。unpeeled surface は adjunct を verbatim 保持し truthful。`おにぎり` の正規 peel は無退行。

coverage backlog(全て honest-None で corruption なし): temporal-nominal+movement(`仕事終わりにジム行った`)、te-form+すぐ(`起きてすぐ水飲んだ`)、`X前に`+intransitive(`朝ごはん前に走った`)、`のど渇いた` symptom contraction。これらは adjunct を時間式として扱う設計が必要。

validation: event suite 1309 bool keys false 0(1560 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #700: object-first chain retrieval(薬飲んで寝た → 薬飲んだ？)

probe 発見: `薬飲んで寝た` は write も正しく canonical(`薬を飲んで寝た`)なのに `薬飲んだ？` が denial——**user-visible lying**。原因: naive parts split が chain の te-form を object slot(`飲んで`)、tail 動詞を action slot(`寝た`)に入れるため、first-action query が action 比較で落ちる。chain-aware matcher は intransitive chain(action slot の chain)のみ対応で object-first chain は盲点だった。

修正: object slot が ACTIVITY_TE_ACTIONS の te-form と一致する場合、first-action の past 形と query を比較。echo は full chain verbatim で truthful。tail-action query(`寝た？`)は topic key が異なるため multi-event indexing の設計級 backlog に残る。negative control: 無関係動詞は reject 維持。

validation: event suite 1308 bool keys false 0(1559 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #699: manner te-adjunct + movement(歩いて帰った/走って学校行った)

probe 発見2件: (1) `歩いて帰った` が全 frame をすり抜ける honest gap——chain frame は object 前提、intransitive に manner group なし、adverb strip は te-form 非対応。高頻度 casual 形。(2) `走って学校行った` が topic `走って学校` に **latent corruption**——ni-drop frame が manner te-form を destination topic に融合。echo は偶然正しく見えるため検出困難な型。

修正: ni-drop frame に manner group(歩いて/走って/泳いで/自転車で)追加+canonical surface への含有、bare movement home には専用 verbatim frame を追加。両 loop 閉結、echo truthful。

validation: event suite 1307 bool keys false 0(1558 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #698: clock/time expression は movement destination でも memory topic でもない(systemic corruption cluster)

probe で systemic corruption cluster を発見: `3時に着いた`/`5時に出た`/`6時に始まった` 等 clock+intransitive/movement verb の write が **topic=時刻式**(`3時`)で index されていた——到達不能で意味のない記憶(corruption class: ack は返るが query 不能)。`3時に大阪着いた` は正しく parse されるため検出が遅れた。根因: movement frame 群の topic charset は digits を許容し、past movement verb には clock group がない。

さらに連鎖 corruption: `昼過ぎに出かけた`——bare daypart strip が 昼 を食い、残りの `過ぎに` が movement frame に topic `過ぎ` として capture される二段 corruption。daypart+過ぎ/すぎ/ごろ/頃 は複合時間名詞。

修正: (1) canonical_event_topic に clock-topic guard、(2) movement consumer 5箇所の guard に時刻式+daypart時間名詞の reject を追加、(3) bare daypart strip が 過ぎ/すぎ/ごろ/頃 前では発火しないよう lookahead 追加。全て honest-None に変換——`昨日着いた` bare arrival 自体が未対応のため coverage 損失なし。bare arrival/clock+bare arrival の proper support は coverage backlog。

validation: event suite 1306 bool keys false 0(1557 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #697: suru cross-aspect matching(aspect-mismatch の安全部分集合)

#696 で記録した設計級 backlog の安全部分を実装: `昼寝した？`(completive query)が progressive 記憶 `昼寝してた` を denial していた。progressive_base_action に suru 進行形の正規化を追加——`してた/してる/している/していた/しています` → `した`。し は suru 語幹で plain-past 動詞に してた 終わりは存在しないため **衝突ゼロ**。

object-verb 進行形(`食べてた`)は意図的に除外——`捨てた` のような te-stem ichidan plain past と区別不能で、原作者の documented な保守的判断を維持。この制約分析も research-log に残す: symmetric reduction は same-form matching を壊さないが、false positive の構成可能性を完全には排除できない(同 topic key 内で異動詞が同 stem に reduce する例は構成困難だが証明不能)。honest backlog として残る。

副次効果: habitual 進行形記憶(`毎日昼寝してる`)に対する completive query も開通。negative control: desire/無関係 topic は reject 維持。加えて no-parts fallback にも aspect-strip 比較を追加(len≥2 guard 付き、parts を持たない surface 用)。

validation: event suite 1305 bool keys false 0(1556 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #696: daypart-compound protection の進行形穴(`昼寝してた` corruption)

probe 発見: `昼寝してた` → topic `寝` + surface `今日寝してた` に **corrupt**(lying-class——記憶は取られるが意味が変わり query 到達不能)。lexical_daypart_compound の guard は `昼寝+した/する/を` のみカバーし、進行形 `してた/してる/している/していた` が穴だった。昼が daypart として strip され残りが progressive frame に parse される。

修正: guard の action list に進行形・完了形を追加。write parse が `('昼寝', '昼寝してた')` に正しくなり loop 閉結。

判明した設計級 backlog: aspect-mismatch cross query——`昼寝した？`(completive)が progressive 記憶 `昼寝してた` を denial。echo は verbatim なので truthfully 答えられるはずだが、aspect 緩和の over-match リスク設計が必要。

validation: event suite 1304 bool keys false 0(1555 checks)、realworld FAIL 0 維持、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #695: bare object progressive query 開通(godan 進行形の構造的 blind spot)

probe で発見: `新聞読んでる？`/`牛乳飲んでた？` が記憶存在下で fallback。二つの独立した構造的原因:

1. **godan 進行形の entry regex blind spot**: woless parser の entry regex が `てる/ている` のみ——godan 動詞の te-form は で/って/いで で終わるため `読んでる`/`買ってる`/`泳いでる` が parser に **入ることすらなかった**。ichidan(食べてる)だけが通る半分の coverage だった。entry alternation に godan 進行形語尾追加。
2. **past-progressive wo-drop query**: `牛乳飲んでた？` は を を落とすのが自然だが episodic object-progressive write frame は を 必須——raw parse 失敗時に を 挿入 retry を追加。

habitual-probe trigger も同じ blind spot を持っていたため同時拡張。negative control: 無関係 topic は honest fallback 維持。

validation: event suite 1303 bool keys false 0(1554 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #694: benefactive request は plan yes/no query ではない(realworld FAIL 根治)

realworld stress で長期間 FAIL していた `犬を教えてくれる？`/`犬について教えてもらえる？` 系5件の根因を特定修正: parse_future_yesno_plan_query が request-benefactive 形(`てくれる/てもらえる/てください/てほしい`)を plan query の動詞として capture し、知識リクエストに **schedule denial** を返していた(lying class——応答 type が完全に間違い)。`Xを教えて` 単独では正しく動いていたため検出が遅れた。

修正: verb capture が benefactive request 接尾辞で終わる場合は None を返し fact-query path に委譲。ambiguous な構文(「犬について教えてくれる?」=过去の確認とも読める)だが、孤立発話では request 読みが支配的。plan yes/no query は無退行を確認。

validation: event suite 1302 bool keys false 0(1553 checks)、realworld stress FAIL 5→0、correction/count/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #693: object-habitual place adjunct + matcher strip の remainder 検証

#692 の続き: object-ful habitual(`毎朝駅で新聞読んでる`)にも place fusion が残っていた——object frame に place group がなく index topic が `駅で新聞` に corrupt。place group 追加。

より重要な構造修正: matcher の adjunct chain strip が **godan te-form を食う** ことを発見。`Xで` strip は lazily 最初の で に止まるはずが、regex の optional group は match を優先するため object+te-form 全体(`新聞読んで`)を place として消費しうる——te-form が で 終わるため。修正: strip 後の remainder が verb fragment(`る/た/んで` 等)または2文字未満なら strip を reject する検証を追加。これは #688 の語内 particle 問題と同じクラスの regex 設計罠。

判明した既存 honest gap: bare object-progressive query(`新聞読んでる？`)は place 無関係に未対応——fixture は freq-form query を assert。realworld の `犬について教えてくれる` 系 paraphrase 5件 FAIL は #692 時点で既存(knowledge query 系の gap、退行ではない)。

validation: event suite 1301 bool keys false 0(1552 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #692: habitual place adjunct 開通(write+retrieval 両側)

#691 の教訓適用で即発見: `毎日ジムでスクワットしてる` — write 側が place を index topic に融合(`ジムでスクワット`)。episodic progressive frame には place group があったが habitual 系にはなかった。place group 追加(freq+place+companion+activity の自然語順に対応)。

retrieval 側も同時に修正必要だった: object slot の freq strip を freq+place+companion chain strip に拡張、habitual fallback 比較も同様に。verbatim surface 設計では adjunct は全て matcher が寛容する必要があることを再確認。negative control: 無関係 activity は reject 維持。

validation: event suite 1300 bool keys false 0(1551 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #691: habitual+companion fusion 修正(#690 同クラス sweep)

#690 の companion fusion は habitual frame にも存在した: `毎日弟とゲームしてる`/`毎日弟と野菜食べてる` が topic `弟とゲーム`/`弟と野菜` に融合。両 freq frame に companion group 追加。

さらに retrieval 側にも2段の companion 非対応があった:
1. habitual fallback 比較(matcher 末尾)—— companion 介在で rest 不一致
2. **parts 経路の object slot**(より根本)—— naive split が `毎日弟と` を object slot に融合し、freq_object_pair(freq 同士の緩和)に合致せず hard reject。fallback 以前に門前払いだった。freq+companion strip で正規化

negative control: 無関係 activity(テニス)は引き続き reject。

教訓: verbatim storage の habitual/progressive 系は adjunct(companion/place)が surface 内に残る設計なので、matcher 側の adjunc 寛容性が開通の bottleneck——write 側を開けても retrieval が追いつかないと user-visible lying になる。

validation: event suite 1299 bool keys false 0(1550 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #690: progressive+companion fusion 修正(user-visible lying)

companion fuzz batchで発見: `昨日弟とゲームしてた` — suru-progressive frame に companion group がなく、topic charset は と を除外しないため companion が topic に融合(`弟とゲーム`)。canonical は verbatim で truthful だが index が non-word になり、plain query `ゲームしてたっけ？` が**memory 存在下で denial**——user-visible lying(companion query は別経路で取れる潜伏まぎらわしさ付き)。

修正: companion pattern 追加(EVENT_COMPANION_CORE+と)。non-progressive suru や place との複合も正しく分割。canonical は verbatim 温存で companion 情報も失われない。

併せて fuzz 記録: `昨日みんなで食べた` は topic `食べ` stem corruption(みんなで collective adjunct 未対応——honest 側に倒すか coverage かは backlog)、`昨日先生と話した` の topic `話` は suru 語として言語学的には正しい。

validation: event suite 1298 bool keys false 0(1549 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #689: time-word swallow 修正(にんじん corruption)

corruption fuzz(particle含有ひらがな名詞 batch)で発見: `昨日にんじん買った` → canonical `んじんを昨日に買った` —— place chain が backtrack で**時刻語 昨日 を呑み込み**、語順の broken な garbage canonical を truth echo(lying-class)。にんじん等の particle 始まり名詞で発火。

修正: place が時刻語で始まることは決してない——re-interpretation として時刻語を time slot に strip し、残 fragment を topic に再融合(`に`+`んじん`)。drop-wo 経路に適用。legit place(コンビニで)・time なしは無傷。

併せて測定: うに/かに(に終わる2字ひらがな名詞)は charset 除外で latent corruption(verbatim surface は truthful・自然 query で正しく echo されるが index が動詞語幹)——user-visible では正しいため既知限界として backlog。おはぎ/はがき(は含有)は charset 上 parse 不能で honest reject——coverage casualty だが lying ではない。

validation: event suite 1297 bool keys false 0(1548 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #688: hiragana object-internal particle peel 一般化(おにぎり corruption 根治)

multi-turn probe(通勤シナリオ)で重大な lying-class 発見: `朝コンビニでおにぎり買った` → echo `今日ぎりをコンビニでおに買った` —— place chain が おにぎり の語内 に を adjunct として消費し garbage canonical を**truth として echo**。#646 のおでん修正は を-frame のみかつ fullmatch だったため、(a) katakana place との chain(コンビニで+おに)で回避、(b) wo-drop 経路は無防備、の2つの穴が残っていた。

修正: peel を segment-exact に一般化——place chain の末尾がひらがな adjunct(内部に で/に/へ を含まない 1-6 字+particle)なら語内 particle として topic に再融合し、chain 上の本物の place(コンビニで)は温存。shared helper(_refuse_trailing_hiragana_place)として module 級に置き を-frame/wo-drop 両経路に適用。うちで/いえで のひらがな home place は従来設計どおり fusion 側の casualty(両経路で一貫)。

残件: `朝市場でうに買った`(2字 object)が topic `買い` に corrupt する別 bug を発見——drop-wo 以外の frame 由来、未調査(backlog)。

validation: event suite 1296 bool keys false 0(1547 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #687: te-continuity fragment topic 根治(wrapper guard)

#686 の class sweep で発見: `本読んでて寝落ちした`(て補助連鎖)が topic `て寝落ち` という fragment に corrupt——lazy charset は を/は/が/に/へ を除外するが て/で を除外しない systematic hole。index が non-word になり自然 query では到達不能(lying-class)。

修正: parse_event_write を wrapper 化し、topic がひらがな て/で+漢字で始まる parse を一律 reject(本物の名詞に存在しない形状——ひらがな topic てがみ等は全ひらがななので無傷)。wrapper は再帰呼出にも一律適用されるため segment 分割由来の garbage も遮断。legit chain(`本読んで寝落ちした`)・bare(`昨日寝落ちした`)は温存。

て/で始まり topic が受け入れられうる全 frame を個別 audit しなくて済む構造修正——今後追加される frame にも自動適用される。

validation: event suite 1295 bool keys false 0(1546 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #686: te-form って fact-write steal + hallucinated generative ack 修正(二重 lying-class)

probe(夕飯シナリオ)から派生調査で発見した2件の truthfulness defect:

1. **te-form って steal(更重い方)**: `電車止まってて会社休んだ` — 動詞の te-form(止まって)+て補助の連鎖を、quotative/topic って として誤分割し garbage fact(電車止ま=て会社休ん)を knowledge に store したうえ ack。generic_fact_parts の って-match で value が裸の て/で始まりの場合は動詞連鎖なので reject。は-marker は動詞に含まれえないため無傷、でかい等の legit value も温存。

2. **hallucinated generative ack**: parse 不能な過去形 write に generation が訓練された write-ack(はい。)を無根拠コピー——記憶は存在しないのにユーザーは保存されたと信じ、後の query は全て denial する systemic な misleading。生成後 guard: bare ack+parse不能+過去形 statement+非 query なら honest fallback に置換。fact-write deterministic ack(is_fact_write経由)は1の修正でそもそも発火しなくなった。

検証: chain unparsed は honest fallback・knowledge 無污染、legit fact write(犬はかわいい)は ack+recall 両存。

validation: event suite 1294 bool keys false 0(1545 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #685: wo-drop が-stem verb steal 修正(`鍋焦がした` symptom frame 横取り)

probe(夕飯シナリオ)で発見: `昨日ハンバーグ焦がした` が topic `ハンバーグ焦` という non-word に corrupt——symptom frame の lazy topic+`がした` 動詞列挙が、がを語幹に含む drop-wo 動詞(焦がした/倒した/直した等)の object write を横取り。index が non-word になるため**いかなる自然 query でも到達不能**な lying-class corruption。#583 の pin(鍋焦がした)も実は corrupt したまま通っていた(write/query が同じ corruption を共有し echo が一致する潜伏型)。

guard: symptom verb が した/しました のとき、body が object+drop-wo 動詞に再分割できるなら drop-wo に譲る。legit symptom(`頭痛がした`)は影響なし。

併せて修正: nominalizer-の confirmation(`焦がしたの覚えてる？`)—— の が topic に融合するのを strip(た/だ anchor で名詞のは無傷)。ただし objectless query vs object-ful memory の照合自体は design-level gap で honest fallback のまま(backlog)。

validation: event suite 1293 bool keys false 0(1544 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-15 #684: embedded-か yes/no recall query (`食べたか覚えてる？`) 開通 + pipeline gate ordering 修正

probe(雪の日シナリオ)で発見: `読書してたか覚えてる？` — yes/no 確認の embedded-か 形(か名詞化+覚えてる frame、casual で中頻度)が全落ち。positive/negative 両方で body 全体が fake topic(`食べなかったか`)に製造され lying-class denial。

構造: strip を parse_negative/parse_positive 内部に入れても**不十分**——topic 抽出(parse_experience_casual_query)の negative-ending gate が strip 前の形で判定するため embedded 形は gate を通らず generic fallback に落ちる。修正は最上流(parse_experience_casual_query 冒頭)での strip + 両 parse 内部 strip(defense in depth)。unknown は引き続き honest fallback。

併せて probe 記録: `朝起きたら雪積もってた`(when節 write)・`昼ごはんは鍋にした`(meal decision copula-variant)・`電車止まってて会社休んだ`(te-chain+因果)は write 側 design-level gap として honest fallback/無記憶——後者は「はい」応答だが parse None で記憶されない(嘘ではないが ack が misleading——ack semantics の既知限界)。

validation: event suite 1292 bool keys false 0(1543 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49。

## 2026-12-13 #683: weekday past write systemic circular-reject 修正

probe で発見: `土曜はゲームしてた`/`土曜日にゲームしてた` が progressive frame で全 reject。#678 で ni_drop に pointwise 修正した circular reject と同根——bare weekday は tense-directed(過去形なら直近の過去曜日)なのに is_strictly_future_write_time が future=True year-bump inference で再評価し coherent な過去 write を reject していた。同関数は 12+ の past-frame guard(weather/emergence/occurrence/attend/composite/money/release/こと)で共有されているため systemic に修正: bare weekday(単独曜日±daypart±に/は)は strict-future 判定で常に False——past-frame guard 内では write 自身が方向を供給するため circular にならない。`明日ゲームした` は依然 reject(明日 は inherently future)。併せて probe 済み: progressive frame の weekday canonical は verbatim 保持で date 解決されない(surface は truthful、date 検索精度は劣る——backlog)。

### validation

- event suite 1291 bool keys false 0(1542 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #682: clock+drop-frame composite——`昨日9時に小児科行った`/`昨日10時に手袋買った`

probe で発見した3件の構造修正:

1. **clock+wo-drop obsolete rejection**: `昨日9時にコーヒー飲んだ` は意図的 reject だったが、clock_only_place 機構(pre-object clock は event time として正しく canonical 化)の整備後は obsolete になっていた。reject 撤廃し pin を正当更新(#605 pattern——truthful loop 検証済みを記録)。
2. **ni_drop movement clock**: `昨日9時に病院行った` が reject——clock group 追加で開通。future plan も `明日9時に病院行く予定` と正しく。
3. **clocked-memory plain-query denial**(lying-class): `昨日10時に手袋を買った` memory に `手袋買った？` が denial——object_event_action_parts が clock prefix で parse 不能だった。clock は extra precision(同じ event)なので extractor で strip——plain query は superset question として到達、何時 query は verbatim surface を読む両立。

ごろ/頃/半 の に-less clock も開通(`昨日9時ごろコーヒー飲んだ`——従来 topic 融合 corruption)。fixture collision(帽子 count 3)で一度退行を踏み無使用 noun rule を再確認。

### validation

- event suite 1290 bool keys false 0(1541 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #681: embedded-か listing query——`昨日何してたか覚えてる？`

probe で発見した lying-class: か-nominalized listing query(`昨日何してたか覚えてる？`)が未対応で `何してたか` 全体が fake topic に融合し、memory 存在下で denial。parse_time_query に embedded-か 経路を追加——empty case は honest fallback 維持。併せて probe 済み design-level: `咳出る？` 等の症状動詞 non-past query が bare future yes/no(#675)に capture されて `その予定は覚えていません` と応答型違いになる件(症状動詞は present-state 読みが支配的——movement 系の future 読みとの区別は semantics 必要)、`喉痛くて病院行った` の cause-adjunct が topic index されない件(喉 で query すると denial——adjunct 副次索引は設計級)。

### validation

- event suite 1289 bool keys false 0(1540 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #680: progressive-past occurrence/weather——`電車遅れてた`/`雨降ってた`

multi-turn probe(commute domain)で発見: occurrence/weather write frame に てた/ていた 形不在で `昨日電車遅れてた`/`昨日雨降ってた` が write 自体 reject。progressive-past は occurrence 系(雨・電車遅延)で支配的な casual 形。高頻度 verb(遅れ/止ま/壊れ/消え/降/やみ/積も/鳴/吹)に列挙追加し write→てた-query loop 開通。cross-aspect query(`遅れた？` vs 遅れてた memory)は #677 documented と同じ design-level aspect mismatch——denial は安全側(honest unknown)。併せて probe 済み design-level: `残業して終電逃した` 異種動詞 chain write、`会議何時から` が非時刻 event に overmatch echo する件(borderline——verbatim memory だが質問に答えていない)。

### validation

- event suite 1288 bool keys false 0(1539 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #679: 食った rough-register wo-drop

probe で発見: `昨日たこ焼き食った` が write 自体 reject——食う/食った は casual 高頻度(特に masculine register)だが wo-drop lexicon 不在。食いました/食った を追加し write→same-form query loop 開通。negative `食わなかった` は既存 frame で開通済み。cross-register(`食べた？` query vs 食った write)は同一動詞の register 違いで同一イベントに到達できない lying-class だが、正規化は echo の register 再構成を伴い design-level marginal として documented のみ。併せて probe 済み: `本屋どこの？`/`どこの本屋？` 施設-place query は honest fallback(design gap)、`駅前の本屋` 型の place 修飾 write は開通済みで `本屋寄った？` には答えられる。

### validation

- event suite 1287 bool keys false 0(1538 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #678: weekday+daypart composite particle-drop + weekday past movement write の circular reject 修正

multi-turn probe で発見した2件の構造修正:

1. **weekday+daypart composite**(`土曜日の朝動物園行った`): time pattern は weekday+daypart 後に に/は を必須とし、particle-less casual で topic 融合(`土曜日の朝動物園`)していた。daypart ありの場合のみ particle optional 化。bare weekday 無 particle は weekday-compound topic(`金曜日限定ランチ`)と区別不能で融合は設計上許容(documented)。

2. **weekday past movement write の circular reject**(高頻度 bug): `土曜日に動物園行った` が全 reject されていた。bare weekday は tense-directed(過去形なら直近の過去曜日)で canonical は正しく過去に解決するが、ni_drop の strict-future guard が future=True inference(year bump)で再評価し circular に reject していた。past-directed resolution と照合するよう修正。object frame は通っていたので movement 系のみの潜伏不整合。echo は正しく `2日前` に re-date される。

### validation

- event suite 1286 bool keys false 0(1537 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #677: duration-start corruption 修正 + progressive-past loop

probe で発見: `朝から掃除してた` が bare daypart strip により topic `から掃除` に corruption(lying-class)。duration-start は design 上 fuzzy-span で deliberate reject(pins: temporal_source_rejected/source_only_temporal_rejected)だが、progressive chain parse が から を topic に吸収して reject を迂回していた。daypart strip 前に から remainder を検出し return None で正直な reject に統一。ついでに progressive-past(`昨日編み物してた`)write→`してた？` query loop の開通を確認。`した？` non-progressive query が progressive memory を denial するのは aspect mismatch——echo すべきかは design-level として documented(honest fallback 側で安全)。併せて probe 済み gap: 状態形容詞 past(`パソコン重かった`)、`ずっと家にいた` existence-duration、`財布忘れて出かけた` 異種動詞 chain——いずれも write-side reject(正直側)。

### validation

- event suite 1285 bool keys false 0(1536 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #676: negative-progressive query contradiction echo——`ヨガしてない？`/`バナナ食べてない？`

probe で発見した lying-class: positive habitual memory(`毎朝ヨガしてる`)存在下で negative-progressive query(`ヨガしてない？`)が denial。negative_positive_correction_match は correction semantics 用に past-tense のみ許容し progressive positive を reject していた。query path に allow_progressive=True を追加: (1) suru frame は してる/している を許容、(2) object/intransitive/movement frame は aspectual ending strip 後に比較、(3) splitter が progressive を parse できない object-ful は freq lead+particles+aspectual strip の flat equality fallback。truthful contradiction echo(記憶をそのまま返す——premise の否定になる)で true negative は honest fallback 維持。correction write path は default False で影響なし。

### validation

- event suite 1284 bool keys false 0(1535 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #675: bare future yes/no query——`眼科行くの？`/`眼科行く？` 開通

future/habitual query probe で発見: parse_future_yesno_plan_query は time word 必須で bare query(`歯医者行くの？`)が全落ち。実運用では確認時に time を省略するのが普通なので実害大。time optional 化し None 時は全 index scan(future event のみ)——object/verb filter は既存のまま。absent 時は `その予定は覚えていません` の honest fallback 維持。habitual query は hedge strip が乗ってほぼ全通を確認。残: `ジョギングしてない？` negative query with positive habitual memory は contradiction echo 設計が必要で design-level、`行くことになってる`/`は明日？` 変種は marginal。

### validation

- event suite 1283 bool keys false 0(1534 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #674: infix when-query いつ頃——`温泉いつ頃行った？` garbage fabrication 修正

count/time query probe で発見: `Xいつ頃V？` で infix_inverted regex(2箇所に存在)が いつ のみ capture し、頃/ごろ が verb capture に吸収されて `温泉頃に行った` という garbage query surface を製造——memory 存在下で denial(lying-class)。parse 直接は正しいのに structured body 経路で corrupt する oracle trap の典型——server flow probe の重要性を再確認。両箇所を修正。併せて infix strip(6507)にも いつ頃/いつごろ を unit 追加。残: count mismatch query(`映画2回見た？` に対し 3回 memory)は echo すると count を confirm する lying になるジレンマ——ideal は `いや、3回` 訂正 echo で design-level。

### validation

- event suite 1282 bool keys false 0(1533 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #673: 見/観 variant unification——cross-script lying-class 修正

negative cross-script probe の調査で判明: `映画観た？`/`観なかった？` は positive/negative 両方で memory 存在下 denial——script 違いの surface exact mismatch。見/観 は viewing event では意味同一なので、parse_event_write 先頭で 観-conjugation を 見 に normalize。compound(観戦/観客/観光)は conjugation 語尾で終わらないので無影響を確認。echo は 見 に正規化されるが orthographic shift のみで semantic identity——既存 canonical normalization と同じ哲学。

### validation

- event suite 1281 bool keys false 0(1532 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #672: negative query の-form + hedge——`食べなかったの？`/`なんか食べなかった？`

negative query probe で発見: negative path は positive とは別経路で同じ gap を持っていた。(1) `(?:の)?` が gate regex(topic intent 判定)と parse 両方に無く `食べなかったの？` が経路に enter すらしない構造、(2) hedge strip が無く `なんか食べなかった？` が fabricate。両方修正。残: `食べてない？` は negative-completion/completive の semantics 差で design-level(strict には別物、denial は保守側)、`映画観なかった` negative cross-script、`ずにいた` ず-form、`んだ` 変種——skip。

### validation

- event suite 1280 bool keys false 0(1531 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #671: 誰に recipient query strip——`誰に電話した？` lying-class 修正

wh query probe で発見: `誰に` recipient query が全形 denial(lying-class)。strip 3箇所(leading/infix/ADJUNCT_LEAD)に 誰と はあるのに 誰に が無かった——dative recipient は高頻度で実運用直結。echo は recipient を含む truthful surface を返す既存設計に乗るだけ。残 MISS: `電話したの誰に？`/`した日いつ？` 語順変種、`っけな`/`いつだっけX` 稀有形、`電話していつ？` progressive+wh——marginal で skip。

### validation

- event suite 1279 bool keys false 0(1530 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #670: hedge infix 拡張——だって/ぐらい/くらい/でも

#669 probe の続き: `ケーキだって焼いた？`/`ぐらい`/`くらい`/`でも` も同じ lying-class denial。hedge strip を拡張。こそ/すら/だけ は wo-query の line-1429 strip で既対応と判明。`ちゃんと焼いた？` 等 manner adverb query は echo が manner 情報を持たないため strip すると別の質問に答える形になり design-level として skip(denial は lying だが manner 未検証の echo より安全側)。`電話かけた` synonym verb、`焼けた` potential、`焼いてた` progressive-past も design-level。

### validation

- event suite 1278 bool keys false 0(1529 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #669: query-side の-form + hedge infix strip——`X行ったの？`/`Xなんか行った？` lying-class 修正

query robustness probe 20件で 11 MISS 発覚——**write は飽和したが query 側は未飽和**だった。そのうち5件は memory 存在下の denial(lying-class):

1. **の-form**: positive query 5 path(wo/intransitive/movement/incoming/woless)全てに `(?:の)?` が無く、最高頻度の口語 query `X行ったの？` が全落ち(honest fallback)。全 path に追加
2. **hedge infix**: `カラオケなんか行った？`/`とか行った？` で hedge particle が query surface に fabricate し denial。なんか/とか/なんて strip を追加——hedge は question を広げるだけで plain event は truthful answer

残 MISS(全て honest fallback、denial なし): `行ったんでしょ`/`っけな` rare 変種、`行った？昨日` 語順逆転、`行ったりした` たり-form、`の覚えてる` 迂回——marginal で skip。`Xさ行った` dialectal さ-infix は単字 risk で skip。

### validation

- event suite 1277 bool keys false 0(1528 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #668: 初めて adverb strip——`昨日初めて入籍した` 開通

social/tech probe 20件で 15 pass。lead adverb lexicon に 初めて/はじめて を追加——`初めて入籍した` が adverb に block されて全落ちしていた。`初めての雪` の の-form は guard 維持(honest fallback)。残 fail: `同窓会あった` #599 trap、`アカウント凍結された` wo-drop passive(marginal)、`キーボード買い替えた` composite wo-drop(open-class)、`ログインできなかった` negative potential(design-level)——いずれも skip。

### validation

- event suite 1276 bool keys false 0(1527 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #667: fitness batch——attend 拡張(大会/マラソン/試合)+ つった + 漕いだ

fitness probe 20件で 15 pass、fail 5のうち3件開通: attend lexicon に マラソン/大会/試合 追加(contraction 開通)、足つった/ふくらはぎつった contraction(が-form は symptom frame で開通済み)、漕いだ wo-drop。`筋肉痛ひどい` intensity state、`新記録出た` emergence/attend 境界は design-level で skip。

remote-work simulation では `ジョギングしてビール飲んで寝た` suru-first chain が verbatim 記憶されるも component query に到達しない documented design-level(te-compound multi-event)を再確認——denial ではなく honest fallback なので truthfulness 問題なし。

### validation

- event suite 1275 bool keys false 0(1526 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #666: benefactive wo-drop chain——`ハンバーグ作ってくれた`/`息子がオムライス作ってくれた`

parenting simulation の残件: benefactive chain の wo-drop 形が全落ち(wo-form は開通済み)。#658 chain rewrite の tail alternation に benefactive auxiliary(くれた/くれました/もらった/もらいました)を追加し、agent が-subject(`息子がハンバーグ作ってくれた`)にも対応する agent group を追加。`XがYしてくれた` は self-log の高頻度形。既存 chain(`ケーキ買って帰った`)の canonical 不変、`見て回った` guard 維持を確認。

### validation

- event suite 1274 bool keys false 0(1525 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #665: ni-drop future/plan——`明日実家帰る`/`明日病院行く予定` 開通

parenting multi-turn simulation で発見: ni-drop movement frame は future `行く` のみ対応で、帰る/寄る/着く/向かう/乗る/入る/出かける/来る の future 形と explicit 予定 suffix が全落ち。casual future は ni-drop が支配的(`明日実家帰る`)なので実運用インパクト大。全 movement 動詞の future 形を alternation に追加し 予定 capture を追加——canonical は既存規則(non-masu future は 予定 付き)で統一。past-time+future-verb reject も維持。`は`-infix(来週末は実家帰る予定)も開通。

同 simulation の残件: benefactive `息子がハンバーグ作ってくれた` の wo-drop 形(wo-form は開通済み)、`夜ご飯は何食べた？` 内容 query、`妻が残業だったから` causal explain——いずれも design-level または honest fallback。

### validation

- event suite 1273 bool keys false 0(1524 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #664: positive-query っけ strip——`ドライブ誰と行ったっけ？` lying denial 修正

weekend leisure multi-turn simulation で発見: positive query path に っけ strip が無く(negative path にはあった)、infix question-word strip の lookahead(た+？直結)が っけ に敗れる。結果 `ドライブ誰と行ったっけ？` で 誰と が query surface に fabricate し memory 存在下で denial——lying-by-omission。っけ strip を関数先頭に追加し全形開通(って+誰と+っけ の三重組み合わせ含む)。simulation 中の他の fallback(`どこ行ったの？` 設計級 discourse、複文 split)は documented design-level。

### validation

- event suite 1272 bool keys false 0(1523 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #663: bare motion intransitive batch——`つまずいた`/`転んだ`/`滑った`

backlog probe の残件: bare self-motion の lexicon gap 3動詞を EVENT_INTRANSITIVE_ACTION_TOPICS に追加(走った型の stem indexing)。`落とし物した` は 落とした verb との greedy 干渉で複雑、`二日酔いだ` state copula は design-level——両者 skip。

### validation

- event suite 1271 bool keys false 0(1522 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #662: occurrence explicit-particle preservation——`床に落ちた` 意味 inversion corruption 修正(lying-class)

backlog probe で発見: occurrence frame は input particle(が/に)を無視し verb class で強制していたため、`床に落ちた`(床の上に落ちた)が canonical `床が落ちた`(床が落ちた=意味 inversion)に corrupt されていた lying-class。`恋に落ちた`→`恋が落ちた` も同じ構造。explicit particle はユーザの意味の一部なので canonical に preserve し、particle 未記述の contraction のみ per-verb-class default( attainment に/他 が)を使うよう修正。`電車に間に合った`/`桜が咲いた` 等の既存 canonical は不変。

medical multi-turn simulation では lying 検出されず(honest fallback のみ)——coverage 飽和の再確認。残り backlog fail は design-level: `渋滞にはまった`(には-marked occurrence)、`有給取れた` potential、`締切過ぎた`、`昼まで寝てた` frame 構造、`起きて歯磨きした` chain+suru-second、`つまずいた`/`転んだ`/`滑った` bare motion intransitive、`落とし物した` suru compound、`二日酔いだ` state copula。

### validation

- event suite 1270 bool keys false 0(1521 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #661: school/tech batch——落ちた occurrence + サボった wo-drop(意味 trap guard あり)

school/tech probe 18件で 13 pass、fail 5件のうち3件を開通: `サーバー落ちた`/`財布落ちた`(occurrence が-drop)、`授業サボった`(wo-drop)。`テストを返された`は既開通済みで wo-drop passive(`テスト返された`)は marginal のため意図的に非対応。`単位取れた` attainment/`懇談会あった` #599 trap は documented design-level のまま。

**意味 trap guard**: `試験落ちた` は occurrence ではなく attainment-failure(不合格)の意味——occurrence frame への 落ちた 追加で `試験が落ちた` という nonsense canonical に parse される退行を battery が検出(occ554_parse_ok)。試験/検定/受験/テスト/入試 topic + 落ちた を fall-through させる guard を追加し、attainment 意味の honest fallback を維持。battery が設計通り機能した事例。

### validation

- event suite 1269 bool keys false 0(1520 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #660: transport delay——`新幹線遅れた` が-drop contraction 開通

travel/shopping probe 18件で16 pass。`X遅れた` transport delay のみ fail——symptom frame には が-required 形があったが contraction が未対応。occurrence lexicon に追加し両形 canonical 統一(昨日新幹線が遅れた)。

### validation

- event suite 1268 bool keys false 0(1519 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #659: seasonal lexicon batch——乾いた occurrence + 断った wo-drop(pin 正当更新あり)

seasonal domain probe 16件で 13 pass——残り honest fallback 3件のうち2件を lexicon 追加で開通: 乾いた occurrence(洗濯物乾いた)、断った wo-drop(飲み会断った)。`忘年会あった` は #599 documented trap で意図的に未対応。

**pin 正当更新**: `喉乾いた` が occurrence frame に capture されるようになり canonical が形(昨日喉が乾いた)に変化。symptom contraction の verbatim pin 2件が退行したが、echo loop は contraction query が query 両形で正確に動作することを確認し canonical 形に pin 更新(#605 と同じ sanctioned pattern)。`昼まで寝てた` は quantity core 拡張では開通せず(frame 構造の問題)——revert して probe 級として記録。

### validation

- event suite 1267 bool keys false 0(1518 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #658: wo-drop object chain——`ケーキ買って帰った` casual chain 開通

multi-turn simulation の最大 gap: object+te-chain の casual wo-drop 形(`ケーキ買って帰った`/`ご飯食べて寝た`)が wo-form のみ対応で全落ち。te-table 境界一致で を挿入 rewrite し既存 chain machinery に乗せる。日常会話で極めて高頻度のパターン。

### validation

- event suite 1266 bool keys false 0(1517 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #657: generic counter つ corruption 修正 + `何Xた？` verb filtering は設計級と判定

multi-turn simulation 続き: `資料2つ作った` が topic `資料2つ` に融合し object/count 両 query から到達不能だった corruption。object-counter reject リスト(冊/個/枚/本/曲)に `つ` を追加し honest fallback 化——既存設計(compound ambiguity では reject)の一貫した拡張。

`何食べた？` verb filtering 検討は negative 判定: 現行は day listing を返す(映像+食事両方を列挙)——厳密な嘘ではないが noisy。verb filter には canonical query rewrite 連鎖(`time+何をした？`)全体の並列 query shape が必要で設計級。research-log に記録のみ。

### validation

- event suite 1265 bool keys false 0(1516 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #656: realistic interaction batch——timeless meal copula + `帰りに` adjunct

multi-turn 実運用 simulation で write-side interaction bug を複数発見し2件修正:
1. timeless meal copula(`朝ご飯は納豆ご飯だった`)——normalize の meal strip が time-prefix 必須で、timeless 入力は frame noun が融合したまま到達不能。parse preprocess で bare copula rewrite + 今日 canonicalize
2. `帰りに` adjunct——`昨日帰りに寄った` が topic `帰り` に corrupt。lead-adverb strip に追加(corruption → honest fallback/正しい parse)

残発見(未修正): `午後は会議3つ出た` counter+object 複合、`何見た？` bare object-question(topic なしで直近 event 解決がない)。どちらも設計級。

### validation

- event suite 1264 bool keys false 0(1515 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #655: composite verb batch——`電車乗り過ごした` 融合 corruption 修正

probe 残件消化: `電車乗り過ごした` が topic `電車乗り過ご` に融合して到達不能だった corruption。#597 composite frame に乗り過ごし/寝過ごし/乗り換え間違えを追加。bare composite(`寝過ごした`——object なし)は frame 構造上 object 必須で honest fallback のまま(設計級残件)。

### validation

- event suite 1263 bool keys false 0(1514 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #654: passive lexicon batch——`注射された`/`踏まれた`/`押された`/`いじめられた`/`助けられた`

健康 probe で passive coverage の残りが純粋な lexical gap と判明——高頻度 self-log 5 動詞を EVENT_INTRANSITIVE_ACTION_TOPICS に追加。place-bearing passive(`病院で注射された`)も開通。残 probe 級: 複合動詞+object 融合(`電車乗り過ごした`→topic `電車乗り過ご`)、`渋滞にはまった`、intransitive alternative。

### validation

- event suite 1262 bool keys false 0(1513 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #653: alternative question——`漫才とオペラどっち見た？` 開通で correction/query frontier 完走

### probe 発見

alternative question(`AとBどっちV？`)は memory 存在下でも全滅——user-listed correction frontier の最後の残件。

### 修正

index oracle rewrite: exactly-one の alternative が memory に存在する場合のみ singular object query に rewrite——通常の retrieval matcher が動詞一致を検証するので mismatch alternative は truthful unknown。both/neither は unparsed のまま honest fallback——coin-flip guess は絶対にしない保守設計。intransitive alternative(`どっち行った？`)は を-frame 限定で未対応(設計級残件)。

### validation

- event suite 1261 bool keys false 0(1512 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 13ms/query avg 23ms

## 2026-12-13 #652: place correction——`いや、書店じゃなくて郵便局だった` 開通

companion correction(#651)と同型の negated verification を place slot に適用: negated place が target event の `Xで` slot に実在する場合のみ置換。これで correction 系の主要 slot(object/companion/place/measure/count/redate/delete/positive-inverse)が全て開通——user-listed correction noise gap は実質閉鎖。残: `どっち行った？` alternative question、correction 中の複合 noise。

### validation

- event suite 1260 bool keys false 0(1511 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49

## 2026-12-13 #651: companion correction——`いや、叔父じゃなくて叔母だった` 開通

### probe 発見

companion event(を を持たない `昨日母と話した`)は object-replace が到達不能で、companion correction が全滅——誰と会ったかの記憶違いは casual conversation で最高頻度の correction 対象。count correction(`いや、2回だった`)は probe 再検証で**既に完動**と判明(count metadata と read-time canonicalization で一貫——idx surface のみを見た初回 probe の誤読、正直に記録)。

### 修正

negated-verified companion swap: `母じゃなくて父だった` の negated companion が target event の companion slot(`母と`)に実在する場合のみ置換。mismatch(`母じゃなくて` と言いつつ target が `兄と` の event)は拒否して memory 無傷。non-negated bare companion correction は検証不能で意図的に非対応。

fixture 教訓(再確認): 家族 noun 祖母/祖父は既存 fixture と衝突(game598 退行を検出)——叔父/叔母に変更。加えて当初 fixture の動詞 `話した` が game598 の topic `話` exact pin と衝突——`相談した` に変更。fixture collision rule の実例2件。

### validation

- event suite 1259 bool keys false 0(1510 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 12ms/query avg 17ms

## 2026-12-13 #650: measurement frame + bare measure correction——`体重59kgだった` 融合 corruption 根治

### probe 発見

measurement write が topic に quantity 融合(`体重59kg`)して indexing され、全ての `体重` query から到達不能——write-side corruption。`血圧120`/`体温36.5度` も同型。measure correction(`いや、58kgだった`)は count machinery が回のみ対応で未対応だった。

### 修正

1. measurement frame: 体重/血圧/体温/身長/スコア/点数/血糖値/心拍数 + 数値 + unit(kg/cm/度/点/mmHg/キロ/センチ、optional) + copula を専用 parse——topic は measurement noun、surface は quantity 保持(data そのもの)
2. bare measure correction: `いや、58kgだった` を unit 検証付きで開通——resolution target が measurement event で unit が一致する場合のみ数値を置換(non-measurement memory の date/count digit を置換する corruption を防ぐ)。event_rewrite kind 新設——surface 置換は既存 machinery

### validation

- event suite 1258 bool keys false 0(1509 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 12ms/query avg 16ms

## 2026-12-13 #649: `間違えた` correction opener——`あれ、間違えた、Xだった` 開通

### probe 発見

correction opener probe: `ごめん,`/`すみません,` は既存 prefix で動いていた(#647/#648 の fallback 開通後)が、`あれ、間違えた、ハイボールだった` は `間違えた` が prefix 未登録で gate fail——stale object が報告され続ける lying。

### 修正

CORRECTION_PREFIX_RE に 間違えた/まちがえた 追加。`間違い`(名詞形)は `間違いを直した` の object を誤 strip する衝突リスクで意図的に除外(verb た形の sentence opener は支配的に corrective)。standalone `昨日電話番号を間違えた` write は object 位置なので無影響を確認。

### validation

- event suite 1257 bool keys false 0(1508 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 14ms/query avg 16ms

## 2026-12-13 #648: bare object correction の recency fallback 一般化——`いや、バレーだった` 開通

### probe 発見(correction 系 single-message 9 件)

`いや、Yだった`(negated clause なし)の bare object correction が single-message mode で全滅。measure correction(`2kmだった`/`59kgだった`)、`ごめん,`opener、person/place correction も未対応と判明。

### 修正

#647 の negated-object 検証付き fallback を一般化: negated clause がない bare correction でも recency target を許可(correction は本質的に意図的操作で、recency target がユーザー意図と一致する)。ただし battery が検出した退行を受けて guard 追加——**negative target への object-replace は拒否**: `昨日読まなかった`→`いや、読んだ` は positive-inverse("やっぱり読んだ")が支配的解釈で object replacement ではない。`読んだ`の`ん`+`だ`が bare object regex に一致する ambiguity は battery の positive_subject_bare 退行として実証された。

### 残件(正直な記録)

measure correction(km/kg——count machinery は回のみ)、`ごめん,`/`あれ、間違えた,` opener、companion/place correction(`父だった`/`図書館だった`——object replace と positional に区別が必要で設計級)、positive write 後の bare verb correction ambiguity。`体重59kgだった`の quantity topic 融合も write-side corruption として確認。

### validation

- event suite 1256 bool keys false 0(1507 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 17ms/query avg 17ms

## 2026-12-13 #647: single-message contrastive correction——negated object 検証付き object-replace

### probe 発見

#646 で残件とした correction fail の根因を特定: object-replace の bare_object path は DISCOURSE_WRITE_ADJACENT_EVENT 必須で、これは client が会話履歴を送る場合のみセットされる。single-message client(history を送らない)では `いや、おでんじゃなくてすき焼きだった` が常に fallback——**correction が言えないと stale memory が報告され続ける lying**。実運用の client 実装次第で頻発しうる。

### 修正

negated object を verification key として利用: strip 時に `Xじゃなくて` の X を捕捉し、adjacency 不在時は bare_correction_target(recency/DISCOURSE_LAST_EVENT)に fallback するが、**target event の object が negated object と一致する場合のみ** replace を許可。`カレーじゃなくて` と言いながら object が `映画` の event は replace しない(guard 検証済み: mismatched では memory 無傷 + honest fallback)。unverified guess による memory corruption を防ぐ truthful 設計。

### validation

- event suite 1255 bool keys false 0(1506 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 13ms/query avg 21ms

## 2026-12-13 #646: hiragana fake-place split 修正——object fragment corruption の根治 + contrastive correction strip

### probe 発見(correction 多用 realistic 会話)

`いや、焼き肉じゃなくてしゃぶしゃぶだった` の correction を追っていたら write 側の根本原因を発見: `昨日おでんを食べた` が place `おで` + topic `ん` の fragment に split され canonical `昨日んをおで食べた` に corruption。`おにぎり`→`ぎりをおに食べた` も同型——pre-object place optional group が object-internal の で/に を fake place として greedy capture する systematic bug。実在地名(図書館で/スーパーで)は正しく動いていたが、ひらがな object は無差別に broken だった。

### 修正

1. hiragana-only place の再融合——実在 pre-object place は proper noun で kanji/katakana 必須、ひらがなのみの "place" は object-internal particle でありえない。`おでん`/`おにぎり` が正しく単一 topic に
2. contrastive correction clause strip——correction pipeline が `XじゃなくてYだった` の negated clause ごと1 noun として扱い object-replace に到達しなかった問題に、inline write(#622)と同型の strip を追加。clean な会話では correction が正しく動くことを確認

### 未解決(正直な記録)

correction は minimal/noise 混入の両方の直接 probe では動くが、event suite の共有状態(数百 fixture の discourse 履歴)下では fail する——discourse-state interaction が残る。実運用の長い会話でも発生しうるため設計級残件として記録。`2kmだった`/`59kgだった` の measure correction も未対応(回 count のみ)。

### validation

- event suite 1255 bool keys false 0(1506 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 14ms/query avg 19ms

## 2026-12-13 #645: companion lexicon kanji/collective 拡張 + 久しぶりに lead-adverb strip

### probe 発見(weekend/leisure multi-turn)

2件:
1. `幼馴染と会った` が parse しない——companion lexicon に 幼なじみ(ひらがな)はあるが kanji 幼馴染 がなく cross-script gap。同期/両親/兄弟/姉妹/親戚 の collective relation も未登録
2. `昨日久しぶりに幼馴染と会った` → topic `久しぶり` に hijack——temporal adverb が lead-adverb strip 未登録で meeting frame の topic を奪う corruption

### 修正

1. EVENT_COMPANION_WORDS に 幼馴染/同期/両親/兄弟/姉妹/親戚 追加
2. EVENT_LEAD_ADVERB_RE に 久しぶりに/久々に/ひさしぶりに 追加——strip 後は正しく 幼馴染 topic に

### 副次 probe 観察(未修正・honest 側)

- `入ってみた` 等 movement+てみた trial form は unsupported(object frame は verbatim で通る非対称)
- mimetic progressive(ごろごろしてた)は unsupported
- verb-only query(歩いた？)は topic `歩き` で denial——memory は terrain object(近所)index で到達不能。設計級

### validation

- event suite 1254 bool keys false 0(1505 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 16ms/query avg 15ms

## 2026-12-13 #644: meal copula strip——`朝ご飯はXだった` coverage 開通

### probe 発見(day-in-life multi-turn)

`昨日の朝ご飯は納豆ご飯だった` が honest fallback——meal-time noun strip(#612系)は 食べ/飲 lookahead の に/には 形のみ対応で、は+copula 形が未対応だった。実運用で高頻度の meal report 形。

### 修正

copula lookahead の parallel strip 追加——`昨日納豆だった` に正規化、echo 開通。既存の食べ/飲 strip は無変更。

### 副次 probe 観察(未修正)

- relative-clause object(`録画したドラマを見た`)は full compound key で index され query `ドラマ見た？` が oracle 不能——head-noun oracle は の-key のみ対応、suffix oracle は probe 再構成が破綻するため設計級
- verb-only query(`説明した？`)は unsupported(honest)
- `帰りに` write は timeless 記憶——echo は date なし verbatim で truthful だが 今日 default との不整合は quality 残件

### validation

- event suite 1253 bool keys false 0(1504 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 14ms/query avg 22ms

## 2026-12-13 #643: 昼休み adjunct 認識 + occurrence quantity-topic guard

### probe 発見(commute/work multi-turn)

2件の corruption:
1. `昼休みに同僚と雑談した` → canonical `今日同僚と休みに雑談した`——bare daypart strip(#558)が 昼 のみ消費し `休みに` が残存、意味 corruption(`休みに雑談した`は別意味「休日に」。lying-adjacent surface)
2. `昨日通勤で1時間かかった` → topic `1時間`——duration statement が quantity を occurrence subject に誤認、到達不能 garbage topic + false ack

### 修正

1. `昼休み` を daypart-shaped adjunct として両 alternation に追加——設計通り daypart canonicalize-away(`今日同僚と雑談した`)で一貫。`昨日昼休みに` も同様に正規化
2. occurrence frame に quantity-topic guard——place extraction 後に適用する順序が本質(extraction 前は prefix 付きで fullmatch が発火しない、初回配置ミスを修正)

### validation

- event suite 1252 bool keys false 0(1503 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 22ms/query avg 16ms

## 2026-12-13 #642: お-prefixed daypart strip——copula meal fusion 修正

### probe 発見(cooking/food multi-turn)

`昨日のお昼はラーメンだった` → topic `のお昼はラーメン` に融合——daypart strip(#612 系)が `お昼` の お-prefix 未対応で、融合 topic のまま copula frame に到達し到達不能 memory + false ack。`の昼は`/`の夜は` は既に正しく strip されていた。

### 修正

daypart strip alternation に `お昼` 追加(1語)。write canonical は `昨日牛丼だった` に正規化、echo 開通。

### 副次 probe 観察(未修正・honest 側)

- `今夜は鍋にしよう` volitional/intention は honest fallback(coverage gap)
- `明日の朝はパンを買う` は正しく記憶されるが timeless `パン買う？` は documented 設計級
- `卵焼きを失敗した` に `卵焼き作った？` の denial は意味不一致で defensible(verb 非同義)

### validation

- event suite 1251 bool keys false 0(1502 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 20ms/query avg 20ms

## 2026-12-13 #641: occurrence leading-place extraction + object frame te-chain guard

### probe 発見(errand/money multi-turn)

2件の corruption:
1. `amazonで荷物が届いた` → topic `amazonで荷物` に place 融合——occurrence frame の topic charset が で を除外しておらず place が topic に融合、どの query からも oracle 不能な到達不能 memory + false ack
2. `着替えて洗濯機を回した` → topic `着替えて洗濯機`——主 object frame に te-chain fusion guard がなかった(drop-wo/suru には #557/#639 で適用済み)

### 修正

1. occurrence frame で leading `Xで` を抽出し canonical adjunct slot へ(`昨日包みがamazonで届いた`)——topic 浄化で oracle 到達可能に。matcher 側は parts-less fallback で pre-flat の で-adjunct strip 比較を追加(flat 化後では名詞境界が消失し topic 自体を食う bug を経て順序修正)——bare query `包み届いた？` 開通
2. 主 object frame に drop-wo 同型の medial te/de guard——honest fallback へ

### validation

- event suite 1250 bool keys false 0(1501 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 17ms/query avg 17ms

### 残件

- `ポストに回覧板が届いた` の に-place は symptom frame 経由で topic `ポストに回覧板` に融合——未修正(設計級: symptom frame は grab-bag で抽出リスク高)

## 2026-12-13 #640: transitivity-pair cross-form echo——を-write/contraction query lying 解消

### probe 発見(family/health multi-turn)

`昨日熱を出した` write 後の `熱出た？` が denial——self memory でも発生する広い lying-class。同一実世界イベントが2つの canonical 形状を持つ: を-write は他動詞形(`熱を出した`)、contraction query は intransitive/emergence frame に再 parse され自動詞形(`熱が出た`)。subject-bearing(`子供が熱を出した`)も同じ構造で denial。

### 診断

matcher の parts 比較が object slot mismatch(`水道が` vs ``)で reject し、parts-less fallback に到達しない。oracle は index 依存のため直接テストで再現しない罠あり——populate 必須。

### 修正

INTRANSITIVE_TRANSITIVE_PAIRS(18 pair: 出た/出した、消えた/消した、壊れた/壊した等)で normalized-flat 比較を parts 比較より前に配置。quantity/adjunct は flat に残るので equality は矛盾なしを意味し truthful。negative event は flat が不一致なので誤マッチなし。TE_NEGATIVE_GODAN と同じ bounded-table 先例。

### validation

- event suite 1249 bool keys false 0(1500 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 12ms/query avg 17ms

### 残件(probe 発見・未修正)

- subject-bearing contraction query は っけ 経路(positive parse 非適用)でのみ echo——bare `？` は subject 挿入で flat 不一致。設計級
- canonical 語順(`熱を子供が出した`は object-first adjunct-after の設計——全 fixture が依存、変更は設計級)
- `明日歯医者に行く予定` write は記憶されるが timeless `歯医者行く？` は parse しない(handover 記載済み)
- `今日は一日中家にいた` duration+state は honest fallback(coverage gap)

## 2026-12-13 #639: suru frame te-chain fusion guard

### probe 発見

`朝起きて顔洗って歯磨きした`/`起きて歯磨きした` が garbage topic `起きて顔洗って歯磨き`/`起きて歯磨き` で記憶され false-ack——te-chain の第一動詞が suru topic に融合。drop-wo frame には同種 guard(#557)があるが suru frame に未適用だった。支持される chain(勉強して寝た/買い物して帰った)は movement 動詞終端で影響なし。

### 修正

suru frame に drop-wo と同型の medial te/de guard——融合 topic を reject し honest fallback へ。

### fixture collision インシデント

初回 fixture が `勉強` topic を使用し polarity_suru exact-pin(110行近い以前 fixture)と衝突して 2 regression——battery が正しく検出。`入浴` に変更して解消。topic 共有の exact-equality pin は substring pin では防げない干渉を受ける実例の再確認。

### validation

- event suite 1248 bool keys false 0(1499 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 16ms/query avg 17ms

## 2026-12-13 #638: agentful passive index key 統一——passive class 全般の lying 解消

### probe 発見

`昨日上司に怒鳴られた` write 後の `怒鳴られた？`/`怒鳴られたっけ` が全て denial——passive memory 存在下の lying-by-omission。agentless passive(#577)は stem-indexed(`怒鳴られ`)で echo が動くが、agentful frame(`Xに怒られた`)は full inflected form(`怒鳴られた`)を topic に使い query-side stem key と構造的に一致しなかった。#577 fixture が structural-pin のみで echo を検証していなかったため潜伏。

### 修正

agentful passive frame の topic を stem 化(ました/た strip)——agentless/query 両側と一致的。全 passive 動詞(怒鳴る/褒める/叱る/呼ぶ/誘う/頼む/濡れる/謝る/感謝/癒す等)で write→yes/no loop 開通。

### validation

- event suite 1247 bool keys false 0(1498 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 12ms/query avg 23ms

## 2026-12-13 #637: やっぱり filler + casual negative retraction(てない)開通

### probe 発見

correction noise variant 調査で2件:
1. `やっぱり違う、一昨日だった` —— やっぱり/やっぱ filler 未対応で redate 不通
2. **`違う、行ってない` —— casual negative retraction 全般**——probe で pipeline 自体は完動作と判明(`違う、行かなかった`/`食べなかった`/`見なかった` は全て正しく replace_negative)。gap は normalize_te_negative のみ——`てない→なかった` の suffix 単純置換が godan 音便で ungrammatical(`行ってない→行かった`)になり silent fail(line4255 documented 通り)

### 修正

- filler strip/gate に やっぱり/やっぱ 追加
- TE_NEGATIVE_GODAN table(25動詞)——音便 te-form を動詞 identity 経由で正しい negative stem に逆変換(`行って→行か`/`読んで→読ま`/`泳いで→泳が`)。`帰って` は 帰る/う/つ の ambiguity が phoneme レベルで不可分なため table は identity 必須——ichidan/suru は stem 不変で table 不要

### 意義

casual 日本語の retraction は `てない` が支配的で `なかった` は稀——実運用の correction noise gap(user-listed)の中核を閉鎖。positive memory が negative canonical(`昨日ピクニックに行かなかった`)に正しく置き換わり lying 解消。

### validation

- event suite 1246 bool keys false 0(1497 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 13ms/query avg 22ms

## 2026-12-13 #636: hesitation filler correction——redate/delete variant 開通

### probe 発見(#635 の variant)

`えーと、違う、一昨日だった`/`えっと、嘘`/`あのー、違う、...` —— hesitation filler(えっと/えーと/あの/あのー/うーん)は日常 correction で最高頻度だが、#635 は驚き interjection(あれ/あら)のみ対応だった。redate correction 自体は pipeline が処理可能で、filler gate 通過のみが bottleneck。

### 修正

- is_correction gate: filler strip を反復対応(`+`量化)し correction-prefix test にも適用——従来は bare-嘘 test のみで `えーと、違う` が gate 不通過
- filler strip 2箇所に あのー?/えーっと/えっと/えーと/うーん 追加+反復量化

### 検証ハイライト

`昨日歯磨きをした`→`えーと、違う、一昨日だった` で canonical `2日前歯磨きをした` に正しく redate。`えっと、嘘` で adjacent write delete。

### validation

- event suite 1244 bool keys false 0(1495 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 14ms/query avg 16ms

## 2026-12-13 #635: correction noise `あれ、嘘`——撤回経路開通

### multi-turn probe 発見(user-listed correction noise gap の実例)

`昨日入れ歯を洗った` write→`あれ、嘘` が honest-fallback で撤回が効かず、後続 query が撤回済み memory を真として報告し続ける lying。bare `嘘` は動くが、驚き interjection(あれ/あら)prefix が is_correction gate と filler strip の両方で未対応だった。correction pipeline 本体(4677-4683)は filler 処理済みと判明——gate+list の拡張のみで開通。

### 修正

- is_correction gate: leading interjection(あれ/あら/あ/ああ/え/ええ)strip 後に bare-嘘 test
- filler strip 2箇所(4540/4679)に あれ/あら 追加

### fixture 方法論の教訓

`.get` は live mutable list reference を返す——correction delete が in-place mutation するため、pin が capture した `before` list も空に見える false regression を3回調査した。server は最初から正しく動いていた。correction pin は必ず `list(...)` copy で capture すること。

### validation

- event suite 1242 bool keys false 0(1493 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 14ms/query avg 16ms

## 2026-12-13 #634: dative-additive も の topic 融合 corruption 修正

### multi-turn probe 発見(家族/連絡 domain)

`父にも連絡した` → topic `も連絡`+surface 残留も——place pattern が recipient `父に` を consume した後、dative-additive の も が topic に融合する lying-class corruption。`母にも電話した` 等同 class。query `父に連絡したっけ` は memory 存在下で fallback(lying-by-omission)。

### 修正

suru frame/drop-wo frame 両方に対称修正——place group が particle 終わり(に/へ/で/から)の場合のみ topic leading も を strip。も-initial 名詞(もやし/もも)は place 非 consume 時は影響なし·len2 以下は guard。canonical surface は も drop——additive object(蕎麦も打った→蕎麦を打った)の既存先例と一貫(additive nuance は memory-relevant でない設計)。

### 残存 noise(対応しない判断)

`妹にも貸した` は objectless-dative 構造で topic `も` 1char——unsupported input であり noise は local(garbage topic は real query に一致しない)。同型の精密対応は設計級。

### validation

- event suite 1241 bool keys false 0(1492 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 19ms/query avg 16ms

## 2026-12-13 #633: causal connective noise(おかげで/せいで)strip

### multi-turn probe 発見

`おかげで遅刻した` の echo が `おかげで遅刻した` —— noise connective が surface に残留。そういえば/ところで 等は strip 済みだが因果 connective(おかげで/おかげさまで/せいで)が未登録だった。infix 位置(`昨日おかげで`)は従来通り非対応(leading-only 設計)。

### validation

- event suite 1240 bool keys false 0(1491 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 11ms/query avg 16ms

### 同 probe の傍証(対応しない判断)

- `それはまだ` が `はい` を返すが記憶なし——全 parse None で LLM generation 由来の応答と思われ systematic な false-ack ではない。backlog に記録
- object-anaphora(`さっき買ってきた` の目的語は discourse のみ)は設計級。`洗剤買った？` cold-start wo-drop segmentation は memory-guided で既知制限

## 2026-12-13 #632: future yes/no query particle 不整合——plan 存在下 denial 修正

### multi-turn probe 発見

`来週ピクニックに行く` write 後の `来週ピクニック行く？`(ni-drop)が `その予定は覚えていません` denial——plan 存在下の lying-by-omission。exact form `ピクニックに行く？` は正しく echo するため particle 不整合と特定。`明日病院行く` write→`明日病院行く？`(同一文字列!)すら denial——write 側 canonical `明日病院に行く予定` に対し query matcher が flat 比較で を のみ除去し に/へ が残っていたため substring が一致しない。

### 修正

future yes/no matcher の flat 比較を particle-less(`をにへがは`除去)に——write/query 間の particle 揺れを両方向で吸収。不在 plan の denial は維持(truthful)。timeless `病院行く？` は方向性が検証できず非対応のまま(backlog)。

### validation

- event suite 1239 bool keys false 0(1490 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 17ms/query avg 20ms

## 2026-12-13 #631: discourse binding noise+self-framed guard——二重corruption遮断

### multi-turn probe 発見(会話履歴あり server flow のみで再現)

`昨日映画見た` でdiscourse frame成立後に `そういえば明日休みになった` を書くと:
1. noise `そういえば` が strip されず topic `そういえば明日休み` に融合
2. explicit `明日` を含む未来内容に `昨日` frame が前置され surface `昨日そういえば明日休みになった` の矛盾canonical
の二重 lying-class corruption。parse_event_write の noise strip は leading position のみで、discourse fallback 経路では frame 前置後に noise が infix 化して素通りしていた。

### 修正(parse_event_write_discourse fallback 経路)

- frame bind 前に inner から leading noise strip(そういえば/ところで/ちなみに/実は等)
- inner が EVENT_TIME_PATTERN を含む場合は bind せず None——self-framed 内容が parse できないのは unsupported であり、矛盾する frame の捏造は truthful でない。honest fallback が正しい答え

### validation

- event suite 1237 bool keys false 0(1488 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 16ms/query avg 19ms

## 2026-12-13 #630: post-topic counter(X2回飲んだ/X3杯飲んだ)——topic融合corruption修正+杯counter

### multi-turn probe 発見

food/health logging simulation で発見——`今日コーヒー3杯飲んだ` 全滅+`コーヒー2回飲んだ` が topic `コーヒー2回`+nonsense surface `コーヒー2回を飲んだ` の lying-class corruption。drop-frame の quantity は pre-topic position のみで、casual 頻出の post-topic counter が未対応。#627 companion_late と同じ構造。

### 修正

- drop-frame に quantity_late position 追加(companion_late 前)——canonical は正位置 `コーヒーを2回飲んだ`
- 杯 を quantity core に追加し EVENT_OBJECT_COUNTER_RE から除去——杯は noun-compound 化が稀で quantity position で正しく segment できる。冊/個/枚/本/曲 は compound risk で reject 維持
- pre-topic `3杯コーヒー飲んだ` も同時開通

### pin 正当更新

object_counter_preobject_rejected から杯を分離——pre-object `2杯白湯を飲んだ` は counter+object の正しい segmentation が可能になり accept が正しい(#605 同様の design evolution)。冊/個/本の compound risk(3本勝負)は reject 維持。object_counter_hai_accepted pin 追加。

### validation

- event suite 1236 bool keys false 0(1487 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 16ms/query avg 17ms

## 2026-12-13 #629: casual cancellation(Xはやめた/Xはキャンセルした)——stale-plan misleading 修正

### multi-turn probe 発見

planning 対話 simulation: postponement(延期)+supersede は既存実装が正しく動く一方、`旅行はやめた` 後も `予定を教えて` が旅行を列挙し続ける stale-memory misleading を発見。cancellation parser は 中止になった/キャンセルになった passive 形と を+decision-prefix 付き やめた のみで、は-particle の casual cancellation が抜けていた——`Xはやめた` は casual で最高頻度の cancel 形。

### 修正

active_cancel regex に は particle 追加+explicit particle(を/は)あれば やめた を prefix なしで受理。habit-quitting(タバコをやめた)との ambiguity は exactly-one-future-candidate gate が構造的に保護——habit object に future plan は存在せず candidate なしで write path に fall-through し event として正しく記憶される。

### 修正過程の退行と guard

初版は nominalized cessation(配送センターから帰るのをやめた)を横取りし 8 pin 退行——active_cancel が topic `Xの`+を で match し candidate なし return None が nominal parser への fall-through を遮断していた。topic endswith の guard で reject し fall-through 復旧。battery 検出の実例。

### validation

- event suite 1234 bool keys false 0(1485 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 15ms/query avg 17ms

## 2026-12-13 #628: bare-daypart discourse binding(朝ジョギングもした in 昨日 frame)——multi-turn probe 発見の interaction bug

### 発見経緯

noise-heavy multi-turn simulation で `あ、そういえば朝ジョギングもした` が `昨日ジョギングした？` で denial される lying-class interaction bug を発見。原因: bare daypart の standalone default(朝→今日 prepend)が parse 内で先に firing し、event が time prefix を持つため discourse_inherited_time が発火しない——昨日-framed 会話では frame date が勝るべき。

### 修正

bare_daypart prepend を frame 非活性時に限定——frame active 時は daypart strip のみ行い timeless parse → discourse binding が frame date を付与。standalone 動作(今日 default)は不変。daypart lossy は documented design 通り。

### 副次発見(未対応・honest 側)

- `昨日何時に寝た？` が無関係 memory(めっちゃ疲れた)を返す——clock 未所持の質問への fall-back 応答、misleading だが嘘ではない。要設計検討
- `結局/でさ/仕事で` 等の leading filler・progressive explanatory(直してたんだよね)は honest-fallback
- `何食べたっけ` が非食事 event を含む全列挙を返す——分類能力不足の honest limitation

### validation

- event suite 1233 bool keys false 0(1484 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 14ms/query avg 17ms

## 2026-12-13 #627: post-topic companion(Xは友達と食べた/X友達と食べた)——multi-turn probe 発見

### 発見経緯

実運用 multi-turn 対話 simulation で発見——`あとカレーを食べた`(bare answer chain)・`ごめん、映画は一昨日だった`(redate correction+supersede)等は既存実装が正しく動く一方、elaboration 形 `カレーは友達と食べた` が死亡。drop-frame の companion は topic 前位置のみで、casual で頻出の topic後 companion 配置が未対応だった。

### 修正

EVENT_DROP_WO_WRITE_RE に companion_late group(drop_marker後・action前)+event_adjunct_from_match の lookup 追加の 2 行級変更。canonical surface は正位置(`カレーを友達と食べた`)に組立。companion core は lexicon 限定なので非-companion の と-phrase 誤横取りなし。

### validation

- event suite 1232 bool keys false 0(1483 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 15ms/query avg 16ms

## 2026-12-13 #626: negative-state verification query(まだXやってない？)——lying denial 修正(user-listed negative state gap)

### server-flow probe 発見

- `まだ宿題やってない？` → `まだ宿題の経験はまだ覚えていません`——**memory 存在下での lying denial**。原因: parse_negative_casual_event_query が frame(昨日)を prepend してから parse_event_write に投げるため、write 側の leading-まだ strip anchor(行頭)が破壊され adverb が topic `まだ宿題` に融合
- `宿題まだやってない？` infix も同根
- positive query `宿題やった？` は negative memory を正しく echo(既存 #567 動作確認)

### 修正

negative query preprocessing で まだ/全然/ぜんぜん/全く/まったく を位置に関係なく strip——negative-completion 文末が保証されている文脈ではこれらは常に pure aspect adverb で strip は lossless。topic noun にこれらを含む rare case は accepted risk。

### validation

- event suite 1231 bool keys false 0(1482 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 13ms/query avg 23ms

## 2026-12-13 #625: query endings(かな/かしら/よねっけ) + long-form progressive-past matcher normalization

### probe 発見

- `映画見たかな？`/`かしら？`/`よねっけ？` → None——self-directed recall endings が confirmation strip に未収録
- `映画を見ていた` progressive-past memory が simple-past query に match しない(双方向)——matcher に progressive normalization なし。echo は verbatim surface を返すので normalization は match にのみ効き lying 不可能な安全クラス

### 設計判断

long form(ていた/でいた/ていました/でいました)のみ正規化——plain past がこれらで終わる動詞は存在しないので same-form match を壊さない。contracted てた/でた は て/で-stem 動詞の plain past(出た/立てた)と衝突し、polite 交叉 match を壊す危険があるため **除外**——documented remaining。出た安全を probe 確認。

### validation

- event suite 1229 bool keys false 0(1480 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 17ms/query avg 18ms

## 2026-12-13 #624: positive-correction fallback + correction 中 filler noise——user-listed correction noise gap 部分閉鎖

### server-flow probe(#623の方法論教訓を適用)

- `違う、一昨日映画を見た` → positive correction content が完全に消失——correction pipeline は negative/ambiguous のみ処理し positive assertion は通さない
- `いや、あの、一昨日映画を見た` → filler noise `あの` で死亡
- `いや、昨日映画を見なかった` → pipeline が正しく negative write+supersede(既存実装確認)

### 実装

event write 失敗時の fallback として: correction prefix strip + filler chain strip(あの/えっと等)後の positive remainder を parse。**original-content parse を先に試す**設計——最初の実装は strip を無条件適用して 3 pin 退行(`いやー` noise strip 横取り/fact correction 経路汚染)を battery が検出、try-original-first に再構成。negative-form remainder(なかった/てない等)は guard で reject——pipeline の ambiguity-conservative 領域を侵さない。supersede は design-level 残件のまま。

### validation

- event suite 1227 bool keys false 0(1478 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 21ms/query avg 21ms。初版実装(pin formatミス1件+try-order設計ミス3件)は battery が検出し修正済み——battery が機能している実例

## 2026-12-13 #623: interjection-led correction ——negative result(revert) + probe 方法論の教訓

### 経緯

- 仮説: `違う、昨日映画見た` 等の interjection-led correction が write 経路で死ぬ→positive content 消失、と考え parse_event_write 先頭で CORRECTION_PREFIX strip を実装
- 結果: event suite で 4 件退行(ambiguous_subject_conservative/subject_correction_index_exact/subject_correction_exact/intj_iya_ok)を battery が検出し **revert**

### 発見(重要)

1. interjection-led correction は **correction pipeline が既に処理している**——`いや、昨日ドラマを見なかった` は ambiguity-aware な conservative 設計(target 不明瞭なら no-op、subject 指定なら negative write)が実装済み。自分の probe は parse_event_write を直接叩いていて server flow の修正経路を見ていなかった——**correction 系の probe は必ず server flow(HTTP)で行う**べきという方法論教訓
2. `いや` は correction marker と単なる間投詞(`いやー美味しかった`)の両義——prefix strip は区別できず、既存の noise-strip 設計を破壊する。strip による「positive content は user の truth-assertion」理屈も supersede なしでは stale-truth を残すため、conservative no-op の方が truthful という結論
3. `いやー肉じゃがを食べた` が `ー肉じゃが` garbage topic に corrupt される退行も確認——strip 非適用でも残る `ー` の混入。これは別クラスの潜伏 bug だが影響小(noise form のみ)

correction noise gap の正しい frontier は server-flow レベルの probe からやり直す必要あり

## 2026-12-13 #622: inline correction `XじゃなくてY` ——corruption 修正(lying-class、user-listed correction noise gap)

### probe 発見

- `昨日じゃなくて一昨日映画見た` → topic `一昨日映画`+surface `昨日一昨日映画をじゃなくて見た` の garbage corruption
- `映画じゃなくてドラマを見た` → surface `ドラマを映画じゃなくて見た`——negated clause が memory に混入
- correction framework(is_correction)は interjection-led(いや/違う/訂正)のみ対応で inline contrastive 形は抜けていた

### 修正

parse_event_write 先頭で `Aじゃなくて/じゃない/ではなく(て)B` を検出し positive remainder B を再帰 parse。`AではなくB` は常に「AでなくB」という対比で B が positive assertion なので lossless。supersede(旧 memory の自動削除)は design-level gap のまま honest limitation として残る——少なくとも記憶される内容は user が truth として表明したもの。`Xじゃない` に rest がない exclamation 形(`すごいじゃない`)は `.+` 必須で no-match、を含む否定文は negated clause が を exclusion で fail し安全。

### validation

- event suite 1225 bool keys false 0(1476 checks)、correction/count/realworld/crowding/weekmonth 無退行、memory scaling 49/49、CPU write avg 13ms/query avg 18ms

## 2026-12-13 #621: infix/leading question-word strip 一般化(いつ/なんで/誰と)——lying-by-omission class

### probe 発見

- `映画いつ見た？` → query surface `映画をいつ見た` contamination、`なんで映画見た？`/`映画誰と見た？` も同じ——#620 の leading strip は どこで系+先頭のみで infix の いつ/なんで/誰と が残っていた
- `いつ映画見た？`/`映画見たのいつ？` 等の casual when-query も同根で不開通
- `どの/何の/どんな映画見た？` content question は honest-None が正しい(システムは内容知識を持たない)

### 設計判断

event surface は question word を決して含まない——なので casual positive query からの strip は常に lossless。echo が truthful surface(date/companion 込み)を返す。 causal question の echo は #539 設計と同じ(memory surface を返し reason 抽出はしない honest limitation)

### validation

- event suite 1223 bool keys false 0(1474 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 24ms/query avg 16ms

## 2026-12-13 #620: query-side topic-marker strip(映画って見たっけ？/は/なんて)——garbage surface corruption 修正

### probe 発見(query-side mega-probe)

- **lying-by-omission class**: `映画って見たっけ？` —— woless oracle が topic noun の後ろを機械的に verb と見なして を を挿入し、query surface が `映画をって見た` に corrupt——memory 存在下で応答なし。`なんて` も同じ
- `映画は見た？` —— contrastive/topic は が block list で skip され全て honest-None——超高頻度 query form の構造的 gap
- `よね/でしょ` confirmation query、`よく寝た？` は別 shape の残件
- write-side probe(わ/よ/ぞ/の/んだ 終末粒子、走っていた progressive)はほぼ全て既対応——write coverage 飽和の再確認。`疲れたっけ` は recall query で write reject が正しい設計

### 変更

- woless oracle の action 計算で って/なんて/は を strip——write 側と同じく topic particle は透明。oracle は body 内に noun key がある場合のみ発火するので te-form 動詞(待ってた)との衝突なし
- confirmation-ending strip(よね/でしょ/でしょう/だよね)を casual query 前処理に追加——`走ったよね？` は write では reject が正しいが query では verification semantics が正しい
- **leading question-adjunct strip(どこで/誰と)——lying-by-omission 修正**: objectless query `どこで走った？` は infix rule(を後方のみ)が効かず question word が query surface を汚染し memory 存在下で denial。echo が場所を保持する設計なので strip は lossless
- fixture collision インシデント1件——歌舞伎は inverted_when fixture が使用済で、game620 初版が enumeration を汚染。未使用 noun rule の grep 確認を怠った人的ミス——展示会(grep 0)に変更

### validation

- event suite 1221 bool keys false 0(1472 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 15ms/query avg 20ms

## 2026-12-13 #619: emotion/release/occurrence lexicon batch + へこんだ 不整合メモ

### mega-probe(36件 domain 横断)

pass 29/36 —— coverage の深さ再確認(感動/びっくり/焦った/喧嘩した/模様替えした/アップデートした/昇進した等は全て既対応)。missing 12 の内訳分析: lexicon gap 7、design-level 5。

### 変更

- intransitive stems: めげ/くじけ/目覚め + ホッと cross-script variant
- release_drop lexicon に 宿題/成績/結果(issue 意味の 出た——movement/症状と衝突しない noun 群)
- occurrence に 上がった(テンション上がった/値段上がった——下がった と同じ設計)

### 意図的除外(honest-None 維持)

- `アプリ落ちた` —— 落ちた は fall-object(が)/exam-fail(に)の両義で occurrence から設計除外済み
- `へこんだ` —— regex は action まで正しく match するが pipeline 内部で reject。凹んだ(kanji)は parse する不整合。hiragana-only stem 関連の何かが絡むが深追いの価値なし——honest-None は安全側
- `振った` bare/`テスト返ってきた`/`こむら返った` —— 低頻度または object-required

### validation

- event suite 1217 bool keys false 0(1468 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 17ms/query avg 18ms

## 2026-12-13 #618: 遅くまで 語順 corruption 修正 + intensifier strip(ちょー/超絶)と除外判断

### probe 発見

- **lying-class**: `昨日遅くまで起きてた` → `昨日まで遅く起きてた` —— まで が遅くの前に移動する語順 corruption。遅くが quantity core で adjunct 再配置される際に まで が分断される。`夜遅くまで` は正しい語順で strip 後に正しく残る狭い edge
- intensifier probe: 超/バカ/鬼/クソ/ちょー/超絶 全て honest-None。ただし strip に 超/バカ/鬼/クソ を入れると compound-productive 衝突で corruption(`超人を見た`→`人を見た` lying、`バカを見た`が None 化)——**除外が正しい**と判断。ちょー/超絶は noun compound を形成しない安全な intensifier
- duration probe(3時間寝た/30分走った/2時間勉強した)は全て既対応
- `全然寝てない`/`全然寝なかった` は scope 維持のため honest-None が正しい設計——verbatim 保存は query 整合が必要な設計級残件
- 複文(映画見て、それから寝た/見てから寝た)は te-compound multi-event の設計級残件として再確認

### 変更

- EVENT_QUANTITY_CORE に 遅くまで を単位として追加(遅くより前に配置)——分断されず verbatim 保持
- strip lexicon に ちょー/超絶

### validation

- event suite 1216 bool keys false 0(1467 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 12ms/query avg 15ms

## 2026-12-13 #617: animal companion(犬と/猫と)+ passive 癒された + 間違えた composite

### probe 発見

- `犬と散歩した`/`猫と遊んだ` —— companion lexicon が human-only で全滅。pet との行動は高頻度 self-log
- `猫に癒された` passive 未対応(他 passive は #577/#600 で開通済み)
- `電車乗り間違えた`/`道間違えた` composite register-miss
- 併せて probe した 9 件(傘忘れた/コンビニ寄った/薬局で薬買った/100均行った等)は全て既対応

### 変更

- EVENT_COMPANION_WORDS への 犬/猫 追加は **revert**——companion core は subject-が pattern と共有で、`犬は走った` 等の generic/三人称文を reject する保守設計(copulaless_generic_event_rejected の精神)を突破し event として fabricate する lying-class リスクと判明。intrans_place fixture で enumeration 汚染として実際に発現。animal-only companion の分離実装は設計級残件
- passive frame+stem map に 癒された——既存 passive と同一設計(surface indexing)
- composite lexicon に 乗り間違えた/間違えた——canonical は を+verb(道を間違えた は正しい日本語)

### validation

- event suite 1214 bool keys false 0(1465 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 13ms/query avg 19ms

## 2026-12-13 #616: 腹いっぱい fusion corruption 修正 + bounded attend frame(授業出た)

### probe 発見

- **lying-class**: `腹いっぱい食べた`/`お腹いっぱい食べた` → topic `腹いっぱい`+nonsense surface `腹いっぱいを食べた`——満腹 adverb 句が object slot に fusion
- `授業出た`/`会議出た`/`ゼミ出た` 全滅——attendance 出た は に を取り wo-drop machinery では表現不能。open topic capture だと emergence(熱出た)を奪う設計級問題
- 他 probe(テスト受けた/徹夜した/残業した/風邪ひいた/頭痛かった/美容院行った等12件)は全て既対応——coverage の深さを再確認

### 変更

- EVENT_QUANTITY_CORE に お腹いっぱい|腹いっぱい 追加——adjunct として保持、object-ful では canonical 再配置(ご飯を腹いっぱい食べた)。ゆっくり/ぐっすり と同じ設計
- bounded attend frame 新設——noun lexicon(授業/講義/会議/ゼミ/部活/練習/打ち合わせ/ミーティング/説明会/セミナー)限定で (に)?出た を verbatim canonical に保持。emergence(熱出た→が出た)との優先順位衝突なし確認

### validation

- event suite 1213 bool keys false 0(1464 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 14ms/query avg 19ms

## 2026-12-13 #615: 無事 corruption 修正 + manner adverb strip 拡張

### probe 発見

- **lying-class**: `無事終わった` → `('無事', '昨日無事が終わった')` garbage topic+nonsense surface。lead adverb strip は 無事に のみ対象で裸 無事 が occurrence frame に落ちていた
- 他 adverb probe 16 件は全て honest-None(corruption なし)——裸 終わった/着いた は topicless design で正しい fallback
- lead adverb strip は lossy-but-truthful の documented design(ずっと寝てた→寝てた は真)。変更しない

### 変更

- strip lexicon の 無事に を 無事に? に——裸 無事 も strip され corruption 消滅
- manner adverb 追加: いきなり/だんだん/ついつい/思いっきり/しっかり/がっつり/たっぷり/ばっちり/少しずつ/どんどん——従来 honest-None だった高頻度 casual adverb 群が strip 経由で開通

### validation

- event suite 1211 bool keys false 0(1462 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 15ms/query avg 15ms

## 2026-12-13 #614: suru-chain(買い物して帰った/勉強して寝た)開通——#607 指針の chain frame 拡張

### probe 発見

suru-chain 全滅: `買い物して帰った`/`勉強して寝た`/`仕事して帰った`/`掃除して寝た` 全て None。casual 日本語で最高頻度の連鎖パターンの一つ。ACTIVITY frame は te-form lexicon 駆動で noun+して を捕捉できない構造的 gap。

### 変更

- SURU_CHAIN_NOUNS bounded lexicon(買い物/勉強/仕事/掃除/散歩/運動/洗濯/料理/食事/休憩/入浴/水泳/ドライブ/旅行/ジョギング/読書/昼寝/昼食/夕食/朝食)+ EVENT_SURU_INTRANSITIVE_CHAIN_RE frame。topic=suru noun、event は verbatim canonical
- write pipeline/ query guard/ matcher 両側に suru_intransitive_chain_parts を配線(#613 の chain-aware 一般化に乗る)。cross-noun control(勉強 query vs 買い物 event)は正しく reject

### validation

- event suite 1209 bool keys false 0(1460 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 13ms/query avg 17ms

## 2026-12-13 #613: benefactive てもらった query loop 開通 + chain-aware matcher 一般化

### probe 発見

`祝ってもらった`/`教えてもらった`/`手伝ってもらった`/`貸してもらった`/`診てもらった` write 全滅(送って/作ってのみ ACTIVITY_TE_ACTIONS に存在)。加えて write が通る `送ってもらった` も **query echo は一度も検証されていなかった**——実測で loop 不開通と判明。

### 変更

- ACTIVITY_TE_ACTIONS に benefactive 5 動詞追加(祝って/教えて/手伝って/貸して/診て)で write 開通
- query 側 2 箇所の構造修正(#607 の chain-aware matcher 拡張指針の正規適用):
  1. `casual_positive_query_event_match` の query 側も chain parts 抽出——event 側のみだった非対称を解消。agent 付き event(友達に祝ってもらった)と agentless query(祝ってもらった)が action 一致で正当にマッチ
  2. intransitive query parser の parts guard が chain parts を受理——従来は simple intransitive parts のみで chain event は全 reject だった
- 異動詞 cross-match(祝って query vs 教えて event)は正しく reject 確認

### validation

- event suite 1207 bool keys false 0(1458 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 15ms/query avg 17ms

## 2026-12-13 #612: date+daypart compound time 開通(昨日夜11時に寝た)

### probe 発見

date-word+daypart 複合が全滅: `昨日夜11時に寝た`/`昨日朝早く起きた`/`昨日深夜2時に寝た`/`明日の朝早く起きる` 全て None。`昨夜11時に寝た` は parse するが canonical は `昨日11時に寝た` —— この設計は daypart を canonicalization で全て drop する(既存一貫動作)。

### 変更

- 正規化で date-word の trailing daypart(朝|昼|夜|夕方|晩|深夜、の有無両方)を clock(数値+時)または速度 adverb(遅く|早く等)の直前でのみ strip。canonical でも drop される以上 lossless。午前/午後は clock の一部なので対象外。verb-final daypart(昨日の昼寝た=昼寝)は曖昧性維持で strip しない honest fallback

### validation

- event suite 1205 bool keys false 0(1456 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 19ms/query avg 19ms

## 2026-12-13 #611: adj_state すぎた intensifier + habitual write-path corruption 修正(lying-class)

### 変更

- adj_state lexicon に すぎた intensifier 追加(忙しすぎた/楽しすぎた/疲れすぎた等9形)——verbatim storage。direct adj echo query(`忙しかった？`)は base adjective にも存在しない設計と判明——day enumeration で検証
- **write-path corruption 修正(lying-class)**: `discourse_inherited_time` は time prefix のない event に discourse frame の日付を prepend するが、habitual event(`毎日ちくわ食べてる`)の frequency frame は EVENT_TIME_PATTERN に含まれず「timeless」と误判され、会話中の habitual write が `昨日毎日ちくわ食べてる` に corrupt していた。freq-prefix event は self-framed として inheritance 除外。game611 fixture の挿入で順序依存の退行として発現——fixture ordering が real bug を露出させた事例

### validation

- event suite 1204 bool keys false 0(1455 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 20ms

## 2026-12-13 #610: object-ful habitual(毎日野菜食べてる) + habitual matcher 整合

### 変更

- write frame: `(freq)(object)(を)?(te)る` —— object verbatim capture(particle insertion なし)、object index。closed te lexicon(食べて/飲んで/読んで/聞いて/見て)
- query: bare progressive probe(`豆腐食べてる？`)は 毎日 prepend を retrieval key として parse(#606 の してる probe と同パターン)
- **matcher の両側 freq-strip**: cross-frequency probe(毎日)と stored(毎朝)の mismatch で game608 が退行——freq prefix を event/query 両側から strip して比較に統一
- **parts path の freq-object 例外**: `semantic_event_action_parts` が freq word を object slot に入れるため cross-freq query が hard-reject されていた——両側 freq の場合は object mismatch reject を skip(action 比較が真のチェック)

### validation

- event suite 1202 bool keys false 0(1453 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 11ms/query avg 16ms

## 2026-12-13 #609: exact-form habitual query(毎朝走ってる？)開通——#608 limitation 解消

### 変更

`parse_positive_intransitive_casual_event_query` に freq-prefix probe の bare parse 追加——freq word は frame そのものなので 昨日 prepend は habitual frame を壊す。#608 で documented limitation だった exact-form query が開通: `毎朝走ってる？` → `毎朝走ってる。`(verbatim 完全一致 path)。bare-form と併せて両形 echo。

### validation

- event suite 1200 bool keys false 0(1451 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 15ms/query avg 17ms

## 2026-12-13 #608: bare-verb habitual(毎朝走ってる) + present progressive query 開通

### 変更

- write frame 追加: `(freq)(te-form lexicon)る` —— closed te-form lexicon(走って/泳いで/働いて/通って/遊んで/歩いて/飲んで/食べて/読んで/書いて/聞いて/見て)、verbatim storage、intransitive 同様 stem index(走り/泳ぎ…)
- EVENT_INTRANSITIVE_PROGRESSIVE に present progressive 自動生成追加(ていた→てる/でいた→でる)——**既存の intransitive query 解決は action-keyed regex で segmentation oracle を経ない**ことを発見(#607 の調査がここで生きた)、`走ってる？` が topic 走り に直接 resolve するように。query entry regex にも てる/ている 追加
- echo 確認: `走ってる？` → `毎朝走ってる。`(matcher freq-strip が効く)

### limitation

- exact-form query(`毎朝走ってる？`)は honest unknown——intransitive query path は bare action のみで freq prefix を扱えない。安全側 degradation として受容
- object 付き habitual(毎日野菜食べてる)は未対応

### validation

- event suite 1199 bool keys false 0(1450 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 17ms/query avg 19ms

## 2026-12-13 #607: te-chain multi-event split — negative result(既存 verbatim-chain 設計と矛盾、revert)

### 試みたこと

`昨日買い物して帰った` 等の te-chain を2 event に split する `parse_event_write_te_chain` を実装——te→ta 変換は音便共有で exceptionless、both-parse 制約、時間継承優先、ひらがな語尾制約(place で との衝突回避)まで作り込み、probe では正しく split した。

### なぜ revert したか

battery で `place_index_ok`/`index_ok` が退行し調査すると、**te-chain は既存設計で既に扱われていた**——`te_chain_parse_ok` pin 群が示す通り、chain は verbatim 単一 event として記憶し、query 側の chain-aware matcher(`movement_intransitive_chain_parts`/`activity_intransitive_chain_parts`)が `158日前寝た？` のような部分 query に応答する設計だった(handover の「te-compound multi-event split必要な設計級」という記載は不正確だった——split ではなく chain-aware matching が確立済み)。split はこの設計と矛盾し、(1) verbatim-chain fixture(`カレー食べて映画見た` fusion guard)と衝突して余分な event を index に書き、(2) negative chain(`疲れて映画を見なかった`)の scope 解釈問題を持ち込む。

### 学び

- 残存 gap は split の欠如ではなく、**chain verbatim frame の pattern coverage**——`買い物して帰った`(suru-chain)は現行 None だが、正しい修正は既存 chain frame の拡張であって split ではない
- 単漢字 ichidan(見て/寝て)と place-で の判別は構造的に困難で、split アプローチ自体も脆弱だった
- negative result として記録——再挑戦する場合は chain-aware matcher の coverage 拡張から入ること

## 2026-12-13 #606: habitual progressive(毎日ジョギングしてる)——handover 主要 gap の1つを閉鎖

### 変更

utterance-level 残件だった habitual/progressive の最小 truthful 版を実装:

- write frame: `(毎日|毎朝|毎晩|毎週|毎月)activity(してる|している|してます|します)` —— frequency lexicon closed(たまに/よくは degree-ambiguous で除外)、activity は canonical topic 必須。**verbatim storage——episodic occurrence への推論は一切しない**(habit の memory は habit の証拠であって個別 event の証拠ではない)
- query 開通に3箇所必要だった: (1) casual query entry regex が た/だ/ました 終わり限定で progressive query を入口で reject していた——してる/している/してます/します を追加、(2) re-parse block で freq-body は frame 無し raw parse(昨日 prefix は habitual frame を壊す)、(3) bare progressive query は 毎日 probe を retrieval key として使用し、matcher 側で freq-strip(`毎日Xしてる` minus freq == bare query_rest なら truthful match——echo は常に full verbatim surface)

### validation

- event suite 1197 bool keys false 0(1448 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write avg 15ms/query avg 21ms

### limitation

- 非-suru habitual(毎日走ってる/泳いでる)は te-form progressive で別設計が必要、未対応
- frequency 違い cross-match(毎朝 write に毎日 query)は matcher freq-strip が部分的にカバー
- count/temporal query との interaction は未検証

## 2026-12-13 #605: negative-polarity indefinite(何も食べなかった)

### 変更

新規 frame: `(time)?(何も|なにも)action(なかった|ませんでした)` —— topic が固定文字列なので action 境界に ambiguity がなく open capture が安全。verbatim storage で particle insertion/semantic rewriting なし。index topic は 何。future guard あり。

`昨日何も食べなかった` は health logging で高頻度。`どこも行かなかった`(#599)に続く negative-polarity indefinite 第2弾。

### validation

- event suite 1194 bool keys false 0(1445 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 13ms/query avg 15ms

### negative_scope pin との衝突と解決

初回 battery で `negative_scope_rejected` pin が fail——`昨日何もしなかった` は #222/#225 系で意図的 reject に pin されていた。調査すると reject 対象は **additive も**(意味の scope を変える)であり、何も/なもの も は NPI(否定極性項)で否定読みに必須の形態素——言語学的に別物。verbatim storage は意味を変えないため echo は truthful と判断し、pin から `昨日何もしなかった` のみ除去(根拠コメント付き)。`は特に`付きや degree/scope 副詞の reject は維持。home583 以来2度目の正当 fixture 更新。

## 2026-12-13 #604: becoming-state frame(Xなった/Xになった)

### 変更

新規 frame: `(time)?topic(に)?なった/なりました` —— illness/role/status 変化の高頻度 self-log(`昨日インフルなった`/`昨日コロナなった`/`昨日先生になった`)。全形がこれまで honest unknown だった clean slate。

### 設計判断

- **contraction の に-insertion は解釈でなく正規化**: なる は文法的に に-complement を必須とし、`Xなった` は `Xになった` の純粋な縮約——wo-drop の を-insertion(解釈の余地あり)とは性格が違う
- **く-final topic は verbatim**: `寒くなった` は く が既に complement 形で完結——に を挿入すると nonsense `寒くになった` に corrupt する。endswith("く") guard で verbatim 保持(実際に初版は corrupt し probe で検出修正)
- **ordering は occurrence の後**: 亡くなった/なくなった が同じ suffix で終わり、先にマッチすると `祖父亡く`+`なった` に fuse する——occurrence を先に通すことで保護(fixture で pin)
- guards: future-time / time-as-topic / canonical_event_topic

### validation

- event suite 1191 bool keys false 0(1442 checks、echo fixture 含む)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 20ms/query avg 16ms(#603 と同一 battery——両者は独立 micro-batch で union 検証)

## 2026-12-13 #603: 抜いた wo-drop + companion 取引先/担当者

### 変更

- wo-drop += 抜いた/抜きました(食事 skip——朝食/昼食/夕食を抜いた)。`朝ごはん抜いた` は は-in-topic charset 制約で残存(えいがと同クラス、設計級)。`朝抜いた` の reject は time-word topic guard で正しい挙動
- EVENT_COMPANION_WORDS += 取引先/担当者——companion+suru/話した開通

### validation

- #604 と同一 battery(#603+#604 union で全 green)——event suite 1191 keys false 0、全 regression 無退行、scaling 49/49

## 2026-12-13 #602: 挫いた/痛めた/回した wo-drop + occurrence下がった

### 変更

- wo-drop += 挫いた/痛めた/回した(+ます形)——`足を挫いた`/`肩を痛めた`/`洗濯を回した`。`洗濯回した` は topic `洗濯回` corruption(composite register-miss 同クラス)だった
- occurrence += 下がった/下がりました(`熱下がった`/`値段下がった`)

### validation

- event suite 1184 bool keys false 0(1435 checks)、correction/count/realworld/crowding/weekmonth 無退行、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 20ms/query avg 20ms

### coverage census(参考測定)

未probeの日常自己ログ32件を新規測定: hit 24/32(75%)。miss は adverb+occurrence 複合(やっと終わった/ようやく片付いた/かなり進んだ/だいぶ痩せた——#601 の canonical guard が honest unknown に落としている、安全側)と抜いた(食事skip動詞)、複合時刻(夜11時)。lexicon 追加は逓減し残りは設計級が中心。

## 2026-12-13 #601: stem怒った + occurrence adverb-topic guard

### 変更

- stem map += 怒った/怒りました(bare objectless——got angry の高頻度感情動詞が抜けていた)
- occurrence frame に canonical_event_topic guard 追加——`ゆっくりできた` が topic `ゆっくり` に backtrack し nonsense canonical `ゆっくりができた` を製造していた。manner/quantity adverb は occurrence subject になりえないので honest unknown に。桜咲いた/終わった/勝った等の legit parse は無退行

### validation

- event suite 1183 bool keys false 0(1434 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49

## 2026-12-13 #600: 壊した corruption + passive(刺された/噛まれた) + stem(吐いた)

### 目的

- probe 継続: `お腹壊した` → topic `お腹壊` corruption(composite register-miss 同クラス——壊した が wo-drop 未登録で suru-fallback が食う)、`蚊に刺された`/`犬に噛まれた` passive 未登録、`吐いた` bare stem 未登録

### 変更

- EVENT_DROP_WO_ACTIONS += 壊した/壊しました(`お腹を壊した`/`パソコンを壊した`——canonical を-insertion は正しい日本語)
- passive += 刺された/刺されました/噛まれた/噛まれました(passive frame の design 通り topic=verb、agent は surface に保持)
- stem map += 吐いた/吐きました(bare objectless——verbatim 記憶)

### honest limitation

- `インフルなった`/`コロナなった`(Xなった becoming-state)は非対応——に-insertion canonicalization は新規 semantic 判断を含むので慎重に。頻度は高いので将来候補

### 修正経緯

- passive regex に最初追加したが、既存 passive 動詞(振られた等)は intransitive stem map で stem indexing される設計で query path も stem を期待する——full-verb topic では query が届かない。intransitive stem map 追加に変更し indexing 一貫性を確保。dedicated passive regex(怒鳴られた等)は agent に必須の動詞用で別役割

### validation

- event suite 1180 bool keys false 0(1431 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 16ms/query avg 16ms

## 2026-12-13 #599: どこもに corruption修正 + occurrence `あった` negative result(revert)

### ship: どこもに corruption 修正

- probe で `昨日どこも行かなかった` → canonical `どこもに行かなかった` corruption(nonsense 語順)を発見。negative-polarity indefinite は に+も の語順が正しい——negative ni-drop で topic `どこも` のとき canonical を `どこにも` に修正。意味は exact に保存され echo は自然な日本語になる

### negative result: occurrence `あった` は revert

- `Xあった`(happening/existence——`同窓会あった`/`会議あった`)は probe で全滅の大きい coverage hole に見えたが、occurrence verbs への追加は **negative-existence echo を破壊** したため revert:
  1. positive query `食パンがあった？` が occurrence parse 可能になると canonical が `食パンの経験は？` に書き換わり、pre-existing の raw-body negative echo path を shadow
  2. matcher 側の修復を試みたが深い: `intransitive_event_action_parts` は negative-existence surface(`食パンがなかった`)を split できず(None)、positive filter が negative memory にマッチしない
  3. shared map(INTRANSITIVE_NEGATIVE_TO_POSITIVE)への `なかった` 追加は write-side surrogate を reroute し、`充電器もなかった` の も-variant(`充電器もがなかった` corruption)と godan guard(`泳がなかった` misfile)を破壊することが確認できた——専用 frame の存在意義そのもの
- 構造的に正しい修正は matcher の existence-negative 対応だが、dedicated frame・も-variant・godan guard・timeless/timeful の絡む設計級の仕事。coverage 利得(高頻度ではある)に対し core behavior 破壊リスクが見合わないと判断し revert——`Xあった` は honest unknown を維持する。再挑戦する場合は matcher の existence-negative parts split から入ること

### honest limitation

- `何も食べなかった` は依然 honest unknown——何も/どこも は negative-polarity の adverbial indefinite で通常の topic/object ではない
- positive query `どこか行った？` と negative write `どこも行かなかった` の照合は polarity-indefinite semantics が必要で未対応

### validation

- event suite 1177 bool keys false 0(1428 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 21ms/query avg 16ms

## 2026-12-13 #598: companion business roles + attainment(勝った/負けた) + leading-の strip

### 目的

- 仕事/競技 domain probe の残件: `部長と話した`(companion 未登録)、`試合勝った`/`負けた`(occurrence 未登録)

### 変更

- EVENT_COMPANION_WORDS += 部長/課長/社長(上司/部下は既存——役職 bare 形が抜けていた)
- occurrence verbs += 勝った/勝ちました/負けた/負けました、attainment tuple にも追加し canonical particle は に(`試合に勝った`)
- leading-の strip: `昨日の試合勝った` で time 直後の topic が の始まりになると `の試合` indexing になり自然 query `試合勝った？` が denial になる lying-adjacent class。time 存在時に限り先頭 の を strip——canonical は `昨日試合に勝った` で両 form が同一 canonical に収束

### honest limitation

- `会議出た`/`授業出た` は意図的に非対応: `部屋出た`(を=退出)と`会議出た`(に=出席)の particle 選択は semantics なしに区別不能で、に-canonical 化は退出意味を歪曲しうる。honest unknown を維持
- `昨日先生怒られた`(に-drop passive)は非対応——passive frame は agent に必須
- 勝たなかった/負けなかった negative 形は未追加(必要になれば INTRANSITIVE_NEGATIVE_TO_POSITIVE パターンで)

### regression 修正(同 commit に含む)

- 初回 battery で ent582(`38日前負けた` bare)退行を検出。根因: occurrence regex が bare-verb 入力を backtrack で topic=time-as-topic(`38日前`)に食わせ、guard が `return None` で後続 frame(intransitive stem-topic——pre-existing の truthful path)を殺していた。guard を fall-through(occurrence = None)に修正——この latent bug は attainment 系全般に存在したが bare fixture がなく暴露していなかった。ついでに bare `勝った` の stem mapping も追加(負けたとの対称性)
- fall-through で home583 timeguard fixture が再解釈を要求: `昨日咲いた` bare が stem frame で verbatim 記憶されるように。#583 guard の本来目的は occurrence frame の particle fabrication(`昨日が咲いた` nonsense)阻止であり、verbatim stem 記憶は fabrication を含まない truthful memory——subject-unknown query(`桜咲いた？`)は依然 honest denial。fixture を更新し stem-unmapped bare verbs(終わった/散らかった/片付いた/壊れた)は従来通り reject

### validation

- event suite 1174 bool keys false 0(1425 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 16ms/query avg 12ms

## 2026-12-13 #597: composite verb pre-frame(register-miss corruption class の構造的部分閉鎖)

### 目的

- broad probe で大規模 corruption class を発見: composite verb(`本読み返した`/`メール見直した`/`薬飲み忘れた`/`ご飯食べ終わった`)が軒並み topic 融合する——`本読み`/`メール見`/`薬飲み` のような garbage topic が製造されどの query からも truthful に辿れない。#590 の `バグ直した` と同クラスだが casual 日本語で極めて高頻度

### 根因

- occurrence/wo-drop lexicon は短い終止動詞(`終わった`/`直した`/`忘れた`/`返した`)を含む。composite 入力の末尾がこれらに一致し、stem(読み/見/飲み/食べ)が topic 側に greedy fusion する

### 変更

- composite 専用 pre-frame を occurrence より前に追加。action は fixed-string 列挙(こぼした/読み返した/読み終わった/見直した/やり直した/かけ直した/書き直した/作り直した/聞き返した/言い直した/飲み忘れた/食べ過ぎた/飲み過ぎた/食べ終わった/飲み終わった/見終わった/買い忘れた/買い足した/出し忘れた/炊き忘れた+ます形)——stem が action の一部なので topic 境界は非 ambiguous
- canonical は `topic+を+action` で echo も自然な日本語

### honest limitation

- **lexicon 外の composite は依然 corrupt する**(例: `歌い直した`——`直した`に食われて `歌い` topic)。完全な構造修正は(a) open morphology + stem/topic 境界解決(名詞 lexicon なしには ambiguous)、または(b) masu-stem lexicon による guard が必要で設計級。ただし corruption は garbage topic への local noise であり他 query を汚染しない
- `食べ過ぎた`型は程度副詞的意味を含むが byte-copy echo は truthful を維持

### validation

- event suite 1170 bool keys false 0(1421 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 14ms/query avg 14ms

## 2026-12-13 #596: ひらがな wo-drop開通 + cross-script verb正規化

### 目的

- handover 残件「ひらがな-only write(安全側honest unknown維持)」——probe で実態は narrow: wo-frame を使う full-hiragana 文(`昨日えいがをみた`)は既に開通しており、未対応は wo-drop のひらがな動詞のみ

### 変更

- EVENT_DROP_WO_ACTIONS にひらがな動詞14形追加(たべた/のんだ/よんだ/みた/うたった/きいた/つくった+ます形)
- `かった`は**意図的に除外**: i-adjective past の語尾であり wo-drop が形容詞文を mid-word split して garbage topic を製造する——curated list が防ぐべき lying class そのもの
- HIRAGANA_DROP_WO_TO_KANJI: canonical 構築時に動詞を漢字形へ正規化。これがないとひらがな write(`ヨーグルトたべた`)が漢字 query(`ヨーグルト食べた？`)と canonical surface で不一致となり lying denial になった。matcher ではなく parse 出力で正規化するので write/query 両側が自動的に一致
- `かいた`/`ひいた`(既存entry)は正規化しない: 漢字が ambiguous(書いた/描いた、引いた/弾いた)で正規化が意味を選んでしまう

### honest limitation

- `えいが`等の が終わりひらがな名詞は wo-drop topic charset(`[^をはが]`)の構造制約で非対応——honest unknown 維持。対応には charset 再設計が必要でリスクが大きい
- topic 側のひらがな↔漢字同一性(`うた`write→`歌`query)は open-ended な名詞 lexicon が必要で未対応——同じく honest unknown

### validation

- event suite 1165 bool keys false 0(1416 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 13ms/query avg 16ms

## 2026-12-13 #595: count query shadow修正(temporal greedy swallow)

### 目的

- probe で発見: `昨日何回映画を見た？` が記憶存在下で `何回映画の経験はまだ覚えていません`——fabricated topic `何回映画` を含む nonsense denial(lying-class)

### 根因

- canonical_user_text/handler の parse chain は temporal → count の順。parse_temporal_experience_query が count infix を greedy に topic へ吞み込む(`昨日何回映画を見た？` → topic `何回映画`)。count parser 自体は timelead/ha/infix 全対応済みだったが到達しない

### 変更

- chain を count-first に(2箇所)。count regex は全て `何回` を必須とし、pure temporal query は `何回` を含まないので shadow 方向は一方向のみ——交換は安全

### 確認

- `昨日何回映画を見た？`/`昨日は何回映画を見た？`/`映画を何回見た？` 全て counted memory echo。temporal(`いつ`)/experience query は無退行
- count answer は retimed/counted_event_text による deterministic compose——#586 時点で generation 非依存と確認。count 系の frontier はこれで閉じた

### validation

- event suite 1160 bool keys false 0(1411 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 16ms/query avg 17ms

## 2026-12-13 #594: negative-occurrence query denial修正(splitter語幹吸収 bug) + weather/occurrence batch

### 目的

- probe で発見: `ネット繋がらなかった` が記憶されているのに positive query `ネット繋がった？` が `まだ覚えていません` を返す lying-class denial——reference case `宿題終わらなかった` では正しく negative echo されるのに

### 根因(2層)

1. `split_event_action_quantity` は adjunct 分割で動詞内部の助詞(繋がる の が、間に合う の に)を adjunct と誤認する。`間に合う` は語幹 `合` が bare に残るため両側で一致し相殺されるが、`繋がる` は語幹全体(繋が)が吸収され bare が `らなかった`/`った` となり first-char 比較が不一致
2. `casual_positive_query_event_match` は split 済みの bare 断片を `correction_action_matches` に渡していたため、negative→positive 正規化(INTRANSITIVE_NEGATIVE_TO_POSITIVE は full form key)がキーできない

### 変更

- correction_action_matches: split 前に negative→positive 正規化——この match は動詞同一性の判定で polarity は caller の責務
- casual_positive_query_event_match: bare 断片ではなく full action を渡す(他 caller と同じ設計)
- weather topics += 虹|初雪、verbs += あった|ありました|起きた|起きました(`地震があった/起きた`/`虹が出た`/`初雪が降った`)
- occurrence += 吠えた|吠えました|逃げた|逃げました(`犬が吠えた`/`猫が逃げた`)

### honest limitation

- splitter の adjunct 誤認自体は残る——consistent mis-split が相殺する限り无害だが、今回のクラスは正規化で構造的に遮断。完全な構造修正は動詞 lexicon を splitter に持たせること(大掛かりで未着手)

### validation

- event suite 1158 bool keys false 0(1409 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 19ms/query avg 17ms

## 2026-12-13 #593: single-message discourse fallback + 今日 direction-neutral binding

### 目的

- #592 で判明: bare answer anaphora は履歴付き client では既に動くが、single-message client(履歴なし)では adjacency scan が `len(frame_user_indices) >= 2` を要求するため一切 bind されない。test harness や最小 client はこちらなので実用上の gap

### 変更

- DISCOURSE_SM_PREV/DISCOURSE_SM_CHAIN/DISCOURSE_SM_DEPTH を追加し、single-message request では scan 相当の chain 意味論を request 間の module state で再現: 直前 turn が frame question 自身なら chain 開始、write-parseable turn が続く限り維持(4 deep 上限)、非 write turn で break——shared-process cross-talk は single-user personal server として受容(comment 明記)
- `今日` の direction guard 修正: `is_future_write_time(今日)` は True(today は future を含む)だが、`今日何した？`/`今日何する？` は同じ frame で回答側の時制が帰属を決める——両方向で truthful なので direction-neutral として扱う
- 方向 guard 自体は維持: `明日何する？`+過去形回答 `映画を見た` は bind せず timeless write になることを fixture 化

### probe結果(修正後、全て single-message chain)

- `明日何する？`→`雪山に行く`→`明日雪山に行く予定` として記憶・echo
- `昨日何した？`→`彫刻を見た`→`根付も買った`の連続 write が両方 bind し `昨日彫刻を見た
根付を買った` 相当で echo
- `今日何した？`→`草鞋を編んだ` が 今日 に bind(修正前は direction guard で不 bind)
- noise turn(`こんにちは`)で chain break し以後 bind しない

### honest limitation

- multi-message client と single-message client が混在すると chain state が汚染しうる(single-user 前提で受容)
- depth 上限は scan の 4 に合わせた近似
- `今夜`/`今週末` 等の他 direction-ambiguous 時間語は未対応(今日のみ)

### validation

- event suite 1155 bool keys false 0(1406 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 17ms/query avg 16ms
- fixture は echo substring ではなく experience_index の structural 検証——multi-event echo は時間 prefix が先頭イベントのみなので substring 判定は偽 negative を生む(教訓)

## 2026-12-13 #592: te-fusion structural guard(lying-class nonsense canonical遮断)

### 目的

- probe で発見: `猫病院連れて行った`→topic `猫病院連れて`+surface `昨日猫病院連れてに行った`——te-compound `連れて行く` が ni-drop frame に誤分割され、echo が nonsense canonical `連れてに行った` を返す lying-class corruption

### 変更

- canonical_event_topic で て/で 終わり topic を一律 reject——日本語の名詞は bare て/で で終わらず、drop_wo path では既に同 shape を無退行で reject していた実績があるため全 frame に統一。te-compound 自体の記憶は設計級残件だが、nonsense を記憶するより honest unknown の方が truthful

### honest limitation

- te-compound(`連れて行く`/`持って行く`/`送って行く`)の truthful 記憶は引き続き非対応——分離 multi-event 化が必要な設計級
- `地震あった`/`初雪降った`/`犬吠えた`/`猫逃げた`/`虹出た` は occurrence/weather 拡張候補だが多義性精査が必要

### validation

- event suite 1150 bool keys false 0(1401 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 14ms/query avg 23ms

### 副次発見(bare answer anaphora の実態)

- probe で確認: bare answer binding(`明日何する？`→`買い物に行く`/`昨日何した？`→`映画を見た`)は **既に実装済みで正しく動く**——ただしクライアントが各ターンを履歴付きで live 処理する場合に限る。discourse frame は DISCOURSE_FRAME_SOURCE live 処理+履歴 scan でのみ adjacent 判定されるため、single-message クライアント(履歴なし)では一切 bind されない。handover の「bare answer chain/anaphora 残件」の実態はこの integration gap

## 2026-12-13 #591: companion lexicon + 複合動詞 batch(受け取った/見逃した corruption修正)

### 目的

- #590 probe で判明した2つの構造修正:
  1. companion+suru名詞は設計級ではなく **companion lexicon 不足**——`友人と喧嘩した`は開通済みで `親友と喧嘩した`/`フレンドと対戦した` だけ None。handover の「設計級残件」記述は誤りだった
  2. 複合動詞 register-miss corruption クラス: `宅配受け取った`→topic `宅配受け`+`宅配受けを取った`、`ドラマ見逃した`→topic `ドラマ見`+`ドラマ見を逃した`——X+取った/逃した で X-verb 未登録だと短い動詞が match して topic に接頭辞が融合。`バグ直した`(#590)と同根因

### 変更

- EVENT_COMPANION_WORDS += 親友|フレンド|夫|妻|彼氏|クラスメート
- wo-drop += 受け取った|受け取りました|祝った|祝いました|あげた|あげました|見逃した|見逃しました|揃えた|揃えました(longest-match で 取った/逃した より先に複合動詞が match)
- occurrence += 当たった|当たりました(`宝くじが当たった`——hit 読みでも が は正しい)
- symptom emergence topics += せき(咳のひらがな variant)|アレルギー

### honest limitation

- 複合動詞 corruption は lexicon 追加でしか潰せない——未知の複合動詞は依然として topic 融合しうる。構造的 guard(topic末尾が動詞幹形なら reject)は誤爆 risk が高く未着手
- `頭痛ひどかった`/`かゆかった` 等の adjective symptom は別 frame 必要で残件

### validation

- event suite 1148 bool keys false 0(1399 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 8ms/query avg 20ms

## 2026-12-13 #590: tech/household batch + バグ直した corruption修正

### 目的

- probe で発見: `バグ直した`→topic `バグ直` corruption(retrieval dead)、`ゴミ捨てた`/`ケーキ焼いた`/`コーヒー淹れた`/`お茶入れた`/`Wi-Fi繋がった`/`友達できた`/`ネット繋がらなかった` が None

### 変更

- wo-drop += 捨てた|捨てました|焼いた|焼きました|淹れた|淹れました|入れた|入れました|直した|直しました
- occurrence += 繋がった|繋がりました|できた|できました(`Wi-Fiが繋がった`/`友達ができた`——できた は completion 読みでも が が正しいので両 reading で truthful)
- INTRANSITIVE_NEGATIVE_TO_POSITIVE += 繋がらなかった|繋がりませんでした、OCCURRENCE_SURFACE_ACTIONS += 繋がった|繋がりました——negative occurrence `ネットが繋がらなかった` 開通
- `バグ直した` corruption は 直した 未登録で noun-suru fusion が `バグ直`+した と誤分割していたのが根因——登録で `バグを直した` に修正

### honest limitation

- `できなかった` は potential との両義で negative 非対応
- `サーバー落ちた`/`会議出た`/`ボーナス出た` は落ちた/出た の多義で安全側 unknown 維持(設計判断既記録)
- `連絡取れた` 等の potential 形は design-level skip class

### validation

- event suite 1144 bool keys false 0(1395 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 16ms/query avg 17ms

## 2026-12-13 #589: hobby/music batch(やめた/聴いた/歌った/踊った/回った/釣れた)

### 目的

- hobby/music probe: `バンドやめた`/`音楽聴いた`/`歌歌った`/`ダンス踊った`/`スタンプラリー回った`/`魚釣れた` が None

### 変更

- wo-drop += やめた|やめました|聴いた|聴きました|歌った|歌いました|踊った|踊りました|回った|回りました(全て合法的なを-object 構文: `バンドをやめる`/`音楽を聴く`/`歌を歌う`/`ダンスを踊る`/`スタンプラリーを回る`)
- occurrence += 釣れた|釣れました(`魚が釣れた` spontaneous occurrence)
- bare objectless forms は既存の stem-topic path が維持されることを確認(`昨日歌った`→(`歌`,`昨日歌った`))

### honest limitation

- `歌わなかった`等の objectless negative surrogate は未対応(既存 design gap、batch 非対象)
- `チケット取れた/取れなかった`は potential 形で design-level skip class(既記録通り)

### validation

- event suite 1139 bool keys false 0(1390 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 13ms/query avg 18ms

## 2026-12-13 #588: gaming/sports batch + companion-fusion guard(lying-class)

### 目的

- gaming/sports domain probe: `ボス倒した`/`装備集めた`/`マラソン走った`/`プール泳いだ`/`山登った`/`スマッシュ決まった` が write None または誤 parse

### 変更

- wo-drop verbs += 倒した|倒しました|集めた|集めました|走った|走りました|泳いだ|泳ぎました|登った|登りました(`マラソンを走る`/`プールを泳ぐ`/`山を登る` は全て合法的なを-object 構文)
- occurrence verbs += 決まった|決まりました
- **companion-fusion guard(lying-class修正)**: probe中に`友達と練習した`→topic`友達と`+surface`友達とを練習した`の nonsense canonical corruption を発見——companion pattern が miss したとき topic末尾の bare `と` は companion 助詞の fusion であり、後ろに を を挿入すると nonsense になる。日本語の名詞は bare `と` で終わらない(`りんごとみかん`等のcompoundは名詞終わりなので影響なし)ので endswith guard で reject——正しい companion path へ回帰

### probe結果(修正後)

- `ボス倒した`→`ボスを倒した`——wo-drop未登録がtopic `ボス倒` corruptionの原因だった
- `装備集めた`→`装備を集めた`、`マラソン走った`→`マラソンを走った`、`スマッシュ決まった`→`スマッシュが決まった`
- `友達と練習した`→(`練習`,`友達と練習した`)——companion正規path

### honest limitation

- `予選落ちた`(落ちたはが/に両義で設計判断reject)、`レベル上がった`(上がった多義)は安全側unknown維持
- `フレンドと対戦した`はcompanion+する名詞の組合せで別机制——残件

### validation

- event suite 1134 bool keys false 0(1385 checks)
- correction/count/realworld/crowding exact mismatch 0、weekmonth全true、reliability ALL PASSED
- memory scaling 49/49、CPU write avg 8ms/query avg 13ms
- 副次修正: canonical_event_topic に quantity/manner 語の bare-topic reject を追加——`ゆっくり走らなかった`が topic `ゆっくり`+`ゆっくりを走らなかった` corruption になる穴を遮断(manner+negative は設計通り reject に回帰)

## 2026-12-13 #587: knowledge注入 ratio-dependence + chain stability control(進行中)

### 目的

- #585の mechanism 分岐: copy退行は量の問題か質的問題か——9%低比率版(75 episodes)で検証
- 同時に未検証だった control 疑義: chain再学習自体が kanji/realword copy を壊す可能性(memdim128の無退行検証には kanji/realword が含まれていなかった)

### 低比率結果(9%、75 episodes)

- memory scaling **47/49** にほぼ回復(length-3のみ3/5)——scaling への影響は量依存
- しかし **kanji copy 2/10・realword copy 0/10 は28%時と同じ完全破壊**——byte-copy 系は量の問題ではなく質的に壊れる
- fluency は相変わらず改善なし(28%でゼロなので9%に期待する根拠はそもそも無い)

### control 結果(決定的): chain再学習自体が byte-copy を破壊する

- **control(データ完全不変の再chain)で kanji 2/10・realword 0/10・scaling 44/49**——知識 content は無関係。**chain 再学習の recipe 自体が byte-copy を維持できない**
- 比較表: production width256(v7からの初回chain)は scaling 49/49・kanji 10/10・realword 10/10。control再chain で scaling 44・kanji 2・realword 0。VA-low で scaling 47・kanji 2・realword 0。VA で scaling 40・kanji 2・realword 0
- #585の机制仮説(unpredictable content 説)は kanji/realword については**棄却**——内容無しのcontrolでも同じ破壊。scaling への影響だけは content 量依存の可能性が残る(VA 40 < ctrl 44 < VA-low 47)
- 解釈: byte-copy 精度は v7→width256 の chain で累積的に形成されたもので、同一データでの反復 chain は corpus 統計への overfit を進め exact-copy 回路を侵食する(catastrophic forgettingの一種)。KANJI_RATIO/REALWORD_RATIO の synthetic copy 訓練は維持されているはずだが、それでも失われる——synthetic copy訓練と実corpus byte-predictの干渉はrecipeの根本制約
- **運用制約(重要)**: 現行 recipe では production checkpoint への追加 chain 学習は byte-copy を壊す——「ちょっと追加学習」は既定で destructive。今後の学習系実験はこの制約を前提に設計すること(scratchからの一発学習、または copy退行を許容する用途に限定)
- ただし production 正確性は deterministic 化により neural copy に依存しないため、実害は count query 等の残存経路に限定される。VB/VC variant は mechanism が変わらないため実施せず打ち切り

### 補足: 評価基準の意味変化(重要な戦略note)

- #584/#586で production memory recall は deterministic 化済み——kanji/realword/scaling が測る neural copy circuit は production 正確性にほぼ寄与しなくなっている(count query等の残存経路のみ)
- つまり copy退行は「正確性の退行」ではなく「neural memory機構の健康度退行」。adoption基準(全ベンチマーク無退行)は依然これをgateするが、基準の解釈はユーザー判断が必要な領域になりつつある
- ただし今回は fluency 改善もゼロなので、判断を迫られるtrade-off自体が存在しない

## 2026-12-13 #585: knowledge-chain corpus injection(negative result、mode collapse)

### 目的

- data scaling frontier: schema-aligned な知識 episode を corpus に混入すれば raw wiki(WIKI_RATIO=0.5でkanji 10→5退行)と違って copy circuit と競合せず、fluency/world-prior を改善できるか——user 要望「知識を先にデータセット化」の予備実験

### 設計

- gen_knowledge_episodes.py で hermes_knowledge.json(1550 topics)から episode bank を合成。VA variant: production canonical schema と同一の chain episode(`好きなXはYです。`write+ack→`好きなXは？`recall)300件を base corpus(755 examples)に追加(28%)
- documented recipe 厳守(arch env 全変数・chain from width256・bs32・1500iter)。**CPU inline で学習可能と判明**(約2s/iter steady、13.1min——GPU不要、VM restart回避)。control再chainは memdim128 の無退行実績から省略
- final_loss 0.053(control 0.040と同程度に収束)

### 結果(完全な negative)

- **copy circuit 破壊**: memory scaling 49→**40/49**(length-4が2/5)、kanji copy 10→**2/10**、realword 10→**0/10**——raw wiki 実験より悪い
- **fluency 改善ゼロ**: 全問が `音楽です。`/`カレーです。` への mode collapse(control は `読書です。` 等だったが同程度に nonsense)
- **in-set parametric recall ゼロ**: 学習済み topic ですら `オリーニョとは`→`音楽です。`——parametric memorization は全く起きていない
- trade-off ですらなく純粋な退行。VA checkpoint は不採用、production は width256 のまま(artifact は保存)

### 机制分析(仮説)

- instruction_loss は corpus episode を memory state 非依存で byte-predict させる。知識回答は corpus に1回しか出ない unpredictable な長文 noun phrase で、copy/記憶なしには予測不能——モデルは「canonical schema の答えは本質的にランダム」と学習し、応答分布を high-entropy 化+copy 精度を犠牲にする方向へ収束したと解釈
- mode collapse はその帰結: どの質問にも corpus 高頻度の短答を返すのが instruction loss を下げる安全側解
- base corpus の favorite episodes は短く高頻度語(色/食べ物)で予測可能だから copy circuit と共存できていた——**知識の「内容語彙の unpredictable 性」自体が copy circuit と競合する**という示唆。schema 一致は必要条件だが十分条件ではない

### 次の仮説(未検証)

1. 知識混入比率を 5-10% に下げれば共存可能か(量の問題か)
2. 各 episode を複数回混入すれば repetition が copy 学習を支えるか(頻度の問題か)
3. corpus ではなく synthetic episodic loss へ実知識 content を注入——retrieval-of-knowledge を学習させる方向(アーキテクチャ思想「知識は retrieval 層」と整合)。training script 改造必要
4. いっそ fluency は別経路(応答 template 拡張/server composition)で解決し、weights は copy/記憶専用に割り切る

### honest conclusion

現行レシピでは知識の重み込みは copy circuit と両立しない。ingest_wiki_facts.py の retrieval-grounded 知識(学習不要・truthful)が依然正しい知識経路。data scaling frontier は open のまま。

## 2026-12-13 #586: fact query echo deterministic化+max_tokens truncation contract

### 目的

- #584の残存 exposure 閉鎖——knowledge/fact query(`Xは？`→`Yです。`)が依然 generation copy 依存で copy-confusion の理論的 lying risk を持っていた

### 変更

- query_key branch で canonical_fact_text から answer を deterministic 構成(generation バイパス)——#584と同じ pattern。aspects は既に truthful な retrieval 結果であり、generation は canonical episode の verbatim copy に過ぎなかった
- **regression修正**: deterministic reply が max_tokens を無視していたため reliability の truncation contract(`max_tokens=1`→finish_reason "length")が破壊。deterministic reply も token encode して超過時は truncate+"length" を返すよう修正——client からは generation と区別できない出力契約を維持

### 結果

- event suite 1127 bool false 0、correction/count/realworld 82/82/crowding/weekmonth 無退行、reliability ALL PASSED、memory scaling 49/49、CPU write 6ms/query 20ms
- latency は write で改善傾向(deterministic path が generation を skip するため)

### 残存 exposure

- count query(`何回`)のみ generation copy 依存——count correction battery は安定しているが同じ理論的 exposure あり
- free-form 会話応答は generation のまま(copy ではなく生成なので対象外)

## 2026-12-13 #584: positive/time experience echo deterministic化(copy-confusion根源修正、lying-class)

### 目的

- #583で解明した copy-confusion の根源修正——retrieval が正しいのに generation が wrong event を返す lying-class を構造的に遮断する

### 背景机制(#583調査の結論)

- experience/time query の echo は reconsolidate で canonical episode を copy cache に seed → generation が copy する設計だった
- copy cache crowding 下では prompt-episode matching が borderline になり、model が current episode ではなく直近 reconsolidate された別 episode を copy する(copy contamination)——wrong echo は常に real memory 内の別 event で arbitrary に見えるが実は直前 query の episode
- fixture 位置依存性は neural state の数値 noise が borderline matchingを flip するためで、retrieval/index 層は無実

### 変更

- positive experience echo: retrieval 済みの correct events から canonical_event_text で answer を構成し deterministic に返答(generation バイパス)
- time query echo(`Xは何をした？`系): 同様に canonical_time_event_text から deterministic 構成
- negative yes/no query は既に deterministic だった——本修正で asymmetry を解消
- generation 出力は元々 canonical episode の verbatim copy であり、deterministic 構成は同じ文字列を**確実に**返すだけ——出力契約は不変

### 検証(決定的実験)

- #583で干渉が発生していた fixture 配置(home583 block を jitsuha 前)に戻して full suite 実行——**1378 checks false 0**。修正前は同じ配置で noise_canonical/kotoshi_surface_ok が arbitrary wrong event を返していた。copy-confusion 遮断を実証
- 初回実行で bare_wkday/compound_date が退行——time query branch が同じ hole を持っていたためで、同修正を適用して解消(whack-a-mole ではなく同根因の対処)
- correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49

### 残存 exposure(honest limitation)

- knowledge/fact query(`Xは？`→`Yです。`)と count query(`何回`)は依然 generation copy 依存——同じ contamination class の理論的 exposure あり。ただし battery 上は安定しており、fact は episode が distinct で発現しにくい可能性。必要なら同パターンで deterministic 化可能
- free-form 会話応答は generation のまま(これは copy ではなく生成なので対象外)
- CPU latency は query で generation を skip する分むしろ改善するはず——bench で確認

## 2026-12-13 #583: food/home batch + time-as-topic guard + 干渉机制解明

### 目的

- `牛乳腐った`/`おかず余った`/`部屋散らかった`/`片付いた` occurrence、`鍋焦がした`/`米炊いた` wo-drop が write None
- probe 中に pre-existing corruption class を発見: bare-verb input(`昨日終わった`等subject noun なし)で regex が backtrack し time語を topic に取り込む `昨日が終わった` という nonsense canonical を全 occurrence verb で製造していた

### 変更

- occurrence verbs += 腐った|腐りました|余った|余りました|散らかった|散らかりました|片付いた|片付きました
- wo-drop verbs += 焦がした|焦がしました|炊いた|炊きました
- **time-as-topic guard**: positive occurrence frame で topic が EVENT_TIME_PATTERN に完全一致する場合は reject——implicit subject は genuinely unknown なので canonicalize せず honest unknown(全 occurrence verb 共通の構造修正)。既存 fixture はこの corrupt 挙動に依存していないことを grep で確認済み
- `乾いた`は`喉乾いた`既存 fixture(symp_nodo)との canonical conflict のため batch から除外

### fixture 干渉の机制解明(重要)

#581 からの未解明問題(fixture 追加で無関係 echo が arbitrary な wrong event を返す)を instrumentation で追跡:

1. **retrieval は正しい**——topic extraction・experience_index lookup・topic_events 全て正しい event を返しているのに response は wrong event。corruption は filtering でも retrieval でもなく downstream
2. wrong echo `昨日講演会を聞いた`は**直前の query が reconsolidate した episode**——copy cache contamination: prompt-episode matching が borderline のとき、model は current episode ではなく最近 reconsolidate された別 episode を copy する
3. fixture 位置依存性は neural state の数値 noise が borderline matching を flip するため——rewrite は retrieval/index 層ではなく generation/copy 層の問題
4. negative yes/no query は既に deterministic reply channel(`unknown_reply`経路)を使っているが、positive experience echo は reconsolidate+generate 経路のまま——この asymmetry が残存 lying-class の源泉

次実験候補: positive experience echo の deterministic 化(canonical_event_text から answer 抽出)——copy-confusion class を根源遮断できる。fixture は今回末尾配置で回避(1378 checks false 0)したが、これは対症療法。

### 結果

- event suite 1378 checks false 0(1127 bool +251、+6 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write/query 実用域維持

### honest limitation

- positive echo の neural copy 依存は残存——deterministic 化は #584 候補
- `洗濯物乾いた`は`喉乾いた`conflict 回避のため未対応(occurrence 乾いたを入れると symp canonical が変わる)

## 2026-12-13 #582: entertainment batch

### 目的

- `続編出た`/`新刊出た`/`レア出た` release-出た、`発売された`/`ネタバレされた` passive、`ガチャ引いた` wo-drop、`負けた` experiencer が write None

### 変更

- release_drop frame 新設: lexicon 続編|新刊|新曲|アルバム|シングル|レア × 出た|出ました——`出た`は movement と衝突するため generic には開けられないが、release noun は movement destination にも symptom noun にもなりえないので lexicon で安全
- intransitive entries += 発売/ネタバレ された(+ました形)
- wo-drop verbs += 引いた|引きました
- intransitive entries += 負けた→負け

### 結果

- 全 write→contraction query echo 開通。`熱出た`(emergence)・`部屋出た` None(movement 拒否)の共存も正しい
- event suite 1121 keys false 0(+6 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 12ms/query 22ms

### honest limitation

- `映画泣いた`(cause-conflation)/`勝てた`(potential)/`ランク上がった`(上がったは多義で危険)は honest unknown 維持
- `ライブ最高だった` が topic `ライブ最高` に indexing される evaluative fusion は既知残件

## 2026-12-13 #581: work/school batch

### 目的

- `配属された`/`評価された`/`注意された` passive と `講義休んだ`/`課題出した` wo-drop が write None

### 変更

- intransitive entries += 配属/評価/注意 された(+ました形)
- wo-drop verbs += 出した|出しました|休んだ|休みました
- side effect: `課題出した` の topic が `課題出`→`課題` に修正(wo-drop が intransitive より正しい topic を返す)

### 結果

- event suite 1115 keys false 0(+6 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 16ms/query 16ms

### fixture collision インシデント(重要な知見)

- 初回 fixture で `37日前レポート出した` を使ったところ、**無関係の `陶芸展を見た？` echo が `今年邦画展を見た` を返す退行**が発生。bisect の結果 fixture-induced(code 単体では無退行)。原因は count/temporal fixture 群が使う topic `レポート` との衝突——同 topic event 追加が index 経由で echo 選択を変えうる。`ゴミ出した`(無使用 noun)に変更して解消。mechanism 詳細は未解明だが、**fixture は必ず無使用 noun で**という既存 rule の重要性を再確認した実例として記録

### honest limitation

- `会議出た`/`面接落ちた`/`単位取れた` は movement/occurrence との衝突回避のため honest unknown 維持(設計判断)
- `手柄立てた` idiomatic compound は残件

## 2026-12-13 #580: sleep/body batch

### 目的

- `目覚まし鳴った`/`ベル鳴った`/`肌荒れた`/`寝違えた`/`汗かいた`/`いびきかいた` が write None。probe 中に `寝つけなかった`→`寝をつけなかった` の wo-drop corruption を発見

### 変更

- occurrence verbs += 鳴った|鳴りました|荒れた|荒れました
- intransitive entries += 寝違えた→寝違え(+ました形)
- wo-drop verbs += かいた|かきました(汗かいた/いびきかいた — hiragana-surface verb。絵かいた 等も同時開通)

### 結果

- 全 write→contraction query echo 開通。雷鳴った(weather)・汗をかいた(wo-drop)との共存も正しい
- event suite 1109 keys false 0(+5 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 16ms/query 17ms

### honest limitation

- `寝つけなかった`/`寝つけた` は wo-drop が `寝をつけた` に corruption——compound verb 寝つく/寝つける の awareness が必要で設計級残件
- `夢出た` は emergence lexicon 外(安全側 honest unknown)

## 2026-12-13 #579: money/arrival batch

### 目的

- `給料入った` が movement ni-drop に横取りされ `給料に入った` の nonsense canonical に(給料は建物ではない)——semantic corruption。`ポイント貯まった`/`セール始まった`/`振り込まれた` は write None

### 変更

- money_arrival_drop frame 新設: lexicon 給料|ボーナス|振込|入金|配当|還付金 × 入った|入りました(money noun は movement destination になりえない)
- occurrence verbs += 貯まった|始まった(+ました形)
- intransitive entries += 振り込まれた→振り込まれ

### 結果

- `35日前給料入った` → `給料入った？` echo(canonical `給料が入った`)、movement `コンビニ入った`→`に入った` は無退行
- event suite 1104 keys false 0(+5 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 13ms/query 22ms

### honest limitation

- `売り切れた` は 売り+切れた に misparse(compound verb 売り切れる が正)——compound lexicon が必要で設計級
- `支払い済ませた`/`引き落としあった`/`交換してもらった` benefactive/compound は残件

## 2026-12-13 #578: experiencer-intransitive emotion verbs

### 目的

- `焦った`/`慌てた`/`落ち込んだ`/`凹んだ`/`むかついた`/`キレた`/`ほっとした` —— 感情の experiencer-intransitive が write None(びっくりした/感動した等は既存)

### 変更

- EVENT_INTRANSITIVE_ACTION_TOPICS += 7 動詞(+ました形)。全て first-person emotion intransitive で object を取らない

### 結果

- `34日前焦った` → `焦った？` echo、他も同様
- event suite 1099 keys false 0(+4 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 18ms/query 24ms

### honest limitation

- `泣けた`/`疲れすぎた` は potential/excess の別機構で未対応
- 感情の causal 修飾(`試験に落ちて落ち込んだ`)は te-causal multi-event の設計級残件

## 2026-12-13 #577: agentless passive batch

### 目的

- `昨日怒鳴られた`/`無視された`/`告白された` が write None —— agentless passive は intransitive entries(#556 振られた pattern)で開通する設計と判明し、カバーが 4 動詞しかなかった

### 変更

- EVENT_INTRANSITIVE_ACTION_TOPICS += 怒鳴られた|無視された|告白された|呼ばれた|誘われた|頼まれた|謝られた|感謝された|裏切られた|騙された|だまされた(+ました形)

### 結果

- `33日前怒鳴られた` → `怒鳴られた？` echo、`33日前彼女に告白された` → agent adjunct 付き echo(友達に無視された も同様)
- event suite 1095 keys false 0(+4 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 9ms/query 16ms

### honest limitation

- agented passive frame の topic は full-verb(`怒鳴られた`)、agentless intransitive は stem(`怒鳴られ`)——pre-existing の fragmentation(#556 からの design)で cross-form 照合なし
- benefactive `助けてもらった`/`親切にされた` は別構文のため未対応

## 2026-12-13 #576: occurrence verbs batch 3 + experiencer-intransitive 別れた

### 目的

- `荷物届いた`/`友達増えた`/`体重減った`/`電話かかってきた`/`別れた` が write None

### 変更

- occurrence write frame verb list += 届いた|増えた|減った|かかった(+ました形)。調査で判明: normalize_event_text が てきた→た に畳むため `かかってきた` の canonical は かかった——結果的に `時間がかかった` 系も開通(全 reading で intransitive、安全)
- EVENT_INTRANSITIVE_ACTION_TOPICS += 別れた|別れました→別れ(疲れたと同じ experiencer-intransitive——companion `彼女と別れた` も frame の companion slot に載る)

### 結果

- `32日前Amazon届いた` → `Amazon届いた？` echo、`32日前彼女と別れた` → `別れた？` で companion 付き echo
- event suite 1091 keys false 0(+5 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 20ms/query 17ms

### honest limitation

- agentless passive(`昨日怒鳴られた`/`無視された`/`告白された`)は passive frame が agent `Xに` を必須とするため未対応——experiencer=speaker の新 frame が必要で別実験
- `連絡来た`→`連絡をもらった` は pre-existing の意図的 semantic normalization(変更せず)
- ~~`返信来た`→`返信に来た` movement normalization との非対称は既存 design~~ → superseded by #823: 非対称ではなく corruption で、返事/返信 を incoming-communication core に追加し receipt canonical に統一した

## 2026-12-13 #575: occurrence verbs batch 2 (割れた/折れた/効いた/治まった)

### 目的

- `画面割れた`/`骨折れた`/`薬効いた`/`頭痛治まった` が write None —— いずれも日常頻出

### 変更

- occurrence write frame verb list += 割れた|割れました|折れた|折れました|効いた|効きました|治まった|治まりました。全て strictly intransitive(transitive は別形 割った/折った)のため generic-topic frame で安全

### 結果

- `31日前画面割れた` → `画面割れた？`/`画面が割れた？` 両 query echo(query 側追加作業ゼロ、#572 効果)
- event suite 1086 keys false 0(+5 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 13ms/query 18ms

### honest limitation

- `乗り過ごした`/`風邪悪化した` は suru frame が topic `乗り過ご`/`風邪悪化` に fuse する borderline(動詞 stem の suru 誤認)——round-trip はするが canonical ではない。設計級
- `乗り間違えた`/`乗り遅れた` 複合動詞、te-causal `落として画面割れた` multi-event は従来通り設計級残件

## 2026-12-13 #574: negative weather/emergence

### 目的

- `昨日雨降らなかった`/`熱が出なかった` は日常的な negative 報告だが write None —— generic negative occurrence machinery(#567)は 降った/出た の movement collision で使えない

### 変更

- negative_weather_drop frame: lexicon 雨|雪|雷|霧|嵐|雹|霜|台風|地震 × negative verb(降ら/やま/積もら/鳴ら/吹か/来なかった+ませんでした形)。canonical `Xが<negative>` で保存、time必須(#567 と同じ day-precision 制約)
- negative_emergence_drop frame: emergence lexicon × 出なかった|出ませんでした
- negative_casual_query_event_match に canonical-surface equality fallback(#572 の negative 版)——polarity は surface 内に埋まっているため equality が negative/positive を混ぜることは構造的にない

### 結果

- `30日前雨降らなかった` → `雨降らなかった？`/`雨が降らなかった？` 両 query で echo、経験 listing にも出る
- `熱出なかった？` も echo。timeless/future は reject
- event suite 1081 keys false 0(+7 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 15ms/query 20ms

### honest limitation

- positive query `雨降った？` に negative memory は echo されない(denial)——negative echo には verb-class 別 negative stem 正規化(降ら→降っ 等)が必要で設計級。#567 occurrence 系とは挙動が異なる非対称あり

## 2026-12-13 #573: body/occurrence extensions (湿疹/くしゃみ/腫れた/枯れた/詰まった)

### 目的

- `湿疹出た`/`くしゃみ出た`/`鼻詰まった`/`声枯れた`/`顔腫れた` 等の身体 occurrence が write None

### 変更

- emergence_drop lexicon += 湿疹|蕁麻疹|くしゃみ|めまい
- occurrence write frame verb list += 腫れた|腫れました|枯れた|枯れました|詰まった|詰まりました(全て strictly intransitive、object を取らないため generic-topic frame で安全)

### 結果

- `29日前鼻詰まった` → `鼻詰まった？`/`鼻が詰まった？` 両 query で echo —— **#572 の canonical-surface equality が効き query 側の追加作業ゼロ**(whack-a-mole 解消の実証)
- event suite 1074 keys false 0(+5 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 13ms/query 21ms

### honest limitation

- negative emergence/weather(`熱が出なかった`/`雨降らなかった`)は未対応——出た/降ったは movement collision があるため occurrence negative machinery に直接載せられず、lexicon 限定 negative frame が必要
- `虫歯できた` contraction は が-form(`虫歯ができた`)は symptom frame で通るが contraction は未対応

## 2026-12-13 #572: contraction-query canonicalization (lying-class fix)

### 目的

- contraction query `雨降った？`/`熱出た？`/`いいことあった？` が memory が存在するのに denial —— #551 weather 以来の全系共通 lying-class defect。原因調査で2段の欠陥を特定:
  1. woless query path の oracle が particle insertion(`を`)してから write re-parse するため `昨日雨を降った` という garbage query surface を製造し real memory を filter out していた
  2. positive matcher が semantic_event_action_parts 非対応動詞(weather/emergence/koto)を parts なしで reject していた

### 変更

- parse_positive_woless_casual_event_query: particle insertion の前に raw-body write re-parse を試す。contraction write と同じ frame(weather/emergence/occurrence)で canonicalize されるため query surface が stored surfaceと一致。legit な wo-drop(`コーヒー飲んだ？`)は wo-drop write frame が同じ canonical を返すので無損失
- casual_positive_query_event_match: timeless query 限定で canonical-surface equality fallback を追加。両側が同じ canonicalization を通る以上、time を除く surface 一致は同じ event——parts 非対応動詞の truthful match を開通

### 結果

- `雨降った？`→`昨日雨が降った。`、`熱出た？`→`27日前熱が出た。`、`いいことあった？`→`28日前いいことがあった。`、`桜咲いた？`→`25日前桜が咲いた。` 全て truthful echo
- explicit-time mismatch(`昨日雨降った？` with 26日前 memory)は従来通り time-scoped denial(over-match なし)、no-memory は honest unknown
- event suite 1069 keys false 0(+5 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 14ms/query 16ms

### honest limitation

- explicit-time contraction query は parts path が動かない依然として denial 気味(timeless でカバーされる実害は小)
- この fix は query 側の構造修正であり、今後追加される contraction write frame は自動的に query も開通する(whack-a-mole 解消)

## 2026-12-13 #571: nominalized-event が-drop (`Xことあった`)

### 目的

- `いいことあった`/`悪いことあった`/`変なことあった` は が-form のみ通り contraction が None —— 日常の出来事報告で頻出

### 変更

- koto_drop frame 新設: `(?P<topic>...{1,10}こと)(?P<verb>あった|ありました)` —— こと-final nominal は movement object になりえないため suffix 自体が安全弁(weather/emergence と同構造)

### 結果

- `28日前いいことあった` → canonical `28日前いいことがあった` で保存、が-form query echo、経験 listing も開通
- `仕事あった`(事-final、こと ではない)は従来通り honest unknown、future reject
- event suite 1064 keys false 0(+6 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 4ms/query 14ms

### honest limitation

- contraction query `いいことあった？` は weather/emergence と同じく honest unknown(query 側 が-drop canonicalization は design-level、全 contraction 系に共通の残件)

## 2026-12-13 #570: symptom-emergence が-drop

### 目的

- `熱出た`/`鼻水出た`/`咳出た` は体調報告の最頻出形だが write が None(が-form のみ通っていた)

### 変更

- weather_drop と同構造の emergence_drop frame 新設: noun lexicon 熱|鼻水|咳|汗|痰 × verb 出た|出ました のみ。出た は movement 動詞でもあるため generic occurrence 動詞への追加は `家出た` collision で危険——noun lexicon 限定が安全弁(emergence 名詞は movement の source/destination になりえない)

### 結果

- `27日前熱出た` → canonical `27日前熱が出た` で保存、が-form query `熱が出た？` echo、listing にも出る
- movement collision `家出た`/`会社出た` は従来通り honest unknown、future も reject
- event suite 1058 keys false 0(+6 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 4ms/query 11ms

### honest limitation

- contraction query `熱出た？` は weather と同じく honest unknown(#551 からの pre-existing design gap——query 側の が-drop canonicalization は設計級)
- 湿疹/蕁麻疹/痰以外の emergence 名詞(吐き気/めまい等)は未対応——めまいは する/出る 両方で動詞が違うため別 frame 要検討

## 2026-12-13 #569: body-part fatigue + person-subject symptom guard

### 目的

- `目が疲れた`/`目疲れた` は日常頻出の体調報告だが write 自体が None

### 変更

- symptom frame verb list に 疲れた/疲れました 追加(が-form write+query は 電車が遅れた と同じ機構で自動開通)
- EVENT_INTRANSITIVE_ACTION_TOPICS に が-less contraction 10 エントリ + が-form 5 エントリ(目/体/肩/首/足)
- **潜伏 bug 修正**: symptom frame が person-subject experiencer(`彼が疲れた`)を乗っ取り topic を人物にしていた——normalize_event_text が は→が 変換するため `彼は疲れた` すら symptom frame に入り topic `彼` の garbage event になっていた(疲れたを verb list に入れて初めて顕在化)。EVENT_COMPANION_CORE guard で人物 subject は intransitive frame に委譲

### 結果

- `24日前目が疲れた` → `目が疲れた？` echo、`23日前肩疲れた` → `肩疲れた？` echo、parse 5 面開通
- `44日前彼は疲れた` が topic `疲れ` に正しく戻る(correction suite の依存経路)
- event suite 1052 keys false 0(+4 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 11ms/query 19ms

### honest limitation

- 行為変更容易注意: guard により `彼が遅れた`/`彼が届いた` 等 person+occurrence 動詞の組合せは honest unknown に変わった(従来は topic `彼` の誤 indexing)。テスト依存なし・意味的にこちらが安全側
- cross-form fragmentation(write が-form/query contraction)は #566 と同じ設計 limitation
- `道に迷った` は MOVEMENT_PAST_ACTIONS 追加だけでは開通せず(destination lexicon 等の深部制約)——設計級残件
- が-less `熱出た`/`鼻水出た` は 出た が movement 動詞でもあるため generic が-drop は危険(`会社出た` collision)——noun lexicon 限定なら可能だが未実装

## 2026-12-13 #568: negative occurrence completion

### 目的

- #567 は 4 動詞(終わら/咲か/受から/間に合わ)のみ——残りの positive occurrence 動詞(#554: 壊れた/消えた/固まった/止まった/切れた/治った/生まれた)の negative 形が未開通

### 変更

- INTRANSITIVE_NEGATIVE_TO_POSITIVE に 7 動詞分追加(なかった/ませんでした両形)——#567 の機構がそのまま効く辞書拡張のみ

### 結果

- `19日前コンクリート固まらなかった` → positive query `コンクリート固まった？` で negative memory echo、傷/データ/電車/パン/電話/赤ちゃん 同様
- event suite 1048 keys false 0(+5 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 15ms/query 18ms

### honest limitation

- 死ななかった/亡くならなかった/なくならなかった は意味的にほぼ使われないため未追加(追加自体は trivial)

## 2026-12-13 #567: negative occurrence writes

### 目的

- positive occurrence(#554/#564)は閉じたが、negative occurrence(`昨日宿題終わらなかった`/`終電間に合わなかった`/`試験受からなかった`)は write 自体が None —— 「できなかった/間に合わなかった」の報告は日常頻出

### 変更

- INTRANSITIVE_NEGATIVE_TO_POSITIVE に occurrence 4 動詞の negative 形を追加(終わら/咲か/受から/間に合わ + ませんでした形)
- parse_negative_occurrence_write 新設: surrogate 経由で positive occurrence 形に復元し、positive frame と同じ particle canonicalization(が/attainment は に)で negative surface を保存
- intransitive_event_action_parts の occurrence validation を negative 形にも拡張(positive_form 経由で OCCURRENCE_SURFACE_ACTIONS 判定)

### 結果

- `16日前課題終わらなかった` → negative query `課題終わらなかった？` で echo、**positive query `課題終わった？` も negative memory を truthful echo**(lying denial ではない)
- `バス間に合った？`→`17日前バスに間に合わなかった。`、`選考受かった？`→`18日前選考に受からなかった。`
- timeless negative は従来設計通り reject(negative_write_time の day-precision 制約)
- event suite 1043 keys false 0(+7 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 13ms/query 16ms

### honest limitation

- occurrence 4 動詞以外の negative(消えなかった/壊れなかった等)は未対応——同じ機構で拡張可能だが頻度を見て判断

## 2026-12-12 #566: body-part pain contractions

### 目的

- `Xが痛い` は symptom frame で身体部位全般に対応済みだが、が-less縮約 `X痛い` は頭痛(#563)以外全て None —— 日常頻出の系統的 gap

### 変更

- EVENT_INTRANSITIVE_ACTION_TOPICS に身体部位 pain 語彙を追加: 腰/歯/喉/腹/胸/背中/足/手/耳 × (痛い/痛かった、が有無両形)、topic は symptom frame と同じ部位名で alignment
- write path では が-form は symptom frame が先に処理(`今日背中が痛い` の today-binding 維持)、intransitive entries は主に query 側の alignment に効く

### 結果

- `20日前腰痛かった` → `腰痛かった？` で time prefix 保持 echo、`歯痛い？`→`歯痛い。`、`腰の経験は？` も正しい
- `昨日何した？` の listing にも疼痛 event が出る
- event suite 1036 keys false 0(+7 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 13ms/query 14ms

### honest limitation

- 関節痛い等の複合部位語・`目が疲れた`/`鼻水出た`/`熱出た` は未対応。bare縮約の present-tense は timeless 記録で symptom frame の today-binding と意味論が微妙に異なる(#563からの既知 design)

## 2026-12-12 #565: drunk/stiffness intransitives + 酔っ払った corruption fix

### 目的

- probe batch で `酔っ払った` が `('酔っ', '酔っを払った')` の nonsense surface に corruption される lying-class bug を発見——`払った` wo-drop が複合動詞を誤分割
- `肩こった` は symptom frame `肩がこった` のが-less縮約(#563と同クラス)で未対応

### 変更

- EVENT_INTRANSITIVE_ACTION_TOPICS に追加: `酔っ払った/酔っ払いました`(topic 酔っ払)、`酔った/酔いました`(topic 酔い)、`肩こった/肩がこった/肩凝った/肩が凝った`(topic 肩、symptom frame と alignment)
- intransitive frame が wo-drop より先に走るため corruption は構造的に遮断

### 結果

- `23日前酔っ払った` → `酔っ払った？` で `23日前酔っ払った。` echo、`酔っ払の経験は？` も正しい
- `肩こった？` echo、`風邪ひいた？`→`風邪をひいた。`(wo-drop側無退行)、`代金払った` wo-drop 無退行
- event suite 1029 keys false 0(+7 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 5ms/query 17ms

### honest limitation

- `道に迷った`/`迷子になった`/`熱出た`/`鼻水出る`/`虫歯できた`/`目が疲れた`/`二日酔い` は未対応(honest unknown維持)。`おなか壊した` は topic `おなか壊` の fusion 気味だが surface は正しい borderline

## 2026-12-12 #564: noun-topic occurrence yes/no loop

### 目的

- #554で開通した occurrence intransitive write(`桜咲いた`/`検定受かった`/`宿題終わった`)は yes/no query で denial になる既存 gap があった
- #563で verb-stem topics(疲れ等)は閉じたが noun-topic occurrence は topic が values に無く guard reject だった

### 変更

- OCCURRENCE_SURFACE_ACTIONS を共有定数化(write frame の verb list と同一)
- intransitive_event_action_parts: verb-stem topics は従来通り values 検証、occurrence verbs は stem == topic+が(attainment は +に)の厳密一致のみ受理——任意の wo-event が suffix 一致で誤 match するのを防ぐ
- parse_positive_intransitive_casual_event_query: regex を occurrence actions に拡張、guard を intransitive_event_action_parts による再検証に統一

### 結果

- `25日前桜咲いた` → `桜咲いた？` で `25日前桜が咲いた。` と canonical surface(particle+time prefix 保持)で echo
- `検定受かった？`→`検定に受かった。`、`工事終わった？`→`26日前工事が終わった。`
- movement(`学校に行った`)/wo(`映画を見た`)の guard test 無退行——に-stem 拡張は attainment verbs 限定で movement を誤認しない
- event suite 1022 keys false 0(+5 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 17ms/query 17ms

### honest limitation

- `落ちた` は従来通り両義で除外。negative occurrence(`終わらなかった`)の yes/no は未検証

## 2026-12-12 #563: symptom intransitives + positive-query frame ordering

### 目的

- 体調・生理状態の縮約形(`頭痛かった`/`お腹すいた`/`喉乾いた`/`眠い`)は日常会話で頻出だが非対応だった
- 既存の symptom frame は `頭が痛い` のが-form のみカバーし、が-less 縮約形は write 自体が None

### 変更

- EVENT_INTRANSITIVE_ACTION_TOPICS に symptom 語彙を追加: `頭痛い/頭痛かった`(topic 頭痛)、`お腹すいた`系(topic お腹)、`喉乾いた`系(topic 喉)、`眠い/眠かった/眠たい/眠たかった`(topic 眠)
- `頭が痛い/頭が痛かった` は既存 symptom frame が topic 頭 で先に処理するため、intransitive 側の topic も 頭 に揃えた(初版は 頭痛 で write/query の index 不整合による退行を起こした)
- **parse_positive_casual_event_query の frame 順序を変更**: intransitive を先頭へ。従来は wo-frame が先に走り、`頭痛かった？` を object 頭痛 + 動詞 `かった` の garbage query(`昨日頭痛をかった`)と誤解析して lying denial していた。intransitive は parse_event_write での再検証 guard があるため先に試しても安全(非intransitive なら None で fallthrough)

### 結果

- `28日前頭痛かった` write → `頭痛かった？` で `28日前頭痛かった。` と正しく echo、timed prefix 保持
- `お腹すいた`/`喉乾いた`/`眠い` も write→yes/no loop 閉通、`眠い？`→`眠い。`
- event suite 1017 keys false 0(+8 fixture)、correction/count/realworld/crowding/weekmonth/reliability 無退行、memory scaling 49/49、CPU write 13ms/query 25ms
- `桜咲いた`(#554)の yes/no denial は topic が 桜 で values に無い別原因で依然非対応(既存 limitation、今回は踏まない)

### honest limitation

- `頭痛`系と `頭が痛い`系は topic が別(頭痛 vs 頭)で cross-form 照合は非対応。bare 縮約形と が-form の統一は canonicalization 設計級
- 現在形 symptom の意味論(今日限定の時間解釈)は symptom frame 側の既存設計に従う

## 2026-12-12 #562: companion ni-drop

probe(social/communication round): social writesはほぼ全て既対応(`友達と遊んだ`/`Xに電話した`/`友達が来た`/`みんなで飲んだ`/`一人で映画見た`等)——coverage深部。唯一のcorruption: **companion+place ni-drop fusion**`友達とコンビニ行った`→topic`友達とコンビニ`。に-form `友達とカラオケに行った`は正しくcompanion付きcanonicalになるのにparticle-less形だけfusion。修正: ni-drop regexにEVENT_COMPANION_COREのoptional companion slot追加——canonical surfaceはcompanion再 emitでに-formと完全一致(`友達とコンビニに行った`)。retrieval/echoは既存machineryがそのまま機能。
結果: event suite **1260 checks false 0**(+3)、correction/count false 0、realworld無退行、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write 17ms/query 15ms(noise帯)。残frontier: symptom states、negative object付きquery、habitual/progressive、te-compound action-query、supersede。

## 2026-12-12 #561: negative movement/potential lexicon + ni-drop negative

probe(negative action/symptom round): negative intransitive machineryは存在したがtimeless negativeは設計上reject("day-precision必須"——正当)。真のgap: (1)**`行かなかった`がlexicon未収録**——`昨日行かなかった`すらNone。(2)ら抜き`寝れなかった`未収録(寝られなかったのみ)。(3)**ni-drop negative `昨日学校行かなかった`**——surrogate`学校行った`はEVENT_INTRANSITIVE_WRITE_REに載らない(ni-dropは別frame)でNone。修正: `行かなかった`/`行きませんでした`/`寝れなかった`/`寝れませんでした`をINTRANSITIVE_NEGATIVE_TO_POSITIVEに追加。parse_negative_intransitive_writeにni-drop fallback追加——canonical`昨日学校に行かなかった`(positive ni-dropのに-insertionと一致)。`来なかった`はbare`来た`がintransitiveに載らない(行き先ambiguous)ので対象外。retrieval確認: negative confirmation query `行かなかった？`echo、`行った？`positive queryにもnegative surface echo(truthful)。design gap記録: object付き`パン屋行った？`はnegative memoryがtopic`行き`にindexされるためhonest unknown——negative eventのmulti-topic indexは設計級。symptom states(`お腹すいた`/`頭痛い`)は全てhonest None——present symptom timelessは設計級frontier。
結果: event suite **1257 checks false 0**(+4)、correction/count false 0、realworld無退行、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write 16ms/query 18ms(noise帯)。残frontier: symptom states、negative object付きquery、habitual/progressive、te-compound action-query、supersede。

## 2026-12-12 #560: directional te-iku + contraction extensions

probe(contraction/directional round): `ちゃった`系は既対応だったがgap散在——`読んじゃったよ`(よ終止でcontraction rewrite不発)、`食べちゃいました`(polite)、**directional te-iku全般`パン買ってきた`/`カレー食べてきた`がhonest None**(日常的に極めて高頻度)。修正: (1)`ちゃった/んじゃった`lookaheadを`よ?`許容に拡張——`読んじゃったよ`→`読んだよ`→既存よ-stripで`読んだ`。(2)`ちゃいました`→`ました`。(3)**te-iku rewrite`てきた`→`た`/`んできた`→`んだ`/`てきました`→`ました`**——ておいた rewriteと同じstem trick(てはmain verbのte-form所属なのでgodan/ichidan両対応)。帰ってきた等のcome-back nuanceはadjunctで中核eventは行為自体——truthful。`行ってきた`はni-drop movement frame所有なので`(?<!行っ)`で除外——`コンビニ行ってきた`既存canonical不変。`見てきた`等objectlessも開通。te-kuru未来形(`行ってくる`)はfuture-orientedで unsupported維持。
結果: event suite **1253 checks false 0**(+4)、correction/count false 0、realworld無退行、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write 14ms/query 19ms(VM noise帯)。残frontier: te-kuru、habitual/progressive、delimited holiday形、te-compound action-query、supersede、correction残件。

## 2026-12-12 #559: bare holiday frame strip(timeless storage)

probe(holiday/season round): `連休旅行した`→topic`連休旅行`、`誕生日ケーキ食べた`→`誕生日ケーキ`、`正月実家帰った`→`正月実家`——holiday語のfusion corruption多数。`お盆帰った`→`お盆に帰った`はni-dropで偽place化(お盆は場所ではない)。修正: bare holiday語(ゴールデンウィーク|クリスマス|夏休み|冬休み|春休み|誕生日|正月|連休|年始|年末|お盆|GW、delimiter無し)をstripして**timeless storage**——正確な日付が決定不能なfuzzy time frameなのでtime prefix無しが唯一truthfulなcanonical。`正月実家帰った`→`実家に帰った`、`お盆帰った`→`帰った`で正しいtopicに開通。bare `週末`は除外——`bare_weekend_rejected` fixtureが示す通り故意のreject(将来/直近ambiguous)で既存design尊重。`週末はX`→今週末の既存mappingも不変。`正月に実家帰った`等delimited形はhonest unknownのまま(残件)。`誕生日プレゼントもらった`等のstripも結果的にtruthful(`プレゼントもらった`)。
結果: event suite **1249 checks false 0**(+5)、correction 221/count 124 false 0、realworld無退行、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write 15ms/query 15ms(VM noise帯、#549 baseline実用域)。
結果のfixture消費: ひまわり/モノレール/尺八/レンタル使用済み。残frontier: delimited holiday形、habitual/progressive、te-compound action-query、supersede、bare answer anaphora。

## 2026-12-12 #558: bare daypart prefix support + ni-drop今日bug fix

probe(habitual/progressive/time-word round): habitual/progressive `毎朝Xしてる`/`X見てる`はhonest unknown(設計級、既知)。bare `週末`/`正月`/`連休`はtime word未収録でfusion corruption(`正月実家帰った`→topic`正月実家`)——残件。主要発見: **bare daypart prefix corruption**——`夜散歩した`→topic`夜散歩`fusion、`朝ジョギングした`→`朝ジョギング`、`朝食べた`→**`朝を食べた` nonsense object**(lying-class garbage memory)。修正: delimiter無しbare daypart(`朝|昼|夜|晩|夕方|深夜`)をstripして`今日`付与——`昼にラーメン食べた`→今日の既存conventionと同じ。lexical compound(朝食/夜食/夜空等)は既存DAYPART_COMPOUND_OBJECTSで保護。同時に2つの潜伏bugを修正: (1)**ni-drop+`今日`がNone**——`is_future_write_time(今日)`=Trueで過去形movementがrejectされていた(正直unknownだが retrieval gap)。`is_strictly_future_write_time`に置換。(2)compound保護の穴——`昼飯`/`朝飯`/`夜飯`/`昼寝`/`朝風呂`/`夜更かし`/`夜遊び`をDAYPART_COMPOUND_OBJECTSに追加、`朝顔咲いた`型intransitive/occurrence動詞でもcompound証明するよう`lexical_daypart_compound`拡張(#553で咲いたがDROP_WOから外れたことで保護が外れていた)。
結果: event suite **1244 checks false 0**(+8)、correction 221/count 124 false 0、realworld無退行、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write 4ms/query 10ms。残frontier: bare `週末`/`正月`/`連休`time word化、`昨日夜`delimiterless複合、habitual/progressive設計級、te-compound action-query、supersede。

## 2026-12-12 #557: te-compound fusion guard + agent-passive既存確認

probe(round 7/query-side/multi-event): query variants `Xたっけ`/`Xたんだっけ`/`XってVたっけ`/`Xのいつだっけ`/`いつVたっけ`/`昨日何食べたっけ`/`何食べたかな`等ほぼ全て既対応——query側coverageは深部。残narrow gap: `映画見たのいつ`(終助詞なし裸形)、`昨日何食べたかな`(かな終止listing)。te-compound `昨日カレーを食べて映画を見た`はwrite自体は既存chain machineryで受理・experience/listing queryは両topicで正しくechoされるが、action-specific yes/no query(`カレーを食べた？`/`映画を見た？`)はcompound surfaceとaction stemが一致せずhonest unknown——memory exists denial(lying-class)。完全な修正はmulti-event split storageで設計級(te/taは連用形を共有するので分割は機械的だが、chain fixtures `ほうじ茶を飲んで軽食を食べた`等がfused単一event前提で1232 checksに組み込まれており書き換えrisk大)。今回はcorruption側のみ閉じる: wo-drop fusion `カレー食べて映画見た`→topic`カレー食べて映画`/`起きて顔洗った`→`起きて顔` はmedial te/deを持つtopicを拒否してhonest unknown化(ひらがなte/deをmedialに含むobject名詞は実質存在しない)。`彼氏に振られた`はagent-passiveとして既に正しくparse/echoされることを確認(#556 assertionミスだった)。 fixture注意: `昨日`writeはbare-weekday fixture date-listing capと衝突(再検証)、shared-timelineでは遠い過去かtimelessを使う。passive topic重複時echoはmulti-lineになるためassertionは`in`で書く。
結果: event suite **1236 checks false 0**(+4)、correction/count/realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write 11ms/query 15ms。残frontier: te-compound action-query(設計級multi-event split)、supersede semantics、`映画見たのいつ`裸形、`Xかな`listing終止、range availability、negative action、bare answer anaphora。

## 2026-12-12 #556: social/transport probe——wo-drop batch 5(`借りた`/`貸した`/`運転した`他)+passive intransitive(`振られた`/`怒られた`)

- probe発見: `本借りた`/`CD借りた`がhonest None——貸借は頻出。`金貸した`はtopic`金貸` corruption、`車運転した`はtopic`車運転` corruption(lying-class)
- 修正: wo-dropに`運転した/貸した/借りた/畳んだ/敷いた/剃った/降りた/拾った/キャンセルした/変更した`+te-stem追加。`バス降りた`のcanonicalは`を`——降りるはvehicleに`を`を取る正しい形。`予約キャンセルした`のcanonicalは`予約をキャンセルした`で#494 cancellation frameと一致
- passive intransitive追加: `振られた/怒られた/褒められた/叱られた`——objectless passiveをverb-stem topicで記憶(intransitive pattern流用)。`Xに振られた`agent付きは残件
- probeで確認した既対応: `友達と喧嘩した`/`仲直りした`/`告白した`/`遅刻した`/`欠席した`/`待ち合わせした`/`タクシー乗った`/`新幹線乗った`/`迎えに行った`/`化粧した`等は正当
- 残件honest unsupported: `告白された`passive対象variant、`約束破った`、`ドタキャンされた`、`友達に貸した`recipient付き、`迎えに行った`は対応済みだが`送迎`系variants
- 結果: event suite **1232 checks false 0**(+3)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 14ms/query avg 19ms(VM noise帯、実用域内)

## 2026-12-12 #555: digital/school probe——benefactive corruption guard+wo-drop batch 4+occurrence breakdown verbs

- probe発見(critical corruption): `奢ってもらった`がwo-drop frameでtopic`奢って`+`もらった`にマッチし`奢ってをもらった`というnonsense surfaceがmemory化——te-formはobjectではあり得ない
- 修正: (1)wo-drop topicが`て`/`で`終わりの場合reject(benefactive`Xてもらった/あげた/くれた`はunsupported honestへ、nonsense memory防止)、(2)wo-drop batch 4: `更新した/練習した/現像した/完成した/弾いた/描いた/落とした/変えた`+te-stem、(3)occurrence frameにbreakdown/cessation動詞`壊れた/固まった/消えた/止まった/切れた`追加——`スマホ壊れた`/`パソコン固まった`/`データ消えた`/`電球切れた`開通
- probeで確認した既対応: `朝飯食べた`/`弁当作った`/`プラモ作った`/`ランニングした`/`ジム行った`/`発表した`/`塾行った`等は正当——頻出域のcoverageはかなり埋まった
- 残件honest unsupported: `授業出た`/`ゼミ出た`attendance出る(noun-dependent canonical)、`ネット繋がらなかった`negative potential、`昼抜きだった`copula、`単位取れた`potential-intransitive、`修理呼んだ`
- 結果: event suite **1229 checks false 0**(+4)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 17ms/query avg 18ms(VM noise帯、実用域内)

## 2026-12-12 #554: occurrence intransitive frame(`桜咲いた`/`宿題終わった`/`試験受かった`/`電車間に合った`)

- probe: が/に-markedすら`桜が咲いた`/`試験に受かった`はhonest None——occurrence intransitiveのframe自体が無かった(#553で`咲いた`をwo-dropから除去した正義化の後続きとしてframeを新設)
- 実装: verb lexiconがstrictly intransitiveなのでnounはunambiguously subject——particle optional両対応、canonical particleはverb class依存(occurrence/changeは`が`、attainment`受かった`/`間に合った`は`に`)。**`落ちた`は意図的除外**——落下物readingは`が`、試験fail readingは`に`でsemantics無しに区別不能。timeless許可(episodic past)、future reject
- fixture衝突の正直な記録: #553で`桜咲いた is None`をassertしたばかりだったが、これはframe新設で正しくparseされるようになったためassertion更新——battery即検出、退行ではなく機能追加に伴うtest更新
- 結果: event suite **1225 checks false 0**(+3)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 5ms/query avg 19ms(実用域内)
- honest note: `犬死んだ`/`子供生まれた`等のsensitive/重要memoryも開通。`彼女できた`は既にsymptom frameの`できた`で対応済みだった

## 2026-12-12 #553: social/money/season probe——wo-drop verb batch 3(`払った`/`下ろした`/`測った`/`染めた`/`かけた`)+intransitive身体変化+`咲いた`正義化

- probe発見: `家賃払った`/`光熱費払った`/`体重測った`/`髪染めた`/`電話かけた`がhonest None——支払い系は頻出ドメイン。`お金下ろした`はtopic`お金下ろ` corruption(lying-class)
- 修正: wo-dropに`払った/下ろした/測った/染めた/かけた`+te-stem追加。intransitive tableに`痩せた/太った/咲いた`追加(objectless身体変化/開花)
- truthfulness修正: **`咲いた`をwo-drop lexiconから除去**——`桜咲いた`が`桜を咲いた`というnonsense canonicalにmisfileされていた(咲くはintransitive、を-transitive読みは非文)。fixture無し speculative entryだった。noun+intransitive compound(`桜咲いた`)はhonest Noneへ——wrong memoryよりhonest unknownの原則
- probeで確認した既対応: `結婚した`/`離婚した`/`花見した`/`年賀状書いた`/`おせち食べた`/`紅葉見た`/`同窓会行った`/`墓参り行った`等は正当
- 残件honest unsupported: `試験受かった`系intransitive合格動詞、`電車間に合った`、`予約取れた`potential-intransitive、`彼女できた`/`子供生まれた`occurrence、`風邪治った`、`桜咲いた`noun+intransitive compound、`宿題終わった`、`太った`はobjectless開通済み
- 結果: event suite **1222 checks false 0**(+3)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 18ms/query avg 17ms(VM noise帯、実用域内)

## 2026-12-12 #552: hobby/school/work probe——wo-drop verb batch 2(`撮った`/`消した`/`開けた`他10動詞)

- probe発見: `ゲームクリアした`→topic`ゲームクリア`化、`エアコン消した`→topic`エアコン消`化、`湯沸かした`→topic`湯沸か`化(lying-class)。`写真撮った`/`窓開けた`等はhonest None
- 修正: `クリアした/撮った/消した/沸かした/覚えた/磨いた/切った/拭いた/開けた/つけた/受けた`+ました形+te-stem11個追加。concat-check assertionをprobeに組み込み(#549 memory lesson適用)
- probeで確認した既対応: `漫画読んだ`/`アニメ見た`/`映画館行った`/`ライブ行った`ni-drop、`復習した`/`合格した`/`残業した`/`有給取った`/`風邪ひいた`等は既に正当——coverageの深部到達を再確認
- 残件honest unsupported: `試験受かった`/`試験落ちた`(intransitive合格動詞、particleは`に`/`を`で設計要)、`頭痛い`present symptom timeless(design)、`花粉ひどい`、`宿題終わった`objectless occurrence、`本読み終わった`複合動詞、`電車間に合った`
- 結果: event suite **1219 checks false 0**(+3)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 6ms/query avg 15ms(実用域内)

## 2026-12-12 #551: weather/occurrence が-drop(`雨降った`/`雪やんだ`/`台風来た`)+weather verb拡張

- probe: が-marked weather writeは`降った/来た/出た`のみ対応で`やんだ/積もった/鳴った`はNone、が-drop形は全てhonest None
- 実装: (1)symptom frame verb listに`やんだ/積もった/鳴った/降ってきた`追加(が-marked側)、(2)weather が-drop frame新設——noun lexicon(雨/雪/雷/霧/嵐/雹/霜/台風/地震)でunambiguous、canonicalは`が`挿入でが-marked writeとretrieval一致。**ni-drop shortcutより前に配置必須**——`台風来た`が`台風に来た`(movement INTO)に mis-surface するのを防ぐ。#550でdocumentedした limitationの台風caseはこれで解消
- 結果: event suite **1216 checks false 0**(+3)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 12ms/query avg 17ms(実用域内)
- honest note: `地震来た`も通る(日本語として微妙だがharmless)。`風`は単一字で他義多いため lexicon除外。`地震があった`timeless positive existenceは既存設計でreject維持

## 2026-12-12 #550: daily life probe——wo-drop verb batch(`なくした`/`逃した`/`抜いた`/`頼んだ`/`取った`/`忘れた`)

- eating out/evening/travel/weather/communication/money probeで発見: `鍵なくした`がtopic`鍵なく`に corruption、`終電逃した`はtopic`終電逃`化——object-verb wo-drop lexiconに無い動詞はobject部分ごとtopicに融合するlying-class
- 修正: `なくした/逃した/抜いた/頼んだ/取った/忘れた`+ました形をwo-drop lexiconに、te-stem(`なくして/逃して/抜いて/頼んで/取って/忘れて`)も追加でnegative completionも開通。canonicalは`を`挿入でtruthful(`鍵をなくした`/`傘を忘れた`)
- probeで確認した既対応: `友達と飲んだ`companion、`夜更かしした`/`二度寝した`/`昼寝した`/`外食した`/`返信した`suru-noun、`ラーメン屋行った`ni-drop、`LINE送った`wo-drop既存
- 観察したaccepted limitation: `台風来た`→`台風に来た`/`給料入った`→`給料に入った`——ni-drop frameの`に`挿入は非場所名詞でsurface awkward(が-marked arrival/occurrence読みが正しい)。event identityは保持されるがsurfaceは歪む——place-noun guardは semantics無しでは不能、documented limitation。`入った`を#549で追加した影響で`給料入った`がhonest Noneから mis-surface化した面は honest note
- 残件honest unsupported: weather が-drop(`雪降った`)、忘れ物verb複合(`鍵かけ忘れた`/`目覚まし忘れた`はset-forgetting)、`乗り過ごした`単一动詞、`電車間に合った`、`既読つけた`、`振り込んだ`、`引き落とされた`、supersede semantics(設計級確認済み)
- 結果: event suite **1213 checks false 0**(+3)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 12ms/query avg 23ms(VM noise帯、実用域内)

## 2026-12-12 #549: ni-drop movement拡張(`薬局寄った`/`駅着いた`/`家帰った`)+`浴びた`wo-drop

- probe: ni-drop movement frameは`行った`系のみで`寄った`/`着いた`/`帰った`等はhonest None。daily casualではparticle省略が最頻出
- 実装: ni-drop action alternationに`帰った/寄った/着いた/出かけた/向かった/乗った/入った`+ました形追加。canonicalは`に`挿入でretrieval uniform維持。`お風呂入った`→`お風呂に入った`がこのframeで正しく開通(movement入るとして正確)。`出た`はambiguity(熱出たsymptom/会議出たattend/部屋出たleave)で意図的除外。`浴びた`はwo-drop lexiconへ(`シャワー浴びた`→`シャワーを浴びた`)
- negative result(自分のbug): lexicon追記時のcomma忘れでPython文字列concatenation(`"提出して" "浴びて"`→merged)が2箇所発生し`レポート提出した`がobjectless-suru readingに退行——battery即検出。tuple追記は末尾comma確認必須の教訓
- 発見したsystematic limitation: `うがい`等が/を/は/に/へを内包する名詞はtopic charset exclusionでそもそもparse不能(`うがいした`None、`うがいをした`はを分割で通過)。charset撤廃は shadowing risk大で設計級
- 結果: event suite **1210 checks false 0**(+4)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 4ms/query avg 11ms(baseline回復——#544-547の高値はVM noiseと確定)
- 残件: `熱出た`/`会議出た`出るpolysemy、`友達会った`companion会った、tekita wo-drop(`牛乳買ってきた`)、forgetting(`ゴミ出し忘れた`)

## 2026-12-12 #548: household domain probe——wo-drop verb lexicon(`干した`/`返した`/`提出した`)+interjection batch 2(`あー`/`てか`/`ていうか`)

- household/shopping/health/work domain probeで発見: `洗濯物干した`がwo-drop lexiconに`干した`が無くtopic`洗濯物干`に corruption(retrieval不能のlying-class)、`メール返した`/`レポート提出した`も同型。`あーカレー食べた`はtopic`あーカレー`化、`てか映画見た`はtopic`てか映画`化
- 修正: EVENT_DROP_WO_ACTIONSに`干した/返した/提出した`+ました形、te-negative stemに`干して/返して/提出して`追加(は-infix negative completionも開通)。lead stripに`あー|あぁ|てか|ていうか`追加
- probeで確認した既対応: `えーっと`/`そういえば`strip、`薬飲んだ`/`資料作った`/`セールで服買った`等は既に正当、`マジで疲れたわ`は#546の効果で開通済み
- 残件(probe確認、honest unsupported): `お風呂入った`/`シャワー浴びた`wo-drop compound、`牛乳買ってきた`tekita wo-drop、`ゴミ出し忘れた`forgetting、`コンビニ寄った`、`熱出た`、`やばい寝坊した`、`普通に寝坊した`のmanner adverb表面残存(marginal)
- 結果: event suite **1206 checks false 0**(+5)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 10ms/query avg 16ms(実用域内)

## 2026-12-12 #547: negative existence(`卵がなかった`/`卵もなかった`)

- user-listed gap: negative existence writeは全てhonest Noneだった(positive `昨日検診があった`はtime-requiredで既対応)
- 実装: existence frameにnegative past(`なかった`/`ありませんでした`)追加、particleは`が|も`。positiveと違い**timelessを許可**——negative pastはhabitual読みがなくunambiguously episodic。future timeはreject。present `ない`はcurrent stateでepisodic memoryではなく意図的に非対応
- 衝突guard: ぐ-godan negative stem(`泳がなかった`=did not swim)が`が`particle readingと完全一致——negative-action semanticsはunsupportedなのでnonsense topicのexistence misfileを防ぐためstoplist(泳/騒/脱/注/磨/嗅)でhonest unknown維持。`金がなかった`等の正当nounは通過
- write→query loop: affirmative query `食パンがあった？`がnegative surface`食パンがなかった。`をtruthful echo(polarity machinery既存のまま開通)
- 結果: event suite **1201 checks false 0**(+5)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 14ms/query avg 21ms(VM noise帯、実用域内)
- 既知symmetric gap: wo-less existence query(`検診あった？`)はpositiveでも同じくhonest unknown——pre-existing limitationで今回の退行ではない。`泳がなかった`等のnegative-action write自体は設計級残件
- test教訓再確認: `昨日`付きfixtureはbare weekday fixtureのdate-listing capと衝突(#539と同じ)——timeless writeで回避

## 2026-12-12 #546: emphasis/filler interjection corruption batch(`マジで`/`ガチで`/`いやー`/`つい`/`思わず`/`なんか`)

- probe: `マジでカレー食べた`がevent surface`カレーをマジで食べた`に corruption(-で終わりがplace adjunct誤読、#534と同クラスだが今回はwrite内leading位置)、`いやーカレー食べた`はtopic`いやーカレー`化、`ついカレー食べちゃった`はtopic`ついカレー`化——全てlying-class
- 修正: EVENT_LEAD_ADVERB_REに`マジで|まじで|ガチで|がちで|いやー|いやぁ|思わず|なんか|なんだか|つい(?!さっき|に)`追加。`つい`は`ついさっき`(time word)/`ついに`(既存adverb)をlookaheadで保護
- `なんか疲れた`/`思わず泣いちゃった`はhonest Noneから開通。mid-position`コーヒーなんか飲んだ`のuncertain marker rejectは維持(leading stripのみなので無干渉、test固定)
- `いやー`はcorrection gate(`^いや`)に先にマッチするがcorrection parseが失敗してwrite pathへfall through——end-to-endで正しくwrite確認済み
- 結果: event suite **1196 checks false 0**(+5)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49。CPU write avg 9ms/query avg 15ms(実用域内)
- honest note: 非leading位置の`カレーをマジで食べた`明示入力は稀なので未対応。supersede semantics(`まだやってない`→`やった`で両方listing)は設計級残件としてprobe確認済み

## 2026-12-12 #545: adverb corruption(`ようやく`/`無事に`) + correction noise(`嘘w`)bare delete

- probe: `ようやくレポートを書いた`のtopicが`ようやくレポート`に corruption(lying-class)、`無事に着いた`はtopic`無事`に corruption。`やっと`等は既存lead-adverb strip対象だったが`ようやく`/`無事に`が抜けていた
- 修正: EVENT_LEAD_ADVERB_REに`ようやく|無事に`追加(positive writeでstrip)、NEGATIVE_UNSUPPORTED_MODIFIER_REにも追加(negative writeはscope有意なのでhonest reject維持)。`無事に`は`に`付きのみstrip——`無事着いた`はunsupported honest維持
- correction noise: `嘘w`/`いや、嘘w`がhonest fallbackだったのを、bare `嘘`/`うそ`を「直前の自分のwriteの撤回」と解釈するdeleteに。`嘘ついた`等のcontent useを防ぐlookahead付きgate。**`最後のは嘘`と違いmemory-order fallbackを使わずDISCOURSE-adjacent writeのみ対象**——冗談markerで無関係な古い記憶が消えるのを防ぐ安全側設計。discourse adjacencyがないcold `嘘w`はno-op honest fallback
- 結果: event suite **1191 checks false 0**(+5)、correction/count/realworld/crowding/weekmonth/reliability無退行、memory scaling 49/49維持。CPU write avg 17ms/query avg 18ms(#544同様VM負荷noise帯。実用域内)
- honest note: bare `嘘`の解釈は「直前writeの撤回」に限定。`嘘だ`/`嘘です`形は`だ`がひらがなでgateに掛からず現状unsupported——cancel semanticsではなくdeleteとしてのみ機能

## 2026-12-12 #544: は-infix negative completion(`Xはまだやってない`)+`やった` wo-drop lexicon

- は-infix開通: `宿題はまだやってない`/`レポートは書いてない`がcanonicalizeしてwrite可能に。drop-wo lexiconにte-negative形を追加——te-stemは音便依存でpast形から機械導出不能(`書いた`godan vs `見た`ichidan)なのでintransitive表と同じくenumerate設計。`やった/やりました`もpositive lexiconに追加(`宿題やった`自体が unsupportedだった)。
- infix aspect adverb strip: `Xはまだ`/`Xを全然`のinfix位置でもobject frameがadverbをactionに呑み込みecho matchingのstem比較が壊れる同class corruption——negative completion限定でparticle直後の`まだ/全然/ぜんぜん/全く/まったく`をstrip。
- test教訓: `絵葉書`はpolarity suite既存fixtureと衝突——object名も共通語は避け`暑中見舞い`/`住民票`を選択。fixture衝突はbattery即検出。
- 検証: event suite **1186 checks false 0**(新規4件)、correction 221/count 124/realworld 82/82/crowding 27/27/weekmonth 27/memory scaling 49/49/reliability全無退行。CPU write avg 4-16ms/query avg 10-18msでrun間変動( stash比較でHEAD同一——変更起因でなくVM負荷noise。実用域内)。
- 残件: `もう`infix(`チケットはもう買ってない`——not-anymore意味区別も未解決)、supersede semantics、range availability、causal inference proper、correction中noise。

## 2026-12-12 #543: negative completion補完——aspect adverb corruption+voiced godan+ないんだ正規化

- **aspect adverb corruption修正(lying-class)**: `全然宿題をやってない`がtopic`全然宿題`でcorrupt writeされていた。#541の`まだ`stripを`全然/ぜんぜん/全く/まったく`に拡張——negative-polarity adverbはpositive意味を持たないのでstripは安全。objectless(`全然読んでない`)にも効く。
- **voiced godan negative completion**: `読んでない`/`飲んでいない`/`遊んでない`等の濁音形はobject frame ending・adverb strip・event_is_negative・negative confirmation queryの4箇所すべて`てない`限定で未対応だった——`でない/でいない`を全経路に追加。
- **adjunct誤読連鎖修正**: `split_event_adjunct`が`遊んで`の`で`をplace adjunctと誤読しbare actionが`ない`にcollapse——correction/echo matchingが全voiced godan negativeで壊れていた。te-negative endingを`ませんでした`同様auxiliary morphologyとして先に剥がす方式に修正。
- **`ないんだ`正規化**: `やってないんだ`のexplanatory のだをnormalize段階で剥がす(`たんだ`と同class)。surface variantが統一されnegative confirmation queryのexact一致率が向上。
- 検証: event suite **1182 checks false 0**(新規5件+#541のんだ期待値修正2件)、correction 221/count 124/realworld 82/82/crowding 27/27/weekmonth 27/memory scaling 49/49/reliability全無退行。CPU write avg 4ms/query avg 10ms(width256)。
- 残件: `Xはまだやってない`は-infix(verb lexicon依存で`レポートは書いた`級の個別対応が必要)、supersede semantics、`もう`のnot-anymore意味区別(現在はnot-yetと同一視)、range availability、causal inference proper。

## 2026-12-12 #542: objectless negative completion(`まだ食べてない`)

- intransitive negative completion開通: `まだ食べてない`/`寝ていない`/`帰ってない`等25動詞×`てない/ていない`をenumerate表でEVENT_INTRANSITIVE_ACTION_TOPICSに追加(progressive表と同pattern——godan音便は機械生成不能)。write→positive query(`食べた？`)がnegative surfaceをtruthful echo、negative confirmation queryも開通。
- 設計判断: state negation(`疲れてない`=疲れていない状態、非completion)は意図的に除外——completionとstateの意味混同を避ける。`濡れ`も同理由で除外。
- test教訓: 同topicに複数negative variant(`謝ってない`/`謝っていない`)があるとpositive queryは複数surface listingを返す——truthfulなのでtestはmembership assertionに。共通動詞は既存fixtureと衝突するので未使用動詞(謝)を選択。
- 検証: event suite **1177 checks false 0**(新規4件+修正1件)、correction 221/count 124/realworld 82/82/crowding 27/27/weekmonth 27/memory scaling 49/49/reliability全無退行。CPU write avg 4ms/query avg 10ms(width256、steady state)。
- 残件: `Xはまだやってない`は-infix、`もう/全然`等の他aspect adverb topic corruption、te-negativeの`なかった`正規化(godan音便逆変換)、supersede semantics(negative completion後のpositive writeで状態解除)、range availability、causal inference proper。

## 2026-12-12 #541: negative completion state(`まだXやってない`)+topic corruption lying修正

- **lying-class修正**: `まだ句帳を書いてないんだ`がtopic`まだ句帳`にcorruptしてwriteされ、`句帳を書いた？`が`経験はまだ覚えていません`を返していた——記憶が存在するのにdenial。leading`まだ`をnegative completion限定でstripしtopic抽出を修正。
- negative completion loop開通: object frame(`宿題をやってない`/`やってないんだ`)+suru frame(`掃除してない`)でplain/んだ両形write可能に。`event_is_negative`を`てない|ていない`endingに拡張し、positive query(`書いた？`)がnegative surfaceをtruthfulにecho、negative confirmation query(`書いてない？`)も開通。suru_event_action_partsに`してない`系ending追加——parts分割不能でpositive echoがfilter落ちしていた連鎖を修正。
- correction`いや、食べてない`は既存normalize_te_negative(correction限定)で`食べなかった`に正規化され既に動作——write pathとは独立に機能していたことを確認。
- scope制限: objectless`まだ食べてない`はintransitive frame未対応でhonest reject維持(test固定)。`Xはまだやってない`のは-infix、godan te-negativeの`なかった`正規化(行ってない→行かなかったは音便逆変換が必要)、`もう/全然`等の他aspect adverb topic corruptionは残件。progressive`まだ見てる`は意味保持のためstrip対象外。
- 検証: event suite **1173 checks false 0**(新規10件含む)、correction 221/count 124/realworld 82/82/crowding 27/27/weekmonth 27/memory scaling 49/49/reliability全無退行。CPU write avg 4ms/query avg 10ms(width256、warm-up除くsteady state)。
- 残件: objectless/infix negative completion、`てないんだ`/`てない`のsurface variant正規化(query `書いてない？`がstored`書いてないんだ`にexact一致しない)、range availability、causal inference proper、correction中noise。

## 2026-12-12 #540: negative availability state(`空いてない`)

- negative availability loop開通: `25日後は空いてない`/`空いていない`/`あいてない`/`あいていない`(ひらがな含む)をnot-free stateとして記憶。positive query`空いてる？`に`いいえ。`+surface、negative query`空いてない？`に`はい。`+surfaceで両極truthfulに応答。explicit free記憶がある日のnegative queryは`いいえ。`+free surface、予定のみの日はyes/noをcommitせず`予定があります`+件数/内容(#538のhedge設計をnegative極にも拡張)、無記憶はhonest unknown。
- scope制限: `ません`形(`空いてません`)は意図的に非対応——`event_is_negative`のaction-correction semantics(`見なかった`等)とsuffix衝突し、訂正frameに誤分類される。testでreject固定。`忙しくない`はnot-busy≠freeの意味論で保守的skip。`まだXやってない`action negative stateはsupersede/訂正interactionが設計級で残件。
- test教訓: all-plan listingは`lines[-MAX:]`のtail-slice——**最遠future**5件を表示する。far-future isolated frameで書いたfixtureは1494日後等にre-expressされてtailを占拠し40/41日後plan fixtureを押し出す。isolationはdate collisionには効くがcapped listing crowdingには逆効果——近い未使用日(25-29日後)のshared timelineが正解。
- 検証: event suite **1163 checks false 0**(新規8件含む)、correction 221/count 124/realworld 82/82/crowding 27/27/weekmonth 27/memory scaling 49/49/reliability全無退行。CPU write avg 4ms/query avg 10ms(width256)。
- 残件: `まだXやってない`action negative state(設計級)、`忙しくない`、range availability、causal inference proper、correction中noise。

## 2026-12-12 #539: causal explanatory query(`何でXの？`)

- causal query loop開通: `なんで/どうして/何で` leadをadjunct query leadに追加し、explanatory endingの`の`/`のですか`をcausal lead限定で剥がしてから既存adjunct-surface retrievalへ接続。`なんで人形浄瑠璃を見たの？`が`まだ覚えていません`を返さず記憶surface(`171日前人形浄瑠璃を疲れて見た`)を返す。stripはcausal lead明示時のみ——bare`Xしたの？`の保守的readingは変更しない。
- honest limitation: causal inferenceではない。答えは既存adjunct-surface挙動の返却で、理由の抽出・検証はしない。causal surface無しで書かれたeventへの`なんで`質問はplain eventを返し得る——これは`の`無しcausal形の既存挙動と同じで、reason抽出は設計級の残件。
- test教訓: causal fixtureに`昨日`を使うとbare weekday fixture(`金曜日に能楽を見た`→当日金曜解決で同日)とdate listing capで衝突しbare_wkday_date_okが落ちた。新規fixtureは遠い`171日前`frameで隔離——same-day fixture混入はcommit前にbatteryで検出。
- 検証: event suite **1155 checks false 0**(新規5件含む)、correction 221/count 124/realworld 82/82/crowding 27/27/weekmonth 27/memory scaling 49/49/reliability全無退行。CPU write avg 4ms/query avg 12ms(width256)。
- 残件: causal inference proper(reason extraction/verification)、negative state(`まだXしてない`/`空いてない`)、range availability、correction中noise、ひらがな-only write。

## 2026-12-12 #538: availability state/query loop(`日曜は空いてる`)

- availability loop開通: declarative `日曜は空いてる`/`空いています`/`あいてる`をfuture stateとして記憶し、`日曜は空いてる？`/`暇？`/`ひま？`で応答。裸曜日の助詞落ちはquery-localでだけ許容(write側のcompound topic保護を維持)。
- truthful semantics: explicit `忙しい`なら`いいえ`、explicit `空いてる/暇/休み`なら`はい`、通常予定は空き無しと断言せず`予定があります`+件数/内容、何も無ければ「予定は覚えていない」——absence of evidenceをfreeと嘘判定しない。range(`来週`)は部分週推理が必要なのでhonest capability limit。
- 連鎖bug修正: `日曜の予定は？`がgenitive bare weekdayをtopic誤認してexperience queryへcanonicalize、`暇だ`がterminal copulaでfuture classificationを外れてpast yearへmisdate。両方修正。availability listingは5件超で件数のみ(実用応答長制御)、`疲れている`は予定と混同しない。
- test hardening: 週/曜日fixturesをfar-future isolated frame化——real calendar進行でrelative fixturesがcapped listingへ混入する既存date sensitivityを解消。
- 検証: event suite **1150 checks false 0**(新規26件含む)、correction 221/count 124/realworld 82/82/crowding 27/27/weekmonth 27/memory scaling 49/49/reliability全無退行。CPU latency write avg 4ms/query avg 10ms(width256)。
- 残件: range availability(`来週空いてる？`)、partial scheduleからの空き時間推論、negative state(`空いてない`)、助詞無しdeclarative(`日曜空いてる`)は設計保留。

## 2026-12-12 #537: postponement leading interjection`あ、でも`

- realistic full form`あ、でも買い物やっぱ日曜に変えた`がleading interjectionで落ちる——postponement入口でscoped strip(句読点optional——実入力は`でも買`のように句読点無し)。redate正しく`12月13日`へ。診断注意: parse_postponement直接testはmemory空だとcandidate gateで常にNone——HTTP flow必須。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #536: infix postponement`買い物やっぱ日曜に変えた`

- long mixed dialogue probeで発見: particle-less topic+infix `やっぱ`のpostponementが落ちてredateされず、planが旧曜日に残るmisinformation状態に。lookahead topic+optional infix markerで対応、redate正しく`12月13日`へ。negative: correction prefix拡張(`あ`/`でも`)は実害なしspeculativeでrevert——真の原因はinfix側だった。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #535: negative result——movement future lexicon拡張はshadowing

- `明日も走る予定`unsupportedを`走る`/`泳ぐ`をMOVEMENT_VERB_FUTUREに追加で対応しようとしたが、既にactivity frameで完全対応済みだった(`明日9時に走る`→`走り`正解)。追加するとmovement frameが先にmatchしclock `9時`をdestination扱いしてtopic`9時`のcorruption——battery即検出(clock_supported_order_ok)。全revert。教訓再確認: 新frame追加前に既存frameのparse確認必須。exercise probe自体は概ねpass(ジョギング/キロ歩行/count listing)。残件: `腕立て30回やった`quantity write、`体重が増えた`body state、`明日も走る`additiveも。

## 2026-12-12 #534: bare-adjunct interjection誤結合修正(corruption critical)

- `まじで`が直前eventにplace adjunctとして結合され`をまじで食べた`というcorruption surfaceがmemory化——bare-answer機能のfalse-positive class(`まじで`/`なんで`等の`-で`終わり相槌はplace answerではない)。mobile noise probeで発見。interjection exclusionで遮断、surfaceは`昨日カレーを食べた`に浄化。ひらがな-only write(`きのうカレーたべた`)は依然unsupported(#491系のhonest unknown、安全側)。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #533: potential-positive query(object+movement lying修正)

- `チケット取れた？`/`ディズニー行けた？`がdenial——potentialはability nuanceであって別eventではない。2層修正: (1)past_action_surface_matchにpotential正規化lexicon(shimau/tekita同列の中央層)、(2)MOVEMENT_PAST_ACTIONSにpotential形追加(write自体も`行けた`で正当)。両形でtruthful surface回答。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #532: nakya`取ら`+music domain probe

- `チケットを取らなきゃ`——ライブ/イベント予約の中核動詞。music probeで`ライブに行く`/`アルバム聞いた`/`ずっと音楽聴いてた`は全てpass。残件: `取れた？`potential completion query、`楽しみだな`anticipation state、`うん、取れた`discourse answer(既知class)。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #531: `何する予定だっけ` query shape

- `今週末は何する予定だっけ`→weekend範囲listing——`予定だっけ`endingが未対応だっただけで範囲listing自体は完全動作(`今週末の予定は？`で12月12日/13日両方正しく列挙確認済み)。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #530: present continuous emotional state

- `落ち込んでる`/`疲れてる`/`イライラしてる`——companion中核の感情開示。present_adj同列の今日canonicalize。既存progressive frameが先にmatchするのでdegree(`ちょっと`)は落ちる——nuance損失だがfabricationではないと判断し正直記録。
- emotion probeで`最悪の一日だった`/`喧嘩した`/`いいことがあった`/`先週は楽しかった`は全てtruthful recall確認済み。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #529: nakya stem拡張(提出し/やら/返さ/払わ)

- `プレゼンの資料を提出しなきゃ`/`宿題をやらなきゃ`/`メールを返さなきゃ`/`家賃を払わなきゃ`——義務表現の残存頻出stem。提出しはcommunication stems同様topic`提出`でindex整合。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #528: bare`在宅` copula lexicon

- `昨日は在宅だった`——wfh最頻出の短縮形。copula lexicon 3箇所に追加(sed global、在宅勤務の後ろでalternation順安全)。
- 残件: bare weekday+copula state(`水曜日は在宅だった`)はclass全体のgap、`会議続きで`compound causal、`提出しなきゃ`submission nakya。work-week probeで`今週何があった？`listing、`終電逃した`、`早退する予定`等は全てpass確認。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #527: impersonal occurrence(`が入った`/`ができた`)

- `昨日は急用ができた`等——plan negotiation中核語彙。symptom frameと同じepisodicが-frameに動詞追加。
- 残件正直記録: `土曜は仕事が入った`(bare曜+過去形のdirection両義——conservative拒否はhonest)、`明日予定が入った`(未来dated occurrence——arrangement semantics)。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #526: んだった remembrance write

- `日曜は祖母の家に行くんだった`→`12月13日祖母の家に行く予定`——plan回想形の頻出表現。んじゃったと同列のnormalize。`明日映画を見るんだった`も同様。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #525: bare曜week-compound corruption修正+potential cancel

- **corruption修正**: `来週の土曜に映画を見る`(日無し曜)が`来週映画をの土曜に見る予定`という意味不明surfaceに——week-compound regexが曜日必須で`来週`だけtime扱いされ残りがbody混入。曜日?化で`12月19日映画を見る予定`に正しくcanonicalize。weekend planning probeで発見、実害大。
- **potential cancel**: `映画行けなくなった`——potential-negative-becameは本質的にcancellation reportでdecision prefix不要。主要動詞potential lexicon+gate条件追加。cancel後のlistingは正直にempty。
- probe残件正直記録: `日曜は祖母の家に行くんだった`(んだった remembrance write)、`午後2時の回だよ`(clock bare answer discourse)、`仕事が入った`(conflict event)、`今週末は何する予定だっけ`(weekend-scope listing query)。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #524: object-verb tekita merge(lying修正+設計更新)

- `駅前のケーキ屋でケーキを予約してきた`→`ケーキいつ予約したっけ`がdenial——te-formからの変換は機械的(`買って`→`買っ`+`た`)で元の設計懸念(stem-based変換の辞書依存)は不適用だった。tekita_base_actionをmovement lexicon限定からgeneral化。test`tekita_object_safe`は旧設計をencodeしていたため`tekita_object_merge`に更新。
- birthday planning probeの残件正直記録: `花束いつ買うんだっけ`(nakya obligationのfuture query)、`ケーキはキャンセルした`(cancel verb)、`Xが母の誕生日なんだ`(が-subject fact)、`祝った`(verb lexicon)、`何見たっけ`のverb-scoped listing未対応(time-scope listingでover-broadだがtruthful)。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #523: leading何時clock query(lying修正2件)

- `何時に起きたっけ`→`朝7時に起きた`——2つの連鎖bug: (1)bare interrogative guardが何-leading全てを殺していた(何時/何回は正当な疑問詞compound)、(2)temporal parserにっけ正規化が無かった。
- 教訓再確認: entry-level正規化はinverted rewrite(`見たのいつだっけ`)が必要とするっけを破壊——2件regressionで検出、normalizationを何-leading限定+clock直前配置に修正。patch scriptがassertで死んだ場合、それ以前のeditは永続しない(write_text未実行)ことも確認。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #522: `Xの予約がある` key正規化

- `明日2時半に歯医者の予約がある`→`歯医者何時だっけ`/`歯医者いつだっけ`——`の予約`はframe noiseでcontentでないためkeyをbare Xに正規化。surfaceはverbatimでtruthful。逆方向suffix logicが効かない形状だった(write Xの予約 vs query Xはprefix関係)。
- 時半clock(2時半)は既にregex対応済みだった。残件: bare noun`待ち合わせ`(する/ある無し)、intransitive infix clock query(`何時に起きたっけ`)。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #521: suru progressive extraction(#515残件解消)

- `ゲームしてた`→`ゲームしてたのいつだっけ`/`ゲームしてた？`——suru extractionのaction listに`してた/していた/してる/している(います)`追加。#515で記録した残件を解消。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #520: shimau completive aspect lying修正

- `鍵をなくしてしまった`→`鍵なくした？`がdenial——shimauはaspectであって別eventではない。tekita normalizerと同列の`shimau_base_action`で`て/でしまった(いました)`をplain pastに正規化して比較。answerはfull surfaceでtruthful。
- 併せて確認: compound verb completion(`見終わった`/`書き終わった`)、`乗り過ごした`、寝坊等は既にpass。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #519: modifier-prefix compound extraction(layer consistency完成)

- `プレゼントいつ買ったっけ`→`昨日クリスマスプレゼントを買った`——object extractionをmodifier-prefix透過に統一(possessor/adjective個別carve-outを廃しparticle-free noun run一般化)。#518 retrieval拡張と合わせてlying-class解消。`クリスマスプレゼント`/`期末テスト`いずれのquery形でもtruthful surface。
- negative result正直記録: oracle trailing substrings(len>=2)は12件regression——`働いた`等の動詞末尾と衝突(`いた`等のgarbage termがbody内部で誤segment)。bisectで特定しrevert。を-drop positive oracle(`プレゼント買った？`)はhonest unknownのまま残件。
- 検証: event suite false 0(n519b)、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #518: modifier-prefix compound key部分修正

- `テストいつだっけ`が`期末テスト`を引けるように——suffix fallbackのwhitelist制限を撤廃(len>=2 guard)。truthful-surface principle: object surfaceは常にfull表示なのでprefix拡張は安全(possessor keyで既に受容済みの論理の一般化)。
- positive confirmation filterにも同じsuffix許容(layer consistency)。
- 残件正直記録: を-object eventの`いつ`query(`プレゼントいつ買ったっけ`)は別解決layerで依然denial、を-drop positive oracle(`ゲーム買った？`)はhonest unknownのまま——multi-layer設計問題、index正規化か中央lookup化が必要。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #517: `大晦日` absolute time word + 年末probe

- `大晦日に帰省する`→`12月31日帰省する予定`——fixed-date canonicalizeでyear inference乗る。
- 残件(documented): `年末`/`年始`vague time、`Xで過ごす`future spend frame、`期末テスト`/`クリスマスプレゼント`のmodifier-prefix compound key——bare query`テスト`/`プレゼント`がindex missするlying-class。write/read両層改造が必要で設計級(#509系の一般化)。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #516: `今から` time word

- `今から買い物に行く`——immediate-future最頻出形。TIME_WORDS追加+canonicalizeを今日へ(残り今日planのruleが既にあったのでgate通過)。surface`今日買い物に行く予定`はtruthful。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #515: progressive-state recall(lying-class修正)

- `さっきまで寝てた`→`寝てたのいつだっけ`がdenial——copulaと同じoracle garbage class: action`てた`にを挿入で`寝をてた`。auxiliary-only action(てた/ていた/てる等)はparticle不挿入に。
- 残件: `ゲームしてた`のsuru progressiveはmodule parseは通るがfilter chainのparts extractionが`した`前提でdenialのまま——narrow、正直に記録。`今から買い物に行く`(今からtime word)、`まだ宿題をやってない`(unfinished negative state)は設計級。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #514: object-object te-chain(設計級gapの記録)

- probeで発見: `昨日映画を見てカレーを食べた`はackされるが**両方引けない**——surface`昨日映画を見てカレーを食べた`自体はtruthfulだが、action比較でfilterがrejectしretrieval不能。ack-lie severity(最悪級: 覚えたと言いつつ実質喪失)。`昨日買い物に行って掃除もした`はtopic`行って掃除`のgarbage corruption。`泳いで、走った`のintransitive chainはhonest reject(安全側)。
- 設計級の理由: object-object/movement+activity chainの正しい分割はte形態素の辞書なし分割が必要で、既存のchain機構(#306)はobject+intransitive限定。multi-event write splittingとして設計が必要。実装は見送り、honest記録。
- 緩和の方向性(将来): (1)te境界の動詞辞書分割で2 eventにsplit、(2)少なくともgarbage topic化はrejectしてhonest fallbackへ。
- 検証: probe記録のみ(parser変更無し)。

## 2026-12-12 #513: weather/day-quality adjectives(`今日は暑かった`)

- 日本語のsmall-talkで最頻出のstate family——暑かった/寒かった/涼しかった/暖かかった/温かかったをadj_state lexiconに追加。#512のcopula-state機構でrecallも通る(adjでも同じtruthful match path)。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #512: copula-state recall(lying-class修正)

- `今日は最悪だった`→`最悪だったのいつだっけ`が**denial**——2箇所の連鎖: (1)positive oracleがcopula actionにもを/にを挿入してgarbage probe`最悪をだった`を構築、(2)parts extractionはcopula stateを知らずfilterが常にreject。両方修正——copula actionにはparticle不挿入+state surface一致はtruthful match。感情state共有はcompanion用途の中核なので実害大。
- 検証: `幸せだった`等でもtruthful。event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #511: meal-frame nouns(`昼飯はそばを食べた`)

- 日報probeで発見: `昼飯は`/`夕飯は`等のmeal-frame nounがwriteを落としていた——日本語の日常会話で非常に頻出。frame nounはmealのtime-ish modifierであってtopicではないのでstrip。`夜ご飯`/`夜空`衝突のdocumented negative resultとは違いこれらのcompoundには衝突nounが無い。time word前置も対応(`昨日朝ごはんは`)。
- 残件: `出張いつだっけ`——`出張で大阪に行く`は目的adjunct付きでdestination keyにindex、purpose recallは設計級(multi-index)。`夕飯はカレーだった`のcopula内容は設計級。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #510: multi-segment attributive(`彼女の誕生日プレゼント`)

- #509のpossessor透過は`Xの`がtopic直前にある場合のみ——`彼女の誕生日プレゼント`のような多段attributiveは途中にcompound segmentを挟む。intervening segment許容に拡張。truthful-surface設計なのでloose matchのcostは低い(応答は常にfull objectを載せる)。
- 残件: `プレゼント買った？`(を-drop positive confirmation)はquery parse shape自体が未対応——variant inconsistency、marginal。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #509: possessor-transparent extraction(lying-class修正)

- `推しのCDを予約した`→`CDいつ予約したっけ`が**denial**——retrieval layerはpossessor keyをsuffix matchするがpositive-confirmation filterはbare query topicでextractして空match——層間の不一致がlying class。`ミケのご飯`も同classだった(#486はretrievalのみでfilter未対応だった)。object_event_action_partsに`Xの`prefix透過を追加——surface truthfulness設計(修飾はobject identityではない)の一貫適用。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #508: prod e2e latency再測定(#502時点checkout相当)

- probe_production_e2e再測定: wiki fact query cold 43ms/warm 8ms、fact teach 8ms、event write 20ms、event query 17ms、unknown query 5ms。#502までのquery/parse追加を入れてもCPU実用域を維持——parser行数の増大はhot path latencyに影響していない(regex fullmatchは軽く、retrievalはindex駆動)。
- 検証: 本計測のみ(parser変更無し)。

## 2026-12-12 #507: existence-flavored day listing(`明日は何がある？`)

- `今日は何があるんだっけ`/`明日は何がある？`——`予定ある？`と同意味のexistence flavor day listing。day scheduling会話の自然な問い方で頻出。future-orientedで返す。
- 検証: 当日/翌日のtruthful listing、空の日はhonest denial。event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #506: verb-form object correction(`いや、うどん食べた`)

- bare form(`いや、うどんだった`)の動詞あり版——同じrepair意図で最頻出のもう一形。gating: restがpositive object event writeとしてparse、discourse-adjacent event存在、action一致(action不一致なら訂正ではなく新情報)。object_replace機構を再利用。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #505: correction filler + emphasis-わ date訂正

- `いや、そうじゃなくてパスタだった`が**ackされて無効**だったlying/misinformation class——`そう`がnegative objectとしてreplacement shapeに誤消費されていた。`そうじゃなくて`はprior statementを指すfillerなのでstripしてbare object訂正に露出。
- `やっぱ明後日だわ`が失効——emphasis-わのstripはnormalize_event_textにあったがdate_only matchingはraw_rest(unnormalized)に対して行う配管の罠。rest優先+raw fallbackのdual matchに。教訓: correction内部でraw/normalizedの使い分けは罠の温床。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #504: bare object-replacement correction(`いや、うどんだった`)

- #503で切り分けた設計級gapを実装: `昨日カレーを食べた`→`いや、うどんだった`でobject reindex訂正——最頻出のobject repair形状。conservative gates: correction prefix必須、time word/interrogative除外、discourse-adjacent eventにをobject必須、new object≠旧topic。consumerはreindex——旧topic delete+new topic write+date metadata引き継ぎ。
- 検証: e2eで`うどんいつ食べたっけ`→truthful surface、`カレーいつ食べたっけ`→honest denial(訂正で消えたので正しい)。date訂正無退行。event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #503: correction-path trailing noise(misinformation class)

- correction probeで発見: `いや、おとといだった😅`/`いや、母と食べた(笑)`がnoiseでparse失敗——**訂正が効かず記憶がwrongのまま残るmisinformation class**。両correction entryとbare adjunct entryでstrip_trailing_noise。
- 重要な切り分け: `いや、うどんだった`(bare object replacement)はnoise無しでもunsupported——noise問題ではなく設計級gap(discourse文脈でどのobjectをreplaceするかの曖昧性)。記録のみ。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #502: query-side noise/interjection robustness(lying-class修正)

- query probeでlying-class発見: `えーっとカレーいつだっけ`はinterjectionがtopicに融合して`えーっとカレーの経験はまだ覚えていません`——**記憶があるのにdenial**。`カレーっていつ食べたんだっけ`のって-topicalizationも同class。`カレーいつ食べたっけ😋`のemojiは丸ごとmiss。
- 修正: (1)parse_experience_casual_query入口でnoise+interjection strip——probe pathはraw contentから`昨日<body>`を構築するのでupstream stripでは届かない(配管の教訓)、(2)infix inverted queryに`(は|って)`、(3)casual_structured_query_body入口にもstrip。
- 残件: `カレーいつだっけ！`(語尾！のwhen-query)はpositive-confirmation filterとの絡みで未解決——marginalなので記録のみ。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #501: trailing emoji strip + stretched interjections

- 実用gap: `昨日カレーを食べた😋`のemoji suffixがwriteを丸ごと落としていた——corruptionではなくmemory喪失だが、実chatでemojiは頻出なので実害大。TRAILING_NOISE_REにemoji/symbol ranges追加。`えーっと`のstretched hesitation variantも追加。
- probeで確認された設計の正しさ: `www`/`(笑)`/`！`suffixは既に通る。all-hiragana write(`きのうたべた`)は#491のdocumented negative result通りreject。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #500: malformed-input corruption guards

- adversarial probeで発見: typo入力がgarbage memory化する4経路——`映画をを見た`(particle重複)、`昨日を映画を見た`(time直後のparticle——time wordがgarbage topic化)、`昨日昨日映画を見た`(time word重複——2個目がtopicに融合)、`見た見た`(動詞reduplication)。全てhonest rejectへ。epistemic marker(気がする/はず/かも/たぶん/っぽい/らしい/そう)は既に正しくrejectされていることを確認——設計は正しかった。
- 教訓2件: (1) `とと`をparticle重複guardに入れると`おととい`/`友達ととても`が踏む——自明なfalse positiveを見落とし、batteryが即検出。guardはを/は/が/に/へのみに限定。(2) heredoc経由で``がchr(1)に化ける既知のescaping hazardを再踏——write toolでpatch script化する運用を厳守する。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #499: present adj degree adverb(`めちゃくちゃ忙しい`)

- slang probeで発見: `今日めちゃくちゃ忙しい`がreject——present adj frameにdegree adverb slotが無かった。めっちゃ/まじで/普通に/ガチで等のslang adverb付きevent writeは既に一通り通ることを確認(parse coverageの深部到達の証左)。degreeはsurfaceにtruthful保持。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #498: communication obligation stems(`連絡しなきゃ`)

- social coordination probeで発見: `山田さんに連絡しなきゃ`がunsupported——nakya frameのstem lexiconにcommunication系が無かった。追加時の罠: objectはtarget personでtopicではない——past frameは`連絡した`を連絡にindexするので、obligationも連絡にしないとretrievalが分裂する。連絡し/返事し/電話しをnoun topic固定で追加。
- 残件: `田中さんとは何の予定だっけ`(companion-keyed inverse lookup)、`先週の飲み会楽しかった`(event evaluation)、`誰と行くんだっけ`(bare infix interrogative)は設計級。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #497: schedulable arrival(`明日荷物が届く`)

- household probeで発見: `明日荷物が届く予定`がunsupported——symptom/impersonal frameは将来時間を一律rejectしているが、配送/訪問は未来plannable。`届く`/`来る`を含むarrival frameを追加し、movement futureと同じく`予定`canonicalizeでevent_is_future整合。
- 動作確認: `明日荷物が届く`/`届く予定`/`届きます`/`来週母が来る`全て`予定`付きsurfaceで記憶、過去形`昨日届いた`は不変、将来symptom(`来週頭が痛い`)はreject維持。
- 残件: `ゴミ出し忘れた`(forgetting statement)、`あ、ゴミ出してきた`(interjection+te-kuru複合動詞+woless三重casual)は未対応。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #496: adjective-prefixed objectのwhen-query filter通過

- #495の残件を解決: `ゲームいつ買ったっけ`のstructured positive filterがobject一致を要求し`新しいゲーム`≠`ゲーム`でrejectしていた問題。object_event_action_partsでseed adjective prefixをmodifierとして透過抽出——形容詞は修飾語でobject identityではないという言語事実に基づく正規化。query/stored両surfaceで一貫するのでverification semanticsも保持。
- 動作確認: `新しいゲームを買った`→`ゲームいつ買ったっけ`→`新しいゲームを買った。`(truthful surface)。
- 残件: `ゲーム買った？`のwoless verification形は別frameで未対応。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #495: adjective-prefixed object retrieval(部分対応)

- sports/hobby probeで発見: `新しいゲームを買った`がtopic`新しいゲーム`にindexされ、`ゲームの経験は？`がdenial——memory exists lying-adjacent。`新しいXを買った`は買い物talkで最頻出。
- 実装: #486のpossessor suffix retrievalを拡張——key末尾がquery topicに一致し、prefix部分がseed adjective(新しい/大きい/小さい/古い/可愛い等)ならretrieve。surfaceはfull objectを保持するのでtruthful。denialをretrievalに変えるだけでcorrect answerを壊さないbounded design。
- 残件: `ゲームいつ買ったっけ`のwhen-queryはstructured positive filterがobject一致を要求し`新しいゲーム`≠`ゲーム`でreject——filter semanticは部品抽出級の深い問題で未対応。topic identity問題(synonymy家族)の一部。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #494: active cessation cancellation(`Xをキャンセルした`)

- arrangement lifecycle probeで発見: `来週歯医者を予約した`→`やっぱり歯医者をキャンセルした`が効かずplanが残る——userが明示的にcancelしたのにmemoryが残るのはlying-adjacent。既存coverageはmovement cessation(`行くのをやめた`)とpassive wa-cancel(`キャンセルになった`)のみで、active object cessationが無かった。
- 実装: `Xをキャンセルした`/`Xキャンセルした`は無prefixでcancellation語彙としてunambiguous、`やめた`はhabit-quit(`タバコをやめた`)とambiguousなのでdecision prefix必須。exactly-one-future-candidate gateはwa-cancelと同一。
- 動作確認: arrangement→cancel→honest denialのfull lifecycle 3種(予約/買う/会議)で完走。
- 残件: `有給取るのやめた`のverb nominalized形はsegmentation困難で未対応、week-compoundのcanonical date解決はarranged frameではverbatim保持(無害だが他frameと不整合)。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #493: present symptomの今日時間語+topic corruption guard(実bug修正)

- probeで発見2件: (1)`今日頭が痛い`/`今日は頭が痛い`がreject——present symptom frameは時間語付きを一律rejectしていたが、`今日`はpresentと矛盾しない。(2)**`今頭が痛い`がtopic`今頭`のgarbage memoryとして書き込まれるcorruption**——`今`はEVENT_TIME_PATTERN未収録でtopicに融合。
- 修正: present動詞は今日系時間語(今日/今朝/今晩/今夜/きょう)を許容しverbatim保持、未認識時間語らしきprefix(今/さっき/あとで/もう)で始まるtopicはreject——corruptionをhonest fallbackへ。
- 残件: `さっきから頭が痛い`のonset duration、`頭痛いつから？`/`昨日から`のonset query/answerは設計級で未対応。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #492: infix adjunct queryのlying修正+1文字companion bare answer

- discourse probeで発見: `昨日カレーを食べた`+bare answer`田中さんと`でadjunctが正しくbindされるのに、**`カレーを誰と食べた？`が`経験はまだ覚えていません`と嘘をつく**——lead form(`誰とカレーを食べた？`)は既対応だがinfix formはpositive_casual parserが`誰と`をevent surfaceに捏造して何にもmatchしなかった。日本語はadjunctをobject後ろにも浮かせるので両form同等に頻出。
- 修正: parse_positive_casual_event_query先頭でinfix adjunct(`を`直後の誰と/どこで等)をstrip——lead formと同じく、回答surfaceがadjunctを保持するのでplain queryが答えになる設計。
- 併せて: bare answer`母と`が効かなかった原因はcompanion最小2文字制限——**母/父/妻/夫という最頻出1文字家族companionを全部落としていた**。adjacency-gatedなのでcollision costは低く1文字へ緩和。
- 動作確認: `昨日映画を見た`→`母と`→`映画を誰と見た？`→`昨日映画を母と見た。`のfull flow完走。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #491: hiragana動詞casual write(不採用——negative result)

- 動機: casual inputのひらがな動詞(`昨日カレーたべた`)はhonest fallbackで、を particle付き(`昨日映画をみた`)は既に通る。retrievalはtopic anchoredでひらがなqueryは問題なく動く——gapはwriteのみ。
- 試行: EVENT_DROP_WO_ACTIONSにunambiguousひらがな変種(みた/たべた/のんだ等)を追加+kanji canonicalizationでscript-split duplicate防止まで実装。
- **12件regressionで不採用**: ひらがな語尾は形態的に無差別——`なかった`が`かった`で終わりnegative formがaction化、`おもしろかった`の形容詞が分割、quantity/manner negative系も衝突。curated kanji-only lexiconはこの衝突を構造的に回避していた。形態素解析なしにひらがな語尾の動詞性と形容詞/否定語尾を区別する方法はなく、誤記憶リスクがbenefitを上回る。
- 結論: woless+hiraganaの二重casual registerは対応しない。honest fallbackは正しい挙動。`いった`(行/言/居)等のhomophone問題もある。tokenizer-levelの制約として研究ログに記録。
- 教訓: lexicon拡張は「追加は安全に見える」が語尾衝突で負のscopeを破壊する——curated listのcuratedたる理由を再確認。

## 2026-12-12 #490: arranged-future past form(実bug修正+3 regression教訓)

- 実対話probeで発見: `来週有給取ったんだ`がunsupported——未来時間語+過去形動詞は日本語ではarrangement/決定表現でcontradictionではない。将来frame要求の非過去語尾と過去frameの未来時間rejectの狭間に落ちていた。
- 実装: 無歧義未来時間語(明日/来週/今夜等——方向解決可能な`週末`は除外)+decision verb lexicon(取った/決めた/入れた/買った/頼んだ/予約した/手配した)限定で`を取る予定`形へcanonicalize。woless casualは動詞境界resegmentで対応。
- **3件のregressionをbattery検出**: (1)genericなサ変`した`derivationがintention nominal(`明日譜面を確認することにした`)を`確認することにする予定`というgarbageに変換、(2)`明日頭痛がした`のsymptom subjectをarrangement化、(3)設計済みの`明日打ち合わせをした`拒否(矛盾入力)を反転。全てgeneric derivation撤廃で解決——arrangementはlexicon動詞のみ。query/parse拡張は広く取りすぎると既存の意味論設計を踏み壊す教訓の再確認(#485/#489に続く3度目)。
- 残件: `来週契約をした`等の非lexicon arrangementはhonest fallback、ました形の非suru動詞はderivation不可。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。e2e`来週有給取ったんだ`→`有給いつだっけ`→`来週有給を取る予定。`を確認。

## 2026-12-12 #488: correction filler interjection+weekday date correction方向推論(実bug修正)

- 訂正flow probeで発見: `いや、嘘、おとといだった`/`あ、違う、やっぱり昨日だった`のfiller入り訂正がparseされず、**`ごめん、火曜日だった`のbare曜日訂正が将来planを過去(12/8)にredateするlying-class bug**——canonical_time_wordの方向推論がfuture eventを考慮していなかった。
- 修正: 訂正入力正規化(嘘/あ/ああをcomma必須でstrip——content先頭の`あ`保護)、DATE_ONLY_CORRECTION_REのnewtimeにbare曜日alternative追加、date correctionのcanonicalizationを`future=event_is_future(old_event)`で方向付け。
- 動作確認: `12月14日会議がある`+`ごめん、火曜日だった`→12/15(forward)にredate、過去eventの`いや、おとといだった`はbackwardのまま正常。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。

## 2026-12-12 #489: bare favorite-value訂正(実bug修正+shadowing教訓再確認)

- 訂正flow probeで発見: `好きな色は青`→`いや、緑だった`が効かずfactが青のまま——bare value訂正はdiscourse favorite keyを参照する仕組みが無かった。#337の`じゃなくて`形のみ対応だった。
- 実装: DISCOURSE_LAST_FAVORITE_KEY globalをfavorite write時に設定、bare value訂正parser(correction prefix+短いparticle-less値、interrogative/time語reject)をfact replacementの前に配置、intent classifier/ack両方に登録。
- **shadowing regressionをbatteryが検出**: `いや、読んだ`(event訂正)が`読ん`+`だ`に分解されてfavorite訂正として消費された——bare value regexの`だ`がverb過去形と衝突。修正: event write時にDISCOURSE_LAST_FAVORITE_KEYをreset——会話がeventに移ったらfavorite訂正contextは無効。`好きな色は青`直後の`いや、緑だった`は正しく効き、event会話中の`いや、読んだ`はevent側へ回る。
- guard確認: prefix無し`犬だった`はmutationしない、time語値`いや、昨日だった`はreject。
- 検証: event suite false 0、correction/count/realworld/crowding/weekmonth/reliability無退行。
- 残件: `あ、違う、やっぱり昨日だった`のre-correctionはsame-date no-op設計で正しい挙動、noun fact(`誕生日`)のbare訂正は未対応。

## 2026-12-12 #487: 濡れた+結局/でも/だって interjection

- 天気probe発見: `でも結局濡れちゃった`——`濡れた`をlexicon追加、結局をlead adverbに、でも/だってをinterjection stripに追加し連鎖でparse可能に。`だって疲れた`も通る。
- probe残件: `洗濯物が乾かない`negative state、`明日の天気は？`天気query(外部知識でmemory外)、`明日傘いるかな`判断依頼、`この間買った除湿機が活躍してる`relative clause+state、`雨はいつまで続くの`未来予測——全てdeferred。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #486: possessor key oracle+suffix retrieval

- ペットprobe発見のlying-class bug: `ミケのご飯をあげた`記憶後`ご飯あげたっけ`でdenial——write topicがpossessor付き`ミケのご飯`でmemory-guided segmentation oracleが効かず、query topic`ご飯`とkey不一致。2段修正: (a)segmentation oracleにhead noun variant追加(parse側)、(b)consumerでkey suffix matching(retrieval側——`の`を含みquery topicで終わるkey)。
- e2e: `ご飯あげたっけ`→`今朝ミケのご飯をあげた。`(truthful surface)。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #485: は-infix when-query+連れて行く+shadowing guard

- `ワクチンはいつ打ったっけ`——は-infixとっけ終わり(？無し)をinfix_invertedに対応。**初回実装は2件のshadowing regression**(入籍日fact pathと`猫はいつ来る？`noise)を起こしbattery検出——episodic when-queryは過去動詞限定+日-ending topic除外のguard追加で修正。query拡張は既存pathとのshadowing test必須の教訓を再確認。
- `動物病院に連れて行く`——連れて行く/連れてくるをmovement verb両方に追加(longest-firstで`行った`との衝突回避)。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #484: なんだっけ/何歳 fact query forms

- ペットprobe発見: `猫の名前なんだっけ`/`ミケは何歳？`——factは正しく格納されているのにquery form未対応でunanswerableだった。FACT_QUERY_RE alternationに`なんだっけ`/`何歳`系追加。e2e: `ミケは何歳？`→`3歳です。`、`猫の名前なんだっけ`→`ミケです。`
- probe残件: `動物病院に連れて行く`連れて行くmovement、`ご飯あげた`あげる verb、`ミケが最近食欲ない`negative state、`猫の年齢教えて`のage/name misrouting(`ミケです`を返す——attribute routing設計級)、`ワクチンはいつ打ったっけ`verb込みwhen-query。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #483: existence yes/no query

- `明日は会議がある？`を対応——time内のfuture eventをtopicでfilterし`はい。SURFACE。`/honest denial。`明日は打ち合わせがある？`(無し)→`その予定は覚えていません`。bare `明日予定ある？`のlisting pathは影響なし。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #482: から-clock existence+copula noun拡張

- 仕事probe発見: `明日10時から会議がある`でtopic`10時から会議`にclockが混入し`会議`queryでretrieve不能——existence frameのclock groupがに限定だった。から-variant追加でtopic`会議`に修正。
- future_copula閉noun list拡張(打ち合わせ/研修/飲み会/会食/商談/面談/説明会/発表会)——write/event_is_future/queryの**3サイト全て同時更新**(片方だけだとlying-class gapになる)。
- probe残件: `企画会議`等のcompound copula-less noun(汎用化はgarbage riskで設計判断済み)、`何時まで残業したの`clock-until query、`明日は会議がある？`existence yes/no queryのhonest denial化、`資料はまだ作ってない`negative state。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #481: future plan tense lie修正(予定でした)

- `飲みはいつ？`→`12月18日田中さんと飲みに行く予定でした`——未来planに過去copulaが付くtense lie。原因: occurrence_past_referenceがsurface time wordを再推論し、bare month-day(`12月18日`)はpast方向defaultで**2025年に着地**——stored metadata(2026)を見ていなかった。#459のyear推論bugと同根。
- 修正: stored date metadataをauthoritativeに。recurring eventsはoccurrence月日を個別matching。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。
- 設計注記: `旅行はいつだっけ`で沖縄planにdenialするsynonymy問題はtopic identityの設計級課題として記録——単純なsubstringマッチでは解決しない(沖縄≠旅行)。

## 2026-12-12 #480: 遅れてた forms+って-when-query modifier stripping

- `今朝は電車が遅れてた`/`バスが遅れていた`——progressive-past delay formsをsymptom frameに追加。通勤probe発見。
- `定期の更新っていつだっけ`——って-variant、question mark無し、`XのY`modifier strip(head noun index)の3点をdirect when-queryに追加。`更新はいつ？`も通る。patch途中でheredoc backtick喰い事故(日本語comment消失)があったがwrite tool化で修正——escaping hazardの教訓通り。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。
- probe残件: `20分くらい`bare quantity answer、`おかげで`因果接続、`いつもは何時に` habitual query、`定期券が切れそう` conjecture、`更新できた？` completion query——いずれもdeferred。

## 2026-12-12 #479: direct nominalized when-query

- `飲みはいつ？`/`田中さんとの飲みはいつ？`を対応——noun-ish activity topicの直接いつquery。companion prefix(`Xとの`)をstrip。indexにeventがある時だけ発火し、`誕生日はいつ？`等fact pathをshadowしない(index-consulting guard——初回実装はbirthday_itsu_ok regressionを起こしbattery検出で修正、memory rule通り出力を読んでからcommit)。
- 応答はdated surface(truthful)。`予定でした`のcopulaが未来planに不自然なのはpolish itemとして記録。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #478: bare-weekday plan query forward fallback

- 飲み会probe発見のlying-adjacent bug: 金曜当日に`金曜日の予定は？`と聞くと当日(空)に解決し`覚えていません`——**来週の金曜のplanが存在するのに**。修正: bare weekdayのfuture queryで当日/直近が空なら同曜日を最大3週先までscanし、見つかればsurface応答。`土曜日の予定は？`(どこにも無し)は正直にdenialのまま。
- 副次bug: fallback経由でeventを返すとreconsolidationがcanonical(空)dateに紐付きneural garbage(`ゲ今ぼ持画…`)を生成——fallback時はsurface直接応答に。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。e2e: `金曜日の予定は？`→`12月18日田中さんと飲みに行く予定。`
- probe残件: `場所は新宿の居酒屋`(bare場所answer discourse)、`19時に集合ね`(bare clock answer)、`二次会はカラオケに行きたいね`(niji复合desire)、`田中さんとの飲みはいつ？`(companion付きいつquery)——いずれもdeferred。

## 2026-12-12 #477: symptom onset forms

- `膝が痛くなった`/`お腹が痛くなっちゃった`——症状の発生形をsymptom frameに追加。ちゃった collapseと組み合わせでcontractionも通る。
- deferred: `コレステロールが高かった`等のが-adjective state(汎用化はsemantic drift危険)、`医者に運動しろって言われた`reported speech、`5キロくらい`bare answer、`何キロ走るの`habitual quantity query。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #476: count/quantity verification lying修正

- 健康probe発見のlying-class bug: `昨日は5キロ走った`記憶後に`今週は3回走った？`と聞くと`走りの経験はまだ覚えていません`——**正しい回数(1回)で聞いてもdenial**。原因: intransitive eventのquantityがsemantic parts[0]に入り、query側quantity(`3回`)とstored(`5キロ`)のmismatchでhard reject。count verificationはunit familyをまたぐ比較で意味をなさない。
- 修正: query parts[0]がquantity句(EVENT_QUANTITY_CORE fullmatch)ならrejectしない——surface応答が常にtruthfulなのに対しhard rejectionは存在する経験を否定するlyingになるため。`3時間勉強した？`vs無quantity記憶も同様に修正。companion/object slotの比較は既存のまま。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。e2e: `今週は3回走った？`→`昨日5キロ走った。`(truthful)。
- 正直な設計注記: 応答はsurface表示でcountの直接確認/否定はしない(loose-match設計の一貫)。count-awareな`いいえ、1回です`応答はdesign-level deferred。

## 2026-12-12 #475: ておいた/といた completion collapse

- `パンも買っといた`/`卵を買っておいた`——買い物probeで発見。ておく-family過去形をplain pastにcollapse(買いはした——truthful)。っがgodan te-stem remnantとして残り`買っ`+`た`/`食べ`+`た`両方正しく着地。
- deferred(正直に記録): `買っとく`/`買っておく`の非過去plan形——godan辞書形が機械的に導出不能で未対応。`何買うんだっけ`の買い物recall、`洗剤も切れてた`の家庭state、`忘れ物しちゃいそう`speculationは設計級。`午後にスーパーに寄る予定`が`今日`に潰れるdaypart lossは既知の設計 limit。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #474: clock-position booking

- `来週の水曜日の午前10時に歯医者の予約を入れた`——clockを挟む自然な語順でもbooking frameが効くように。surfaceはclock保持`12月16日午前10時に歯医者の予約`。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #473: clock query

- `映画は何時？`/`映画は何時だっけ`を対応——surfaceにclockがあればsurfaceごと応答(truthful)、なければhonest。`Xは何時から？`等variant含む。clock queryは#449のclock writeと対になりscheduling loopが閉じた。
- gap記録: `来週の水曜日の午前10時に歯医者の予約を入れた`——clock位置がbooking frameのtime直後topic期待を崩しappointment変換が効かない。deferred。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #472: active postponement forms+meta-op write遮断

- `歯医者を木曜日に変更した`/`木曜日に変えた`/`じゃあ木曜日に変えた`をpostponement対応——active voice(`変えた/ずらした`)とを-topic、weekday target(time patternがにを内包するため外側にをoptional化)、interjection strip。redate flowが自然な日本語で完走。
- corruption遮断: rescheduling動詞はplanに対するmeta-operationでeventではない——`歯医者を木曜日に変更した`がobject eventとして、`木曜日に変更した`がtopic`変更`としてgarbage記憶されるのを遮断。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #471: booking-action frame+muri cancel particle修正

- 予約probe発見(**critical**): `来週の水曜日に歯医者の予約を入れた`が過去のbooking行為として格納され`来週の予定を教えて`に載らない——ユーザーが最も記憶してほしいappointment本体が見えない。booking frame追加: future time+`Xの予約を入れた/した/取った`はappointment surface`DATE+Xの予約`として格納(timeless bookingは従来通り過去memory)。`の予約`末尾をevent_is_future closed-setに追加(booking frame由来surfaceは構造上future-only)。
- 連鎖修正: `やっぱり来週の水曜日は無理になった`のcancelが効かない2重bug——(a)`やっぱり`がstripされずtopic化、(b)normalizeがtime後のはを剥がすのでmuri regexのparticle必須が不一致。両方修正しcancel flow完走(booking→listing→cancel→消去をe2e検証)。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #470: inverse preference verification

- `パクチーは好き？`→`いいえ。嫌いな食べ物です。`/`パクチーは嫌い？`→`はい、そうです。`——preference factはkey`嫌いな食べ物`側にありfood名では引けない逆参照問題をaspect membership scanで解決。好き/嫌い双方向、compound aspectはsubstring含有で判定。未知なら従来通りhonest fallback。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #469: future yes/no plan query

- `明日カレー作る？`/`明日カレーを作るの？`/`来週映画を見る予定？`を対応——planがある時は`はい。+surface`、無い時は`その予定は覚えていません`。pilotで最頻出と予想される自分のplan確認形。time word必須・dictionary-form動詞限定で過去query/fact queryと非重畳設計。wo-drop比較はを-strip flat match。
- shadowing退行1件をtestが検出: `明日予定ある？`(bare plan existence listing)を食った——`予定`含有verbをexclude。memory entry通りvalidation読みが救った。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #468: time-prefixed count query+persistence検証+probe consolidation

- `昨日は何回映画を見た？`(time+は+何回の自然な語順)を対応——`映画を2回見た`と正しくcount応答。`何回目`ordinalは除外。
- **persistence検証(pilot critical)**: server再起動後もevent(`明日歯医者に行く予定`)とfact(`青です`)が正しくretrieve——disk format経由の耐久性を確認。
- probe consolidation(回数/映画probe): 新規hitは`何回目？`ordinal discourse、`先週も見たっけ`のも-additive query、`先週は見てない`negative assertion——全てdiscourse/設計級。parser級cheap winのhit率は10 utteranceあたり1-2件まで低下。
- `映画は先週見た？`が昨日のeventで応答する挙動を確認——surfaceは`昨日`を含むので嘘ではないがtime mismatchを明示しないloose-match。設計判断として記録(厳密にするとrecallを大きく損なう)。
- 検証: event 1124 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #467: favorite key mismatch lying-class bug修正+だっけ query

- fact probe発見(**critical**): `私の好きな色は青`がgeneric pathでkey`好きな色`に格納される一方queryは`user:色`を引く——**書き込んだmemoryが永遠にretrieveできない**key不一致。`私の`有無でwrite pathが分岐していた。favorite側で私の/うちのstrip+generic側の除外をstrip後nameに適用し両側修正。query側`私の好きな色は何？`もprefix許容。
- 副次bug: `好きな色は何だっけ`がinterrogativeのままfact WRITEにcanonicalizeされていた(interrogative-capture)——`何だっけ/かな/なの`形valueをfavorite_fact_partsでreject。
- `って何だっけ`/`は何だっけ`recall query variant追加。
- 検証: event **1124 assertions false 0**(新規3件)、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。
- 教訓: write path分岐(prefix有無等)は必ずkey一致性をtestせよ——parse成功だけではretrieve不能に気づかない。

## 2026-12-12 #466: echo fallback noun-only化+probe総括

- echo応答をpure noun topic(`ルギア`)限定に tightening——動詞/文末形(の/た/な/る/く/い/し/き/ます)やtime wordを含む「topic」は常にmalformed questionか節で、echoはnonsense。
- 料理会話probe総括(重要な構造的発見): recall系(`昨日何作ったっけ`→`昨日カレーを作った`)は連続して正しく動作。unsupportedは全て**discourse依存bare answer**(`チキンカレーだよ`/`じゃがいもと人参と玉ねぎ`/`今月3回目だよ`)——3probe連続で同じ壁。会話qualityの最大leverageはutterance-level discourse(bare answerの話題binding)であり、parser coverageのlong-tailはほぼ尽きたと判断。#457のbare adjunct answerがこの方向の第一歩として既に存在する。
- 検証: event 1121 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #465: うん/ええ interjection+interrogative echo抑制

- 家族会話probe: 最終recall`先週の土曜日って何してたっけ`→`12月5日実家に帰った`は正しく動作。中間のdiscourse項目は概ね設計外と確認。
- 修正: `うん、`/`ええ、`interjection strip追加(`うん、昨日映画を見た`が書ける)。interrogative含有topic(`何日に帰るの`)のecho応答を抑制——疑問詞を含む「topic」のechoは nonsense。
- deferred記録: timeless つもり/ことにした(`駅前の和菓子屋で買うつもり`)、comma-compound(`元気だったよ、一緒に買い物に行った`の第2節event)、三人称reported speech(`父は腰が痛いって言ってた`)、bare approximate date answer(`10日ごろかな`)、`また`repetition adverb、destination-less `行く予定`。
- 検証: event 1121 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #464: `何するか決めた`future direction修正+social noise

- probe発見lying-adjacent: `土曜日は何するか決めた？`がverb-recall patternの`た`に食われて**過去方向**の経験queryに誤routingされ、`12月5日の経験はまだ覚えていません`と答えていた(来る土曜の話なのに先週の土曜を参照)。`何するか決めた/考えてる/かな`はfuture-plan queryとして優先pattern化。e2eで正しく`12月12日友達とカラオケに行く予定`と応答。
- social noise追加: それは疲れるね/早いね/楽しみだね/大変だね系。
- probe記録(deferred): `朝から会議が3つもあって疲れた`(counter+も+causal)、`午前中に`daypart detail existence書き込みでdrop(day-level設計通りだが情報損失)、`午後は休みを取ったから家でゆっくりする`はcausal compoundのまま格納(truthfulだが分解なし)。
- 検証: event 1121 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #463: casual interrogative wo-drop write汚染遮断+の-ending query

- 雑談probe続きで**critical**発見: `昨日の夜は何してたの`がevent WRITEされtopic`何`で記憶される#419級汚染がwo-drop casual形で残存。bare 何/なに直接+動詞stemは常にinterrogativeなので位置不問でreject(`何か/何を/何が`は除外)。`昨日何食べた`も遮断。
- query側gap: `昨日何してたの`/`昨日の夜は何してたの`がunanswerableだった——casual questionは`？`を落とすのが普通。の-endingに`？`を補完してtime-query解決。write-side interrogative rejectが堅いので反転リスクなし。
- 検証: event 1121 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #462: anti-parroting応答+social noise拡充

- 自然な雑談probe(16 utterance)で発見: `じゃあ買い物行かない？`のような文全体がbare-`？`query fallbackで「topic」扱いされ、`じゃあ買い物行かないについてはまだ知りません`と**ユーザーの言葉をそのままオウム返し**する悪い応答を生成。8文字超のunmatched inputは文とみなしgeneric honest fallbackへ。短いtopic(`ルギアは？`)は従来通りechoして教えてもらう導線を維持。
- social noise追加: いいね/いいよ/それはよかったね/そうなんだよね/うんうん/わかる系。雑談で`答えられません`が連発される体験を緩和。
- 未対応として記録: invitation/negotiation acts(`買い物行かない？`/`10時くらいでどう？`/`うんそれでいいよ`)、negative plan statement(`明日は特にないよ`)、hearsay weather(`午後から雨らしいよ`)——これらはmemory-writeではなくdiscourse/negotiation actで、現frame設計の外。応答quality向上のみでは意味を捉えられない。
- 検証: event 1121 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #461: nakya intransitive stem object-binding corruption修正

- `明日早朝に起きなきゃ`がtopic`早朝`でcorruption記憶されていた——intransitive stem(起き|寝)はに/をobjectを取らないので、object binding時はframe全体をreject。honest unknown優先。`早く起きなきゃ`の`早く`topic化も同時に遮断。daypart+obligation coverage(`早朝に起きなきゃ`を正しく記憶する方)はdeferred。
- probe確認済み仕様: duration(`3時間寝た`)は既にparse可能、`明日行く`destination-less movementはdiscourse依存で対応しない設計。
- 検証: event 1121 assertions false 0、correction/count 0 false、crowding/realworld/weekmonth/reliability無退行。

## 2026-12-12 #460: sentence-final よ strip拡張+present-day adj state

- trailing よをた/い/です/ます語尾後でもstrip(`疲れたよ`/`頭が痛いよ`/`休みですよ`)——#450は`だよ`のみで、実使用頻出の`忙しいよ`/`痛いよ`が漏れていた。
- present-day self-state追加: bare現在形形容詞(`忙しい`/`今日は忙しい`/`今暇だ`)は会話では「今日の状態」を意味するのに無対応だった。`今日`canonical化で格納。lexiconは忙しい|暇のclosed-set(過去形adj_frameと対称)。
- 検証: event 1121 assertions false 0(旧spec`忙しい is None`を新specへ更新+新規3件)、correction/count 0 false、crowding/realworld無退行。

## 2026-12-12 #459: verbatim-frame canonicalization全面化+year-inference lying bug修正

- #458のsystematic監査: existence/symptom/passive/copula/adj各frameがverbatim格納でbare曜日未解決のまま残り、date-driven retrievalから漏れる同種bugを一括修正。`canonicalize_surface_time` helperで全frameのtime wordをcanonical化。
- 副産物で**より深いlying-class bug**を露出・修正: canonical化されたsurface(`12月15日健康診断がある`)はfuture markerを失い、`event_is_future`がFalseと判定→`event_write_date`のyear推論が**去年(2025)に着地**。existence/copula/adj future frameはwrite consumerがfuture-onlyを強制するため末尾`ある/忙しい/休みだ`等は確実なfuture marker——closed-setを`event_is_future`に追加(particle-less形でtopic regexがmis-splitする落とし穴も`rest`直検査で回避)。
- 3つ目の連鎖bug: 上記修正で`来週検診がある`等のundated eventsがlistingに載るようになり、`9999-12-31`sort keyがtail-sliceを氾濫させdated plans(`40日後市役所`)を押し出す問題を露出。sort-only heuristic(range start/`time_target_date`)で修正——metadata非登録の設計(count-correction range意味論)は維持。
- 検証: event suite **1121 assertions false 0**(新規5件: canonical化/listing/date-metadata)、correction/count 0 false、crowding 20/20+7/7、realworld全exact、weekmonth/absolute/relative/reliability無退行。
- 教訓: surface canonicalizationは見た目の変更ではなくretrieval意味論の変更。将来canonical化を広げる際は(a)write-date方向推論(b)listing sort(c)frame marker消失の3点を必ず監査する。

## 2026-12-12 #458: future_copula canonicalization lying-class bug修正

- 実使用probe発見(**critical**): `水曜日は在宅勤務`がbare曜日verbatimで記憶され、`来週の予定を全部教えて`のdate-driven listingから漏れていた——全件列出力が実は不完全というlying-class bug。causeはfuture_copula frameがcanonical timeを計算しながらsurfaceには適用していなかった設計ミス。
- 修正: surfaceを`canonical_time + rest`で再構築。`水曜日は在宅勤務`→`12月16日在宅勤務`で正しくlistingに乗る。
- 検証: event 1116 assertions false 0、correction/count 0 false、crowding 20/20+7/7、realworld全exact、weekmonth/absolute/relative/reliability無退行。

## 2026-12-12 #457: bare adjunct answer(`駅前のカフェで`)

- 実使用probeの核心flow: `明日ランチを食べる`→`どこで？`→`駅前のカフェで`がadjunct additionとしてbindされ`明日ランチを駅前のカフェで食べる予定`に。write-adjacency設計: 直前のuser messageがwriteまたはinterrogative経由のwrite chain(3件までscan)、targetはwriteされたevent自体。object event限定(movementはcanonical adjunct orderが曖昧)、no-existing-adjunct gate踏襲。
- negative/残件: adjunct answer後のchain継続(`母と`を続けて追加)は未対応——adjunct適用でsurfaceが変わりwrite membership判定が外れるため。movement eventへのadjunct addition。
- 検証: event 1116 assertions false 0、correction/count 0 false、crowding 20/20+7/7、weekmonth/realworld/reliability無退行。

## 2026-12-12 #456: bare daypart-scoped query(`午後は何したの？`)

- bare daypart queryをimplicit今日解決——write側のbare daypart expansionと整合。day-level memoryはdaypartでfilterできないため回答は当日全件(impreciseだがtruthful、documented limitation)。
- 検証: event 1116 assertions false 0、correction/count 0 false、realworld/crowding無退行。

## 2026-12-12 #455: degree adverb付きevaluative state(`すごく楽しかった`)

- `すごく/とても/めっちゃ`等のdegree adverb付きadj state/topic evalを受理——frame matchはstrip後、surfaceはtruthfulな原文保持。time-word後位置(`昨日はすごく楽しかった`)とtopicは後位置(`昨日映画はすごく面白かった`)の両方対応。
- 検証: event 1116 assertions false 0、correction/count 0 false、crowding 20/20+7/7、realworld無退行。

## 2026-12-12 #454: 予定ね emphasis + weekday-referring cancel(`土曜日は無理になった`)

- 実使用probe: 計画会話の中核flowが通った。`じゃあ来週の土曜日に買い物に行く予定ね`の`予定ね`trailingがwriteをkillしていた(よね confirmationとは別物)。`あ、ごめん、土曜日は無理になった`は3層: leading interjection(あ、ごめん)、無理になったcancel form、そして最深部——bare曜日cancelはdiscourse参照(話題の土曜=12/19)だがbare解決は直近土曜(12/12)を指す。weekday fallback設計: 解決dateに候補無し時、同曜日のfuture eventをexactly-one-group gate付きでcancel。
- negative/残件: bare `無理になった`(topic無し)は未対応。weekday fallbackは複数の土曜planがあるとambiguous拒否(安全側)。`いいよ、行こう`のvolitional acceptanceはdiscourse級でdefer。`すごく楽しかった`のintensifier付きadj state未対応。
- 検証: event 1116 assertions false 0、correction/count 0 false、crowding 20/20+7/7、weekmonth/absolute/relative/realworld/reliability無退行。e2e計画flow完走(write→weekday cancel→喪失確認)。

## 2026-12-12 #453: present-tense symptom(`頭が痛い`)

- 現在形symptom(`頭が痛い`/`頭痛がする`/`咳が出る`)をimplicit今日解決で受理——bare daypartと同じ設計。past time+present tenseは不整合としてreject、futureも拒否。健康logは実使用の頻出領域。
- 検証: event 1116 assertions false 0、correction/count 0 false、crowding 20/20+7/7、realworld無退行。

## 2026-12-12 #452: 変更 postponement同義語+range-dated event延期+topic plan query

- 実使用probe発見3件: (1) `明後日に変更になった`——延期と同義だが未対応、(2) range-dated event(`来週健康診断がある`)はdate metadataが無くpostponement対象から完全に漏れていた(延期formすら効かない deeper bug)、(3) `健康診断の予定は？`topic plan queryがlying的にunknownを返していた(経験queryは既にfuture eventを返すのに接続されていなかった)。
- 修正: 変更系動詞をpostponement regexに追加、postponable判定をdate metadata無し時にfuture time prefix fallbackへ拡張、pipeline/canonicalize両方に`Xの予定`→topic経験query rewrite追加(time-word形式`明日の予定`は除外)。
- 検証: event 1116 assertions false 0(postpone e2e regression test含む)、correction/count 0 false、crowding 20/20+7/7、weekmonth/realworld/reliability無退行。

## 2026-12-12 #451: casual progressive contraction + suru progressive

- `寝てた`/`飲んでた` casual contraction: enumerate lexiconのていた形からい-drop variantを機械生成(global normalizationは`立てた`系stem corruption riskのため不採用)。suru progressive `ゲームしてた`/`勉強していた`をframe追加——日常報告の頻出形。future time reject、plain past `した`と`してた`は区別維持。
- 検証: event 1113 assertions false 0、correction/count 0 false、crowding 20/20+7/7、weekmonth/realworld無退行。

## 2026-12-12 #450: future availability state(`明日は忙しい`)+だよ emphasis

- `明日は忙しい`/`明日暇だ`: future time + present adjはfuture availability stateとして受理(present timelessは従来通りreject)。availability報告は計画会話の中核。`休みだよ`等のだ終わり+よ emphasis strip追加(ねはconfirmation-seekingで危険なので対象外)。
- 残件: `忙しいよ`のadj直後よ、`買ったよ`のた後よは未strip(frame側が許容するものは動く)。`Xが痛い`present symptom、`してた`casual progressiveは未対応。
- 検証: event 1113 assertions false 0、correction/count 0 false、crowding 20/20+7/7、weekmonth/realworld無退行。

## 2026-12-12 #449: clock time on object events + じゃあ interjection

- 実使用probe発見: `じゃあ明日午後2時に映画を見る予定`がparseされない——計画会話の中核表現。3層の問題: (1) pre-object clockは`会議を9時にした`のreschedule読み保護で全面rejectされていた、(2) `明日午後2時`がdelimiterless daypart ambiguity判定に誤命中、(3) existence frame(`明日14時に会議がある`)がclockをtopicに融合。
- 設計: pre-object clockはambiguousでないのでadjunctとして受理、canonical surfaceではclockをpre-object保持(post-object再配置はreschedule読みと衝突しrecall時にユーザーをmisleadingする)。existenceはclock slot追加。bare clock(`午後2時に`始まり)はbare daypart同様`今日`へexpand。`じゃあ`interjection strip追加。
- negative/残件: wo-drop+clock(`昨日9時にコーヒー飲んだ`)は未対応でrejectのまま。`明日午後に`のbare daypartは従来通りdrop(既知の情報loss)。
- 検証: event 1113 assertions false 0(clock spec 3件更新)、correction/count 0 false、crowding 20/20+7/7、weekmonth pass。e2e `じゃあ明日午後2時に映画を見る予定`→write→plan queryでclock付きsurface recall確認。途中heredoc escaping事故(\1制御バイト化)再発——patch file必須の教訓再確認。

## 2026-12-12 #448: 週末range postponement(`来週末に延期になった`)

- weekend compound(`来週末`等)をSat+Sun pairへ解決してpostponement可能に。global time_target_dates変更はcount-correctionがrangeのdate-empty semanticsに依存していたため3件regression——postponement局所helper(weekend_range_dates)にscope縮小で解消。
- redates先が週末rangeの場合は両日のdate metadataを登録。e2e: `来週の金曜日に会議がある`→`来週末に延期になった`で週末queryヒット・元日付喪失を確認。
- 検証: event 1111 assertions false 0、correction/count 0 false、weekmonth pass。教訓: range resolutionはglobal導入できず consumerごとにopt-inが必要(#447 negative resultの発展として正直に記録)。

## 2026-12-12 #447: bare objectless verb cancel(`やっぱり読まない`)

- 実使用probe発見: `明日本を読む`→`やっぱり読まない`がfallback。intransitive activity reading(`読まない`=読書activity cancel)がobject verbをshadowし、topic`本`の下に候補が無くsilent miss。解決: bare stem resolutionをhelper化し、intransitive topic-pathで候補0件かつprefix/decision存在時にfallback——object-event readingにexactly-one-group gate付きで倒れる。movement以外のobject verb(見/読/食べ/飲/買/書/聞)をstem mapに追加。
- 検証: event 1111 assertions false 0、correction/count/crowding 20/20+7/7/realworld全exact/weekmonth/absolute/relative無退行。e2e cancel flow動作確認。
- negative/deferred: `来週末に延期になった`はweekend compoundがdate解決不能(range)でpostponement不可——週末rangeのdate設計が必要でdefer。

## 2026-12-12 #446: prod e2e再測定(width256 default + #434-445適用後)

- pikachu cold 137ms/warm 6ms、wiki cold 21-35ms、fact write 8ms、fact query 16ms、event write 12ms、event query 19ms、unknown 4ms。width256化と全query-path拡張後もCPU実用域を維持——parser coverage拡大はlatencyに影響していない(#430の2倍問題は再現せず、あれは測定時の一時的要因だった可能性)。
- 応答品質: fact retrieval/event retrieval/unknown honesty全て正しい。

## 2026-12-11 #445: adjacency-gated discourse inheritance(amnesia修正) + 経験listing

- probeでcriticalなamnesia発見: `昨日何した？`→`映画を見た`でbare writeはtimeless parseが先に成功しtime無しで格納——後の`昨日何した？`が`覚えていません`と応答(厳密にはly­ingではないがユーザーからは記憶喪失)。discourse_inherited_timeをbare入力にも拡張。
- ただし無制限bindingはstale frameの誤captureを起こす(event suite 2件のexact-surface退行で検出)。設計解決: **frame adjacency**——frame設定queryが直前のuser message chain内にある時のみbind。chainはwrite継続で延長(`映画を見た`→`買い物もした`の列挙flow)、非write messageで切断。connective-led(`そして`)は自己完結なのでungated。
- `Xの経験を全部教えて`listing formも追加(past-directed)。
- 検証: event 1111 assertions false 0(discourse testはadjacent flag込みに更新)、correction/count/crowding 20/20+7/7/realworld全exact/weekmonth/absolute/relative/reliability無退行。e2e: bare過去write 2件が両方bind・retrieval成功。

## 2026-12-11 #444: discourse bare-answer binding + additive-mo future plan

- 実使用会話probe最大のgap: `明日何する？`→`買い物に行く`(connective無しbare回答)がdiscourse frameにbindされずfallback。parse_event_write_discourseをbare入力にも拡張——frameが無ければcandidates空で無変化なので安全。`あと`/`それと`をadditive connectiveに追加。
- `明日映画も見る`のadditive object もがfuture plan非対応だったのを修正——EVENT_FUTURE_WRITE_REのobject particleを`[をも]`へ拡張し、past mo-pathと同じguard群(も-ending noun `もも`、particle-ending fragment、adverbial time も)を適用。canonically をで格納。
- DISCOURSE_LAST_TIME_WORDをempty time queryでも設定——空frameこそplan入力が始まる場面。trade-off: empty frame後の`他には？`がfallthroughせず`他にはありません`と答えるがtruthfulなので許容。
- 検証: event 1111 assertions false 0(regression test追加: mofuture/discourse_bare)、correction/count/crowding/realworld/weekmonth/reliability/absolute/relative全無退行。e2e会話flow確認: bare回答2件がplan listingに正しく出る。

## 2026-12-11 #443: って-category-noun query(`ピカチュウってどんなポケモン？`)

- #439の`はどんな<noun>？`のって-variant不足を実使用probeで発見し追加。event 1109 assertions false 0、realworld/reliability無退行。
- 同probeで確認: attribute fallback(`ピカチュウの進化系は？`)はbase factでtruthful応答——relational composition(進化関係の推移的結合)は範囲外として正しく動作。

## 2026-12-11 #442: compound aspect分割(`かわいくて頭がいい`)

- compound writeが全体1aspectとして格納されverification(`猫はかわいい？`)がmissするcorruption修正。`くて`(i-adj continuative、verbは使わないので安全)はstem+いへ復元し分割、`し`も分割。
- 初回実装で`おいしい`が`おい`に破壊される退行をevent suite検出——語内の`し`は後続が`い`(しい語尾)、chain`し`は新規内容に続くので`(?=[^い])`lookaheadで区別。battery駆動開発が機能した事例。
- 検証: event 1109 assertions false 0、realworld/reliability/correction無退行(他suiteは直前batteryでpass、split非依存)。

## 2026-12-11 #441: forget command + 全部/もっと teaching variants

- `Xのこと忘れて`/`Xについて忘れて`でknowledge_index削除——Mem0のDELETE操作に相当し、fact操作set(ADD/UPDATE/DELETE/verify/list)が揃った。`を忘れて`形は意図的に非対応: `宿題を忘れて`はevent文(ユーザーが忘れた)であってmemory操作ではない。未知keyは`もともと覚えていません`でtruthful。memory_state自体はappend-onlyで残るが、retrievalはknowledge_index駆動なので実効的に忘れる(制約は正直に記録)。
- `について全部/もっと教えて`バリアント追加(garbage topic `猫について全部`の修正)。
- 検証: event 1109 assertions false 0、correction/count/crowding/realworld/weekmonth/reliability/absolute/relative全無退行。

## 2026-12-11 #440: fact verification yes/no questions(`猫はかわいい？`)

- memory操作の core missing piece: assertしたfactの検証質問が全てfallbackだった。exact aspect match→`はい、そうです。`、key既知でaspect無し→`いいえ。Xは<aspects>です。`(memoryについてtruthful)、key未知→通常honest unknownへfallthrough。
- 設計上の注意2点: (1)interrogative語(何/どこ/いつ等)を含むvalueはverificationから除外——`猫は何を食べた？`が`いいえ`と誤答するのを防ぐ。(2)`not qm`ゲートは不適切だった——bare`？` alternativeが`猫ってかわいい？`をgarbage topicとして先に吞むため、fvを無条件計算に変更(fv regexは`は?`直前にvalue必須なので`ルギアは？`等の真のretrieval queryはmatchしない)。
- 検証: event 1109 assertions false 0、correction/count/crowding/realworld/weekmonth/reliability/absolute/relative全無退行。

## 2026-12-11 #439: i-adjective negative retraction + どんな<noun> query

- 実使用probeで発見: `いや、猫はかわいくない`がunhandledだった。FACT_RETRACTION_REに`くない/くありません`を追加——surfaceはstem+くない、aspectはstem+いに変換。conservative設計は不変(aspect未格納ならfireしない)。
- `猫はどんな動物？`(category-noun interrogative)をquery対応。`はどんな[^は？]{1,10}？`を追加、`はどんなもの？`/bare`はどんな？`は既存alternativeが先にmatchするのでshadow無し。
- 検証: event 1109 assertions false 0、correction/count/crowding/realworld/weekmonth/reliability全無退行。

## 2026-12-11 #438: on-demand Wikipedia topic ingestion(知識coverage拡張)

- ユーザー実使用で`猫のこと知ってる？`がhonest unknownだった直接の動機から。既存wiki corpus(2107記事)は固定sampleで猫/犬すら無い——coverageはcorpus依存のままでは拡張できない。
- `ingest_topic.py`: ja.wikipedia APIからintroをfetchし既存parse_article pipelineでfact化、memory+knowledgeへ書き込み。resolve先title(ネコ)と要求title(猫)の両方へindexするので`猫は？`/`ネコは？`どちらでも引ける。`狭義には`先頭modifierのstripも追加。
- 検証: ingest quality test pass、`猫のこと知ってる？`/`猫は？`がtruthful回答、未知topic(カピバラ)はhonest unknown維持。event suite無退行は#436 batteryで確認済み(このchangeはmemory_server非依存のingest側のみ)。
- 使い方: `python ingest_topic.py 猫 犬` でサーバーの知識に追加可能。運用側で任意topicを拡張できる。

## 2026-12-11 #436: attribute query(`ルギアのタイプは？`)のgrounded回答

- compound key(`XのY`)がknowledge indexに無い時、base topic(`X`)のaspectsで直接回答を合成。key remap方式はchain replayとdesyncしてgarbageを生成したが(#435 negative)、reply合成方式はmemory経路を経ないため安全。base keyも無ければ従来通りhonest unknown。
- ユーザー実使用のscreenshot発見からの修正。検証: event 1109 assertions false 0、correction/count/crowding/realworld/weekmonth/reliability無退行。

## 2026-12-11 #437: 関連論文survey(ユーザーリクエスト)

- **MemLoRA (arXiv 2512.04763, 2025-12)**: 最も関連。memory operation(knowledge extraction, update ADD/UPDATE/DELETE, memory-augmented generation)をsmall LoRA adapterへ蒸留し、SLMがon-deviceでmemory操作可能に。LoCoMo benchで10倍大きいbaselineを上回る。cpu-llmのparser distillation frontier(Issue #5/#6方向)の具体的先行事例——regex parserでやっている抽出/更新判定を蒸留adapter化する方法論が確立済み。Mem0のADD/UPDATE/DELETE構造はcpu-llmのfact replacement/retraction設計と同型で、方向の正当性を裏付け。
- **LightMem (arXiv 2604.07798)**: SLM駆動の軽量agent memory。STM/MTM/LTMの3層とonline/offline consolidation分離。cpu-llmのexperience index consolidationと同じ問題意識。fixed retrieval budgetの発想は参考。
- **Edge Deployment of SLMs (arXiv 2511.22334)**: CPU/GPU/NPU backend比較。cpu-llm(3.5M)にはほぼ無関係だがCPU推論の計量手法は参考。
- **BitNet.cpp**: ternary LUT推論6.25x高速化。cpu-llmスケールでは転送よりpython loop支配なので不適合(過去評価と同じ結論)。
- 結論: **MemLoRAが次の学習frontier(parser distillation)の方法論として最有力**。データscalingに入る際にmemory操作の蒸留データ生成手順として採用検討。

## 2026-12-11 #435: Expert Tiering論文評価(arXiv 2612.15161) — 直接適用なし、設計思想のみ一致

- ユーザーリクエストで評価。内容: 188GB Qwen MoEを128GBワークステーションで動かすexpert tiering(専門家重みをDRAM/SSDへtierし、routing予測で先読みstream、single-copy tier)。
- 判定: **現cpu-llmへ直接適用するものは無い**。対象は188GB級MoE、cpu-llmは3.5M/14MBでメモリ階層問題自体が存在しない。量子化+offload系の研究はcpu-llmのスケールでは常に不適合(#298 OneCompressionと同じ結論)。
- 概念的一致のみ: 「重みを全部載せず必要時に外部から引く」思想はcpu-llmの「知識は重みではなく外部memory」と同じ方向。routing localityでexpert cacheが効く=経験indexの参照局所性と同型。将来ユーザーが大きめbase modelをCPU運用したくなった時の選択肢として記録。
- negative resultとして記録: attribute query fallback(`ルギアのタイプは？`→base keyへのfallback)はgarbage応答を生成し不採用。memory textとchain replayがquery surfaceで整合する設計のため、key remapはdesyncを起こす。honest unknownの方がgarbageより上位と再確認。

## 2026-12-11 #434: bare noun-phrase fact request(`ルギアの図鑑説明`)

- ユーザー実使用報告から: 512版の挙動は#389の結論通り変わらず(容量=需要先行、flunency=data-boundを再確認)。screenshot内で唯一の実用gapだった`ルギアの図鑑説明`(疑問符なしnoun phrase)をfact queryとして認識——retrievalはgroundedなので誤認してもfabricateしない。
- 検証: event suite 1109 assertions false 0、correction 221/221、reliability pass。

## 2026-12-11 #433: whitespace collapse+えーと interjection

- 内部空白(半角/全角)は日本語入力で意味を持たないのに全frameを阻害していた——normalizeでcollapse。`えーと、`interjection追加。
- 検証: event suite 1109 assertions false 0、correction 221/221無退行。

## 2026-12-11 #432: 祝日copula+state yes/no query

- copula lexiconに祝日/祭日/振替休日/休日追加。`来週の月曜日は休み？`/`祝日？`のstate yes/no query対応——topic retrievalでstate surface(date入り)が返る。`休み？`に対し`祝日`memoryを持っていても推論しない(semantic inference外、truthfulなliteral回答)。
- 検証: event suite 1109 assertions false 0、correction 221/221無退行。

## 2026-12-11 #431: `何する予定？` query+agreement noise

- `明日は何する予定？`(何する+予定 shape)対応。agreement noise追加: そうだよ/そうだね/ほんと/本当/たしかに。
- 検証: event suite 1109 assertions false 0、correction 221/221無退行。

## 2026-12-11 #430: prod e2e latency再測定(#318比較)

`probe_production_e2e.py`再測定(2 trial一致):

- pikachu cold query: **188-191ms**(#318時点87-91msから約2倍)
- pikachu warm: 8ms、wiki cold: 25-51ms、fact write: 11-12ms
- event write: **19-20ms**(同9msから約2倍)、event query: 28-29ms、unknown: 5ms

正直な評価: 当初「parser coverage深化のregex cost」と推測したが、**profileで否定された**——parse_event_writeは0.6ms/write、write_experience_eventは0.9msで、どちらもe2e 20msの説明にならない。costはe2e pipelineの他部分(response生成/永続化/reconsolidation/HTTP)か、共有VMの負荷varianceの可能性が高い。#318との差分の帰属は**未解決**と正直に記録する。全てCPU実用域(worstでも200ms未満)なのは変わらない。

結論: 実用判定は維持(CPUで問題なく使える)。latency計測は定期実施の価値あり。

## 2026-12-11 #429: `しないと` obligation+`今度の日曜日`

- `洗濯しないと`/`買わないと`/`ないといけない` obligation対応(なきゃ frameと同shape)。`洗濯し` stem追加。
- `今度の(X)曜日`対応——fixed week offsetではなくdirection-aware bare weekday解決(未来=次回/過去=直近)。未対応時は`映画を今度の日曜日に見た`の語順破壊surfaceが生成されるcorruptionだったのも解消。
- 検証: event suite 1109 assertions false 0、correction 221/221無退行。

## 2026-12-11 #428: evaluation query `映画はどうだった？`+の-topic bleed修正

- evaluation loopが閉じた: `映画は面白かった`のwriteがあれば`映画はどうだった？`でtruthfulに返る。queryはtopic解決のみで、最新event(評価自体を含む)がそのまま答えになる設計。`どうでしたか`形も。
- `昨日の映画は面白かった`でtopicが`の映画`にbleedするcorruption修正(leadingの strip)。
- 検証: event suite 1109 assertions false 0、correction 221/221無退行。

## 2026-12-11 #427: cessation cancel `行くのやめた`(を-drop)

- `買い物に行くのやめた`のを-drop cessation cancel対応。particle-less二重casual(`買い物行くのやめた`)はgreedy topicがtrailingにを吞みcanonical particle-ful formを破壊するため**不採用**(revert)——atomic negativeとして記録。
- 検証: event suite 1109 assertions false 0、correction 221/221無退行。

## 2026-12-11 #426: existence frame week-compound修正+daypart write探索(negative)

- **実bug修正**: `先週の金曜日に飲み会があった`がrejectされていた——`is_future_write_time`がcanonical absoluteをfuture=True year inferenceで再解決し、先週compoundを**未来にbump**してmisclassify(存在frameのpast/future整合checkがfalse拒否)。explicit-past marker(先週/先月/去年等)をshort-circuit。bare曜日はfuture=True inferenceがdirection決定のcircular dependency回避に必須と判明し維持——`土曜日に行く`の分類が空転する所まで検証で確認。
- **negative result**: date word+daypart(`昨日の夜映画を見た`)のwrite対応は**不採用**。EVENT_TIME_PATTERNへoptional daypartを入れると`夜ご飯`(meal frame)と`夜空`が衝突し5件regression——`夜`が時間語かlexical compoundの一部かは形態素解析なしに分離不能。delimiter付き(`昨日の夜に`)だけ救おうとしても同じ衝突が起きる。既存reject specが正しい設計だったと再確認しrevert。
- 教訓: time classificationのyear inferenceは双方向に罠があり、canonical化済みabsoluteの再解決は原則危険。direction-aware resolutionとyear inferenceの依存関係はresearch-log記載通り。
- 検証: event suite 1109 assertions false 0、correction 221/221、count 124/124無退行。

## 2026-12-11 #425: `来週の予定を全部教えて`+`会議は中止になった`

- time-qualified plan listingに`全部`対応。`会議は中止になった`のは-topic cancel対応(existence frame含む、exactly-one-candidate gate)。
- 検証: event suite 1109 assertions false 0、correction 221/221、count 124/124無退行。

## 2026-12-11 #424: postponement(`明後日に延期になった`)+redate year bug修正

- **延期対応**: `明後日に延期になった`/`検診は来週の水曜日に延期になった`でfuture planをredate。exactly-one-candidate gate、day-resolvable新日付のみ(`来週に`単独はrangeなのでreject)。`それは`anaphoraもtopic扱い。existence frame(`検診がある`)はevent_is_futureがFalseを返すため、postponable判定はstored date>=todayで統一。
- **実bug修正**: redate consumerが`time_target_date(new_time)`をdirection無しで再計算し、bare absolute `12月16日`のyear推論が**2025年(去年)に着地**していた——未来planのredateが過去日付 metadataを立てるlying-class bug。future eventのredateはfuture=Trueで再解決。既存のpast correction redatesは相対time wordなので影響なし(無退行確認済み)。
- ack配線: parse_postponementをfallback/ack_intent判定に追加(mutation成功なのにfallback応答していた)。
- 検証: event suite 1109 assertions false 0、correction 221/221、count correction 124/124無退行。

## 2026-12-11 #423: bare/topic-less movement cancel(`やっぱり行かない`)

- `やっぱり行かない`(topic無し)と`やっぱりキャンプ行かない`(time無しtopic有り)のcancel対応。correction/decision prefix(`やっぱり`/`いや`等)をcancel intent signalとしてnegativeをpromote——bare否定がpresent-state陳述と区別できない問題はprefixで解決、exactly-one-future-candidate gateは維持。topic無しは全future planをverb stemで走査して一意のときのみ。
- 検証: event suite 1109 assertions false 0、correction 221/221、count correction 124/124無退行。

## 2026-12-11 #422: bare weekday `の予定` query(`土曜の予定は？`)

- bare曜日+`の予定/用事/出来事`をtime wordとして認識(は suffix付与)。write/query両方がdirection-aware解決で同一dateを指すのでround-tripする。bare曜日はnext occurrence(=直近土曜)を指すので`来週の土曜`planは`来週`まで明示しないと引けない——documented設計通り。
- 検証: event suite 1109 assertions false 0、correction 221/221無退行。

## 2026-12-11 #421: noise ritual優先順位修正

- `大丈夫？`がfact-query fallback(`大丈夫についてはまだ知りません`)に負けていた——noise checkが query_key branchの後にあったordering問題。noise ritualはexact full-input matchでfact keyと衝突しないので先へhoist。
- 検証: event suite 1109 assertions false 0、correction 221/221無退行。

## 2026-12-11 #420: time-prefixed yes/no query(`昨日映画は見た？`)

- time lead stripでplain experience queryへ解決——回答surfaceはdateを持つのでtruthful(adjunct queryと同じtradeoff、documented)。
- 検証: event suite 1109 assertions false 0、correction 221/221無退行。

## 2026-12-11 #419: interrogative write contamination guard(critical)

- **critical pollution修正**: `昨日映画を何回見たの`が**質問のままmemoryにwrite**され(「はい。」ack)、`昨日何を食べた`がtopic`何`で記憶されていた——後続queryが`映画を何回見た`というgarbage eventを返すcascade污染。疑問詞を含むwriteはmisheard questionとしてreject(何を/何が/何回/いつ/どこ/誰等)。`何か`(indefinite)と`いつもの`(lexicalized)は通す。
- query-shape probeが依然として最重要の実bug発見源であることを再確認。
- 検証: event suite **1109 assertions false 0**(新規1件)、correction 221/221無退行。

## 2026-12-11 #418: `昨日のこと覚えてる？`lying修正 + か-ending question inference

- **lying修正**: `昨日のこと覚えてる？`が`昨日`をtopicとするexperience queryにmisrouteされ、既存memoryに「覚えていません」と答えていた——時間listing queryとして対応。query-shape scanで発見。
- `昨日何をしましたか`(か-ending、？無し)が落ちていた——か-endingはほぼ確実にquestionなので？を補う。polite formは実利用で頻出。
- 検証: event suite 1108 assertions false 0、correction 221/221無退行。

## 2026-12-11 #417: ni-drop movement(`コンビニ行った`)対応

- casual ni-drop movement——wo-dropと同じregister。`昨日コンビニ行った`→canonical`昨日コンビニに行った`でretrieval uniform。`初詣行った`も通る。movement frame(に/へ有り)は引き続き優先、bare`行った`はintransitiveのまま。timeless futureは他frameと同じくreject。
- seasonal scan 22項目中gap僅か1件でcoverage programはほぼ収束と判断できる。badarch checkpoint削除(cleanup)。
- 検証: event suite **1108 assertions false 0**(新規1件)、correction 221/221無退行。

## 2026-12-11 #416: social noise大幅拡充

- smalltalk scanで16/32がhonest fallbackに落ちていた——`おつかれ`(ひらがなvariant)/`お疲れ様でした`/`すみません`/`ごめんね`/`了解`/`はじめまして`/`おやすみ`/`じゃあね`等の挨拶ritual variantsをnoise応答へ。memoryを持たないritualに「答えられません」は不自然。
- `眠い`/`お腹すいた`はpresent-state designのdeferred対象なので意図的にfallbackのまま。`一人で見た`系は既に正しくparseすることを確認。
- 検証: event suite 1107 assertions false 0無退行。

## 2026-12-11 #415: queryの-form + timeless adj state + full battery確認

- `今週の予定ある？`のの-form plan existence query——最も自然な形が抜けていた。
- timeless bare adj state(`嬉しかった`/`楽しかった`)を#410と同じundated semanticsで受け入れ——日報で頻出。lexiconは小さくpositive-onlyなのでambiguity risk限定。
- **full battery再確認**(core path変更累積の保険): crowding 20/20+7/7 exact、count correction 115/115、weekmonth/relative/absolute/reliability全pass、realworld 82/82。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #414: `出かけた` movement対応

- `散歩に出かけた`/`買い物に出かけた`——出かける familyをmovement lexiconへ(日常で非常に頻出)。household scan 30項目でgapは僅か2件まで縮小。coverage long-tailはほぼ収束しつつある。
- 残: `家にいた`(presence/stay、設計級)、bare `出かける`destination-less future(marginal)。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #413: social event lexicon batch

- `親戚が来た`(visitor arrival、が-markedでmovement衝突なし)、`子供と遊んだ`(companion lexiconに子供/子ども)、`謝った`、`上司に謝られた`/`感謝された`/`怒鳴られた`(passive)。social scan 30項目中7件gapをほぼ解消。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #412: attend-movement `会議に出た`対応

- movement verb lexiconに`出た/出る`系追加——`会議に出た`/`授業に出た`/`明日会議に出る`の出席動詞(仕事・学校talkで非常に頻出)。が-symptom `咳が出た`とはparticleが違うので衝突なし。
- scan残gap: `締め切りに間に合った`idiom、`異動になった`state-change(設計級)。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #411: destination-less/transport `行った`対応

- `電車で行った`/`自転車で行った`——movement frameはに/へ destination必須なので落ちていた。intransitive lexiconに`行った`追加で`タクシーで帰った`と同じで-adjunct機構に乗る。destination有りは引き続きmovement frame優先(topic=駅)。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #410: timeless episodic symptom/passive対応

- `頭痛がした`/`雨に濡れた`/`電車が遅れた`/`パソコンが壊れた`のtimeless形——object frameは既にtimelessをundatedで受け入れているのにsymptom/passiveだけtime必須だった不整合を解消。同じundated semanticsで受け入れ。日報的な自然な報告はtimelessが多いので実用価値あり。
- destination entertainment(scan 32/32)は既にfull coverageだった。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #409: device trouble/ incoming call lexicon

- `パソコンが壊れた`/`wifiが切れた`/`アプリが落ちた`/`電話がかかってきた`をsymptom frame lexiconへ(が-subject必須なので汎用動詞でもoverreachは限定的)。corruption-scan 32/38 parse、残gapはこれでほぼ解消。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #408: 日常動詞lexicon batch(濡れた/乗り遅れた/咳が出た/こった/過ぎた)

- corruption-scan(48日常表現)でtimeless gapとlexicon gapを洗い出し。time prefix付きなら大半は通ることが分かり、純粋なlexicon gapだけbatch追加: passive系`雨に濡れた`/`バスに乗り遅れた`、symptom系`咳が出た`/`肩がこった`、excess漢字variant`食べ過ぎた`。
- 残るgap: `自転車で行った`のtransport手段、`歩いて帰った`のte-manner(deferred te-chainと同設計課題)、`残業になった`系。timeless形はframe依存で残る。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #407: bare `もう` adverb corruption修正

- `もう食べた`が`もうを食べた`というbroken surfaceにcorruptされていた——bare `もう`がlead adverb lexiconになくobjectless frameが変に拾った。`やっと`等と同じdrop-classに追加。negative scope側(`もう食べなかった`=もう〜ないの意)is unsupported modifierとして未対応メモ。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #406: counted existence + んだね + noise拡充

- `会議が3つもあった`のcounted existence対応(counterはverbatim surfaceの一部)。
- `行くんだね`/`行くんだよ`のんだ+終助詞strip。`んだよね`はよね confirmation-seeking reject specが上位で発火するので従来通りreject——`行ったよね`は尋ねであり記憶するとfalse memoryになる設計は正しい。
- noise応答に`大丈夫？`/`よかった`追加。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #405: weekday+daypart compound(`土曜の夜に`)対応

- `土曜の夜に映画を見る`/`日曜の朝に出発する`をdirection-aware解決——daypartはintra-day modifierとして落とし、曜日dateに解決(#400の機構に乗る)。過去は直近、未来は次回で正しい。
- 検証: event suite 1107 assertions false 0、correction 221/221無退行。

## 2026-12-11 #404: bare time-only query`日曜は？` + query direction threading

- `日曜は？`/`明日は？`のbare time-only query対応(weekdayはparticleを食うので別regex)。
- **lying-adjacent修正**: future queryの曜日が**後方向(past)にresolve**されて既存planに「覚えていません」と答えていた——canonical_time_wordがdirectionを落としていた。`_events_for_time`/`time_target_date`/query pipeline2箇所にfuture paramを通した。retrievalのcore pathなのでrealworld含む広めのbatteryで検証。
- 検証: event suite **1107 assertions false 0**(新規1件)、correction 221/221、realworld 82/82 exact無退行。

## 2026-12-11 #403: topic-shift interjection(`ところで`/`ちなみに`)対応

- **corruption修正**: `ところで昨日映画を見た`が`昨日映画をところで見た`というinterjection混入surfaceにcorruptされていた。strip listに`ところで`/`ちなみに`/`そういえば`を追加(fact path含む)。
- query pathでもleading interjectionをstrip——`ところで土曜に何か予定ある？`が通る。topic-shift markerは実対話で非常に頻出。
- 検証: event suite 1106 assertions false 0、correction 221/221無退行。

## 2026-12-11 #402: bare曜日のは-topic + 短縮形対応

- `日曜日は実家に帰る`のは-topic bare曜日と、`日曜は`/`土曜に`の短縮形(終わりの日を落とす話し言葉)を#400のdirection-aware解決に乗せた。未来=次回/過去=直近で正しく解決。
- 検証: event suite 1106 assertions false 0、correction 221/221無退行。

## 2026-12-11 #401: bare週末のdirection-aware解決

- `週末に映画を見た`が`映画を週末に見た`という**語順破壊surface**にcorruptされていた実bugを修正——bare週末はEVENT_TIME_PATTERNに無く、に-adjunctとして変な経路で拾われていた。
- 書き込み・query両方でleading bare週末をdirection解決: future→今週末、past→先週末(土日当日は今週末)。`週末の予定は？`queryも通る。
- delimiter-less `週末何した`はcompound ambiguityで未対応のまま(既存設計どおり)。
- 検証: event suite 1106 assertions false 0、correction 221/221、weekmonth全true無退行。

## 2026-12-11 #400: bare曜日のdirection-aware解決(未来=次回/過去=直近)

- **実bug修正**: 旧reject guardは`る/ます/予定/つもり`終わりだけ捕捉し、`行く`のく終わりfuture動詞をすり抜けさせていた——`土曜日に買い物に行く`が**直前の土曜(過去)にmisdate**されて記憶されるlying-class bugだった。
- 設計変更: bare曜日+futureをrejectする代わりに方向解決——futureは次回 occurrence(当日含む)、pastは直近。`土曜日に映画を見る`→12/12、`土曜日に映画を見た`→12/5。日本語のbare曜日は実際にはこの意味でほぼ一意なので、rejectは過剰保守だった。
- week_compound_iso_date/week_compound_date/canonical_time_wordにfuture paramを通し、5つのfuture構築site(copula/intransitive_future/suru_future/future_match/movement future)だけfuture=True。past frameとquery経路はdefault後方向のまま。
- 旧spec`bare_wkday_future_rejected`は意図的なspec変更で`bare_wkday_future_resolved`へ更新。
- 検証: event suite **1106 assertions false 0**、correction 221/221無退行。

## 2026-12-11 #399: ちゃった/んじゃった contraction + social noise拡充

- `疲れちゃった`/`昨日ケーキ食べちゃった`/`飲んじゃった`のちゃった contractionをplain pastへ正規化——casual talkで非常に頻出。regret nuanceはday-level memoryでは無意味なので落とす。
- noise応答に`いいね`/`ただいま`/`行ってきます`/`頑張って`等の挨拶ritualを追加——honest fallbackに落ちていたのは不自然。
- 未対応メモ: `ちょっとコンビニ行ってくる`の目的語付きdeparture announcement(state追跡は設計級deferred)、`夕方に歩いて帰った`のte-manner adjunct。
- 検証: event suite **1105 assertions false 0**(新規2件)、correction 221/221無退行。

## 2026-12-11 #398: 午前/午後/午前中daypart対応(から消費はrevert)

- `午前中は仕事だった`/`午後は映画を見る`のは-marked meridiem daypartを今日へ解決(daypart stripは午前/午後を既に認識していた——prepend listだけがgapだった)。
- **regression経緯**: `午後から会議がある`を通そうとしてstripの`から`消費を追加したら4件退行——`朝から映画を見た`のtemporal-source reject spec(`から`はduration-STARTでday解決すると主張を偽る)とcomma lookaheadの破壊。**から消費はrevertしspec通りrejectのまま**。 reject specは設計の仕様書という教訓を再確認。
- 検証: event suite **1103 assertions false 0**、correction 221/221無退行。

## 2026-12-11 #397: desire/nakya cancellation対応

- `やっぱり沖縄行きたくない`/`やっぱり牛乳いらない`でpending wish/obligationを削除——撤回後も記憶が残るlying-adjacent gapを解消。exactly-one-candidate ruleで保守的に。
- 検証: correction **221 assertions false 0**(新規2件)、event 1103/1103無退行。

## 2026-12-11 #396: timeless obligation/planのupcoming listing修正

- `牛乳買わなきゃ`(timeless)がplan listingに出ない不整合を修正——undated future eventはcompletion evidenceが存在しない以上pending扱いが正直(completion machinery自体が無い)。range/date無しfutureをupcomingに含める。
- 検証: event suite **1103 assertions false 0**、correction 219/219無退行。
- 残gap(probe確認済み): desire/nakyaのcancellation(`やっぱり沖縄行きたくない`/`やっぱり牛乳いらない`)——撤回後も記憶が残るlying-adjacent gap。

## 2026-12-11 #395: memory_dim128は現行scaleで中立(正直なnegative)

- memory_dim 64→128の探索学習(chain from width256、1500iter、transplantがck/cv projectionも正しく拡張することを確認)——結果は**benchmark完全無退行だが利益も測れない**: scaling 49/49・crowding 20/20+7/7・realworld 82/82全てmemdim64と同じ。artifactは`checkpoints/japanese_memdim128_width256_doc1500_seed1337.pt`に保存。
- **scaling探索の総括**: width(96→512)・memory_dim(64→128)いずれも現行benchmarkで容量増の利益が測れない——容量は全方向で需要に先行している。binding constraintはモデル容量ではなく**データ/coverage**(fluencyは依然data-bound、casual coverageはparser側で進行中)。これ以上の容量scalingはデータか語彙が育つまで意味を持たないという正直な結論。
- 副作用の確認: chain trainingはoutputを`japanese_instruction_seed1337.pt`へ上書きする——artifactは即座にrename保存してgit restoreしないと混ざる(今回正しく処理)。

## 2026-12-11 #394: casual speech深化(`行くんだ`/`今日さ、`)

- 非過去explanatory`行くんだ`/`見るんです`(のだ on dictionary forms、く/る語尾限定——`読んだ`等の過去形とは無衝突)
- time-word`さ`interjection(`今日さ、上司に怒られた`)——comma必須time anchored
- 実写probeの失敗分析から発見: `上司に怒られたんだ`は`さ`+`んだ`の二重で落ちていた
- 検証: event suite **1103 assertions false 0**、correction 219/219無退行
- 残件: `明日までに`deadline(time suffix semantics、`夜遅くまで`durationと区別が必要で見送り)、`まだ終わってない`status対話、`沖縄`bare answer anaphora(discourse級)

## 2026-12-11 #393: topic evaluation(`映画は面白かった`)対応

- enjoyment reportの最頻出form。`は`必須でself-state adj frameと区別、positive lexiconのみ(verb negative scope specsとは無関係——形容詞評価はpositive-past)。timelessも許容(object eventのtimeless designと同じ保守degradation)。
- retrievalは既存listing経路で動くことを確認(`昨日何かした？`/`映画の経験は？`両方に出る)——専用queryは不要と判断。
- 検証: event suite **1102 assertions false 0**、correction 219/219無退行。

## 2026-12-11 #392: `じゃあおやすみ`leading noise対応

- 挨拶/社交noiseのleading`じゃあ`/`それじゃ`/`じゃ`をstripしてlookup。remainderがnoise tableにある場合のみ適用なのでquery corruption無し。
- 検証: event suite **1102 assertions false 0**無退行。
- memory_dim128探索runはiter 500/1500通過中。

## 2026-12-11 #391: は-marked daypart(`昼はラーメン食べた`)対応

- `昼は`/`夜は`/`朝は`のは-marked daypartも今日へexpand(に-formと同じwrite/query不整合class)。`今日の昼は`はnormalizeが既に処理するためprependだけで通る。
- 検証: event suite **1102 assertions false 0**(desire/nakya test込み)無退行。
- 実写realistic probe所見: 挨拶(`ただいま`→`おかえりなさい`)・`そういえば来週の水曜日に検診だ`・なきゃは通る。残gap: `会議が3つもあった`counter+も、`お腹すいた`present state(設計級)、`カレーにする`decision、`じゃあ`leading noise。

## 2026-12-11 #390: desire(`映画見たい`)memory kind対応

- `沖縄行きたい`/`寿司食べたい`のdesire write/query対応——**planではなくwishなのでupcoming listingには入れず**、`やりたいことある？`/`したいこと教えて`の専用queryでlisting。surface verbatimでtruthful。masu-stemは列挙。
- 過去recall`見たっけ？`がdesire surfaceを拾わないことも確認(memoryはexperienceなしで嘘をつかない)。
- 検証: event suite **1100 assertions false 0**(nakya test込み)、correction 219/219無退行。desire regression test追加(次回runから1102件)。

## 2026-12-11 #389: width512-3000でlength-6退行解消+`なきゃ`obligation対応

- **scaling科学の進展**: width512を3000iterで学習し直したところ#380のlength-6退行(48/49)が**解消し49/49**。退行は容量/干渉の問題ではなくtransplant希釈+iter不足だったと確認。width512-3000はフルバッテリ無退行: event 1099/1099・correction 219/219・realworld 82/82・crowding 20/20+7/7・scaling 49/49(`checkpoints/japanese_width512_doc3000_seed1337.pt`として保存)。**width scalingはiter比例の学習コストで正しくconsolidateされる**——padded transplantはwidth方向の有効なscaling手法と確認。
- **採用判断**: width512-3000は基準充足だがデフォルトはwidth256のまま——現行vocab/copy構造では512の追加容量に測れる利益が無く、per-step latencyだけ増える。データ/語彙がスケールした時点で再評価。width256が sweet spot という正直な結論。
- `牛乳買わなきゃ`/`歯医者行かなきゃ`/`宿題しなきゃ`obligation対応——日常で最頻出のpending-task形式。negative stemは列挙、surface verbatim(obligationのままtruthful)、event_is_futureをなきゃ語尾へ拡張しupcoming listingで正しくretrieve。
- 検証: event suite 1099 assertions false 0、correction 219/219無退行(nakya regression test追加済み、次回runから1100件)。

## 2026-12-11 #388: `やっぱり明後日になった`reschedule announcement対応

- `やっぱり(time)になった`の予定変更announcement形式をdate-only correctionへ追加(`に変更`無しの自然形)。discourse上の直近future plan一意ruleでredate——`明日は何かある？`から消え`明後日`へ正しく移動。
- 検証: correction **219 assertions false 0**(新規1件)、event 1099/1099無退行。
- width512-3000iter学習が完了——#380のlength-6退行がtransplant希釈/iter不足由来か検証中。

## 2026-12-11 #387: timeless plan query拡張+再来週/再来月time word

- `予定を全部教えて`/`予定ある？`/`何か予定ある？`/`予定ありますか`でupcoming plan全件listing。
- **topic fusion bug修正**: bare `再来週`/`再来月`/`先々月`がEVENT_TIME_WORDSに無く`再来週映画を見た`がtopic`再来週映画`に融合していた(fusion bug class再発)。語彙追加+time_range/is_future_time_word/strictly-future整備で`再来週映画を見る予定`write対応、過去形+未来時のincoherent文は正しくreject。
- 検証: event suite **1099 assertions false 0**、weekmonth 27/27、correction 218/218無退行。
- 教訓: range語彙はwrite guard・range解決・未来判定の3箇所に分散していて片方だけだと不整合になる——今回3箇所同時に揃えた。

## 2026-12-11 #386: `週末まであと何日？`calendar arithmetic

- `Xまであと何日？`/`あと何日でX？`対応(週末/今週末/来週末/絶対日付)。memory access無しのpure計算なのでconstruction的にexact。負の日付(過去日)はNoneでfallback。
- 検証: event suite **1099 assertions false 0**無退行。

## 2026-12-11 #385: trailing `なあ`対応

- `疲れたなあ`/`見たなあ`の感叹尾がparseを阻害していたのをtrailing noiseへ追加。`疲れた`はtimeless designで既に保存されるためstripだけで通る。単独`な`は語内部衝突リスクで非対応のまま。
- 検証: event suite **1099 assertions false 0**、realworld無退行。

## 2026-12-11 #384: week-compound日付登録のlying修正

- **lying-class実bug修正**: `来週の火曜日に検診がある`がwrite受理されるのに`来週の火曜日は何かある？`で`12月15日の予定はまだ覚えていません`と嘘をついていた。原因は`event_write_date`がtime prefixをcanonicalizeせずweek compoundがdate登録されないこと+compound解決がmonth/day文字列経由で年を失いtense heuristicで2025へ巻かれる二重bug。compoundはISO日付を直接計算する`week_compound_iso_date`で正確に登録。
- 検証: event suite **1099 assertions false 0**、correction 218/218、weekmonth 27/27無退行。exact-date query(`12月15日は何かある？`)でも正しくretrieve。
- 残件: `父の職業は何？`のattribute-alias(職業≒会社員valueのkey不一致)はhonest fallbackで安全側、意味論級なので後回し。

## 2026-12-11 #383: `今日`の時制両義性の正しい処理+`風邪をひいた`語彙

- **実bug修正(自分が混入させたもの)**: `is_future_write_time`に今日を含めたところ`今日は雨だった`/`今日映画を見なかった`の過去形がrejectされる退行が発生——今日は時制両義(非過去動詞ならplan、過去動詞なら過去)なので、reject guardはstrictly-future(明日以降)のみを弾く`is_strictly_future_write_time`へ分離。accept gate(plan frame)は今日を受け入れるまま。
- `今日映画を見る`/`今日歯医者に行く`の当日plan対応——`今日の予定は？`で正しく一覧。
- `風邪をひいた`/`ピアノをひいた`+wo-drop `風邪ひいた`対応(ひく語彙追加)。
- 検証: event suite **1095 assertions false 0**(新規2件)、correction 218/218、count correction 124/124、weekmonth/crowding/realworld無退行。
- 教訓: 時制guardの意味論を変える変更は両方向(gateとguard)の caller を全数確認しないとshadowing退行を起こす——今回はprobeが即検出。

## 2026-12-11 #382: width256デフォルトcheckpoint採用+`にも`additive movement

- **width256を正式採用**: ユーザー基準「全ベンチマーク無退行+CPU実用性確認」を充足——event 1093/1093、correction 218/218、count correction全true、crowding 20/20+7/7、weekmonth全true、reliability ALL PASSED(全てwidth256実行)、realworld 82/82・memory scaling 49/49(#378実測済)。CPU latencyもwrite 9ms/query 24msで実用域(#378)。`evalenv.sh`とmemory_serverのデフォルトCHECKPOINTを`japanese_width256_doc1500_seed1337.pt`へ変更。width auto-detect(#373)でN_EMBD env不要のまま動作確認。
- `カラオケにも行った`/`母にも会った`のadditive `にも`対応——もはdiscourse級の付加標識でcanonical surfaceから落とすのが意味的に正しい。
- 今後の学習runはINIT_CHECKPOINTをwidth256へ更新すべき(documented recipeのchain ruleに従う)。
- 検証: event suite **1094 assertions false 0**(新規1件)、width256フルバッテリ無退行。
- 進行中: width512の3000iter学習(length-6退行がtransplant希釈由来かの検証、#380のroot cause probe)。

## 2026-12-11 #381: bare daypart write/query不整合の解消と`今日は在宅勤務`present day-state

- **write/query不整合の実bug**: `昼に散歩した`がwrite`はい`で受理されるのに`今日何した？`で引けない——canonical date無しで受理されるのはreject/resolveどちらにも劣る最悪の状態。bare daypart+にを`今日の`展開で解決(normalize前に適用——daypart stripが正しく走る必要がある)。`今日何した？`→`今日散歩した。`と正しく応答。
- `今日は在宅勤務`/`今日は出勤`present day-state対応——future copula frameを今日へ拡張(過去形は`だった`のcopula_stateが担当)。
- 検証: event suite **1093 assertions false 0**(新規2件)、correction 218/218、realworld/crowding/memory scaling/reliability無退行。
- 残件: `それから？`continuation(honest fallbackで許容)、`昨日の夜遅くまで残業だった`複合時間+state。

## 2026-12-11 #380: width512(13.06M params)scaling curve測定——sublinear cost剛性と初の微小retrieval退行

width256の成功を受けscaling curveを測定。同recipe(chain from v7、width transplant、1500iter)。

- **checkpoint**: `japanese_width512_doc1500_seed1337.pt`、**13.06M params(v7の22倍)、49.8MB**、final_loss 0.186(width256の0.040より高い——transplant random領域の希釈か)
- **latency scaling curve(CPU)**:
  | width | params | write | query |
  |---|---|---|---|
  | 96 | 0.59M | 6ms | 22ms |
  | 256 | 3.48M | 9ms | 24ms |
  | 512 | 13.06M | 14ms | 36ms |
  22倍のparamsでlatencyは1.6-2.3倍のみ——**sublinear**。chain replay/ONNX支配の設計ではparametric capacityはほぼ無料で、write encodingのみ線形に効く
- **benchmark**: realworld **82/82**完全parity。**memory scaling 48/49**——length-6 groupで1件落ち、width96/256の49/49から微小退行(**rerunで再現確認済み**——noiseではなく実退行)。retrieval correctnessは維持(`昨日映画を見た。`正答)
- 解釈: width256までは完全無料、width512で初めて微小なcostが見え始めた。実用採用はwidth256が現時点の最適点候補。width512は研究用artifactとして保持
- negative honest: freeform fluencyはwidth512でも改善せず——parametric fluencyの問題は容量ではなくデータ/学習信号の問題という#109/#110の結論を再確認

## 2026-12-11 #379: full-history実対話probeの修正群——topic-inclusive correction/clock query lying/itsudrop lying/movement cancel

full-history clientでの実対話probeで発見した実bug群を修正:

- **topic-inclusive date correction** `いや、映画は一昨日だった`——topic指定でdiscourse不要、unique単date eventに限定
- **topic-inclusive adjunct correction** `いや、映画は母と見た`——同様にtopic同定+stem一致+無adjunct条件
- **clock query lying修正(critical)**: `昨日何時に歯医者に行った？`が`覚えていません`と嘘——何時infixをstripしてwrite parser canonicalize、filter側も同型
- **infix-いつ particle-drop lying修正**: `歯医者いつ行った？`がreconstruction失敗で嘘——write parse失敗時はbare topic fallback(truthful)へ。っけ混入でreconstructionが常に失敗する別bugも修正
- **particle-less movement cancel**: `やっぱりキャンプ行かないことにした`——casualに-drop+nominal negativeの組合せ。nominal cancelの単date制限が`来週末`(2日range)を誤rejectする問題はdateset一致条件へ緩和
- **んですか interrogative**対応、write側は既に安全
- **#377退行の修正混入**: adj_state lexiconがintransitive`疲れた`をshadowしnegative-scope reject specを2件破壊していた——positive adjectiveのみへ縮小。process教訓: background validationのoutputを読む前にcommitしたことが原因、memoryに記録
- test infrastructureの罠: correction suite末尾のserver.shutdown()以降にtest挿入するとconnrefusedで死ぬ
- 検証: event suite **1091 assertions false 0**、correction suite **218 assertions false 0**(新規3件全pass)、count correction 124/124、realworld 82/82無退行

## 2026-12-11 #378: width256 scale-up(3.48M params)——CPU costほぼゼロで全benchmark完全parity

ユーザー要求「v0.1性能でいいのでスケールさせたものが欲しい」に対応。N_EMBD 96→256 padded width transplant + documented recipe厳守(arch env 10変数込み、chain from v7、bs32、1500iter、cuda)。final_loss 0.040。

- **checkpoint**: `japanese_width256_doc1500_seed1337.pt`、**3.48M params(v7の5.9倍)、13.9MB**(v7は0.59M/2.4MB)
- **CPU latencyはほぼ不変**: write avg 9ms(v7は6ms)、query avg 24ms(v7は22ms)。production inferenceがchain replay/ONNX支配なのでparametric widthはhot pathのcostにほぼ寄与しない——**「知識を重みに持たせない」設計の核心的優位性の実証**。容量だけは5.9倍に増やせる
- **benchmark完全parity**: realworld stress **82/82**、memory scaling **49/49**(全length group/schema/multi/noise)。server width自動検出(#373)でenv無しload
- negative honest記録: freeform parametric fluencyは相変わらず壊れている(`東京とは何ですか`→`しして。`)——width拡大がfluencyを救わない#109/#110の知見を再確認。productionはchain replay依存なので実害は無し
- 罠記録: 初回runはarch env未指定でcopy-cache無し誤archを学習し破棄(#374でhandover修正済み)。test_memory_scaling等のstandalone scriptはauto-detect無しなのでN_EMBD=256 envが必要
- 結論: **width scalingはCPU実用性を損なわず採用可能**。次の論点はデータ/iterスケーリングとmemory_dim・depth方向の拡大

## 2026-12-11 #377: bare adjective state `昨日は忙しかった`対応

- 一人称経験state(`忙しかった/疲れた/楽しかった/嬉しかった/悲しかった/つまらなかった/暇だった`+否定形、lexicon列挙)をwrite対応——topic noun無しの超頻出形。`昨日何した？`で`昨日忙しかった。`と応答。
- probeスキップ確認: `明日雨らしい`hearsay(記憶対象でない)、`見るつもりだったけど見なかった`contra-expectation複文(設計級)、`週末は何する？`bare週末query(write側の意図的rejectと一貫性判断で保留)。
- 検証: event suite **1088 assertions false 0**(新規2件)、correction/realworld/memory scaling/reliability無退行。

## 2026-12-11 #376: future copula state `明日は休み`対応

- `明日は休み(だ)`をscheduled day-stateとしてwrite対応——topic lexicon列挙(休み/仕事/授業/会議/試験/面接/出張/旅行/検診/歯医者/病院)で無制限`XはY`のfact混線を防止。`明日何する？`/`明日の予定教えて`で`明日休み。`と正しく応答。
- probe確認済みの非対応(意図的スキップ): 空白分かち`昨日 Netflix を見た`(日本語では稀)、`明日14時から会議`のbare clock noun。ASCII topic(Netflix/iPhone)は空白無しならwrite/query/fact全て正常動作。
- 検証: event suite **1086 assertions false 0**(新規2件)、correction/realworld/memory scaling/reliability無退行。

## 2026-12-11 #375: verb-specific object recall `昨日何を見たっけ？`のlying修正

- **lying class発見**: `昨日何を見たっけ？`がpositive parserで`何`topic fabricationされ`何の経験はまだ覚えていません`と嘘応答。interrogative-as-noun corruptionの残存系。
- 修正2層: (1)time query化——`(time)何を?Vたっけ？`をtime listingとして解決(verb filterはretrievalがtopic-keyedなので残件、day listingはtruthfulで実用的)。実際の応答は`昨日映画を見た
ドラマを見た。`と正しく両方列挙。(2)fabrication guard——bare interrogative(何/なに/なん)で始まるcasual queryをpositive parserでreject。
- `どうだった`評価質問はhonest fallbackのまま(評価意味論は設計級、正直な unknownが正しい)。
- 検証: event suite **1084 assertions false 0**(新規1件)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。

## 2026-12-11 #374: plan existence query variants対応とarch env documentation gap修正

- `明日何か予定ある？`/`明日予定ある？`をplan listing query化(何か予定/用のinfixとbare形式)。#372までの`明日何かある？`はカバー済みだったが予定入り形が抜けていた。
- **arch env documentation gap修正(critical ops)**: width256初回runがarch flag未指定でcopy-cache無しの誤アーキテクチャを15分学習して破棄——scriptはarch flagをinit checkpointから引き継がずenvで再指定が必要。handoverのdocumented recipeに全10変数を明記。positive側面: server write/query pathが誤arch checkpointで500を返したため即検出できた。誤arch checkpointは`japanese_width256_badarch_seed1337.pt`として保持。
- 検証: event suite **1083 assertions false 0**(新規2件)、correction/realworld/crowding/memory scaling/weekmonth/reliability無退行。

## 2026-12-11 #373: `何かした？`listing化+`って`topicalization+`の出来事は？`+checkpoint width自動検出

- `昨日何かした？`をlisting queryとして解決——yes/no分類でもlist応答は両読みに正しい答え(empty=no、非emptyが即答え)。`昨日って何かした？`のってtopicalizationと`昨日の出来事は？`も同型対応。
- scale-up準備としてcheckpoint width自動検出——N_EMBDはweight shapeにしか残らないため`tok_emb.weight`から推論(env明示が優先)。width256 checkpointがenv無しでload可能になる。width96ではno-op確認。
- 検証: event suite **1081 assertions false 0**(新規3件)、correction/realworld/crowding/memory scaling/weekmonth/reliability無退行。

## 2026-12-11 #372: でしょ/じゃん confirmation対応とplan query wo-drop

- `映画見たでしょ`/`見たじゃん`を`よね`と同じconfirmation classとして処理——write reject+query canonicalize。verb-finalのでしょ/じゃんは確認question。
- `明日の予定教えて`wo-drop対応——`を?`optional化(時刻指定plan queryと全plan query両方)。
- 検証: event suite **1078 assertions false 0**(新規3件)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。

## 2026-12-11 #371: indirect question`見たかどうか教えて`対応

- `映画を見たかどうか教えて`/`見たかどうか`をconfirmation questionとして解決——`かどうか(教えて...)`をstripして`？`へ正規化。request frame付きindirect questionは日常会話で頻出。
- 検証: event suite **1075 assertions false 0**(新規1件)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 並行作業としてwidth256 scale-up学習(N_EMBD 96→256 padded width transplant、documented recipe厳守)をGPUで進行中——ユーザー要求「v0.1性能でいいのでスケールさせたものが欲しい」に対応。

## 2026-12-11 #370: よね confirmation questionのfalse memory化阻止とwo-drop count query lying修正

- interrogative probe第2ラウンドで**critical発見**: `昨日パリに行ったよね`が`はい。`でWRITE化——よねは確認questionなのに casual emphasisとしてwrite regexに含まれていた。**存在しないeventを聞くだけでfalse memoryが作られる**最悪class。`よ/ね`はstatement emphasisとして残し`よね`のみwrite reject。query側は`よね`を`っけ`同様stripしてconfirmation解決——`昨日映画を見たよね`は正しくevent応答、存在しなければhonest empty応答。
- `カレー何回食べた？`wo-drop count queryのlying修正——#339のinfix対応は`を`必須だった。inverted when-queryと同じくwrite parser canonicalizeで解決、filter側も同型追加。
- ``制御文字trap4度目——backreference不要なsub設計(`stripして末尾に？再付加`)で回避するのが正解と学習。
- 検証: event suite **1074 assertions false 0**(新規3件)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行、wiki ingest 9/9。
- 残件: `昨日何か食べた？`meal query、`映画を見たかどうか教えて` indirect question、`昨日映画見たでしょ` confirmation variant。

## 2026-12-11 #369: casual interrogative marker `っけ/かな/かしら`のquestion mark-less対応

- interrogative adversarial probeで発見: corruption(`はい。`化)は#368のguardで全滅していたが、`映画見たっけ`/`映画を見たかしら`/`誕生日はいつかな`がhonest fallback。これらのmarkerはinterrogative-onlyなのでquestion mark補完は意味保存——parse_experience_casual_queryで`っけ/っけか/かな/かしら`終端に`？`補完+marker strip。FACT_QUERY_REへ`はいつかな`、BARE_FOLLOWUPへ`っけ`+optional question mark追加。
- 検証: event suite **1071 assertions false 0**(新規2件)、correction/realworld/crowding/memory scaling/weekmonth/reliability無退行、wiki ingest 9/9。
- 残件: `昨日何食べた？`meal query、`何を見たっけ`object-recall followup(open-ended、discourse依存)。

## 2026-12-11 #368: inverted when-query lying cluster修正(重要)

- query coverage probeで発見した**lying class bug群**:
  1. `映画見たのいつだっけ？`(casual inverted)が記憶存在下で`覚えていません`——positive-confirmation filterがinterrogative混じりのmangled surfaceで照合し全件空化。canonical invertedはfilter parserが認識失敗して**偶然**通っていただけだった
  2. `映画いつ見た？`(infix inverted)未対応で同様にlying
  3. `歯医者いつだっけ？`(verb-less)はpositive parserが`いつだっけ`を動詞と誤認しgarbage query surface`歯医者をいつだ`を捏造して空化
  4. **最深**: `誕生日はいつだっけ`(question mark無し)がFACT WRITE化し`誕生日=いつだっけ`のgarbage memoryにsilent corruption——is_fact_writeのinterrogative guardが`？`終端のみで、marker終端(だっけ/かな)やは+疑問詞終端を通していた。**pre-existingのsevere corruption**
- 修正: structured bodyをwrite parserでcanonicalize、infix/verb-less pattern追加、is_fact_writeへinterrogative marker/疑問詞終端guard。`はいつだっけ`query ending追加。
- 検証: event suite **1069 assertions false 0**(新規4件含む)、correction/realworld/crowding/memory scaling/weekmonth/reliability無退行、wiki ingest 9/9。test topic collision(`紙人形`既存testと衝突)で偽退行1件——unique topic運用の教訓再確認。
- 残件: `昨日何食べた？`meal query、`明日の予定教えて`particle-less variants、positive parserのinterrogative動詞誤認の根本修正。

## 2026-12-11 #367: parser coverage benchmark(定量)とpassive`怒られた`

- probe-anecdoteではなく定量coverage測定のためprobe_parser_coverage.py新設。**既修正caseでなく未見の30文で測定(重要:既修正caseだと100%で循環)**——novel coverage **29/30 = 97%**。parser frontierは日常event記述domainで概ね穷尽。
- 唯一のgap: passive`昨日上司に怒られた`。passive experience lexicon(怒られた/褒められた/叱られた/呼ばれた/誘われた/頼まれた+敬体)をtime必須で追加、surface verbatim。godan passive stemは動詞依存なので列挙。
- 検証: event suite 1065 assertions false 0、correction 215/215、count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: counted existence`会議が3件あった`、bare`週末`、anaphora evaluation、passive negative/correction。passive topicはverb側(agent indexingは未対応)。

## 2026-12-11 #364: excess form `寝すぎた`と`はやく`のは-collision修正

- adversarial probeで発見: `昨日寝すぎた`がfallback(object pathの`飲みすぎた`は動くのに)。intransitive lexiconへ主要7動詞のすぎ forms追加、surface verbatim。
- **は-collision修正**: `明日はやく起きる`の`は`がtime separatorとして消費され`やく起きる`に破壊——はやく/はやいの語頭はなのでlookahead除外。kanji`早く`はseparatorとしての`は`と語が分離するため元々正しく、hiraganaのみblind spotだった。
- quantity coreへ`はやく/おそく`hiragana variants追加。
- `明日また映画を見る`の`また`stripは`またたび`collisionでprevious session意図的reject維持——今回は実施せず。
- 検証: event suite **1065 assertions false 0**(新規4件含む)、correction/realworld/crowding/memory scaling/weekmonth/reliability無退行。

## 2026-12-11 #362: copula state `昨日は休みだった`、届く、distance quantity

- family/work/sports probeで発見: `昨日は休みだった`がhonest fallback——頻出のstate report。`(time)は?(topic)だった`をtime prefix必須でevent化(timeless`XはYだ`factとはshapeで分離)。`昨日は雨だった`weatherも同frameで対応。`荷物が届いた`をimpersonal verb listへ。
- `昨日5キロ走った`: quantity coreへキロ/km追加。count regexesは回/時間/分のみなので距離quantityがoccurrence count化しないことは構造で保証。surface保持でtruthful。
- `週末テニスをした`のbare週末はtense依存解決が必要で複雑——deferred。`昨日の夜更かしした`はdaypart collision設計通り正しくreject(`昨日夜更かしした`なら通る)。
- 検証: event suite **1061 assertions false 0**(新規3件+再確認)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。

## 2026-12-11 #361: daypart query `昨日の夜は何をした？`(query側のみ)とhandover更新

- probeで発見: `昨日の夜は何をした？`が`何の経験は...`というbroken surface fallback。query側は`何`anchorがcompound後に来られないので安全にstrip可能——parse_time_query全5 patternにoptional daypart追加。
- **write側stripは意図的reject維持**: 最初write側もstrip実装したがbattery が`昨日の夜空を見た`(夜空=night sky compound)/`昨日の夜ご飯に`(meal frame)corruption regressionを即検出——pre-existing testの`daypart_bare_rejected`がまさにこのdesign rejectionをencodeしていた。`また`/`もも`に続く3度目の教訓: reject testは仕様書。
- Windows heredoc escape trap再発: patch scriptの``backreferenceが``制御文字化——chr()連結scriptで修正。test変数名reuse(`daypart_query`clobbering)で無関係assertionが偽退行する罠も確認。
- handover.mdを#342→#361へ更新(utterance-level discourse frontier着手の記録含む)。
- 検証: event suite **1058 assertions false 0**(新規2件含む)、correction/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `一昨日から風邪をひいている`継続state、`週末`bare time word、`それおいしかった？`evaluation anaphora。

## 2026-12-11 #360: progressive past `寝ていた`とadjective state report `忙しかった`

- weekend outing probeで発見: `昨日寝ていた`/`昨日働いていた`/`昨日仕事が忙しかった`がhonest fallback——日報で頻出。progressiveはactivity-in-progress memoryとしてplain pastと同topicへ(te-formはgodan音便でlexicon依存なので列挙、tekita lesson)。objectless activity verbsにも主要6動詞追加。`忙しかった/楽しかった`はsymptom/impersonal frameのverb alternationへ(negative forms含む)。
- `一日中`/`ずっと`をlead adverb stripへ追加——duration情報の喪失だがstored surfaceの主張は**弱く**なる方向なのでtruth-preserving(保守設計と整合)。
- 検証: event suite **1056 assertions false 0**(新規3件含む)、correction/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `昨日の夜`daypart付きtime word、`一昨日から風邪をひいている`継続state、`週末`bare time word、object verb progressiveのquery cross-form未検証。

## 2026-12-11 #359: impersonal event `雨が降った`/`バスが遅れた`

- probeで発見: `昨日雨が降った`/`昨日電車が止まった`/`昨日バスが遅れた`がhonest fallback——日記・日報で頻出のimpersonal-subject event。symptom frameと同構造なのでverb alternationを共有lexiconへ拡張(降った/遅れた/止まった/終わらなかった+敬体)。past形のみ・time必須・surface verbatimはsymptomと同じ設計。
- 検証: event suite **1053 assertions false 0**(新規3件含む)、correction/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `雨だった`copula weather、impersonal eventのcorrection/query cross-form、`終わらなかった`のnegative polarity統合なし。

## 2026-12-11 #358: adjective property query `Xはどんな？/どう？`

- probeで発見: copula-less形容詞fact(`猫はかわいい`)はgeneric_fact_partsで既にwrite可能だったが、性質を尋ねる自然なquery形`猫はどんな？`/`猫はどう？`/`猫ってどんな？`だけhonest fallback——`は何？`では性質を聞けない。FACT_QUERY_REへ4 ending追加のみ。これでoriginal handover gap listのcopula-less形容詞factはwrite/query両対応でclose。
- 検証: event suite **1050 assertions false 0**(新規3件含む)、correction/realworld/crowding/memory scaling/weekmonth/reliability無退行。

## 2026-12-11 #357: potential negative `寝られなかった`とnegative-scope adverb設計確認

- health log probeで発見: `昨日寝られなかった`/`眠れなかった`がhonest fallback——睡眠報告で頻出。INTRANSITIVE_NEGATIVE_TO_POSITIVEへpotential forms追加(寝られ/眠れ、敬常体)。`なかなか`はdifficulty nuanceの喪失はdegree adverb precedentで許容しstrip。
- **設計確認(negative result的)**: `あまり`/`全然`は最初stripへ入れたが、NEGATIVE_UNSUPPORTED_MODIFIER_REでraw input検査される既存設計を発見——これらはnegative scopeを変える(`あまり寝られなかった`≠`寝られなかった`)のでrejectが**正しい設計**だった。positive側でのcorruption riskもあるためstripからrevert。`眠れなかった`のpositiveは`寝た`へ正規化(同義動詞)。
- 検証: event suite **1047 assertions false 0**(新規3件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `雨が降った`weather(impersonal eventのmemory semantics)、`仕事が終わらなかった`negative未完成aspect、object potential negativeのquery cross-form。

## 2026-12-11 #356: symptom statement `Xがした/痛かった`

- health log probeで発見: `昨日頭痛がした`/`昨日歯が痛かった`がhonest fallback——hermesの健康log用途で頻出。existence statementと同じくsurface verbatim+time必須(past形のみ、present`痛い`は現在状態でepisodic memoryではない)。future/timelessはreject。
- 検証: event suite **1044 assertions false 0**(新規6件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `なかなか寝られなかった`potential negative、`今朝頭痛がする`present state memory semantics、symptom correction。

## 2026-12-11 #354: adjunct追加correction `いや、母と見た`

- correction probe残件: `いや、母と見た`/`いや、寄席で聞いた`がhonest fallback。discourse単一target+action stem一致+**既存adjunct無し**(particle-free action partで判定——`と/で/に/へ`を含めば reject)の保守条件で、canonical位置(`<topic>を`直後、companion→place順)へinsert。既存adjunct持ちやaction mismatchはreject(mergeはmorphology無しではscramble risk)。
- 検証: correction 214 assertions false 0(新規3件含む)、event suite無退行、count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: 既存adjunctの置換(`母と`→`父と`)、movement/intransitive frameのadjunct追加、複合adjunct同時追加のcanonical order検証。

## 2026-12-11 #353: date-only correction `いや、一昨日だった`

- correction probeで発見: `いや、一昨日だった`/`いや、昨日じゃなくて一昨日だ`がhonest fallback——date修正は自然な訂正で頻出。discourse live target必須(bare countと同じ単一candidate rule)で、surfaceのtime prefix swap+**date metadataのrebuild**が必要だった——最初の実装はsurfaceだけswapしてmetadataが旧dateのままmoveしなかった(query verificationで検出)。range word/multi-date eventはambiguousなのでreject。explicit old time指定時はcurrent prefixとの一致を検証。
- 検証: correction 211 assertions false 0(新規2件含む)、event 1038、count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `いや、母と見た`のadjunct追加correction、multi-date event redate、range-word redate。

## 2026-12-11 #352: `他には？` follow-up listing

- time-frame queryの直後の`他には？`を解決: 同一frameのうち既に提示したevent(DISCOURSE_LAST_EVENTS)を除く残りをlist。全件提示済みなら`他にはありません。`(truthful)。frame無し/不確実な場合はhonest fallback。query→follow-up chainとcapped listing(MAX_EVENTS超過)の残件提示が主な効用で、writeを挟むとframeがreseatされる設計(bare correction優先の既存semantics)はdocumented limitation。
- 途中でregex bug: fullwidth `？`をASCII quantifier `?`と書き間違えてpatternがdeadだった——module import後のcompiled pattern直接検証で検出。日本語regexのASCII/fullwidth混在はinspect対象。
- 検証: event suite **1038 assertions false 0**(新規2件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `それ/あれ`anaphora write、evaluation質問、multi-event時の選択的follow-up。

## 2026-12-11 #351: bare follow-up queryのdiscourse解決(`いつ見たの？`/`誰と見たの？`)

- **utterance-level discourse frontier初手**: probeで`いつ見たの？`/`誰と見たの？`/`どこで見たの？`が全てhonest fallback——topicを持たないfollow-up queryは自然対話で頻出だが、これまでtopic必須だった。既存のDISCOURSE_LAST_EVENTS/prime_discourse_from_messages(bare correction用)を再利用し、(1)query verbのstemとsurface-final actionの一致、(2)exactly-one-candidate ruleの2条件を両方満たす時だけ解決。回答はmatching event surfaceそのもの(inverted when-queryと同じtruthful form)。`何で/なんで`はwhy/how ambiguityで除外。
- mismatch verb(`いつ泳いだの？`でmovie event)は正しくhonest fallbackへ落ちることを確認。
- 検証: event suite **1036 assertions false 0**(新規3件含む、full-history clientで検証)、correction 209、count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `他には？`(query-discourse必要)、`それ/あれ`anaphora write、multi-event時の選択、evaluation質問(`おもしろかった？`)。

## 2026-12-11 #349: fact `はいつ？` queryと`私の/うちの`key正規化+`っていう`命名文

- fact/probe実bug3件: (1)`私の誕生日は3月15日`は記憶されるのに`私の誕生日はいつ？`が非対応——FACT_QUERY_REに`はいつ？/はいつですか？/いつだっけ/いつかな`等を追加。(2)`誕生日いつだっけ`はkey不一致(`私の誕生日` vs `誕生日`)——single-user memoryでは`私の/うちの`prefixはredundantなのでwrite/query両側でstrip。(3)`うちの猫はミケっていう`命名文がverb-ending guardで喪失——sentence-final quotative`っていう/という`をstrip。

## 2026-12-11 #350: `実は`interjection fact corruption修正

- **実bug**: `実は餃子より焼きそばが好き`がcopulaless splitでkey `実`+garbage aspectのcorruption memoryになっていた。`実は/正直`をfact path両方(copulaless/generic)でstrip——is_correctionへは入れない(訂正semanticsではない)。比較preference`XよりYが好き`自体はcategory/極性のsemanticが必要でhonest reject維持(deferred)。
- 検証: correction 209 assertions false 0(新規5件含む)、event 1033、count/realworld/crowding/memory scaling/weekmonth/reliability無退行。

## 2026-12-11 #345: casual inverted when-query `X見たのいつだっけ/かな`

- `映画見たのいつだっけ`がhonest fallback——casualでは`っけ/かな`終わりで`？`無しが普通。WHEN_QUERY_INVERTED_REの終端を`ですか？/だっけ/かな/っけ`(question mark optional)へ拡張。
- 検証: event suite無退行(後続#346-#348と同時battery)。

## 2026-12-11 #346: existence statement `Xがある/あった`

- `来週検診がある`/`昨日通帳の確認があった`がhonest fallbackでmemory喪失——予定・実績報告で頻出。surface verbatim保持+time word index。`ある`形はfuture time必須(timeless/pastはhabit/ambiguous)、`あった`形はpast必須でmismatchはreject。
- 検証: event suite無退行。残件: existence planのcancellation(`検診をキャンセル`は`Xを/に`action frame前提で非対応)。

## 2026-12-11 #347: は-particle negative cancel `やっぱり遠足は行かない`

- `やっぱりランチに行かない`は動作したが`は`variantは非対応。EVENT_NEGATIVE_CANCEL_REのparticleへ`は`追加でmovement/object両方のcancel対応。unique-candidate ruleが安全弁。
- なお`Xに行くのをやめた`nominal cessationは既存実装で動作確認(probe sequencing artifactだった)。

## 2026-12-11 #348: `もも食べた`topic corruption修正とsuru additive も

- **実bug**: `昨日もも食べた`がadditiveも regexでtopic `も`+particleもに誤splitされ`昨日もを食べた`というcorruption memoryになっていた。も-ending nounはgenuine additiveと区別不可能だが`ももも食べた`は稀なので、も-ending topicをrejectしてwo-dropへ落とす。`すもも`も修正。genuine additive(`柿も食べた`)は維持。
- suru frame: `昨日掃除もした`がtopic`掃除も`に融合していた問題をstripで修正(future pathも)。object frameと同じくadditive nuanceはmemory-relevantではない設計。
- 検証: event suite **1033 assertions false 0**(新規13件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。

## 2026-12-11 #344: continuation interjection `あと、/そうそう、/それと、/そうだ、`

- daily-report probeで発見: `あと、カレーを作った`/`そうそう、あと犬の散歩をした`がhonest fallbackでmemory喪失。日報styleの列挙continuation markerは実用頻出。comma保持の`そうそう`等と、comma無しでも時間readingが常に`で/から/は`を伴う`あと`をiterative strip(3回まで、stacked対応)。`そうだね`等のcontent useはcomma必須で保護、`あとで映画を見る`は引き続き非対応(vague future)。
- 検証: event suite 1021 assertions false 0(新規3件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: topic-`も` additive(`カレーも作った`、noun-も衝突の設計検討中)、`Xがある`plan existence(`来週検診がある`)、casual when-query(`映画見たのいつだっけ`)、movement cancel cross-frame(`やっぱりランチは行かない`)。

## 2026-12-11 #342: fusion防止adverb追加と`また`の設計判定理解

- multi-turn probeで発見: `昨日偶然映画を見た`/`たまたま`/`ちょうど`が`偶然映画`等のfake topicに融合するcorruption。`偶然/たまたま/ちょうど/ついに/遂に`をEVENT_LEAD_ADVERB_REへ追加してstrip。
- **negative result/lesson**: `また`も同時に追加したが`short_adverbs_rejected`/`noun_prefix_parse_ok`のregressionで検出——`またたびを使った`のobject noun prefixと衝突し、previous sessionが`また`を**意図的にreject**する設計だったことが判明。`また映画を見た`と`またたびを使った`はlexicon無しでは区別不可能。`また`はrevertしdocumented tradeoffを維持。bare`も`は`今日もちを食べた`との区別が不可能で最初からskip。
- 検証: event suite 1018 assertions false 0(新規5件+既存regression解消)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `も/また`のadditive/repetition nuance喪失(morphology級)、`もちろん`。

## 2026-12-11 #341: `最近何をした？`をtrailing 7日range query化

- multi-turn probeで発見: 昨日のevent存在下で`最近何をした？`が`最近の経験はまだ覚えていません`というmisleading応答。`最近`は本質的にvagueだが、回答はexact date surfaceを伴うためselection windowだけの問題——trailing 7日のdocumented approximationとして`time_range`へ追加(shortcut comment付き、upgrade pathはusage log較正)。
- 動作確認: 昨日のeventは含まれ、10日前のeventは正しく除外される。
- 検証: event suite 1014 assertions false 0(新規2件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: write側の`最近`は引き続きvague surface保持(query非対称はdocumented)、`ここ数日`/`近頃`、vague time query全般の較正。

## 2026-12-11 #340: social noise応答と`予定なんだ`explanatory ending

- multi-turn probeで発見: (1)`へえ/そうなんだ/なるほど/お疲れ/よろしく/ばいばい`等のsocial noiseに対して`Factを教えてもらえれば覚えます`という不適切な応答(noiseに記憶要求は変)。NOISE_REPLIESへ一般的な相槌・挨拶・了解語を追加。(2)`明日映画を見る予定なんだ`がhonest fallbackでmemory喪失——`予定+なんだ`のexplanatoryは日常で頻出。`(?<=予定)なん(だ|です)$`と`つもり`版をstrip。`転んだ`等の`んだ`で終わる動詞はlookbehindで無害。
- 検証: event suite 1012 assertions false 0(新規5件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `最近何をした？`vague time query意味論、`大丈夫？`の知識query誤認(socialかどうか文脈依存でnoise化は見送り)、`映画と寿司の経験は？`multi-topic、habitual query。

## 2026-12-11 #339: adjunct query(`どこで/誰と`)とinfix count queryのlying response修正

- multi-turn probeで発見した**lying response**(honest fallbackより悪い): `どこで映画を見た？`がevent存在下で`映画の経験はまだ覚えていません`と虚偽応答。原因は2段: (1)query parse段でadjunct leadが除去されず、(2)`casual_structured_query_body`が`どこで`付きbodyをpositive queryとしてfilterし全eventが脱落。
- `映画を何回見た？`(infix count)も同じく虚偽のempty応答。lead form(`何回映画を見た？`)は動いていたのでinfixをlead相当へrewrite。
- 設計: adjunct質問はsurface自体がadjunctを含むため、lead stripしてplain experience queryとして応答すれば質問に答えられる。`ADJUNCT_EXPERIENCE_QUERY_LEAD_RE`を共有化し、parse/filter両経路で除去。
- 検証: event suite 1007 assertions false 0(新規4件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `最近何をした？`のvague time query意味論(空応答はmisleading)、`映画と寿司の経験は？`multi-topic、 habitual query `よく映画を見る？`の知識query誤認、adjunctでの絞り込み回答(`映画館で`だけを答える)は未対応でfull surface返し。

## 2026-12-11 #338: 告白interjection(`実は/本当は`)とinverted when-query

- multi-turn probeで発見: `実は昨日映画を見た`/`本当は寿司を食べた`がhonest fallback。`実は`は日常会話で頻出のleading interjectionなのでstrip listへ追加(正直/ほんとはも)。
- `映画を見たのはいつ？`のinverted when-queryが未対応でfallback、さらに`映画を見たのいつ？`は知識queryと誤認されて`映画を見たのいつについてはまだ知りません`というconfusing応答になっていた。`(のは|は|の)いつ(ですか)?？`終止形をplain experience queryへrewrite。`(?!いつ)`でlead formとの競合を回避。
- 検証: event suite 1003 assertions false 0(新規3件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 観察した既知仕様: `昨日映画を見た`と`昨日映画を見たよ`の再述はcount=2になる(occurrence semantics、restating vs反復の区別は意味論が必要なため設計通り)。
- 残件: `何をした？`timeless queryの`何`topic扱い(nonsense queryなので低優先)、`どこで映画を見た？`place query、`誰と映画を見た？`companion query。

## 2026-12-11 #337: fact replacement correction(`いや、XじゃなくてY`)

- 実multi-turn probeで発見: `好きな果物はりんごです`→`いや、りんごじゃなくてみかん`がhonest fallbackで訂正できず、factが誤りのまま残った。preference/fact訂正の自然な形なので対応。
- 設計: correction prefix(`いや/違う`等)必須——bare`東京じゃなくて大阪に行った`は正当なevent文であり、prefixなしだとfact mutationへhijackされる。old aspectを保持するkeyが**一意**の場合のみ置換(曖昧ならfallback)、key直接操作後はindex-driven retrievalがそのまま新aspectを返す。
- 動作確認: favorite/generic両方で置換+即時query反映。prefixなしはreject、event-like inputは安全にスルー。
- probe hygiene教訓: server testは`EXPERIENCE_INDEX_PATH`も含め全`*_PATH`を隔離しないとrepo localのproduction stateを汚染する(今回`INDEX_PATH`という存在しないenv名でprobeしてしまい、repoの`hermes_experience_index.json`を読み書きしていた)。
- 検証: correction suite 204 assertions false 0(新規5件含む)、event/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: bare cancel(`やっぱり見ない`)のdiscourse解決、multi-aspect時の部分置換確認、`AじゃなくてBじゃなくてC`連鎖。

## 2026-12-11 #336: 記憶指示コマンド(`Xって覚えておいて`)対応

- memory-centric agentの実使用で自然な`昨日映画を見たって覚えておいて`/`ことを覚えて`がhonest fallbackでmemory化されなかった。imperative te-form wrapperを剥がし、inner statementを通常の全write validationへ通す設計——innerが不正なら従来通りfallbackなので汚染リスクは増えない。
- state formとの区別: `映画を覚えてる/覚えている`(私が覚えている)は`る`で終わりimperative te-formと一致しないため誤unwrapされないことをtest確認。
- `東京は日本の首都ですって覚えて`のfact指示も動作。
- 検証: event suite **1000 assertions** false 0(新規3件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `Xのことは忘れて`のtargeted forgetting command(deletion semanticsはcorrection系に存在するが命令形未対応)、`メモして`系の薄い指示。

## 2026-12-11 #335: casual trailing noise strip(`!`/`www`/`笑`)

- probeで発見: `昨日映画を見た！`/`見たwww`/`見た(笑)`のようなcasual trailing noiseがあるとwrite全体がrejectされmemoryが完全に失われていた(corruptionではなくlossだが頻出)。末尾の`!！…~〜`/`w/ｗ`(1-4個)/`^^`/`(笑)`/`笑`をstripしてからparse。fact pathにも適用。
- **重要なやらかしと修正**: 初版は`?`/`？`もnoiseに含めていたが、これはqueryをwriteに反転させる致命的regressionだった(97/997 fail)。`映画を見た？`の疑問符が剥がれてwriteとして記憶されていた。疑問符はnoiseではない——コメントに教訓として明記。
- 検証: event suite 997 assertions false 0(新規4件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `ですね/だね`のfact confirmatory ending、`見ちゃったw`系の複合noise+ちゃった、emoji末尾(Unicode範囲扱いのため非対応)。

## 2026-12-11 #334: 季節/年末年始/approximate dateのvague time認識

- probeで発見: `今年映画を見た`→topic `今年映画`融合、`去年の夏に映画を見た`→surface scrambling(`去年映画をの夏に見た`)、`12月10日ごろ`→topic `ごろ映画`融合(いずれも実bug)。
- 対応: `今年`/`来年`をvague year word化、`(去年|今年|来年)の(春|夏|秋|冬)`、`12月10日ごろ/頃`、`12月上旬/中旬/下旬`をtime patternで認識。いずれもdate resolutionなしのvague timeとして**truthfulなsurfaceをそのまま保持**——approximateな表現をexact dateに偽装しないのはprecision-firstの設計判断。topic retrievalは通常通り効く。
- alternation順序: plain absolute date patternが`12月10日`prefixだけ先に消費しないよう、ごろ/旬alternativeを前に置く必要があった。
- 検証: event suite 993 assertions false 0(新規6件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `来年映画を見る`等のvague future+future actionはhonest fallback(解決不能なdateをinventしない)、`夏に`単体はadjunct surface(undated)、`毎週/毎月`habitual、`年末/年始/クリスマス`のdate解決(現在はcoherent adjunct surface)。

## 2026-12-11 #333: bare曜日(`金曜日に`)のpast date解決

- `金曜日に映画を見た`がtime word未認識でlocative adjunct風surface(`映画を金曜日に見た`)に留まり、date semanticsが失われていた。bare曜日+`に`をmost-recent weekday(today含む)へ解決するようにした。
- 設計上の重要な制約2つ:
  1. bare曜日は`に`必須。`金曜日限定ランチを食べた`のような正当なcompound topicを壊さないため(実際に初版でregressionしかけた)。`に`なしbare曜日は従来通りtopic融合のknown limitation
  2. future actionとの組合せ(`金曜日に映画を見る`)はdirection ambiguous(this/next)なのでearly reject。初版はpast dateがfuture planをhostする意味破綻を起こした
- week-compound(先週の金曜日等)は#332のままunambiguous対応。
- 検証: event suite 987 assertions false 0(新規3件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `に`なしbare曜日のtopic融合、`金曜日の夜に`系daypart compound(adjunct surface扱いでundated)、`毎週金曜日`等の habitual。

## 2026-12-11 #332: 週compound曜日のdate解決とscrambling corruption修正

- probeで発見: `先週の金曜日映画を見た`でtopic `の金曜日映画`へgarbage融合、`先週の金曜日に映画を見た`では`先週`だけがtime wordとしてmatchし残りの`の金曜日に`がadjunct化されて`surface=先週映画をの金曜日に見た`という語順破壊corruptionが発生していた(実害大、自然な入力)。
- `(先々週|先週|今週|来週|再来週)(の)?[月火水木金土日]曜日(に)?`をtime patternに追加し、Monday-start週算術でexact dateへcanonicalize。alternation順序が重要:`先週`単体が先にmatchするとprefixだけ消費するため、compoundを先に置く必要があった。
- surfaceは`12月4日`absolute formにcanonical化——週相対表現は時間経過でsurface自体が誤りになるため、exact dateが最もtruthful。`先週`単体のvague表現は従来通り保持。
- end-to-end確認: write後にabsolute date query(`12月4日は何をした？`)で正しくretrieve。testは`week_compound_date`で期待値を動的計算しdate-independent。
- 検証: event suite 984 assertions false 0(新規4件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: bare曜日(`金曜日映画を見た`)はtense依存解決が必要で未対応(topic融合corruptionは残る)、`12月10日ごろ`/`12月上旬`のvague date、週の開始はMonday-start前提。

## 2026-12-11 #331: ひらがな時間語と追加時間表現のcanonicalization

- #330同族: `きのう映画を見た`/`ついさっき`/`先々週`/`一昨年`でも時間語がtopicへ融合していた。casual会話で頻出のひらがな時間語を中心に対応。
- canonicalize: `きのう`→昨日、`きょう`→今日、`あした`→明日、`あさって`→明後日、`ついさっき`→さっき。`先々週`/`一昨年`はvague time(先週/去年の先例)としてsurface保持。surface自体がcanonical timeへ書き換わるため敬常体統合やdate queryがそのまま効く。
- `きょう映画を見る予定`は既存設計通りreject(今日はpartly-past dayのためfuture非対応)。
- 検証: event suite 980 assertions false 0(新規4件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: bare daypart先頭(`夜映画を見た`)は`朝顔を買った`系との区別がつかず非対応のまま(現在はtopic融合される既知の汚染リスク、使用頻度は低いと判断)。`昨日の夜`系はhonest fallback。

## 2026-12-11 #330: 曖昧過去時間語のtopic融合汚染を修正+時間語coverage拡大

- probeで発見: `この間映画を見た`/`先日映画を見た`/`先ほど映画を見た`で未認識の時間語がtopicへ融合し、`この間映画`のようなgarbage topicで記憶されていた(実bug)。
- 既存の`最近`先例に従い対応: `先ほど`/`今さっき`は`さっき`(同日)へcanonicalize、`この間`/`この前`/`先日`はdate resolutionなしの曖昧過去としてsurface保持で記憶。曖昧語の精密なdate推定は推測になるため行わない。
- end-to-end確認: `先日昆虫展を見た`のwrite後、topic queryで正しいsurfaceが返る。
- 検証: event suite 976 assertions false 0(新規5件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: 曖昧過去eventのdate query精度(vagueはvagueのまま返る設計)、`きのう`系ひらがな時間語、`ついさっき`。

## 2026-12-11 #329: event文末のcasual終助詞/説明形式canonicalization

- probeで発見: `昨日映画を見たんだ`が説明形式ごとsurfaceに残り、`見たの`とは不整合だった。`見たわ/ぞ/って`はhonest fallbackでlossy。
- 共通funnel(normalize_event_text)で文処理の最初にcanonicalize: `たんだ/たんです`→`た`、文末`わ/ぞ/さ/って`を除去。`た`直後にanchoredしているため、過去形そのものの`読んだ`(読+んだ)は誤剥がしされない。
- 効果: `昨日映画を見たんだ/わ/ぞ/って/んです`がすべて`昨日映画を見た`に正規化され、plain writeとの重複統合・correction照合が効く。
- 検証: event suite 971 assertions false 0(新規4件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 残件: `見ちゃった/見てしまった`はsurface保持のまま(設計判断)、`見たりした`のたり形aspect、negativeの`なかったんだ`系(未probe)。

## 2026-12-11 #328: comma-clause融合のevent汚染を遮断

- #327と同族の実bug: `昨日映画を見た、面白かった`のようにcommaで接続された評価節がevent surfaceへ融合し、複文全体が1つのeventとして記憶されていた。
- normalizationは時間語直後のcomma(`昨日、映画を見た`)を既に除去するため、normalized surfaceに残るcommaは節境界以外の正当な用途を持たない。残存comma/`，`を含むevent writeを保守的reject。
- 動作確認: `昨日、映画を見た`は正常記憶を保持、`昨日映画を見た、面白かった`はhonest fallback。
- 検証: event suite 967 assertions false 0(新規2件含む)、correction/count/realworld/crowding/memory scaling/reliability無退行。
- 残件: comma区切りの複文split、`猫はかわいい。犬もかわいい。`のcopulaless複数文は先頭のみ記憶(lossy,非汚染)、`東京は、日本の首都です`のtopic直後commaは非対応(lossy,非汚染)。

## 2026-12-11 #327: contrastive/causal trailing clauseのmemory汚染を遮断(実bug修正)

- 診断probeで発見: `昨日映画を見たけどつまらなかった`/`昨日映画を見たのに面白くなかった`/`昨日映画を見たので今日は疲れた`のような対比・因果接続節を含む入力が、接続節ごとevent surfaceとして記憶されていた。factも同様で`猫はかわいいけど犬もかわいい`がaspect `かわいいけど犬もかわいい`として汚染記憶された。
- これらの複文は正しく扱うには節レベルの意味解析が必要で、単純splitでは主節/従属節の極性・時制が決められない(例: `見たけどつまらなかった`はeventはpositive、評価はnegative)。誤記憶回避を優先し、`けど/のに/ので`を含むevent/fact writeを保守的にrejectしてhonest fallback化した。
- `から`/`し`は意図的に対象外: `疲れたから早めに寝た`系causal chainは#304-305で意図的に対応済みの記憶であり、動作確認で保持された。
- 検証: event suite 965 assertions false 0(新規5件含む)、correction/count/realworld/crowding/memory scaling/weekmonth/reliability無退行。
- 補足発見: 拡張regression battery(普段回さない34 test)を初めて一括実行。31 pass、`test_server_hierarchical_memory`はmemory_state遅延化(書込時にfast weightを即エンコードしない設計)への前提未更新で失敗するが、cap160でfact10件ではevictionが起きずvacuousであり、reconsolidation意味論は`test_server_reconsolidation`/`test_server_importance_reconsolidation`でカバー済み。`test_hardnegative_copy`は外部server接続前提の非標準test。
- 残件: `が、`(逆接)、`し`(列挙)接続節、`AがB`順の文末コントラスト、複文の正しい節split実装(形態素/節解析級)。

## 2026-12-11 #326: 長期運用scale妥当性probe(index-driven retrieval)

Q23系の懸念(経験蓄積でmemory劣化)に対し、現行architectureの定性的な強みを定量確認: production回答はpersistent index由来のdeterministic compositionが支配的で、copy cacheはreplay加速に過ぎない。index自体はdict lookupでO(1)のはず。

検証: knowledge_indexへ3000 facts・experience_indexへ300 events(各1 entry)を直接注入した状態で、memory_state reset込み worst-case cold query latencyを計測:

- fact query: mean 24.0ms / min 13.4ms
- event query: mean 23.5ms / min 17.3ms
- unknown query: mean 5.5ms
- inventory query: mean 4.7ms

小規模時(20ms前後)とほぼ flat。mixed usage(60 entries、corrections/retractions/noise interleave)のretrieval正確性も9/9。

結論: index-driven deterministic retrievalは長期運用scaleで劣化しない。残るscaling懸念はcopy cache側(entry混雑時の選択精度、Q23系)で、これはdeterministic化により実害が限定的。inventory応答のformat自体は全件列挙しないので大規模でも問題ないが、fact列挙が3件capなのは大規模運用では情報量不足になり得る。
