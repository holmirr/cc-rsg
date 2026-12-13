# モノレポ構成・ディレクトリ責務

## ワークスペース構成

モノレポは以下の3ワークスペースで構成する。

| Workspace | パッケージ名 | 役割 | 実行場所 |
| --- | --- | --- | --- |
| `apps/web` | `@repo/web` | Next.js Webアプリケーション | ローカル / Vercel |
| `apps/container` | `@repo/container` | Node.js バックエンド | ローカルDocker / OCI ARM |
| `packages/shared` | `@repo/shared` | 共通コード、型、スキーマ、DB関連処理 | `@repo/web`・`@repo/container` から参照 |

依存方向は `@repo/web` → `@repo/shared` および `@repo/container` → `@repo/shared` の一方向とし、`@repo/shared` から各アプリ固有コードへの逆参照や、`web` と `container` 間の直接参照は行わない。

## 標準ディレクトリ構成

```text
my-project/
├── .env
├── .env.development
├── .env.preview
├── .env.production
├── .env.deploy
├── .gitignore
├── .dockerignore
├── package.json
├── package-lock.json
├── tsconfig.base.json
├── README.md
│
├── apps/
│   ├── web/                  # Next.js アプリ（内部構成は web/structure.md 参照）
│   └── container/            # Node.js コンテナアプリ（内部構成は container/docker.md 参照）
│
├── packages/
│   └── shared/
│       ├── package.json
│       ├── tsconfig.json
│       ├── db/
│       │   ├── drizzle.config.ts
│       │   ├── migrate.ts
│       │   ├── schema.ts
│       │   ├── client.ts
│       │   └── drizzle/      # 生成されたSQLマイグレーション・meta/
│       └── src/
│           ├── index.ts
│           ├── types/
│           ├── schemas/
│           └── utils/        # エラー正規化ヘルパー等の共通ユーティリティ
│
└── scripts/
    ├── dev.mjs
    ├── deploy.mjs
    ├── deploy-preview.mjs
    ├── stop-preview.mjs
    ├── rollback.mjs
    ├── lib/
    │   ├── env.mjs
    │   ├── docker.mjs
    │   ├── ssh.mjs
    │   └── release.mjs
    └── remote/
        ├── activate.sh
        ├── stop-preview.sh
        ├── rollback.sh
        └── prune-images.sh
```

## 各ディレクトリの責務

- **`apps/web`**: Next.js アプリケーションコードのみを管理する。ホスティング先は Vercel とする。
- **`apps/container`**: Node.js バックエンドコード、`Dockerfile`、環境別 Docker Compose 定義を管理する。
- **`packages/shared`**: Web と Container で共有する型、バリデーションスキーマ、ユーティリティ（エラー正規化処理を含む）、および PostgreSQL / Drizzle 関連処理（`db/`）を集約する。DBマイグレーションの実行本体は `packages/shared/db/migrate.ts` に置き、各起動・デプロイスクリプトから呼び出す。
- **`scripts/`**: 開発PCから実行するローカル開発・デプロイ・Preview停止・ロールバックの制御スクリプトを配置する。
  - **`scripts/lib/`**: `dotenv` による環境変数読み込み（`env.mjs`）や、コンテナ運用で使用する Docker・SSH/SCP・リリース管理の共通モジュールへ責務を分割し、スクリプト間の重複実装を防ぐ。
  - **`scripts/remote/`**: コンテナ運用時にリモートホスト（OCI）の Bash で実行するシェルスクリプトをリポジトリ内で管理する（リモート側ファイルシステムには配置せず、SSH標準入力から流し込む。詳細は `container/remote-scripts.md` を参照）。
