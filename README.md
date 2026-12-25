# IR Code Finder

リモコンを無くしてしまった機器でも、どの赤外線コードで操作できるかを探せる
Home Assistantカスタム統合です。

[SmartIR](https://github.com/smartHomeHub/SmartIR) のコミュニティコード集
（全カテゴリ：エアコン、扇風機、照明、テレビ等）を取得し、サイドバーの
パネルから候補コードをBroadlinkリモコン（RM4 Proなど）でテスト送信できます。
機器が反応したコードを見つけたら、その `device_code` をSmartIRの設定に
使えます。

## 機能

- サイドバーパネル「IR Code Finder」（管理者のみ）
- SmartIRの全カテゴリ対応（climate / fan / light / media_player）
- メーカー名・型番で候補を絞り込み
- 代表コマンド（on/offなど）をワンクリックでテスト送信
- 詳細表示で候補の全コマンドを個別にテスト送信
- 反応したコードのSmartIR設定例を表示

## 必要なもの

- Broadlinkのユニバーサルリモコンが設定済みのHome Assistant
  （`remote.*` エンティティ。RM4 Pro / RM miniなど）
- Home Assistantからインターネットへ接続できること
  （候補コードは実行時にGitHubから取得し、メモリにキャッシュします）

## インストール

### HACS（カスタムリポジトリ）

1. HACSでこのリポジトリをカスタムリポジトリとして追加
   （カテゴリ：統合）
2. 「IR Code Finder」をインストール
3. Home Assistantを再起動

### 手動

`custom_components/ir_code_finder` をHome Assistantの
`config/custom_components/` にコピーして再起動してください。

## セットアップ

1. 設定 → デバイスとサービス → 統合を追加 → **IR Code Finder**
2. Broadlinkリモコンのエンティティを選択
3. サイドバーの **IR Code Finder** を開く

## 使い方

1. カテゴリを選ぶ（シーリングライトなら light）
2. 心当たりがあればメーカー名・型番で絞り込む
3. 候補の「テスト送信」を押して、機器が反応するか見る
4. 反応したら詳細で他のコマンドも確認し、`device_code` を
   SmartIRの設定に書く

```yaml
light:
  - platform: smartir
    name: Ceiling Light
    device_code: 1000
    controller_data: remote.rm4_pro
```

## 注意

- テスト送信は実際に赤外線を出します。エアコンが点いたり消えたり、
  テレビの音量が変わったりするので、機器の状態に影響してもよい
  状況で探してください。
- 送信できるのはSmartIRコード集のBase64形式Broadlinkコードのみです。
- この統合はコード学習はしません。学習はBroadlink統合の
  `remote.learn_command` を使ってください。

## ライセンス

MIT。[LICENSE](LICENSE) を参照してください。

候補赤外線コードは [SmartIR](https://github.com/smartHomeHub/SmartIR)
プロジェクトとその貢献者によるものです。このプロジェクトはそれらを
取得してテスト送信するだけです。

---

## English

IR Code Finder is a Home Assistant custom integration that helps you find
which infrared code controls your device, even when you have lost the
original remote.

It fetches the community code library from
[SmartIR](https://github.com/smartHomeHub/SmartIR) (all categories:
climate, fan, light, media_player) and lets you test-send each candidate
code through your Broadlink remote (e.g. RM4 Pro) from a sidebar panel.
Watch the device, find the code it reacts to, then use that `device_code`
in your SmartIR configuration.

### Features

- Sidebar panel "IR Code Finder" (admin only)
- All SmartIR categories: climate, fan, light, media_player
- Filter candidates by manufacturer or model name
- One-click test transmission of a representative command
- Detail view to test every command of a candidate individually
- Shows a ready-to-paste SmartIR configuration snippet

### Requirements

- Home Assistant with a Broadlink universal remote configured
  (a `remote.*` entity)
- Internet access from Home Assistant

### Installation

Add this repository to HACS as a custom repository (category:
Integration), install "IR Code Finder", and restart Home Assistant.
Or copy `custom_components/ir_code_finder` into your
`config/custom_components/` directory manually.

### Setup and usage

Add the integration from **Settings → Devices & services**, select your
Broadlink remote entity, then open **IR Code Finder** in the sidebar.
Pick a category, test-send candidates, and watch whether the device
reacts.

### Notes

- Test transmissions really emit IR signals; device state may change.
- Only Base64-encoded Broadlink codes from the SmartIR library are sent.
- This integration does not learn codes.

### License

MIT. See [LICENSE](LICENSE). Candidate IR codes are provided by the
[SmartIR](https://github.com/smartHomeHub/SmartIR) project and its
contributors.
