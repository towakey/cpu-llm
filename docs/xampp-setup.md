# XAMPPローカル環境セットアップ

Apache CGI経由で memory_server を動かす環境。OpenAI互換APIが `http://localhost/llm/memory_chat.py` で使える。

## 仕組み

```
ブラウザ/HermesAgent → Apache(CGI) → cgi-bin/memory_chat.py → memory_server.py (port 8000, 常駐)
```

CGIスクリプトはバックエンド(memory_server)が起動していなければ自動でバックグラウンド起動し、
リクエストを中継する。モデルは常駐プロセスに1度だけロードされるため2回目以降は速い。
memoryファイル(hermes_fast_memory.pt)は常駐プロセスが管理するので経験は蓄積される。

## セットアップ手順

1. XAMPPをインストール (https://www.apachefriends.org/)
2. Python 3.10+をインストールし、`pip install torch` (CPU版でOK)
3. このリポジトリをクローン: `git clone https://github.com/towakey/cpu-llm`
4. `cgi-bin/memory_chat.py` の1行目(shebang)を自分のPythonパスに書き換える
   例: `#!C:/Python312/python.exe` (torchが入っているPython)
5. `C:\xampp\apache\conf\httpd.conf` の末尾に以下を追加(パスはクローン先に合わせる):

```
ScriptAlias /llm/ "C:/path/to/cpu-llm/cgi-bin/"
<Directory "C:/path/to/cpu-llm/cgi-bin">
    AllowOverride None
    Options +ExecCGI
    Require all granted
</Directory>
AddHandler cgi-script .py
```

6. XAMPPコントロールパネルからApacheを起動
7. 動作確認:

```
curl -X POST http://localhost/llm/memory_chat.py -H "Content-Type: application/json" -d "{\"model\":\"tiny-titans-cpu\",\"messages\":[{\"role\":\"user\",\"content\":\"こんにちは\"}],\"temperature\":0}"
```

初回はモデルロードで10-60秒かかる。2回目以降は1秒以内。

## HermesAgentから使う

`docs/hermes-agent.md` と同じだが、baseURLを `http://localhost/llm/memory_chat.py` にするだけ。

## 動作確認済みの例

- write ack: 「好きな食べ物は寿司です。」→「はい。」
- noise応答: 「こんにちは」→「こんにちは。何を手伝いますか。」
- recall: 「好きな食べ物は？」→「寿司です。」

## 制限事項

- バックエンドはポート8000を使う。他アプリとの競合に注意
- Apache停止後もバックエンドは残る。止めたい場合はタスクマネージャ等でpythonプロセスを終了
- shared hosting(さくら共用サーバ等)ではバックグラウンドプロセスが殺される可能性がある。
  その場合はリクエスト毎にモデルをロードする純粋CGI版が必要(未実装。毎回数十秒かかる)

## 純粋CGI版(さくら共用サーバ等、バックグラウンドプロセス不可の環境向け)

`cgi-bin/memory_chat_pure.py` は常駐バックエンドを使わず、リクエスト毎にモデルをロードする版。
このVM実測で **1リクエスト約2.2秒**(torchロード+モデルロード+推論込み)。memoryは
`hermes_fast_memory.pt` ファイルで永続化されるため、**別プロセスのリクエスト間でも経験が保持される**
ことを確認済み(コーヒーwrite→別リクエストで「コーヒーです。」recall成功)。

- エンドポイント: `http://localhost/llm/memory_chat_pure.py`
- セットアップは通常版と同じ(shebang書き換え+httpd.conf)
- 制限: 同時リクエストが重なるとmemory書き込みがlost updateしうる(個人利用なら実害小)
- さくら共用サーバではPythonのバージョンとtorchが入るか要確認。torchが入らない環境では動かない
