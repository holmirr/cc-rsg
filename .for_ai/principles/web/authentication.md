# Web 認証・認可規約

## 認証の基本方針と環境変数

認証には Auth.js（`next-auth@beta`）を採用し、デフォルトで Credentials Provider と JWT セッション方式（`session: { strategy: "jwt" }`）を使用する。

- **`AUTH_SECRET` の管理**: ユーザーが事前に用意した値を環境変数に設定する。ソースコード、Git、ログ、クライアントバンドルに含めてはならない。
- **明示設定を禁止する環境変数**: `AUTH_URL` と `AUTH_TRUST_HOST` は明示的に設定しない（Auth.js のホスト自動判定と Vercel 自動認識を利用し、通常構成で `trustHost` の個別設定も行わない）。

## `src/auth.ts` への集約と Route Handler

`NextAuth()` の呼び出しは `src/auth.ts` の1箇所に集約し、他ファイルでの重複実行や Route Handler 内での再定義を禁止する。

```ts
// src/auth.ts
import NextAuth from "next-auth";
import Credentials from "next-auth/providers/credentials";
import { verifyCredentials } from "@/libs/auth/credentials";
import { isAccessAllowed } from "@/libs/auth/authorization";

export const { handlers, auth, signIn, signOut } = NextAuth({
  providers: [
    Credentials({
      credentials: {
        username: { label: "ユーザー名" },
        password: { label: "パスワード", type: "password" },
      },
      async authorize(credentials) {
        const username = credentials.username;
        const password = credentials.password;
        if (
          typeof username !== "string" ||
          typeof password !== "string" ||
          !username.trim() ||
          !password
        ) {
          return null;
        }
        return await verifyCredentials({ username, password });
      },
    }),
  ],
  session: { strategy: "jwt" },
  pages: { signIn: "/login" },
  callbacks: {
    authorized({ auth, request }) {
      return isAccessAllowed({
        pathname: request.nextUrl.pathname,
        session: auth,
      });
    },
  },
});
```

```ts
// src/app/api/auth/[...nextauth]/route.ts
import { handlers } from "@/auth";
export const { GET, POST } = handlers;
```

### `authorize()` と JWT / セッション設計

- **検証ロジックの分離**: `authorize()` で入力型・形式を検証したうえでプロジェクト固有の検証関数（`verifyCredentials` 等）を呼び出す。認証成功時はユーザー情報、認証情報不一致時は `null` を返し、システム障害等の異常は認証不一致と区別して扱う。
- **パスワード保護と防御**: パスワードをDB保存する場合は安全なハッシュを使用し平文保存を禁止する。認証試行へのレート制限など Credentials 単体では提供されない対策も検討する。
- **JWT・セッションの最小化**: 保持する情報は最小限とし、追加項目（`user.id`・権限・組織等）は `jwt()` / `session()` コールバックと `src/types/next-auth.d.ts` の型拡張で定義する。秘密情報を session に含めない。権限変更の即時反映が必要な処理では JWT の値だけに頼らず最新の権限を確認する。

## Proxy（`src/proxy.ts`）によるページ認可

Next.js v16 のページアクセス制御には従来の `middleware.ts` を使わず **`src/proxy.ts` を使用する**（`middleware.ts` の使用は禁止）。

```ts
// src/proxy.ts
export { auth as proxy } from "@/auth";

export const config = {
  matcher: [
    "/((?!api/|api$|_next/static|_next/image|favicon.ico|robots.txt|sitemap.xml).*)",
  ],
};
```

- `matcher` は公開静的ファイルや API 構成に応じて調整し、Auth.js エンドポイント（`/api/auth/*`）や内部リソースを誤って保護しない。
- `callbacks.authorized()`（および分離した `isAccessAllowed`）でページ認可を判定する。ログイン画面など未認証ユーザーが訪れるページでリダイレクトループを起こさないこと。高負荷なデータ取得や業務ロジックを Proxy に集約しない。

## 処理箇所ごとの責務分離と二重認可の禁止

| 処理箇所 | 責務 |
| --- | --- |
| Proxy（`src/proxy.ts`） | ページへのアクセス制御 |
| Server Components | ページ描画、表示に必要なユーザー情報の取得 |
| Server Actions / Route Handlers | 各操作・APIに対する**独立した認証・認可**（Proxy結果のみへの依存禁止） |
| データアクセス処理（`libs`） | データの閲覧権限・所有権などのデータ単位認可（省略禁止） |
| Client Components | UIの表示・操作制御（ボタン非表示等はセキュリティ上の認可とみなさない） |

- **Server Components での不要な二重認可禁止**: Proxy で保護済みのページにおいて、単なる未ログインリダイレクト目的だけで `if (!session) redirect("/login")` を重複実装しない（ユーザー名や `user.id` を利用するために `await auth()` を呼ぶことは許容される）。
- **個別決定事項**: 認証情報の取得元（DB/外部API/環境変数等）、認証項目、他プロバイダー要否、公開/保護パスのデフォルト方針、ロール/権限モデル、セッション有効期間、ログインURLと遷移先はプロジェクトごとに決定する。
