# Container デプロイ・リリース・運用規約

## デプロイ制御の基本方針

OCI ARM インスタンス上の Node.js コンテナは、開発PCから実行する Node.js スクリプト（`deploy.mjs`, `deploy-preview.mjs`, `stop-preview.mjs`, `rollback.mjs`）で一元制御する。`deploy.mjs`（Production）と `deploy-preview.mjs`（Preview）は同じ処理を重複実装せず、`scripts/lib/`（`env.mjs`, `docker.mjs`, `ssh.mjs`, `release.mjs`）の共通処理に環境情報を渡す構成とする。

- **イメージ配布と不変タグ**: Dockerイメージは GitLab Container Registry に保存し、`production-<git-sha>` / `preview-<git-sha>` のように Git コミット SHA を含む不変タグで管理する。同一タグの上書きは禁止し、原則として作業ツリーがクリーンであることを事前検証する。
- **デプロイ元ブランチ**: GitHub の `main` ブランチを Production、`preview` ブランチを Preview の標準デプロイ元とする（OCI の Preview API は共有の単一環境とする）。

### `.env.deploy` の設定項目

```env
OCI_HOST=oci.example.com
OCI_USER=ubuntu
OCI_SSH_KEY=/home/user/.ssh/oci_key
OCI_BASE_DIR=/opt/my-project

GITLAB_REGISTRY=registry.gitlab.com
GITLAB_IMAGE=registry.gitlab.com/group/my-project/container
GITLAB_PUSH_USER=deploy-user
GITLAB_PUSH_TOKEN=replace-with-token

PROD_RETAIN_IMAGE_COUNT=5
PREVIEW_RETAIN_IMAGE_COUNT=3
```

GitLab Registry の push 権限と OCI 側の pull 権限は可能な限り分離する。

## OCI上のリリースディレクトリ管理

```text
/opt/my-project/
├── production/
│   ├── releases/
│   │   └── release-20261122-a1b2c3d4/
│   │       ├── .env
│   │       ├── .env.production
│   │       ├── release.env
│   │       └── apps/container/docker-compose.prod.yml
│   ├── current   # 現在稼働中の正常リリースへのシンボリックリンク
│   └── previous  # 直前の正常リリースへのシンボリックリンク
└── preview/
    ├── releases/
    ├── current
    └── previous
```

- **`release.env`**: リリースごとに `CONTAINER_IMAGE` と一意な `RELEASE_ID`（日時 + Git SHA 等）を記録し、起動・ロールバック時に必ず参照する。
- **リリースの不変性と権限**: 作成後のリリースディレクトリは変更せず、再デプロイ時は新規ディレクトリを作成する。不要なOSユーザーから読めないよう適切なファイル権限を設定する。OCI 上に `scripts/` は配置しない。

## デプロイ手順（10ステップ）と障害時制御

`npm run deploy` および `npm run deploy:preview` は以下の順序を厳守する。

1. **事前検証**: `.env.deploy` 読込、SSH・Registry 情報検証、Git SHA 取得・作業ツリー確認、対象環境・必須ファイル確認、ローカルのビルド・型チェック、対象DB接続確認。
2. **イメージビルド**: `apps/container/Dockerfile` でモノレポルートから ARM64 イメージをビルド（失敗時は即時終了）。
3. **Registry へ push**: GitLab Container Registry へ push（失敗時は OCI 操作へ進まない）。
4. **OCI へ SSH 接続**: `.env.deploy` の接続情報で接続。
5. **リリースファイル転送**: SCP で新規リリースディレクトリへ対象 Compose ファイル、`.env`、`.env.<stage>`、`release.env` のみを転送（`.env.deploy` と `scripts/remote/*.sh` は転送しない）。
6. **イメージ pull**: SSH 経由で OCI 上に新イメージを pull（この時点では切り替えない）。
7. **開発PCからDBマイグレーション**: 子プロセスで `@repo/shared` の `migrate:preview` または `migrate:production -- --confirm-production` を実行。**失敗時はデプロイを即時中断し、OCI 上の新コンテナ起動も既存コンテナ停止も行わず非ゼロ終了する**（途中変更が生じたDB状態は確認のうえ手動復旧する）。
8. **`activate.sh` 実行**: SSH 標準入力経由で新リリースの Compose 起動とヘルスチェックを実行。
9. **起動判定と自動ロールバック**: 成功時はリリースを確定して次工程へ進む。失敗時は開発PCから `rollback.sh`（対象: 更新前の正常リリースを指す `current`）を SSH 経由で実行する（初回デプロイ等で旧リリースがない場合は失敗終了）。
10. **イメージ整理**: 起動成功時のみ `prune-images.sh` を SSH 経由で実行する。整理が失敗しても稼働済みの新リリースはロールバックせず、警告として記録する。

## ロールバック・Preview停止・イメージ世代管理

- **手動ロールバック（`npm run rollback` / `-- --stage preview`）**: `rollback.sh` により `previous`（または明示指定したリリースID）の旧イメージ・旧Composeを同一Composeプロジェクト名で再適用し、ヘルスチェック成功後に `current` と `previous` を更新する。ロールバック時にDBマイグレーションは実行しない。
- **Preview停止（`npm run stop:preview`）**: `stop-preview.sh` で `my-project-preview` に対して `-v` を付けずに `docker compose down` を実行する。リリース履歴・設定・イメージ・DB・名前付きボリューム・Production環境・Vercel Previewは保持し、再開時は `npm run deploy:preview` を実行する。
- **Dockerイメージ整理**: OCI上の本プロジェクト用イメージを対象に、環境別に保存数（`PROD_RETAIN_IMAGE_COUNT` / `PREVIEW_RETAIN_IMAGE_COUNT`）を超えた古いイメージを削除する。`current`・`previous`・他環境から参照中のイメージは保存数を超えても保護を優先し、`docker image prune -a` による無条件削除は行わない。

## 運用制約とスコープ外事項

- デプロイ・停止・ロールバックの同時実行を防ぎ、各段階のエラーはすべて明示的に報告する。SSH 切断時は OCI 上のコンテナ・リリースの実状態を確認してから復旧する。
- **対象外**: Kubernetes 導入、ブランチ単位の OCI Preview 自動生成、複数OCIインスタンスへの分散配置、ブルーグリーンデプロイ、ゼロダウンタイム保証、GitLab Registry 側のイメージ自動削除。
