# NestDAQ プラグイン

[NestDAQ](https://github.com/spadi-alliance/nestdaq) の FairMQ プロセス群を、NestDAQ の Redis に直接つないで監視・制御します。NestDAQ 付属の daq-webctl と同じキーとチャネルを使うので、両方を同時に使えます。

## 設定

ノードの担当デバイスを `nestdaq` にし、画面の「接続設定」または `configure` 操作で次を指定します。

| 項目 | 既定値 | 内容 |
| --- | --- | --- |
| registry_url | `redis://127.0.0.1:6379/0` | `--registry-uri` に渡している Redis（`tcp://` 表記も可） |
| metrics_url | `redis://127.0.0.1:6379/1` | `--metrics-uri` の Redis。空欄ならメトリクスを読まない |
| separator | `:` | `--separator` |
| step_timeout | 60 | ラン開始・停止の各段階で全プロセスの状態遷移を待つ秒数 |
| auto_increment | true | ラン停止後に `run_info:run_number` を 1 増やす（daq-webctl の Auto increment と同じ） |
| stop_to_idle | true | 停止時に STOP の後 RESET TASK・RESET DEVICE まで進めて IDLE にする（以前の metis_vue と同じ） |
| hook_timeout | 60 | pre/post スクリプトの制限時間（秒） |

## 監視値 `nestdaq`

1 秒ごとに `daq_service:<service>:<instance>:fair-mq-state` などを読み、サービスごとの状態数、各プロセスの状態・ホスト・CPU・メモリ・メッセージレート（`metrics:cpu-stat`、`metrics:ram-stat`、`metrics:num-msg`、`metrics:mb`）、ラン番号、トポロジー（5 秒ごと）を流します。`monitor_samples()` で CPU、メモリ、レート、状態番号、ラン番号を履歴にも渡します。

状態判定: Redis に届かなければ `unknown`、ERROR のプロセスがあれば `critical`、直前のラン開始・停止ジョブが失敗していれば `warning`、それ以外は `healthy`。

## 操作

- `start_run {run_number?, services?}`: 番号を設定 → pre-start スクリプト → CONNECT → DEVICE READY 待ち → INIT TASK → READY 待ち → `latest_run_number` と `run_start_unix_time` を記録 → RUN → RUNNING 待ち → post-start スクリプト。すでに済んでいる状態遷移は飛ばします。
- `stop_run {services?, increment?}`: pre-stop スクリプト → STOP → RUNNING がなくなるまで待つ →（stop_to_idle なら）RESET TASK → RESET DEVICE → IDLE 待ち → post-stop スクリプト → 番号を 1 増やす。
- `cancel_job`: 待機を打ち切ります。送ったコマンドは取り消しません。
- `set_run_number`、`increment_run_number`、`set_run_comment`（`run_info:run_comment`）、`change_state {command, services?, instances?}`（1 回送るだけで待たない）
- `set_endpoint`、`delete_endpoint`、`add_link`、`delete_link`: `daq_service:topology:*` を書き換えます。プロセスが次に CONNECT するときに使われます。

ラン開始・停止は数秒以上かかるので非同期です。操作はすぐに `{"job_id", "status": "accepted"}` を返し、進捗と結果は監視値の `job` に出ます。どこかのプロセスが時間内に目的の状態にならなければジョブは失敗し、遅れているプロセス名と状態を表示します。自動で再試行はしません。失敗の種類は以前の metis_vue と同じく `run_info:daq_error_status`（`script_error:<キー>`、`wait_for_state_change`、`publish_error`）にも書きます。

## 開始・停止の前後に実行するスクリプト

以前の metis_vue / metis_fastapi と同じ Redis キー `run_info:pre_start_script`、`run_info:post_start_script`、`run_info:pre_stop_script`、`run_info:post_stop_script` にコマンドを置きます。画面の「開始・停止の前後に実行するスクリプト」か `set_hook {name, command}` で設定し、`run_hook {name}` で 1 つだけ実行することもできます。

- スクリプトは NestDAQ プラグインを担当するノードのホストで実行します。実行ファイルは絶対パスで、そのノードの設定（`/setup` の「プログラムを実行できるディレクトリ」、または環境変数 `METIS_PROCESS_ALLOWED_DIRS`）に挙げたディレクトリの中にあるものに限ります（設定時と実行時の両方で確かめます）。引数は続けて書けますが、シェルは通しません。パイプなどが必要ならスクリプトの中に書いてください。
- 環境変数 `METIS_HOOK`、`METIS_RUN_NUMBER`、`METIS_SERVICES`、`NESTDAQ_REGISTRY_URL`、`NESTDAQ_METRICS_URL` を渡します。出力と終了コードは操作ログに残ります。
- pre-start が失敗（0 以外で終了、制限時間超過）すると、状態遷移コマンドを送らずに開始を中止します。post-start、pre-stop、post-stop の失敗は報告して続けます（停止を止めないため）。
- 以前の版がスクリプトの前後で行っていたスケーラーの suspend/resume と、一定時間ごとにランを切り替える auto run change はまだ移植していません。

送ったコマンドや書き換えたキーは、すべてノードの操作ログ（`GET /api/operation-log`）に `action` として残ります。

## 試験用の擬似 NestDAQ

`tests/fake_nestdaq.py` は DaqServicePlugin と MetricsPlugin の振る舞いをまねる小さなプログラムです。FairMQ なしで画面を試せます。

```bash
redis-server --port 6379 &
python tests/fake_nestdaq.py --redis redis://127.0.0.1:6379/0 --metrics redis://127.0.0.1:6379/1 --delay 0.3 Sampler=2 Sink=1
```
