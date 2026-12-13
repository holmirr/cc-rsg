# Container アプリケーション・Docker規約

## `apps/container` の役割と構成

`@repo/container` は Node.js（24 LTS 基準）によるバックエンドワークスペースであり、ローカル開発時は Docker Compose、Preview・Production では OCI ARM64 インスタンス上の Docker コンテナとして稼働する。

```text
apps/container/
├── package.json
├── tsconfig.json
├── Dockerfile
├── docker-compose.dev.yml
├── docker-compose.preview.yml
├── docker-compose.prod.yml
└── src/
    ├── index.ts
    ├── health.ts        # ヘルスチェック用エンドポイント（/health）
    ├── config/
    └── services/
```

- 共有ロジック・型・DBクライアントは `@repo/shared` を依存パッケージとして参照する。
- コンテナの正常起動判定のため、`http://127.0.0.1:3000/health` で応答するヘルスチェックエンドポイントを実装する。

## `Dockerfile` マルチステージビルド規約

`apps/container/Dockerfile` は以下の3ステージ構成とする。

1. **開発用ステージ（`dev`）**: Node.js ベースイメージ上で npm workspaces の依存関係をインストールし、`tsx` 等の開発・監視ツールで開発サーバーを起動可能にする。
2. **ビルド用ステージ**: `npm ci` で依存関係を復元し、`@repo/shared` → `@repo/container` の順にビルドする。
3. **本番実行用ステージ**: コンパイル済み JavaScript 成果物と本番用依存関係（実行時に必要な Drizzle ORM・`postgres.js`・共有スキーマを含む）のみを配置し、Linux ARM64 で実行可能にする。

### イメージからの除外対象

- いかなる `.env*` ファイルもイメージに含めない（環境変数は起動時に注入する）。
- DBマイグレーション実行処理（`drizzle.config.ts`, `migrate.ts`）および生成済みSQLファイルはイメージに含めない。

### ビルドコンテキスト

`@repo/shared` を参照できるよう、必ず**モノレポルート**をコンテキストとしてビルドする。開発PCが ARM64 以外の場合は Docker Buildx のエミュレーション環境を利用する。

```bash
docker buildx build \
  --platform linux/arm64 \
  --load \
  -f apps/container/Dockerfile \
  -t example-image:local \
  .
```

## Docker Compose 構成

### 開発用（`docker-compose.dev.yml`）

```yaml
services:
  app:
    build:
      context: ../..
      dockerfile: apps/container/Dockerfile
      target: dev
    env_file:
      - ../../.env
      - ../../.env.development
    ports:
      - "127.0.0.1:3001:3000"
```

- ソースコードの bind mount と `tsx` watch 等により変更を即時反映させる。
- ホストOS・CPUアーキテクチャとのネイティブ依存パッケージ不整合を防ぐため、コンテナ内の `node_modules` はホストと分離して独立管理する。
- Compose 内では DB マイグレーションを実行しない。

### Preview / Production 用（`docker-compose.preview.yml` / `prod.yml`）

Preview と Production は独立した Compose ファイルを使用する（Production では `env_file` を `.env.production` に変更する）。

```yaml
services:
  app:
    image: ${CONTAINER_IMAGE}
    restart: unless-stopped
    env_file:
      - ../../.env
      - ../../.env.preview
    ports:
      - "127.0.0.1:${APP_HOST_PORT}:3000"
    healthcheck:
      test:
        - CMD
        - node
        - -e
        - "fetch('http://127.0.0.1:3000/health').then(r => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 15s
```

- `CONTAINER_IMAGE` はリリースごとの `release.env` から注入する。Compose ファイル内の変数展開（`${APP_HOST_PORT}` 等）のため、起動コマンド側でも `--env-file` を明示指定する。

```bash
# リリースディレクトリをカレントとした起動例（本番は -p my-project-prod と対応ファイルを使用）
docker compose \
  -p my-project-preview \
  --env-file .env \
  --env-file .env.preview \
  --env-file release.env \
  -f apps/container/docker-compose.preview.yml \
  up -d --wait
```

## 同一OCIインスタンス上での環境分離要件

Preview と Production を同一の OCI インスタンス上で稼働させるため、以下の要素を完全に分離し、Preview の停止・再デプロイで Production が停止しない構成とする。

- Docker Compose プロジェクト名（例: `my-project-preview` / `my-project-prod`）、コンテナ、Docker ネットワーク、永続化ボリューム
- ホスト側公開ポート（リバースプロキシおよび DNS 設定も環境別に分離）
- 環境変数、接続先 PostgreSQL データベース、リリース履歴、およびロールバック対象
