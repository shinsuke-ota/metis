# AMANEQ

AMANEQ との通信には Python 標準ライブラリの UDP ソケットを使います。
担当ノードから AMANEQ の UDP ポート 4660 に接続できれば動作します。
hul-common-lib や amaneq-soft の実行体のインストールは不要です。
`driver.py` に `get_version`、`read_scr`、`read_mzn_scr`、`show_mikumari`、
`read_register`、`write_register`、`read_mzn_register`、`write_mzn_register`、
`gen_user_reset`、`gen_mzn_userreset`、`initialize` を非同期関数またはメソッドとして用意しています。

`/setup` で担当プラグインを `amaneq` にして、ボードごとにインスタンスを登録します。
各インスタンスの Diagnostics で IPv4 アドレスと HRTDC メザニンの装着位置を設定します。
ボードは１つのインスタンスに登録してください。

Scalers ではフリーランの全入力を表示します。「更新周期 (秒)」はボードごとに保存されます（既定は1秒）。
レートは、同一スケーラーの積算値差を、ハートビートフレーム番号の差と 524.288 µs の積で割って求めます。
最初の読出しや再接続の直後は積算値が先に表示され、次の正常なラッチからレートが表示されます。
HRTDC のチャンネル番号は Upper が 0–31、Lower が 32–63 です。
TDC Settings のマスクは TDC 設定に反映され、スケーラーはマスク済み入力も計数します。

上流ノードの「AMANEQ 一括操作」から接続中の Str-HRTDC を初期化できます。
初期化は本体リセット、メザニンリセット、TDC 制御レジスタ設定、DDR と LUT の初期化を順に実行します。
電源投入後やリセットが必要なときに操作します。

別の UI から同じ操作を行うには、上流の `POST /api/devices/{device_id}/operations` に
`{"operation":"initialize","parameters":{}}` を送ります。
受付結果の `id` と `GET /api/devices/{device_id}/monitors/amaneq/events` の
`initialization.id` を照合し、`state` と `slots` から結果を確認できます。
マスク変更は `set_mask` に `{"channels":[7,8],"masked":true}` を渡します。

## MikumariClock-Root / Hub

AMANEQ User Guide によると、MikumariClock-Root（ID 0xF000）と Hub（0xF100）は Str-LRTDC と同じ Streaming TDC と
スケーラーを持ち、入力は本体の 64 ch です（レジスタアドレスも Str-LRTDC と同じ）。このため Scalers タブでスケーラーを、
TDC Settings タブで CH 0–63 のマスク（kTdcMaskMainU / MainD）を扱います。HRTDC メザニンの選択は出しません。
スケーラーのチャンネル数は資料に書かれていないので、ボードの kAddrNumCh が示す数をそのまま使います。

## Heartbeat frame の ON/OFF

Synchronization タブ、または `{"operation":"set_hbf_state","parameters":{"on":true}}` で、hul-common-lib の
`set_hbfstate <IP> on|off` と同じ書き込み（MIKUMARI Utility `kAddrHbfState` = 0x00B0'0000）をして読み戻します。
フレーム状態を変えられるのはクロック網の root（MikumariClock-Root / Hub、ファームウェア ID 0xF000 / 0xF100 も登録できます）で、
下流には LACCP で伝わります。スタンドアロン動作のボードは常に ON です。現在値は監視値 `hbf_state` に出ます（このボードのレジスタ値）。
ラン開始・停止に合わせて切り替えるには NestDAQ プラグインの `hbf_devices` を使います。

ボードへのアクセス（定期のスケーラー読み出し、`read_scalers`、`set_hbf_state`、マスク、同期状態、初期化）は、
同じ IP アドレスごとに１つのロックで順番に行い、途中で割り込みません。NestDAQ プラグインからの ON/OFF やスケーラー記録も
AMANEQ プラグインの操作として届くので、同じロックを通ります。同じノード内で１枚のボードを２つのインスタンスに登録しても
ロックは共有されますが、別のノード（別のプロセス）から同じボードに触ると排他できません。１枚のボードは１つのノードだけに登録してください。

[AMANEQ User Guide](https://spadi-alliance.rcnp.osaka-u.ac.jp/ug-amaneq/)
