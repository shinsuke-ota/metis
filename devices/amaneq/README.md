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
「監視履歴に保存するチャンネル」で OFF にしたチャンネルは、積算値とレートを監視履歴に保存しません（既定は全チャンネル保存）。
Str-HRTDC と Str-LRTDC で同じ設定です。一括設定では `unsaved_channels` に保存しないチャンネルを書きます。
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

## TDC 制御レジスタ

TDC Settings タブの「TDC 制御レジスタ」で、amaneq-soft の RegisterMap.hh にある次の設定を読み書きします。
番地は HR-TDC（メザニン側）と LR-TDC（本体側、MikumariClock-Root/Hub も同じ）で自動的に切り替わります。
書き込みは装着した全スロットに対して行い、読み戻して確かめます。

| 名前 | レジスタ | HR-TDC | LR-TDC |
|---|---|---|---|
| bypass | kEnBypass：bit0 TDC delay、bit1 ペアリング、bit2 LACCP オフセット補正（LR のみ） | 0x2050 | 0x1040'0000 |
| tot_filter | kTotFilterCtrl：bit0 有効、bit1 TOT=0 を通す | 0x2060 | 0x1050'0000 |
| tot_min / tot_max | kTotMinTh / kTotMaxTh（HR 22 bit、LR 16 bit） | 0x2070 / 0x2080 | 0x1060'0000 / 0x1070'0000 |
| trigger_emulation | kTrgEmuCtrl：bit0 トリガーモード、bit1 veto モード | 0x2090 | 0x1080'0000 |
| trigger_emulation_delay / width | kTrgEmuDelay（8 bit）/ kTrgEmuWidth（16 bit） | 0x20A0 / 0x20B0 | 0x1090'0000 / 0x10A0'0000 |
| hbf_throttling | kHbfThrottCtrl：0 なし、1/2/4/8 で 1/2〜1/16 | 0x20C0 | 0x10B0'0000 |
| self_recovery | kSelfRecoveryMode | 0x20E0 | 0x10D0'0000 |
| user_register | kHbdUserReg（16 bit、書き込み専用。表示は METIS が最後に書いた値） | 0x20D0 | 0x10C0'0000 |

API は `read_tdc_registers {}` と `write_tdc_register {"name": "bypass", "value": 2}` です。
後者は `write_mzn_register <IP> up 0x2050 0x2 1` と同じ書き込みです。項目を足すときは `driver.py` の `TDC_REGISTERS` に追加します。

## FPGA の温度と電源電圧

Diagnostics タブに、本体 FPGA の温度・VCCINT・VCCAUX と、HR-TDC メザニン FPGA の温度、XADC の警報を表示します。
hul-common-lib の `read_xadc`、amaneq-soft の `read_mzn_xadc` と同じ読み方で、10 秒ごとに読み、監視履歴（`amaneq/xadc/...`）にも残します。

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
