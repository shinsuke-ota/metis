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

## 監視値 `nestdaq`

1 秒ごとに `daq_service:<service>:<instance>:fair-mq-state` などを読み、サービスごとの状態数、各プロセスの状態・ホスト・CPU・メモリ・メッセージレート（`metrics:cpu-stat`、`metrics:ram-stat`、`metrics:num-msg`、`metrics:mb`）、ラン番号、トポロジー（5 秒ごと）を流します。`monitor_samples()` で CPU、メモリ、レート、状態番号、ラン番号を履歴にも渡します。

状態判定: Redis に届かなければ `unknown`、ERROR のプロセスがあれば `critical`、直前のラン開始・停止ジョブが失敗していれば `warning`、それ以外は `healthy`。

## 操作

- `start_run {run_number?, services?}`: 番号を設定したうえで CONNECT → DEVICE READY 待ち → INIT TASK → READY 待ち → `latest_run_number` へ番号を記録 → RUN → RUNNING 待ち。すでに済んでいる段階は飛ばします。
- `stop_run {services?, increment?}`: STOP を送り、RUNNING のプロセスがなくなるまで待ってから番号を 1 増やします。
- `cancel_job`: 待機を打ち切ります。送ったコマンドは取り消しません。
- `set_run_number`、`increment_run_number`、`change_state {command, services?, instances?}`（1 回送るだけで待たない）
- `set_endpoint`、`delete_endpoint`、`add_link`、`delete_link`: `daq_service:topology:*` を書き換えます。プロセスが次に CONNECT するときに使われます。

ラン開始・停止は数秒以上かかるので非同期です。操作はすぐに `{"job_id", "status": "accepted"}` を返し、進捗と結果は監視値の `job` に出ます。どこかのプロセスが時間内に目的の状態にならなければジョブは失敗し、遅れているプロセス名と状態を表示します。自動で再試行はしません。daq-webctl の pre/post-run コマンドは実行しません。

送ったコマンドや書き換えたキーは、すべてノードの操作ログ（`GET /api/operation-log`）に `action` として残ります。

## 試験用の擬似 NestDAQ

`tests/fake_nestdaq.py` は DaqServicePlugin と MetricsPlugin の振る舞いをまねる小さなプログラムです。FairMQ なしで画面を試せます。

```bash
redis-server --port 6379 &
python tests/fake_nestdaq.py --redis redis://127.0.0.1:6379/0 --metrics redis://127.0.0.1:6379/1 --delay 0.3 Sampler=2 Sink=1
```
