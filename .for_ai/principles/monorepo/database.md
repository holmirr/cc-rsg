# データベース・マイグレーション規約

## 基本方針と接続前提条件

PostgreSQL と Drizzle ORM（ドライバ: `postgres.js`、マイグレーション生成: Drizzle Kit）を採用し、DB関連コードをすべて `packages/shared/db/` に集約する。

- **単一スキーマ・環境別適用**: スキーマ定義とマイグレーションSQLは全環境で共通化し、適用先DBのみを切り替える（環境別のスキーマやSQLファイルを作らない）。
- **開発PCからの実行徹底**: マイグレーション適用は Development・Preview・Production すべてで開発PCの Node.js プロセスから実行する。Docker Compose 内や OCI ホスト上でのマイグレーション実行は行わない（`--from-process-env` 等のリモート実行用オプションも設けない）。
- **事前ネットワーク確立前提**: 開発PCおよび各アプリ実行環境から対応するDBへ接続できることを必須条件とし、DBへのアクセスは必要なユーザー・ネットワークに制限する。プライベートネットワーク内のDBへ接続するためのVPNやSSHトンネルは事前確立を前提とし、マイグレーションスクリプト内にトンネル自動構築処理を含めない。

## ディレクトリと設定構成

```text
packages/shared/db/
├── drizzle.config.ts   # Drizzle Kit 設定（DB接続不要で差分SQL生成）
├── schema.ts           # テーブル・カラム・制約・インデックス定義
├── client.ts           # アプリ実行時に共有利用する Drizzle クライアント生成
├── migrate.ts          # 開発PCから実行する環境別マイグレーション処理
└── drizzle/            # 生成されたSQLマイグレーションとメタデータ（Git管理必須）
```

### `schema.ts` と `drizzle.config.ts` の例

```ts
// packages/shared/db/schema.ts
import { pgTable, integer, text, timestamp } from "drizzle-orm/pg-core";

export const users = pgTable("users", {
  id: integer("id").primaryKey().generatedAlwaysAsIdentity(),
  email: text("email").notNull().unique(),
  createdAt: timestamp("created_at", { withTimezone: true }).defaultNow().notNull(),
});
```

```ts
// packages/shared/db/drizzle.config.ts
import { defineConfig } from "drizzle-kit";

export default defineConfig({
  dialect: "postgresql",
  schema: "./db/schema.ts",
  out: "./db/drizzle",
});
```

### `packages/shared/package.json` のスクリプトと依存関係

- **必須依存**: `dependencies` に `drizzle-orm`, `postgres`, `dotenv`、`devDependencies` に `drizzle-kit`, `tsx`, `typescript` を含める（`"type": "module"`）。
- **スクリプト**:
  - `"generate": "drizzle-kit generate --config=./db/drizzle.config.ts"`
  - `"migrate": "tsx db/migrate.ts"`
  - `"migrate:dev": "tsx db/migrate.ts dev"`
  - `"migrate:preview": "tsx db/migrate.ts preview"`
  - `"migrate:production": "tsx db/migrate.ts production"`

## マイグレーション生成・適用ルール

1. **SQL生成**: 開発時に `npm run generate -w @repo/shared` を実行し、`db/drizzle/` に出力されたSQLを開発者が確認したうえでメタデータとともにGitコミットする。起動時やデプロイ時にマイグレーション生成を自動実行してはならない。
2. **適用制御（`migrate.ts`）**:
   - 対象環境引数は `dev`・`preview`・`production` のみ許可し、省略や不正値は即エラーとする。
   - 本番適用（`production`）では `--confirm-production` フラグの明示指定を必須とする。
   - ルートの `.env` と `.env.<stage>` を `dotenv.config({ override: true })` で読み込み、対象ステージ専用ファイル自体に `DATABASE_URL` が明示されていなければエラーとする（誤って別環境のURLを使う事故を防ぐ）。
   - Drizzle 標準マイグレータにより適用済みSQLの重複実行を防ぐ。通常運用では `npm run dev` / `deploy:preview` / `deploy` が内部的に呼び出す。

```ts
// packages/shared/db/migrate.ts（主要処理）
import { config } from "dotenv";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import postgres from "postgres";
import { drizzle } from "drizzle-orm/postgres-js";
import { migrate } from "drizzle-orm/postgres-js/migrator";

const stage = process.argv[2];
if (!["dev", "preview", "production"].includes(stage)) {
  throw new Error("Invalid migration stage");
}
if (stage === "production" && !process.argv.includes("--confirm-production")) {
  throw new Error("Production confirmation required");
}

const rootDir = fileURLToPath(new URL("../../../", import.meta.url));
const suffix = stage === "dev" ? "development" : stage;

const common = config({ path: resolve(rootDir, ".env"), override: true });
if (common.error) throw common.error;

const specific = config({ path: resolve(rootDir, `.env.${suffix}`), override: true });
if (specific.error) throw specific.error;
if (!specific.parsed?.DATABASE_URL) {
  throw new Error(`DATABASE_URL is missing in .env.${suffix}`);
}

const migrationsFolder = fileURLToPath(new URL("./drizzle/", import.meta.url));

async function main() {
  const client = postgres(process.env.DATABASE_URL!, { max: 1 });
  try {
    await migrate(drizzle(client), { migrationsFolder });
  } finally {
    await client.end();
  }
}

main().catch((error) => {
  console.error("Migration failed:", error);
  process.exitCode = 1;
});
```

## ロールバック耐性とアプリケーションからの利用規約

- **後方互換スキーマ変更**: アプリケーションのロールバック時にDBマイグレーションの自動逆適用は行わない。スキーマ変更は原則として旧バージョンのアプリケーションと互換性を保てる段階的変更とし、Production DBで破壊的変更を行う場合は事前にバックアップと復旧手順を用意する。
- **サーバー専用利用**: `db/client.ts` の Drizzle クライアントは Node.js バックエンド、または Next.js のサーバー側処理（Server Components / Server Actions / Route Handlers）からのみ利用する。`DATABASE_URL` やDBクライアントをブラウザ向けバンドルに絶対に含めてはならない。
