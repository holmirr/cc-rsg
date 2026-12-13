# モノレポ技術スタック・開発標準

## アーキテクチャ方針

TypeScript と npm workspaces を用いたモノレポ構成を採用する。フロントエンド（`@repo/web`）とバックエンド（`@repo/container`）を独立したワークスペースとして管理し、共通ロジック・型・データベース関連コードを共有パッケージ（`@repo/shared`）に集約する。

- **過度なツール・抽象化の回避**: Turborepo、Nx、Kubernetes などの導入は必須とせず、不必要なツールや抽象化レイヤーを避ける。
- **依存関係の一元管理**: npm workspaces で全ワークスペースの依存関係を一元管理し、互換性を確認したバージョンを `package-lock.json` に固定する。
- **起動・更新前のマイグレーション完了**: Development・Preview・Production の全環境で、アプリケーションの起動または更新より前に開発PCからのDBマイグレーションを完了させる。

## コア技術スタック

| 分類 | 採用技術 | 備考 |
| --- | --- | --- |
| 言語 | TypeScript | ルート `tsconfig.base.json` で共通設定を定義 |
| パッケージ管理 | npm workspaces | ルート `package.json` で管理 |
| ランタイム | Node.js（24 LTS 基準） | ローカルスクリプトおよびバックエンド実行基盤 |
| フロントエンド | Next.js（App Router） | 詳細は `web/` 配下の原則を参照 |
| バックエンド | Node.js + Docker / Compose v2 | 詳細は `container/` 配下の原則を参照 |
| データベース | PostgreSQL + Drizzle ORM / Kit | ドライバは `postgres.js`。詳細は `monorepo/database.md` を参照 |
| TSスクリプト実行 | `tsx` | マイグレーション等のローカルTypeScript実行 |
| 環境変数読み込み | `dotenv` | ローカル起動・デプロイスクリプトで使用 |

### 外部サービスの役割分担

| サービス | 用途 |
| --- | --- |
| GitHub | ソースコード・ブランチ・コミットの正式な管理先、Vercel連携元 |
| Vercel | `@repo/web`（Next.js）のビルド・ホスティング |
| GitLab Container Registry | `@repo/container` 用Dockerイメージの保存・配布専用（ソース管理には使用しない） |
| OCI（ARM64） | Preview / Production コンテナの実行基盤 |

## npm workspaces と TypeScript ビルド規約

### ルート `package.json`

```json
{
  "name": "my-project",
  "private": true,
  "workspaces": [
    "apps/web",
    "apps/container",
    "packages/shared"
  ],
  "scripts": {
    "dev": "node scripts/dev.mjs",
    "deploy": "node scripts/deploy.mjs",
    "deploy:preview": "node scripts/deploy-preview.mjs",
    "stop:preview": "node scripts/stop-preview.mjs",
    "rollback": "node scripts/rollback.mjs",
    "build:web": "npm run build -w @repo/shared && npm run build -w @repo/web"
  }
}
```

- 各ワークスペースに個別の `package.json` を配置し、`apps/web` と `apps/container` は `@repo/shared` を依存パッケージとして宣言する。
- ルートの `scripts/lib/env.mjs` で `dotenv` を利用するため、ルート `package.json` にも `dotenv` を直接依存関係として宣言する。

### `@repo/shared` のビルド境界

- 各ワークスペースの `tsconfig.json` はルートの `tsconfig.base.json` を継承する。
- `@repo/shared` は TypeScript を JavaScript へコンパイル可能にし、`exports` は実際のビルド成果物を指すように定義して Web・Container 間で同一の共有コードを参照する。
- `packages/shared/db/` 配下のうち、実行時に必要な `client.ts` や `schema.ts` は通常の `shared` ビルドに含める。
- 開発PC専用の `drizzle.config.ts`、`migrate.ts`、および生成されたSQLマイグレーションファイルは、コンテナ用Dockerイメージに含めない。

## ローカル開発フロー（`npm run dev`）

モノレポルートでの `npm run dev`（`scripts/dev.mjs`）は以下の順序で処理する。Production環境のローカル起動は対象外とする。

```text
npm run dev
  → .env + .env.development 読み込み
  → 開発PCから Development DB へ Drizzle migrate（失敗時は即エラー終了）
  → @repo/shared 初回ビルド（および必要に応じた変更監視）
  → @repo/web（ローカル Node.js プロセス）と @repo/container（docker-compose.dev.yml）を並列起動
  → Ctrl+C で Next.js 停止・Compose down を実行して終了
```

- DBマイグレーションが失敗した場合、アプリケーションプロセスは一切起動しない。
- 子プロセスの起動には `child_process.spawn` を使用し、標準出力・標準エラーの表示、エラーおよび終了コードの伝播、シグナル受信時のクリーンアップを行う。
- Next.js は Docker を使わずローカルプロセスとして起動し、`dev.mjs` が読み込んだ環境変数を子プロセスへ渡す（Next.js 標準のアプリルート基準 `.env` 自動読み込みには依存しない）。

## 主要運用コマンド一覧

| コマンド | 用途 |
| --- | --- |
| `npm install` | 全ワークスペースの依存関係をインストール |
| `npm run dev` | 開発DBマイグレーション後、ローカル開発環境を起動 |
| `npm run generate -w @repo/shared` | Drizzle マイグレーションSQL生成 |
| `npm run migrate:dev -w @repo/shared` | 開発PCから開発DBへマイグレーション適用 |
| `npm run migrate:preview -w @repo/shared` | 開発PCからPreview DBへマイグレーション適用 |
| `npm run migrate:production -w @repo/shared -- --confirm-production` | 開発PCから本番DBへマイグレーション適用 |
| `npm run deploy:preview` | Preview DBマイグレーション後、OCIへPreviewコンテナをデプロイ |
| `npm run stop:preview` | OCI上のPreviewコンテナを停止 |
| `npm run deploy` | 本番DBマイグレーション後、OCIへProductionコンテナをデプロイ |
| `npm run rollback` | Production（`-- --stage preview` 指定時はPreview）をロールバック |
