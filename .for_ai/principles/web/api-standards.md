# Web HTTP API（Route Handlers）規約

## 用途と採用基準

HTTP エンドポイントが必要な場合は App Router の Route Handlers（`src/app/api/<path>/route.ts`）を使用し、以下の用途に限定する。

- 外部システムへ公開する HTTP API
- Webhook の受信
- HTTP によるファイル配信・ダウンロード提供
- 外部サービス連携コールバックなど、Server Actions では適さない HTTP 通信

### Server Actions・`libs` との使い分け

- **フォーム送信**: 通常の画面フォーム送信には Route Handlers を作らず Server Actions（`web/forms-and-actions.md`）を優先する。
- **サーバー内呼び出し**: Server Components から同一アプリケーション内の Route Handlers を HTTP（`fetch`）経由で呼び出さず、共通のサーバー側ライブラリ（`libs`）を直接呼び出す。
- **定期画面更新**: クライアントの定期表示更新のためだけに取得専用 Route Handler を新設することは原則避け、`router.refresh()`（`web/data-and-cache.md`）を利用する。

## 独立した認証・認可の実装

Route Handlers はページ表示とは異なる経路から直接呼び出されるため、`src/proxy.ts` のページ認可結果に依存せず、**ハンドラ内で独立した認証・認可を必ず実行する**。

```ts
// src/app/api/example/route.ts（Auth.js セッションを利用する内部向けAPIの例）
import { auth } from "@/auth";

export async function GET() {
  const session = await auth();

  if (!session?.user) {
    return Response.json(
      { message: "認証が必要です。" },
      { status: 401 }
    );
  }

  // 認証済みであっても対象リソースへの操作・閲覧権限がない場合は 403 を返す
  return Response.json({ message: "Success" });
}
```

- 認証済みユーザーであっても対象データへの所有権やロール権限がない場合は適切な認可エラー（`403` 等）を返す。
- 外部システム・Webhook 専用のエンドポイントでは必ずしも Auth.js を使う必要はなく、APIキー検証や HMAC 署名検証など要件に適した認証方式を採用する。
