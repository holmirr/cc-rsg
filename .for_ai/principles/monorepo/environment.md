# 環境分離と環境変数規約

## 3環境の定義と実行基盤

Development・Preview・Production の3環境を明確に区別して運用する。

| 項目 | Development | Preview | Production |
| --- | --- | --- | --- |
| アプリ環境識別子（`APP_ENV`） | `dev` | `preview` | `production` |
| `@repo/web`（Next.js） | ローカルプロセス | Vercel Preview | Vercel Production |
| `@repo/container`（Node.js） | ローカル Docker（`dev`） | OCI ARM（`preview`） | OCI ARM（`prod`） |
| PostgreSQL | 開発DB | Preview DB | 本番DB |
| DBマイグレーション実行元 | 開発PC | 開発PC | 開発PC |

- PostgreSQL のホスティング先は固定しないが、3環境それぞれに独立したDBと認証情報を用意し、対応する `DATABASE_URL` で接続する。
- Preview の停止や再デプロイによって Production が停止・影響を受けないことを必須条件とする。
- アプリケーション固有の環境判定には `APP_ENV` を使用する。Next.js の `NODE_ENV` に `preview` を指定してはならない（Preview ビルドでも `NODE_ENV=production` とし、環境識別は `APP_ENV=preview` で行う）。

## 環境変数ファイルの構成と優先順位

モノレポルートに以下の環境変数ファイルを配置し、各ワークスペースで共有する。

| ファイル | 用途 | マージ順序 |
| --- | --- | --- |
| `.env` | 全環境の共通デフォルト値 | ベース（最初に読み込む） |
| `.env.development` | 開発環境の上書き設定 | `.env` を上書き |
| `.env.preview` | Preview環境の上書き設定 | `.env` を上書き |
| `.env.production` | 本番環境の上書き設定 | `.env` を上書き |
| `.env.deploy` | コンテナデプロイ操作専用設定（SSH・Registry等） | アプリ環境変数にはマージしない |

### 設定例（プレースホルダー）

```env
# .env
APP_NAME=my-project
LOG_LEVEL=info

# .env.development（.env.preview / .env.production も同様に環境別の値を定義）
APP_ENV=dev
LOG_LEVEL=debug
APP_HOST_PORT=3001
DATABASE_URL=postgresql://dev_user:password@dev-db.example.net:5432/app_dev
NEXT_PUBLIC_API_BASE_URL=http://localhost:3001
```

- `.env.[stage]` 内の `DATABASE_URL` は、マイグレーションを実行する開発PCと、アプリケーションの各実行環境（Web / Container）の双方から到達可能な接続先とする。
- `.env.deploy` の具体的な変数定義（OCI接続先・GitLab Registry認証情報・イメージ保持数）は `container/deployment.md` を参照する。

## 環境変数の読み込み実装（`scripts/lib/env.mjs`）

ローカルスクリプトでの読み込みには `dotenv.config()` を使用し、`readFileSync` による手動パースは行わない。

```js
import { config } from "dotenv";
import { resolve } from "node:path";

const stageFiles = {
  dev: "development",
  preview: "preview",
  production: "production",
};

export function loadEnv(stage, rootDir) {
  const suffix = stageFiles[stage];
  if (!suffix) {
    throw new Error(`Invalid stage: ${stage}`);
  }

  const common = config({
    path: resolve(rootDir, ".env"),
    override: true,
  });
  if (common.error) throw common.error;

  const specific = config({
    path: resolve(rootDir, `.env.${suffix}`),
    override: true,
  });
  if (specific.error) throw specific.error;

  return process.env;
}
```

- `override: true` により既存のプロセス環境変数も含めて決定論的に上書きし、選択したステージ設定を明確に反映させる。
- Vercel などのマネージドホスティング環境ではプラットフォーム側の環境変数設定を利用し、このローカル用読み込み処理を無条件に実行しない。

## Git管理と機密情報保護方針

- 個人開発を前提とするため、ユーザーの指定に従い `.env`（およびプロジェクトの運用方針に応じた `.env.development` / `.env.preview` / `.env.production`/`.env.deploy`）のGit管理を許容する。`.gitignore` がGit管理対象の環境変数ファイルを誤って無視しないよう設定する。
- Docker イメージ内には、いかなる `.env*` ファイルも含めない。
