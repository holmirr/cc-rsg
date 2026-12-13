# Web データ取得・キャッシュ・定期更新規約

## データ性質に応じたキャッシュ方針

すべてのデータを一律にキャッシュする、または一律にキャッシュしない方針は採らず、データの性質に応じて使い分ける。

| データの種類 | キャッシュ方針 |
| --- | --- |
| 定期更新対象のデータ | キャッシュしない |
| ユーザー固有のデータ | 原則キャッシュしない（他ユーザーと共有されるキャッシュへの混入を厳禁とする） |
| リアルタイム性が必要なデータ | キャッシュしない |
| 更新頻度の低い公開データ | 必要に応じてキャッシュする |
| マスターデータ | データの性質・更新頻度に応じて判断する |

### 非キャッシュ取得とキャッシュ取得

- **キャッシュしない取得**: `fetch(apiUrl, { cache: "no-store" })` 等を使用し、Next.js の Data Cache やページ全体の静的キャッシュ、DBクエリの永続キャッシュによって古い情報が返されないようルートのレンダリング方式も含めて確認する（外部API・CDN側のキャッシュ鮮度も確認する）。
- **キャッシュする取得**: `fetch(apiUrl, { next: { revalidate: 3600, tags: ["public-data"] } })` や Next.js v16 の Cache Components 等の対応APIを使用する場合は、以下の4点を明確にする（具体的な対象・有効期間・無効化条件はプロジェクトごとに決定）。
  1. キャッシュ対象
  2. キャッシュの有効期間
  3. キャッシュの無効化条件
  4. ユーザー間で共有してよいデータかどうか

### データ更新時のキャッシュ無効化

Server Actions でデータを更新した際は、採用したキャッシュ方式に応じて `next/cache` の API を適切に使い分け、更新対象と無関係なキャッシュを不用意に失効させない。

| API | 主な用途 |
| --- | --- |
| `revalidatePath(path)` | 特定パスに関連するキャッシュの再検証 |
| `updateTag(tag)` | Server Action からタグ付きデータを即時失効させる |
| `revalidateTag(tag, "max")` | タグ付きデータを再検証し、段階的に更新する |

## 定期的な画面更新（`setInterval` + `router.refresh()`）

Client Components が Next.js サーバーから一定間隔で最新データを反映する必要がある場合は、`setInterval` と `router.refresh()` を組み合わせ、Server Components のデータ取得・描画を再利用する。

- 定期更新のためだけにデータ取得専用の Route Handler を新設することは原則避ける。
- RSC の更新にブラウザ全体の再読み込み（`window.location.reload()` 等）を使用しない（`router.refresh()` により影響を受けない Client state を維持したまま RSC Payload を更新する）。

```tsx
// src/components/AutoRefresh.tsx（パス固有なら対象パスの components/ に配置）
"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

type Props = { intervalMs: number };

export default function AutoRefresh({ intervalMs }: Props) {
  const router = useRouter();

  useEffect(() => {
    if (!Number.isFinite(intervalMs) || intervalMs <= 0) return;

    const timer = window.setInterval(() => {
      router.refresh();
    }, intervalMs);

    return () => {
      window.clearInterval(timer);
    };
  }, [router, intervalMs]);

  return null;
}
```

### 実装上の注意事項

- `router.refresh()` 自体はサーバー側の Data Cache を自動失効させないため、定期更新対象のデータ取得は必ず非キャッシュ設定にする。
- アンマウント時に必ず `clearInterval()` でタイマーを破棄する。
- 更新間隔はプロジェクトごとに決定し、短すぎる間隔で Vercel Functions や外部APIへ過剰なリクエストを送らない。必要に応じてバックグラウンドタブでの停止、重複更新防止、エラー時の間隔調整を実装する。
