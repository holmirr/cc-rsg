# SSHリモートスクリプト実行規約

## 基本方針

`scripts/remote/` 配下のシェルスクリプトは開発PCのリポジトリ内でのみ管理し、SSH の標準入力を通じて OCI 上の `bash -s --` に直接流し込んで実行する。スクリプトファイル自体を SCP で転送したり、OCI 上に保存・常設・更新したりする運用は行わない。

```bash
ssh -T ubuntu@oci.example.com \
  'bash -s -- production release-002 /opt/my-project' \
  < scripts/remote/activate.sh
```

```text
scripts/
├── deploy.mjs / deploy-preview.mjs
│   ├── lib/docker.mjs
│   ├── lib/release.mjs
│   ├── packages/shared/db/migrate.ts
│   └── lib/ssh.mjs ──→ remote/{activate.sh, rollback.sh, prune-images.sh}
├── stop-preview.mjs
│   └── lib/ssh.mjs ──→ remote/stop-preview.sh
└── rollback.mjs
    └── lib/ssh.mjs ──→ remote/rollback.sh
```

ローカルの Node.js スクリプトが全体の実行順序とエラー判定を担い、リモートのシェルスクリプトは OCI 上の Docker 操作のみを単発で実行する（リモートスクリプト同士を直接呼び出さない）。

## `scripts/lib/ssh.mjs` の責務とインターフェース

SSH・SCP に関する以下の処理を `scripts/lib/ssh.mjs` に集約する。

- SSH接続先の組み立て、秘密鍵指定、接続先ホスト鍵の検証（SSH秘密鍵自体は絶対に OCI へコピーしない）
- ファイルの SCP 転送、リモートコマンド実行、ローカル `.sh` ファイルの SSH 標準入力実行
- 標準出力・標準エラーの転送、終了コードの厳密な検証、接続失敗時のエラー処理

```js
await runRemoteScript({
  host: "oci.example.com",
  user: "ubuntu",
  identityFile: "/home/user/.ssh/oci_key",
  script: "scripts/remote/activate.sh",
  args: ["production", "release-002", "/opt/my-project"],
});
```

内部では `child_process.spawn` で非対話モード（`-T`）の SSH を起動し、子プロセスの標準入力へスクリプト本文を渡しつつ、引数には適切なシェルクォート処理を施す。

## 各リモートシェルスクリプトの仕様

| スクリプト | 引数 | OCI上で実行する処理 |
| --- | --- | --- |
| `activate.sh` | `<stage> <release-id> <base-dir>` | リリース検証、`release.env` 等の読込、Compose起動、ヘルスチェック確認後にのみ `current` / `previous` を更新して終了コードを返す（失敗時はリンクを変更せず非ゼロ終了） |
| `rollback.sh` | `<stage> <target> <base-dir>` | `<target>`（手動時 `previous`、自動復旧時 `current`、または明示リリースID）の旧設定・イメージを検証・必要に応じ pull し、Compose起動とヘルスチェック成功後に必要に応じ `current` / `previous` を更新 |
| `stop-preview.sh` | `<base-dir>` | Preview の `current` リリースから Compose ファイルを特定し、プロジェクト名 `my-project-preview` で `docker compose down`（`-v` なし）を実行（Production 停止機能は持たせない） |
| `prune-images.sh` | `<stage> <retain-count> <base-dir>` | 対象環境のイメージから `current`・`previous` および他環境参照イメージを保護したうえで、保存数を超える古いイメージを削除 |

## 実装・セキュリティ上の必須注意事項

- **標準入力の消費禁止**: SSH の標準入力はスクリプト本文の読み取りに使用されるため、スクリプト内で対話入力を要求したり、標準入力を消費するコマンドを無防備に実行したりしてはならない（入力が必要な場合は別手段で渡すか別SSH実行に分ける）。
- **パスと状態の独立性**: SSH 接続時のカレントディレクトリに依存せず、リソースパスは引数 `<base-dir>` 等の絶対パスから組み立てる。リモートスクリプト同士をファイルパスで参照しない。
- **引数検証と機密保護**: 受け取る `<stage>` や `<release-id>` をスクリプト冒頭で検証し、異常時は即座に非ゼロ終了コードを返す。リモートコマンド引数にトークンやパスワード等の秘密情報を直接埋め込まない。
