# Guaranty Tasks — Frontend

React + Vite + TypeScript + TailwindCSS + React Router + TanStack Query + React Hook Form + Zod, per the blueprint's mandated stack. No axios or other unlisted dependencies — the API client is a small hand-written `fetch` wrapper (`src/lib/api.ts`).

## A note on verification

Like the backend, this was built in a sandboxed environment **with no network access**, so `npm install` could not actually run and no dependency (`react-router-dom`, `@tanstack/react-query`, `react-hook-form`, `zod`, `@hookform/resolvers`, or their type definitions) could be installed to run a real `tsc` type-check or `vite build`. Node and a bare global TypeScript compiler *were* available, but without the project's actual dependencies installed there was nothing meaningful to type-check against.

What I did instead, since I couldn't rely on the compiler to catch mistakes here the way `py_compile` did for the backend:
- Wrote every file by hand against each library's real, current API (React Router v6 route/element patterns, TanStack Query v5's object-argument hook signatures, React Hook Form v7 + `@hookform/resolvers/zod`, Zod v3).
- Ran an automated cross-check (a small Python script, not shipped) verifying that **every `@/...` import in every file resolves to a real file**, and that **every named import matches an actual named export** in its target module — this caught zero mismatches on the final pass, but it caught and fixed one real bug along the way (see below).
- Manually traced the auth flow, the admin RBAC nav-filtering logic, and the withdrawal form's conditional fields for logical correctness.

**One real bug this process actually caught**: Vite does not read `tsconfig.json`'s `paths` config on its own — I'd used `@/...` imports throughout every file (per `tsconfig.json`'s `paths` mapping) but had not configured a matching `resolve.alias` in `vite.config.ts`. Without that fix, every single import in the app would have failed to resolve at build/dev time despite type-checking cleanly against `tsconfig.json` in isolation. Fixed in `vite.config.ts`.

**A second gap this process caught**: the FINANCE-role wallet capabilities (`useAdminWalletTransactions`, `useAdjustBalance`) had hooks written but no page or route actually using them — built and wired in as `AdminWalletPage` once the export-matching script's hook-usage cross-check flagged the hooks as defined-but-unconsumed.

Please actually run `npm install && npm run build` yourself before deploying — this eliminates most, but not all, of the risk of relying on a from-memory implementation of library APIs I could not execute against.

## Running locally

```bash
cd frontend
cp .env.example .env      # set VITE_API_URL if your backend isn't on localhost:8000
npm install
npm run dev                # http://localhost:5173
```

Requires the backend (Phases 1–9) running and reachable at `VITE_API_URL`.

## Structure

```
src/
  lib/api.ts            — fetch wrapper: JWT attach, single-flight refresh-and-retry on 401
  lib/queryClient.ts     — TanStack Query client config
  types/index.ts         — TypeScript types mirroring the backend's DRF serializers
  context/AuthContext.tsx — current user, login/logout, bootstraps from stored token
  hooks/                 — one file per domain (useTasks, useWallet, useReferrals,
                            useWithdrawals, useNotifications) plus useAdmin.ts, which holds
                            every admin-side hook grouped by domain with role comments
  schemas/                — Zod schemas per form (auth.ts, tasks.ts, admin.ts)
  components/ui/          — Button, Input, Select, TextArea, Card, Badge, Spinner, EmptyState, ErrorBanner
  components/layout/      — AppShell (mobile bottom nav / desktop side nav), AdminShell
                            (role-filtered sidebar), AuthLayout, route guards
  pages/                  — one file per user-facing page
  pages/admin/            — one file per admin page
```

## Design decisions worth flagging

- **No axios.** The blueprint's frontend stack list doesn't include it, so the API client is a
  small `fetch`-based wrapper instead of pulling in a dependency that wasn't asked for.
- **JWT refresh is single-flighted.** If several requests 401 at once (e.g. a page that fires
  four queries in parallel right as the access token expires), they all await the *same*
  in-flight refresh call rather than each independently hitting `/auth/token/refresh/` — the
  first refresh's result is reused by all of them.
- **The admin sidebar filters its own items by role**, mirroring
  `apps/core/permissions.py`'s `require_admin_roles` mapping exactly (documented in a comment
  right on the nav item list). This is UI convenience only — hiding a nav link doesn't grant or
  revoke any actual access; the API enforces every role requirement itself regardless of what the
  frontend shows. A MODERATOR who manually navigates to `/admin/wallet` would just get 403s from
  every request the page makes.
- **`admin_role` was added to `/me/`'s response** (a small, deliberate backend change — see the
  top-level README's Phase 10 section) specifically so the frontend can decide whether to show
  the admin shell at all, without that endpoint becoming writable for role data — it's exposed as
  a read-only field, exactly like everything else `/me/` returns.
- **Starting a task navigates to the wallet page** as a pragmatic MVP choice — proof submission
  happens from the task detail page (`/tasks/:taskId`), which shows the submission form once a
  submission exists in the `STARTED` state. A more polished flow would deep-link straight back to
  the task detail page after starting it; noted here rather than silently done differently from
  what a first read of the code might suggest.
- **Admin action confirmations use `window.prompt`/`window.confirm`** for reasons (suspension
  reason, rejection reason, resolution notes) rather than modal components — a deliberate scope
  cut to keep the admin panel's file count and review surface manageable; swapping these for a
  proper modal component is a pure UI polish task with no data-flow changes needed.
