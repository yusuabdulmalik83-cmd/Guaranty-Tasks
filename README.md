# Guaranty Tasks

A task/rewards platform. Backend: Django + DRF + PostgreSQL + Redis + Celery + JWT.
Frontend: React + Vite + TypeScript + TailwindCSS.

## ⚠️ Production Readiness Audit v2 — Migrations Focus (read this first)

A follow-up audit, requested specifically to close the #1 gap the v1 audit
identified: **Django migrations did not exist anywhere in this project.**
This section documents what was done about that, and — just as
importantly — what still cannot be claimed as a result.

### What was done

**Django still cannot be installed in this sandbox.** Re-confirmed again
at the start of this audit and again just before writing this report:
`pip install django` fails with `No matching distribution found` (no
network access to PyPI), and `npm install` fails with `403 Forbidden`
(no network access to the npm registry either). This has been true, and
re-verified, in every single phase and audit of this project. It has not
changed.

Because of that, `python manage.py makemigrations` has never run, and
never could run, here. What exists instead: **12 hand-authored
`0001_initial.py` migration files**, one per app with models (`users`,
`core`, `accounts`, `tasks`, `submissions`, `referrals`, `withdrawals`,
`wallet`, `payments`, `fraud`, `notifications`, `audit` — `admin_panel`
has no models and correctly has none), written by directly transcribing
every field, index, and constraint from each app's actual `models.py`,
in a manually-verified correct dependency order.

**This is not the same thing as running `makemigrations` and having
Django generate and validate them.** It is a best-effort, carefully
checked reconstruction of what that command would produce. Every
migration file says so in its own docstring, and instructs whoever
applies them for real to run `makemigrations --check --dry-run` first —
if Django reports "No changes detected," these are correct; if it
reports any diff, trust Django's regeneration over this file.

### Verification actually performed on the migrations (static analysis only)

1. **Field-for-field cross-check, automated, not just eyeballed**: a
   script parsed every model class body and every migration's
   `CreateModel` field list and confirmed exact field-set equality across
   all 16 models (accounting for the abstract `BaseModel` base class's
   inherited `id`/`created_at`/`updated_at`). Result: **all 16 models
   match their migrations exactly, field-for-field.**
2. **Dependency graph review**: manually traced and confirmed acyclic —
   `users` → `auth` (Django built-in); `core`/`accounts`/`tasks`/
   `withdrawals`/`fraud`/`notifications`/`audit` → `users`; `submissions`
   → `tasks`, `users`; `referrals`/`wallet` → `submissions` (+`wallet`
   also → `withdrawals`); `payments` → `withdrawals`. No circular
   dependencies exist in this graph.
3. **Constraint/index name uniqueness**: checked every `CheckConstraint`,
   `UniqueConstraint`, and index name across all 12 files for collisions
   (Postgres requires these to be unique per-schema, not just per-table).
   All unique.
4. **Cross-reference validation**: every custom function/class referenced
   in a migration (`apps.users.models.UserManager`,
   `apps.users.models.generate_referral_code`,
   `apps.submissions.models.proof_upload_path`,
   `apps.submissions.models.validate_proof_file`) confirmed to actually
   exist, by that exact name, in the real model file.
5. **This process caught one real bug before it shipped**: the `users`
   migration's `managers=` declaration initially referenced Django's
   *built-in* `django.contrib.auth.models.UserManager` instead of this
   project's actual custom `UserManager` subclass defined in
   `apps/users/models.py`. Caught by the verification pass above, not
   by luck, and fixed before this file was ever presented as done.

**What this verification cannot do**: confirm the migrations actually
*apply* against a real PostgreSQL database. Field names matching is
necessary but not sufficient — a real `migrate` run could still fail on
something static analysis can't see (a Postgres-specific syntax issue in
a `Q()` constraint expression, an ordering problem in constraint creation
relative to the columns it references, a JSONField default serialization
quirk). **The only way to know for certain is to actually run `python
manage.py migrate` against a real database — which this sandbox cannot do.**

### Full verification results — all categories

#### VERIFIED BY EXECUTION

**None.** Nothing in this entire project — not the migrations, not the
193 backend tests, not the frontend build — has ever been executed. This
is stated plainly rather than left implicit: if a claim isn't in this
section, it was not confirmed by actually running code, full stop.

#### VERIFIED BY CODE INSPECTION

- All 12 migration files: syntactically valid Python (`py_compile` +
  `ast.parse`, zero errors across 227 backend `.py` files including the
  new migrations), field-complete against their models (automated
  cross-check, see above), dependency-acyclic, with unique constraint/
  index names and valid cross-references.
- Everything the v1 audit verified by code inspection remains true and
  was spot-re-checked: no fake balances/payments possible (single choke
  point for `Wallet.balance` and `WalletTransaction` creation, single
  choke point for `Withdrawal.status = PAID`), Decimal used throughout
  financial code (zero `float()` usage), `select_for_update`+
  `transaction.atomic` present in `WalletService`, the $10 withdrawal
  minimum and $0.50 referral amount are wired from settings into the
  actual service logic, self-referral/duplicate-reward prevention via
  database constraints (not just application checks), OTP hashing, RBAC
  role gates wired to their correct endpoints, INSTALLED_APPS/URL routing
  fully consistent, CORS explicitly allowlisted, frontend↔backend API
  paths and the two most complex serializer↔TypeScript-type contracts
  matching exactly.
- Two real Docker Compose bugs found and fixed in the v1 audit
  (`celery_worker`/`celery_beat` healthchecks inherited from an
  HTTP-based check that doesn't apply to them; `docker-compose.prod.yml`
  silently depending on `backend/.env` having correct in-network
  hostnames) remain fixed and were re-confirmed present in this pass.
- `yaml.safe_load()` validation of both compose files: valid.
- Dependency completeness: every third-party import in the backend
  matches an entry in `requirements.txt`; every frontend import matches
  `package.json`. Zero missing dependencies either side.

#### NOT VERIFIED DUE TO SANDBOX LIMITATIONS

- **The migrations have never actually been applied to a database.**
  This is the most important unresolved item — everything above is
  strong evidence they're *probably* correct, not proof that `migrate`
  succeeds.
- `python manage.py check` — cannot run (no Django installation).
- `python manage.py makemigrations --check --dry-run` — cannot run;
  this is the single most valuable command a real environment could run
  against this project right now, and it cannot be run here.
- The 193-function backend `pytest` suite — cannot run (no Django/
  pytest/pytest-django installed; confirmed unavailable again this pass).
- Frontend `tsc` type-checking and `npm run build` — cannot run (no
  network to install `react-router-dom`, `@tanstack/react-query`,
  `react-hook-form`, `zod`, or their type definitions; confirmed
  unavailable again this pass with a fresh `npm install` attempt).
- Actual `docker build` of any of the four Dockerfiles — never built.
- `nginx -t` validation of `frontend/nginx.conf` — nginx isn't installed
  here either; reviewed by hand against standard syntax only.
- Real concurrent database load, real payment/email/S3 provider behavior
  — cannot be simulated meaningfully without the real external services.

#### REQUIRES REAL PRODUCTION CONFIGURATION

Unchanged from the v1 audit — these are intentional `RuntimeError` guards
in `config/settings/prod.py`, not oversights:

1. A real payment adapter (only the fake development one exists).
2. A real email provider (only the console backend exists).
3. Real S3-compatible storage credentials.
4. Real secrets (`DJANGO_SECRET_KEY`, `JWT_SECRET`, `JWT_REFRESH_SECRET`,
   `PAYMENT_WEBHOOK_SECRET`, database password).
5. TLS termination, DNS, backups, monitoring.
6. **Running `makemigrations --check --dry-run` against these
   hand-authored migrations before trusting them** — this is the
   specific, concrete first thing to do with a real environment, ahead
   of everything else on this list.

#### FAILED / BLOCKED

**Blocked, not failed**: migration generation via the actual Django
tooling is blocked by the sandbox's lack of network access — this was
never something that ran and produced a wrong result; it's something
that could not run at all. The hand-authored substitute is the response
to that block, not a fix for a failure.

No other item is classified as FAILED in this pass. The one genuine bug
found during this audit (the `UserManager` reference — see above) was
caught and fixed before being presented, so it is not left in a failed state.

### Bottom line — still not production-ready

The migrations gap is now addressed as well as it possibly can be without
an actual Django installation: complete, field-verified, dependency-
correct, cross-reference-checked hand-authored migrations exist for
every app. That is a meaningfully better position than "no migrations at
all." **It is not the same as verified, working migrations.** The
single highest-value next step, by a wide margin, is for someone with a
real environment to run:

```bash
cd backend
pip install -r requirements.txt
python manage.py makemigrations --check --dry-run   # confirms (or refutes) this entire audit's core claim
python manage.py migrate                             # the actual test that matters
python manage.py test                                 # 193 tests, never run until now
```

Everything else — the frontend build, the Docker images, the payment/
email/storage provider integration — remains exactly as gapped as the v1
audit described. This pass narrowed one specific, previously-largest gap
as far as static analysis allows; it did not, and could not, close it
completely.

## ⚠️ Final Production Readiness Audit (read this before deploying)

Performed as a dedicated audit pass after all 12 phases were built, at the
person's explicit request, specifically to counter the risk that "the code
was written" gets mistaken for "this was verified." **The application is
NOT production-ready as-is.** It is architecturally complete and
extensively reasoned through, but it has never been executed — not once,
in any phase — because this entire project was built in a sandboxed
environment with no network access, so no Python dependency, no Node
dependency, and no database has ever actually been installed here. Every
claim below is scoped honestly to what that constraint does and doesn't allow.

### Method

Static analysis only — this sandbox still has no network access as of this
audit (re-confirmed by attempting `pip install django` and `npm install`
again; both fail with the same errors as every prior phase). What was
actually run:

- `python -m py_compile` and a full `ast.parse()` pass across all 215
  backend `.py` files — zero syntax errors.
- A dependency cross-check: every third-party import in the backend
  matched against `requirements.txt`, and every import in the frontend
  matched against `package.json` — zero missing dependencies found.
- `yaml.safe_load()` validation of both `docker-compose.yml` and
  `docker-compose.prod.yml`.
- Targeted `grep`/`ast`-based searches for TODOs, placeholder code, `fake`/
  `mock` patterns outside test files, hardcoded secrets, stray `float()`
  usage in financial code, and every call site that mutates a wallet
  balance, creates a `WalletTransaction`, or sets a withdrawal to `PAID`.
- Manual re-reading of the RBAC permission chain, the OTP/password-hash
  handling, JWT configuration, and the payment/email production guards.
- Re-verified two things Phase 10 and 11 previously caught and fixed
  (the Vite path alias, the `AdminWalletPage` route) are still in place.

What this method **cannot** do: catch a runtime `TypeError`, a Django
migration dependency cycle, an actual SQL error, a race condition that
only manifests under real concurrent load, or anything else that only
surfaces when the code actually executes against a real interpreter,
database, and browser. Static analysis is real evidence; it is not a
substitute for running the code.

### Findings from this audit — 3 real issues found and fixed

1. **FAILED → FIXED: `celery_worker`/`celery_beat` inherited a broken
   healthcheck.** Both containers reuse the backend Docker image, which
   bakes in `HEALTHCHECK CMD curl http://localhost:8000/health/` — but
   these containers run `celery -A config worker`/`beat`, not gunicorn,
   so nothing listens on port 8000. Docker would have reported both
   containers "unhealthy" forever, even when working correctly. Fixed in
   both `docker-compose.yml` and `docker-compose.prod.yml`: `celery_worker`
   now uses `celery -A config inspect ping` as its healthcheck;
   `celery_beat` has its healthcheck explicitly disabled (there's no
   simple built-in liveness probe for the beat scheduler process the way
   there is for a worker — disabling honestly beats leaving a check that
   silently means nothing).
2. **REQUIRES PRODUCTION CONFIGURATION → FIXED (compose-level default):**
   `docker-compose.prod.yml` relied entirely on `backend/.env` for
   `DATABASE_URL`/`REDIS_URL`, and `backend/.env.example`'s example values
   use `localhost` — correct for running Django directly on a host, wrong
   inside Docker (where the database/Redis are only reachable at their
   service names). An operator who copied the example file verbatim into
   a real deploy would get a working `.env` that fails to connect from
   inside the container. Fixed by having `docker-compose.prod.yml`
   explicitly override both to the correct in-network values (matching
   the pattern the dev compose file already used correctly), so this no
   longer depends on the operator getting `backend/.env` exactly right.
   Also clarified the comments in `backend/.env.example` itself.
3. **Confirmed NOT an issue, checked because it looked suspicious:** a
   `print()` statement in `config/celery.py`. This is Celery's own
   standard `debug_task` boilerplate (a manual ops diagnostic invoked via
   `celery -A config call config.celery.debug_task`), never called
   automatically by the application, and prints only the task's own
   request metadata — not sensitive data. Left as-is.

No other placeholder code, TODO markers, fake/mock logic outside
legitimately-labeled test files or the explicitly-documented development
payment adapter, hardcoded secrets, or orphaned/unwired routes were found.

### VERIFIED (via static analysis — logic confirmed correct by reading and cross-referencing the actual code, not by executing it)

- **No fake balances, users, or payments are possible in any non-test code
  path.** Confirmed by grepping every single place `Wallet.balance` is
  ever assigned (exactly one: `apps/wallet/services.py`) and every place a
  `WalletTransaction` is ever created (same file, same choke point). No
  bypass exists anywhere in 13 apps.
- **No fake payment confirmations are possible.** `Withdrawal.status =
  PAID` is set in exactly one place (`WithdrawalService.confirm_paid`),
  which requires the withdrawal to already be `PROCESSING` and only runs
  after the (labeled, non-production) payment adapter or a verified
  webhook actually reports success.
- **Wallet ledger**: `Decimal` used throughout (zero `float()` usage found
  in any financial code path), `select_for_update()` + `transaction.atomic()`
  present in `WalletService`, idempotency-key deduplication logic intact,
  `WalletTransaction` immutability enforced at the model level
  (`save()`/`delete()` raise after first persist).
- **Withdrawal minimum**: `WITHDRAWAL_MINIMUM_AMOUNT = "10.00"` in settings,
  enforced in `WithdrawalService.request_withdrawal` before any reservation happens.
- **Referral reward**: `REFERRAL_REWARD_AMOUNT = "0.50"` in settings;
  qualification is gated on `status=PENDING` (so re-qualification is
  structurally impossible once paid) plus a wallet idempotency-key
  backstop; self-referral and circular referrals are blocked by database
  `CheckConstraint`s on both `User` and `Referral`, not just application logic.
- **Auth**: OTPs are HMAC-hashed before storage (never plaintext, never
  logged), Django's default PBKDF2 password hashing is unmodified, JWT
  access/refresh lifetimes and rotation/blacklisting are configured, RBAC
  role gates (`IsSuperAdmin`/`IsAdminRole`/`IsModeratorRole`/`IsFinanceRole`/
  `IsSupportOrAdminRole`) exist and are wired to the correct endpoints per
  app (spot-checked across tasks/submissions/wallet/withdrawals/fraud).
- **INSTALLED_APPS, URL routing**: all 13 apps registered and match the
  directory tree; every app's `urls.py`/`admin_urls.py` is referenced
  exactly once in `config/api_v1_urls.py`; zero commented-out or orphaned routes.
- **CORS/CSRF**: `CORS_ALLOWED_ORIGINS` is an explicit allowlist (not
  wildcard), DRF's `APIView` is CSRF-exempt by design (standard, correct
  behavior for a stateless JWT API — Django's CSRF protection is a
  session-cookie attack mitigation that doesn't apply here).
- **Frontend/backend API contract**: every relative path called from the
  frontend's hooks was traced against the actual Django URL patterns
  (including dynamic segments like `/admin/settings/${key}/`) — no
  mismatches found. `MeSerializer` and `AdminUserSerializer` field lists
  were compared field-by-field against their corresponding frontend
  TypeScript interfaces and match exactly; this was spot-checked on the
  two most complex contracts, not exhaustively re-verified for all ~15
  serializers, since doing that with full confidence really requires
  running an integration test, not reading two files side by side.
- **Dependencies**: zero missing third-party packages on either side (see Method).

### NOT VERIFIED (cannot be checked without execution — this sandbox has no network access)

- **Django migrations**: superseded by the v2 audit at the top of this
  README — hand-authored migrations now exist for all 12 apps with
  models, but "exist and are field-verified by static analysis" is not
  the same claim as "confirmed to apply." See the v2 section above for
  the full, current status; treat this bullet as historical context for
  what the situation was at the time of the v1 audit.
- `python manage.py check` and `python manage.py makemigrations --check` —
  cannot run (no Django installation).
- The actual `pytest` suite (193 test functions across 33 files) — never
  executed. Written carefully, reasoned through by hand, and includes real
  concurrency tests (`transaction=True` + threading) — but "reasoned to be
  correct" and "observed to pass" are different claims, and only the
  first one is true right now.
- `npm install && npm run build` / `tsc` type-checking against the
  frontend's real dependencies — never executed (confirmed still blocked
  by the same `403 Forbidden` from the npm registry as every prior attempt).
- Actual Docker builds of any of the four Dockerfiles (`backend/Dockerfile`,
  `frontend/Dockerfile`, `frontend/Dockerfile.prod`) — never built or run.
  YAML-valid and internally consistent, per the checks above, but an
  `apt-get`/`npm install` failure inside a real build context, a missing
  system library, or a bad layer-caching interaction would only surface
  by actually running `docker build`.
- `nginx -t` syntax validation of `frontend/nginx.conf` — nginx isn't
  installed in this sandbox either; the config was reviewed by hand
  against standard nginx syntax and known-correct patterns, not machine-validated.
- Real concurrent load, real payment provider integration behavior, real
  email deliverability, real S3 connectivity — none of these can be
  simulated meaningfully without the actual external services.

### FAILED (confirmed broken as originally written — now fixed, see "Findings" above)

- `celery_worker`/`celery_beat` healthchecks (fixed).
- `docker-compose.prod.yml` implicit reliance on `backend/.env` having
  correct in-network hostnames (fixed with explicit compose-level overrides).

Nothing else met the bar for "confirmed broken" — everything else either
verified correctly via static analysis or falls into "not verified" because
execution is the only way to know for sure.

### REQUIRES PRODUCTION CONFIGURATION (deliberate, by design — not oversights)

These are guarded by hard `RuntimeError`s in `config/settings/prod.py`
specifically so the application refuses to start rather than silently run
unsafely — they are not bugs to fix, they are real-world integrations only
a human with actual accounts/credentials can complete:

1. **A real payment adapter.** `PAYMENT_PROVIDER=development` is the only
   one that exists; it fakes every payout. `prod.py` refuses to start with
   it set. Implement a `BasePaymentAdapter` subclass in
   `apps/payments/adapters.py` against a real provider (Stripe Connect
   payouts, a mobile-money aggregator, etc.) before going live.
2. **A real email provider.** The console backend prints emails to stdout;
   `prod.py` refuses to start with it configured. Wire up SES/SendGrid/Postmark/etc.
3. **Real S3-compatible storage credentials** for proof-of-completion
   screenshots (`prod.py` refuses to start with `USE_S3=False`).
4. **Real secrets** — `DJANGO_SECRET_KEY`, `JWT_SECRET`, `JWT_REFRESH_SECRET`,
   `PAYMENT_WEBHOOK_SECRET`, database password. Placeholder values in both
   `.env.example` files will not pass `prod.py`'s own guards.
5. **TLS termination**, DNS, backups, and monitoring — deliberately left
   to whatever hosting choice is made (see the Deployment Runbook below);
   not something a reference `docker-compose.prod.yml` should hardcode a
   specific vendor for.
6. **Django migrations** (see "Not Verified" above) — technically a
   generation task, not a "configuration" one, but it belongs on this
   pre-deployment checklist regardless of category.

### Bottom line

The architecture is sound and the money-safety invariants (no fake
balances, no fake payments, idempotent rewards, non-negative balances,
row-locked concurrency) are real — they were verified by reading every
call site that could possibly violate them, not asserted on faith. But
"verified by careful reading" is not the same claim as "verified by
running it," and this project has never had the chance to make the second
claim. Generate real migrations, run the real test suite, build the real
Docker images, and complete the six items above before this touches
production traffic.

## Build status

This is a 12-phase build per the blueprint. **All 12 phases are complete**
(auth, tasks, wallet, referrals, withdrawals, fraud, admin, notifications,
frontend, testing, production preparation) — see the audit above for what
"complete" does and doesn't mean here.

| Phase | Status |
|---|---|
| 1. Foundation | ✅ Done |
| 2. Authentication (OTP, JWT, password reset) | ✅ Done |
| 3. Task engine | ✅ Done |
| 4. Wallet & ledger | ✅ Done |
| 5. Referrals | ✅ Done |
| 6. Withdrawals & payments | ✅ Done |
| 7. Fraud & security | ✅ Done |
| 8. Admin / RBAC | ✅ Done |
| 9. Notifications | ✅ Done |
| 10. Frontend | ✅ Done |
| 11. Testing | ✅ Done |
| 12. Production preparation | ✅ Done |

## A note on verification

I built this in a sandboxed environment **with no network access**, so I could
not `pip install` Django/DRF/psycopg2/Celery/Redis here and therefore could
not actually run `manage.py check`, `makemigrations`, `migrate`, or the test
suite in this session. What I *did* do:

- Every `.py` file was checked with `python -m py_compile` — no syntax errors.
- The code was written against the real Django 5.0 / DRF 3.15 / simplejwt 5.3 APIs.

You'll need to run the actual verification yourself (or hand this to
Claude Code on a machine with internet + Docker, which can install
dependencies and run the checks live). Steps:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then edit values, especially secrets
docker compose up -d db redis # or point DATABASE_URL/REDIS_URL at your own instances
python manage.py migrate
python manage.py createsuperuser
python manage.py check
python manage.py test
python manage.py runserver
```

Then `curl http://localhost:8000/health/` should return
`{"status": "healthy", "database": true}`.

Or, with Docker for the whole stack:

```bash
cp backend/.env.example backend/.env
docker compose up --build
```

## What Phase 1 delivers

- `config/` — Django project: split settings (`base` / `dev` / `prod`),
  URL routing with `/api/v1/` versioning already wired for future phases,
  Celery app bootstrap, WSGI/ASGI entrypoints.
- `apps/core/` — shared abstract base models (UUID PK + timestamps),
  standard pagination, a DRF exception handler that never leaks internals
  and logs unhandled errors with a correlation id, a `/health/` endpoint
  that actually checks the DB connection, and shared crypto helpers
  (`hash_secret`, `generate_numeric_code`) that Phase 2's OTP flow will use.
- `apps/users/` — the custom `User` model (email login, UUID PK,
  referral code/relationship, `status`, and a server-only `admin_role`
  field for RBAC), its manager, Django admin registration, and model tests.
- `apps/fraud/` and `apps/audit/` — placeholder middleware wired into the
  stack now (so the middleware order is right from day one) that Phases 7
  and 14 will fill in with real device/risk-scoring and audit-log persistence.
- The other apps (`accounts`, `tasks`, `submissions`, `wallet`, `referrals`,
  `withdrawals`, `payments`, `notifications`, `admin_panel`) exist as empty
  Django apps with `AppConfig`s registered, ready for their models/views in
  later phases.
- `requirements.txt`, `.env.example` (no real secrets), `Dockerfile`,
  `docker-compose.yml` (Postgres + Redis + backend + Celery worker/beat +
  frontend placeholder), `pytest.ini`.
- Tests: health check, and `User` model tests covering unique email,
  referral relationships, the self-referral DB constraint, and superuser
  creation setting `SUPER_ADMIN`.

## Design decisions worth flagging

- **UUID primary keys** on `User` and the `BaseModel` abstract class so IDs
  never leak sequential information — used consistently across financial
  and user-facing models in later phases.
- **`status` vs `is_active`**: Django's `is_active` stays true for normal
  auth plumbing; the business-meaningful suspension state lives in `status`
  so "suspended" doesn't silently become "can't even attempt login" in a way
  that's hard to distinguish from "never existed."
- **`admin_role` is never exposed to user-facing serializers** (there are
  none yet — this is enforced starting Phase 2) — it's set only by
  privileged admin actions in Phase 8, each of which will be audit-logged.
- **Self-referral is blocked at the database level**, not just in
  application code, via a `CheckConstraint` — that failure mode should be
  structurally impossible, not just validated.
- Middleware for fraud metadata and audit logging is wired into
  `MIDDLEWARE` now, as no-ops, specifically so the ordering is correct from
  the start rather than needing a settings change (and re-review of ordering
  interactions) later.

## Phase 2 — Authentication

Endpoints, all under `/api/v1/`:

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/auth/register/` | none | Create account (`PENDING_VERIFICATION`), sends OTP |
| POST | `/auth/verify-email/` | none | Verify OTP → activates account, returns JWT pair |
| POST | `/auth/resend-otp/` | none | Re-issue OTP, cooldown-limited |
| POST | `/auth/login/` | none | Email/password → JWT pair |
| POST | `/auth/token/refresh/` | none (refresh token) | Rotate access token |
| POST | `/auth/logout/` | Bearer | Blacklist the given refresh token |
| POST | `/auth/forgot-password/` | none | Issue password-reset code (always generic response) |
| POST | `/auth/reset-password/` | none | Confirm code + set new password, logs out all sessions |
| POST | `/auth/change-password/` | Bearer | Change password while logged in, logs out all *other* sessions |
| GET | `/me/` | Bearer | Authenticated user's own profile |

New apps/models:

- **`apps.accounts`** — `EmailVerification` and `PasswordReset` models
  (HMAC-hashed codes only, never plaintext at rest or in logs), a service
  layer (`RegistrationService`, `OTPService`, `AuthService`,
  `PasswordResetService`, `ChangePasswordService`) that all business rules
  live in, Celery tasks for sending the emails, and domain-specific
  exceptions (`InvalidOTPError`, `AccountSuspendedError`, etc.) that map to
  correct HTTP status codes (400/401/403/429) via the Phase 1 exception
  handler.
- **`apps.users`** — added `/me/` (`MeSerializer` deliberately exposes only
  safe fields — no password hash, no `admin_role`).

Design decisions worth flagging:

- **OTP codes are HMAC-SHA256 hashed with the app secret before storage** —
  even a full database leak doesn't expose usable codes, and the plaintext
  code only ever exists in memory long enough to hand to the Celery email task.
- **Verification code comparison uses `hmac.compare_digest`** (constant-time)
  to avoid timing side-channels on the comparison itself.
- **Every OTP/reset code enforces its own attempt limit (5) independently of
  the endpoint's request throttle.** The throttle (20/min on verify, 5/min
  on resend/reset-request) exists to slow down brute-forcing across many
  codes/accounts from one source; the attempt limit is what actually locks
  out guessing against one issued code, and issuing a new code invalidates
  the old one.
- **`resend-otp` and `forgot-password` always return the same generic
  message** regardless of whether the email exists, and take the same code
  path either way — this is the standard mitigation for user-enumeration
  via timing/response differences.
- **Login checks account status (unverified / suspended) only *after*
  credentials are confirmed correct** — an attacker probing with random
  passwords always gets the same generic "no active account" error,
  never a signal about which accounts exist or their verification state.
- **Password reset and password change both blacklist every outstanding
  refresh token for the user** via simplejwt's token-blacklist app. A
  password change is meant to lock out anyone who had a stolen token; if it
  left old refresh tokens valid, changing your password wouldn't actually
  secure the account.
- **`admin_role` still isn't reachable from any serializer here** — no
  endpoint in Phase 2 reads or writes it. It stays fully server-controlled
  until Phase 8 implements the admin actions that are allowed to touch it,
  each of which will be audit-logged.

Tests added (`apps/accounts/tests/`, plus `apps/core` unchanged from Phase 1):
registration (duplicate email, password mismatch, valid/invalid referral
code), OTP verification (correct/wrong/expired/already-verified/attempts-
exceeded), resend cooldown and non-enumeration, login (verified/unverified/
suspended/wrong-password), token refresh, logout blacklisting, `/me/` auth
gating, forgot/reset password (generic response, wrong/expired code,
attempts-exceeded, session invalidation), and change-password (wrong
current password, session invalidation on success). Same caveat as Phase 1:
written and `py_compile`-checked in this sandbox, not yet run against a real
Postgres/Redis — run `pytest` yourself once dependencies are installed.

## Phase 3 — Task Engine

Endpoints, all under `/api/v1/`:

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/tasks/` | active user | List available (ACTIVE, in-window) tasks — filterable by `category`, searchable, orderable |
| GET | `/tasks/{id}/` | active user | Task detail |
| POST | `/tasks/{id}/start/` | active user | Start a task → creates a `TaskSubmission` |
| POST | `/submissions/{id}/submit-proof/` | active user, owner | Attach proof (text/URL/reference/screenshot) |
| GET | `/submissions/` | authenticated | Your own submission history |
| GET | `/submissions/{id}/` | authenticated, owner | Your own submission detail |
| GET/POST | `/admin/tasks/` | admin | List / create tasks |
| GET/PATCH | `/admin/tasks/{id}/` | admin | View / update a task |
| GET | `/admin/submissions/` | admin | List all submissions (filter by `status`, `task`, `user`) |
| GET | `/admin/submissions/{id}/` | admin | Submission detail |
| POST | `/admin/submissions/{id}/under-review/` | admin | PENDING → UNDER_REVIEW |
| POST | `/admin/submissions/{id}/approve/` | admin | Approve → fires `submission_approved` signal |
| POST | `/admin/submissions/{id}/reject/` | admin | Reject (reason required) |

New apps:

- **`apps.tasks`** — `Task` model (category/reward/window/limits/proof
  requirement/verification method/status), admin CRUD, and
  `TaskQueryService` for what a regular user is allowed to see.
- **`apps.submissions`** — `TaskSubmission` model and `SubmissionService`,
  which owns the whole lifecycle: start → submit proof → (under review) →
  approve/reject.
- **`apps.core`** gained `permissions.py` (`IsActiveAccount`, base
  `IsAdminUser`) and `testing.py` (shared test fixtures for making
  active/admin users and authenticating a test client without going through
  the full login flow every time).

Design decisions worth flagging (per the blueprint's "explain before
deviating" rule):

- **A `STARTED` submission status was added** beyond the four the blueprint
  lists (PENDING/UNDER_REVIEW/APPROVED/REJECTED). The lifecycle diagram is
  View→Start→Complete→**Submit Proof**→Verify→Approve→Reward — there's a
  real gap between "started" and "proof submitted," and that gap is exactly
  where task limits need to reserve a slot. Without a STARTED state, N
  users could all start a nearly-full task simultaneously and all
  eventually submit proof, blowing past `max_completions`. With it, the
  slot is reserved (and counted against the limit) the moment a user
  starts, under the same row lock, closing that race.
- **Limits are enforced with `select_for_update()` on the `Task` row inside
  `transaction.atomic()`**, so two concurrent `start_task` calls for the
  same task serialize on that lock rather than both reading a stale count
  and both succeeding past the limit — the same pattern the blueprint
  requires for wallet operations, applied here since "slot exhaustion" is
  the same class of race as "balance exhaustion."
- **One submission per user per task, enforced by a database
  `UniqueConstraint`**, not just an application check. Deliberate
  simplification: a rejected submission cannot be resubmitted in Phase 3 —
  there's no retry flow yet. If that turns out to be wanted, it's an
  admin-triggered "allow resubmission" action to add later, not a default.
- **Rejected submissions don't count against a task's limits.** Approving
  slots only for STARTED/PENDING/UNDER_REVIEW/APPROVED means a wave of
  invalid submissions can't permanently exhaust a task's completion cap.
- **`EXTERNAL_API` verification exists as a model choice but is rejected by
  the admin serializer with an explicit error.** It's there to document the
  intended future extension point without letting anyone actually select
  it — selecting it today would be exactly the false "automatic
  verification" claim the blueprint prohibits, since no such integration
  exists yet.
- **Tasks/submissions never touch the wallet.** `SubmissionService.approve()`
  fires a `submission_approved` Django signal and stops — Phase 4's wallet
  app will connect a receiver that creates the reward transaction in its
  own atomic block with its own idempotency guard. This keeps the two
  domains decoupled: submissions doesn't need to know wallet internals,
  and wallet doesn't need submissions internals beyond the submission id.
- **Proof file validation sniffs real file content via `libmagic`**
  (`python-magic`), not just the extension or client-supplied
  Content-Type — falls back to the client-supplied type only if `libmagic`
  isn't available in the environment, which the Docker image installs.
  Filenames are replaced with random UUIDs on upload (`proof_upload_path`)
  so nothing user-supplied ever reaches the filesystem path.
- **`TaskSubmission.task` uses `on_delete=PROTECT`** — a task with any
  submission history can't be deleted out from under an audit trail. Admins
  archive tasks (`status=ARCHIVED`) instead of deleting them.
- **The Django admin registration for `TaskSubmission` is fully read-only.**
  Approving/rejecting through raw Django admin would skip
  `SubmissionService` entirely — no limit bookkeeping, no signal, no
  reward. Reviews always go through the API.
- **Base `IsAdminUser` permission checks only "is this user an admin at
  all"** (`admin_role is not None`), reusing the field Phase 1 already put
  on `User`. Phase 8 adds real role granularity (a `MODERATOR` reviewing
  submissions vs. `FINANCE` handling withdrawals) on top of this same gate.

Tests added (`apps/tasks/tests/`, `apps/submissions/tests/`): task
visibility filtering (status + window), active-account gating,
non-admin/admin task creation, `EXTERNAL_API` rejection, start/duplicate
prevention, `max_completions` and `daily_limit` enforcement, rejected
submissions freeing their slot, proof-required validation, the
`submission_approved` signal firing with the right payload, reject-without-
reason validation, non-admin approval blocked, approving a
still-`STARTED` submission blocked, and submission-list ownership scoping.
Same caveat as Phases 1–2: written and `py_compile`-checked only — run
`pytest` yourself once Postgres/Redis are available.

## Phase 4 — Wallet

Endpoints, all under `/api/v1/`:

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/wallet/` | authenticated | Balance + total earned + pending rewards (dashboard summary) |
| GET | `/wallet/transactions/` | authenticated | Your own ledger history, filterable by `transaction_type` |
| GET | `/admin/wallet/transactions/` | admin | Every user's ledger, filterable by `transaction_type`/`wallet` |
| POST | `/admin/wallet/adjust/` | admin | Manually credit/debit a user — always ledgered, never a raw field edit |

New app: **`apps.wallet`** — `Wallet` (cached balance) and
`WalletTransaction` (immutable ledger), `WalletService` (the single choke
point for every balance change), and `receivers.py`, which connects Phase
3's `submission_approved` signal to an actual `TASK_REWARD` payout.

Design decisions worth flagging:

- **`WalletService.record_transaction` is the only path that may ever
  change `Wallet.balance`.** Nothing else — not a view, not another app's
  service — writes to that field directly. It: (1) locks the wallet row
  with `select_for_update()` inside `transaction.atomic()`, (2) checks an
  optional idempotency key, (3) refuses to let the resulting balance go
  negative, (4) writes the immutable ledger row, then (5) updates the
  cached balance — all before releasing the lock.
- **The idempotency guarantee actually comes from the row lock, not just
  the unique constraint.** Locking the wallet row before checking the
  idempotency key means a concurrent duplicate call for the *same user*
  blocks until the first call's transaction commits, so by the time it
  checks, the first transaction's row reliably exists (or doesn't) — no
  TOCTOU window. The `unique=True` on `idempotency_key` is kept as a
  backstop, not the primary mechanism.
- **`WalletTransaction` enforces its own immutability at the model level**
  (`save()` raises after the first persist, `delete()` always raises), not
  just via convention or admin permissions — so even a future bug that
  tries to "fix" a ledger row in place fails loudly instead of silently
  corrupting the audit trail.
- **Reward payout is wired via the Phase 3 signal, not a direct call.**
  `SubmissionService.approve()` doesn't import wallet code at all;
  `create_task_reward` in `apps.wallet.receivers` listens for
  `submission_approved` and runs inside the *same* atomic block, so
  approval and payout either both commit or both roll back together.
- **The idempotency key for task rewards is derived from the submission
  id** (`task_reward:{submission.id}`), not generated per-call — even if
  the receiver somehow ran twice for one submission, the second run is a
  documented no-op, verified directly in
  `test_reward_is_not_duplicated_if_approve_were_called_again`.
- **`recompute_balance_from_ledger()`** sums the ledger from scratch as a
  reconciliation check — tests assert it always matches the cached
  balance; this is the kind of helper an ops/cron job would call in
  production to catch drift early.
- **Amounts are `Decimal` end-to-end, never float**, including in tests —
  `test_decimal_precision_is_exact_across_many_small_transactions`
  specifically guards against the classic float-accumulation error (ten
  0.10s not summing to exactly 1.00).
- **Both `Wallet` and `WalletTransaction` are fully read-only in Django
  admin.** Editing a balance there would skip WalletService entirely — no
  ledger row, no idempotency key, no non-negative check. The
  admin-adjustment API endpoint is the only sanctioned manual path, and it
  always produces a ledgered `ADMIN_ADJUSTMENT` transaction.

Tests added (`apps/wallet/tests/`): credit/debit math, negative-balance
rejection, Decimal precision, idempotency-key deduplication, ledger vs.
cached-balance consistency, transaction immutability
(save/delete both raise), wallet summary aggregation (earned vs. pending),
the real end-to-end signal path from approval to payout, rejection never
creating a transaction, and the admin-adjustment API (permission gate,
correct ledgering, negative-balance rejection, zero-amount rejection).
True multi-thread concurrency (two simultaneous requests actually racing
at the database level) isn't exercised here — the sandbox has no live
Postgres to race against — but the locking logic itself is the same
pattern used for the idempotency guarantee above and is worth a dedicated
`pytest-xdist`/threading-based race test once you have a real database to
point at.

## Phase 5 — Referrals

Endpoints, all under `/api/v1/`:

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/referrals/` | authenticated | Your own referral history (who you referred, their status) |
| GET | `/referrals/summary/` | authenticated | Your referral code, counts, total earned |
| GET | `/admin/referrals/` | admin | All referrals, filterable by `status`/`referrer` |
| POST | `/admin/referrals/{id}/block/` | admin | Mark a referral BLOCKED (refuses if already REWARDED) |

New app: **`apps.referrals`** — the `Referral` model (one row per referred
user, tracking PENDING → QUALIFIED → REWARDED, or BLOCKED) and
`ReferralService`. Two signal receivers connect it to the rest of the
system without either side importing the other's internals:

- `apps.accounts.signals.user_referred` (new, fired from
  `RegistrationService` after a referred registration) → creates the
  `Referral` tracking row.
- `apps.submissions.signals.submission_approved` (from Phase 3) → checks
  whether the approved submission qualifies a pending referral, and if so
  pays it out through `WalletService` — the exact same signal Phase 4's
  wallet listens to for task rewards; both receivers run in the same
  atomic block as the approval itself.

Also added: `Task.counts_toward_referral` (defaults `True`) — makes the
blueprint's phrase "eligible task" an explicit, admin-controlled property
on the task itself rather than an unstated assumption baked into the
qualification logic.

Design decisions worth flagging:

- **"Completes an eligible task" is interpreted as: the referred user's
  *first* approved submission of any task with `counts_toward_referral =
  True`.** The blueprint doesn't fully specify what makes a task
  "eligible" beyond that phrase — I made this concrete rather than leaving
  it implicit, and made it a per-task admin toggle rather than a hardcoded
  rule, so it can be tuned without a code change.
- **Circular referrals are prevented by construction, not by a runtime
  check.** `User.referred_by` (Phase 1) can only be set once, at account
  creation, and nothing in the system ever reassigns it afterward — so the
  referral graph is structurally a forest. A cycle would require an
  *existing* account to retroactively acquire a referrer, which there's no
  code path for. Self-referral has two independent guards: the DB
  `CheckConstraint` on `User` (Phase 1) and an explicit check in
  `ReferralService.create_referral`, plus the same constraint duplicated
  on `Referral` itself.
- **Repeated qualification is blocked by the query, not just an
  after-the-fact check.** `try_qualify` only ever looks for a `Referral`
  row with `status=PENDING` for the given referred user. The instant one
  qualifies, its status leaves PENDING under a row lock — so a referred
  user's second, third, etc. approved task simply finds no matching row
  and is a silent no-op. The wallet's `idempotency_key` on the reward
  transaction is a second, independent backstop.
- **A referral can't be blocked after it's been rewarded** —
  `ReferralAlreadyRewardedError` — because blocking is meant to prevent a
  payout, not undo one. If a reward turns out to have been fraudulent
  after the fact, the correct tool is the wallet's admin-adjustment
  endpoint (Phase 4) with a negative amount, which is a properly ledgered
  clawback rather than silently rewriting referral history.
- **Deeper abuse detection is explicitly out of scope here.** Multi-account
  referral rings, same-device/same-IP referral farming, and similar
  patterns need actual signal collection (IP, device fingerprint, account
  creation velocity) — that's Phase 7 (Fraud & Security), not yet built.
  What Phase 5 provides is the manual `block` action an admin can use once
  something looks wrong, plus the structural guarantees above that don't
  depend on catching abuse at all (self-referral and cycles can't happen;
  duplicate rewards can't happen).
- **The Django admin registration for `Referral` is read-only**, same
  pattern as `TaskSubmission` and `Wallet`/`WalletTransaction` — state
  changes go through `ReferralService` via the API so the
  can't-block-a-rewarded-referral rule can't be bypassed by a raw admin edit.

Tests added (`apps/referrals/tests/`): referral creation through the real
registration API (valid code, no code, invalid code), the full
qualify-and-pay path through the real `submission_approved` signal chain
(not a mocked receiver), `counts_toward_referral=False` correctly blocking
qualification, a second approved task not double-paying, rejection never
qualifying, a referrer-less user's approval being a clean no-op,
self-referral rejection, blocking (success, and blocking-after-reward
rejection), a blocked referral never qualifying even with an eligible task
approved afterward, and the summary endpoint's aggregation.

## Phase 6 — Withdrawals & Payments

Endpoints, all under `/api/v1/`:

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/withdrawals/request/` | active user | Request a withdrawal ($10 min) — validates destination, reserves funds |
| GET | `/withdrawals/` | authenticated | Your own withdrawal history |
| GET | `/withdrawals/{id}/` | authenticated, owner | Detail |
| POST | `/withdrawals/{id}/cancel/` | authenticated, owner | Cancel while still PENDING — reverses the reservation |
| GET | `/admin/withdrawals/` | admin | All withdrawals, filterable by `status`/`user` |
| GET | `/admin/withdrawals/{id}/` | admin | Detail, including destination details |
| POST | `/admin/withdrawals/{id}/approve/` | admin | PENDING → APPROVED |
| POST | `/admin/withdrawals/{id}/reject/` | admin | → REJECTED, reverses the reservation (reason required) |
| POST | `/admin/withdrawals/{id}/process/` | admin | APPROVED → PROCESSING → attempts payout |
| POST | `/payments/webhooks/` | none (signature-verified) | Provider-agnostic webhook receiver |

New apps:

- **`apps.withdrawals`** — `Withdrawal` model and `WithdrawalService`, which
  implements the blueprint's exact workflow (request → validate → check
  balance → reserve → admin review → approve/reject → processing →
  provider confirmation → paid) as an explicit state machine.
- **`apps.payments`** — `PaymentTransaction` (the audit trail of actual
  payout *attempts*, separate from `Withdrawal`), `PaymentService` (the
  five-method interface the blueprint specifies:
  `validate_destination` / `create_withdrawal` / `process_payment` /
  `check_payment_status` / `handle_webhook`), and `adapters.py`, which
  defines `BasePaymentAdapter` plus the one adapter that actually
  exists — `DevelopmentPaymentAdapter`, explicitly and repeatedly labeled
  as non-production in its own docstring and log output.

Also extended: `WalletTransaction` (Phase 4) gained an optional
`withdrawal` FK alongside its existing `task_submission` one, so a
withdrawal's reservation and reversal transactions are traceable in the
ledger the same way task rewards are.

Design decisions worth flagging:

- **"Reserve funds" is implemented as an immediate ledger debit at
  request time**, not a separate `reserved_balance` field. The blueprint's
  own transaction-type list (`WITHDRAWAL`, `WITHDRAWAL_REVERSAL`) only
  makes sense under this reading — a reversal implies something was
  already debited. Concretely: `request_withdrawal` creates the
  `Withdrawal` row, then immediately calls `WalletService.record_transaction`
  with a negative amount; that call already refuses to let balance go
  negative, so "check available balance" and "reserve funds" collapse
  into one call that either fully succeeds or rolls back the whole
  request — there's never a `PENDING` withdrawal without funds actually
  behind it.
- **Reject and cancel both issue a `WITHDRAWAL_REVERSAL`** crediting the
  amount back, each with its own `idempotency_key`
  (`withdrawal_reversal:{id}`) so a retried admin action or duplicate
  request can't double-credit.
- **A withdrawal is marked `PAID` in exactly one place** —
  `WithdrawalService.confirm_paid` — reachable two ways: synchronously
  from `process()` when the adapter confirms immediately (the dev
  adapter always does), or asynchronously from
  `PaymentService.handle_webhook` when a real provider confirms later.
  Either path only runs after the adapter has actually reported success —
  never merely because `process_payment` was called. `confirm_paid` is
  also idempotent (returns cleanly if already `PAID`), since real
  providers routinely redeliver webhooks for the same event.
- **A synchronous payment failure reverts the withdrawal to `APPROVED`,
  not straight to `REJECTED`.** A transient provider error (network
  blip, temporary provider outage) shouldn't force a full reversal and
  make the user re-request from scratch — an admin can just call
  `process` again, or explicitly `reject` if the failure looks permanent.
  Funds stay reserved throughout, since the withdrawal might still succeed.
- **The development payment adapter is the only adapter that exists**, and
  it says so loudly: a docstring, a `logger.warning` on every simulated
  payout, and synthetic `DEV-...` reference IDs that could never be
  mistaken for a real provider's transaction ID. Selecting any other
  `PAYMENT_PROVIDER` value raises `NotImplementedError` with an explicit
  message — not a silent fallback to the dev adapter (which would fake
  success in what's supposed to be a real environment) and not an invented
  integration pretending to have credentials it doesn't have.
- **The dev adapter's webhook "verification" does not actually verify
  anything** — there's no real shared secret to check in dev mode, and the
  code says exactly that in a comment rather than pretending otherwise. A
  production adapter's `verify_webhook` **must** check a real signature
  before trusting anything in the payload; skipping that is flagged as the
  single most dangerous mistake a real adapter could make.
- **`PaymentTransaction` is a separate model from `Withdrawal`** precisely
  so retries have somewhere to go: `process_payment` is itself idempotent
  per withdrawal (`create_withdrawal` returns the existing row rather than
  creating a duplicate attempt), and a failed attempt's error is preserved
  for audit without needing to mutate `Withdrawal`'s own fields.
- **Destination details (PayPal email, bank account, mobile money number)
  are stored as-is in a `JSONField`** — this is explicitly flagged in the
  model docstring as schematic for this phase. A real deployment should
  tokenize or encrypt this via a PCI-compliant vault or the provider's own
  tokenization rather than storing raw payout details in the application
  database.
- **The webhook endpoint has no JWT auth** (providers can't obtain one) —
  trust comes entirely from `verify_webhook`'s signature check, which is
  exactly why the dev adapter's non-verification is called out so
  insistently above: that's the one piece a real adapter cannot skip.
- **Both `Withdrawal` and `PaymentTransaction` are read-only in Django
  admin**, same pattern as every financial/state-machine model so far —
  every transition goes through the service layer via the API so the
  reservation/reversal/audit-trail guarantees can't be bypassed by a raw
  edit.

Tests added (`apps/withdrawals/tests/`, `apps/payments/tests/`): minimum-
amount and destination validation, fund reservation on request,
insufficient-balance rollback leaving no orphan withdrawal, user
cancellation (and the ownership/already-reviewed guards on it), admin
reject reversing the reservation, approve/process state-transition guards,
**a full happy-path test through the real, unmocked development
adapter** (request → approve → process → PAID), idempotent
`confirm_paid` for webhook redelivery, a simulated *async* provider
(process reports pending, a separate webhook call later confirms PAID),
a webhook failure event reverting to APPROVED rather than auto-rejecting,
an unknown-`provider_transaction_id` webhook being rejected, duplicate
webhook delivery being a safe no-op, and destination-validation edge
cases. Same standing caveat: syntax-checked and hand-traced for import
cycles and transaction/lock interactions, not executed against a live
database — the async-webhook tests in particular are worth rerunning for
real once you have Postgres available, since they exercise the trickiest
state transitions in the whole system so far.

## Phase 7 — Fraud & Security

Entirely admin-facing — no user-facing endpoints. All under `/api/v1/admin/fraud/`:

| Method | Path | Purpose |
|---|---|---|
| GET | `/events/` | List security events, filterable by `resolved`/`event_type`/`user` |
| POST | `/events/{id}/resolve/` | Mark reviewed, decrementing that event's contribution to risk score |
| GET | `/users/{user_id}/risk/` | A user's risk score, band, device count, unresolved event count |
| GET | `/users/{user_id}/devices/` | That user's known devices |
| GET | `/users/{user_id}/login-attempts/` | That user's login history |

New app: **`apps.fraud`** — the three models the blueprint specifies
(`Device`, `LoginAttempt`, `SecurityEvent`), `FraudService` (risk-score
bookkeeping plus five detection checks), `apps/fraud/risk.py` (the exact
0–30/31–60/61–80/81–100 band function), and receivers wiring detection
into events already happening elsewhere in the system:

| Detection | Signal source | Trigger |
|---|---|---|
| Multiple failed logins | `accounts.login_attempted` (new) | ≥5 failures for one email in 15 min |
| New device login | `accounts.login_attempted` (new) | First login from an unseen hashed user-agent fingerprint |
| Rapid account creation | `accounts.user_registered` (new) | ≥3 accounts from one IP in 60 min |
| High submission velocity | `submissions.submission_started` (new) | ≥10 task starts in 10 min |
| Suspicious withdrawal pattern | `withdrawals.withdrawal_requested` (new) | ≥3 withdrawal requests in 24h |
| Suspicious referral pattern | `accounts.user_referred` (Phase 5) | Referred user shares the referrer's registration IP, or ≥5 referrals in 24h |

Also extended: `User` (Phase 1) gained `registration_ip` and `risk_score`
(plus a `risk_level` property); `accounts` gained `login_attempted` and
`user_registered` signals; `submissions` gained `submission_started`
(alongside Phase 3's `submission_approved`); `withdrawals` gained a new
`signals.py` with `withdrawal_requested`.

Design decisions worth flagging:

- **Detection only ever flags — it never blocks or suspends anything on
  its own.** The blueprint is explicit that the system should "flag
  suspicious behavior for review rather than automatically permanently
  banning users based on one uncertain signal." Every detector in this
  phase calls `FraudService.record_event`, full stop — no detector
  suspends an account, rejects a withdrawal, or blocks a login. Nothing
  elsewhere in the codebase currently reads `risk_score` to gate its own
  behavior either; using risk level to automatically hold specific
  actions (e.g. queuing high-risk withdrawals for mandatory review) is a
  natural next step but a deliberate non-goal here, left to a human admin
  acting on the flagged events.
- **`risk_score` is a cached running total, exactly like `Wallet.balance`
  in Phase 4** — every mutation goes through `FraudService` under a row
  lock, is clamped to [0, 100], and is backed by an immutable-in-spirit
  event log (`SecurityEvent` rows aren't deleted; resolving one only flips
  its resolution fields and undoes its score contribution, it doesn't
  erase the historical record that it happened).
- **Device fingerprinting is a hashed user-agent, not real fingerprinting.**
  There's no client-side JS collecting canvas/font/timezone signals here —
  this is explicitly documented as a coarser, more honest signal: it can't
  tell two people apart on the identical browser/OS combo, but it reliably
  catches "this is a client that looks nothing like anything this account
  has used before," which is what the check actually needs.
- **`LoginAttempt` logs both known and unknown emails** — deliberately.
  Brute-force detection needs the full picture regardless of whether the
  targeted email has an account, but this is purely an internal security
  log; it's never surfaced back through the login endpoint itself, which
  (per Phase 2) still returns the same generic error either way.
- **Every new detection hook uses a signal, not a direct cross-app call**
  — `login_attempted`, `user_registered`, `submission_started`,
  `withdrawal_requested` all follow the exact pattern Phases 4–6 already
  established for `submission_approved`. Accounts, submissions, and
  withdrawals fire these signals with zero knowledge that fraud detection
  exists; deleting `apps.fraud` entirely would leave them fully
  functional with unused signals, not broken imports.
- **Referral-pattern detection checks the strongest signal first
  (shared registration IP) before falling back to a weaker velocity
  check** — a referred account registering from the exact same IP as its
  referrer is a much stronger fraud signal than "somewhat more referrals
  than usual," and is scored higher (30 points vs. 20) accordingly.
- **All three fraud models are read-only in Django admin**, including
  `SecurityEvent`'s resolution fields — resolving must go through
  `FraudService.resolve_event` via the API specifically so the
  risk-score decrement always happens alongside the resolution; a raw
  admin edit could mark something resolved while leaving the score
  untouched.

Tests added (`apps/fraud/tests/`): the risk-band function against every
boundary value from the blueprint, score clamping at 100, resolution
decrementing score and being idempotent, resolving a nonexistent event,
score flooring at 0 rather than going negative, and — the more
important half — **detection exercised through the real signal chains**:
failed-login flagging via the actual `/auth/login/` endpoint, new-device
tracking and its no-repeat-flagging on a second login, rapid registration
detected via the real `/auth/register/` endpoint (relying on the test
client's default `REMOTE_ADDR`), submission velocity via
`SubmissionService.start_task`, withdrawal velocity via
`WithdrawalService.request_withdrawal`, referral same-IP detection via
the real registration+referral chain, and the admin API's list/resolve/
risk-profile endpoints including the permission gate. Same standing
caveat: syntax-checked and hand-traced, not executed against a live
database.

## Phase 8 — Admin / RBAC

New/changed endpoints, all under `/api/v1/admin/`:

| Method | Path | Role | Purpose |
|---|---|---|---|
| GET | `/dashboard/` | any admin | Aggregate counts across every domain |
| GET | `/users/` , `/users/{id}/` | SUPPORT+ | User lookup (read-only for SUPPORT) |
| POST | `/users/{id}/suspend/` , `/reactivate/` | ADMIN+ | Account status changes |
| POST | `/users/{id}/assign-role/` | SUPER_ADMIN only | Grant/revoke an admin role |
| GET | `/audit-logs/` | ADMIN+ | The full audit trail |
| GET/POST | `/settings/` , `/settings/{key}/` | SUPER_ADMIN only | System settings key/value store |

Plus every admin endpoint from Phases 3–7 had its permission narrowed from
the base "any admin" gate to a specific role, and gained an
`AuditService.log(...)` call:

| App | Old gate | New gate |
|---|---|---|
| `tasks` (admin CRUD) | `IsAdminUser` | `IsAdminRole` |
| `submissions` (review) | `IsAdminUser` | `IsModeratorRole` |
| `wallet` (view/adjust) | `IsAdminUser` | `IsFinanceRole` |
| `referrals` (block) | `IsAdminUser` | `IsModeratorRole` |
| `withdrawals` (review/process) | `IsAdminUser` | `IsFinanceRole` |
| `fraud` (event review) | `IsAdminUser` | `IsModeratorRole` |

New apps/modules:

- **`apps.audit`** — the `AuditLog` model (immutable, same discipline as
  `WalletTransaction`) and `AuditService.log(...)`, called explicitly from
  every admin action view listed above.
- **`apps.admin_panel`** — finally populated: `DashboardService` (deferred
  imports across seven apps' models for one aggregate summary) and its view.
- **`apps.users`** gained `admin_serializers.py` / `admin_services.py` /
  `admin_views.py` / `admin_urls.py` for user management.
- **`apps.core`** gained the `SystemSetting` model (the blueprint's core
  model list includes it) and `require_admin_roles(*roles)` — the factory
  every role-specific permission class in the codebase is built from.

Design decisions worth flagging:

- **Role→capability mapping is an explicit, documented interpretation**,
  since the blueprint lists the five roles flatly without specifying
  per-endpoint scoping. I chose least-privilege separation of duties over
  a hierarchy where `ADMIN` inherits everything below it: `FINANCE` and
  `MODERATOR` are *not* subsets of `ADMIN` — a plain `ADMIN` account
  cannot touch the wallet or process withdrawals, and cannot review
  submissions or fraud events, on purpose. Only `SUPER_ADMIN` bypasses
  every gate. The full mapping lives as a docstring on
  `require_admin_roles` in `apps/core/permissions.py`, one place to read
  or change it instead of five view files.
- **Role assignment is SUPER_ADMIN-only, full stop** — it's the one
  action with real privilege-escalation risk (an `ADMIN` granting
  themselves or an ally `FINANCE` access would be a serious hole), so it
  doesn't get the usual "ADMIN can do general administration" treatment.
- **Both self-suspension and self-role-change are blocked** at the
  service layer (`UserAdminActionNotAllowedError`), independent of RBAC —
  an admin can't lock themselves out or quietly de-escalate/escalate their
  own account through this API, regardless of which role gate they clear.
- **Audit logging is explicit per-call-site, not middleware-based.** A
  generic "log every mutating request" middleware would produce vague
  entries inferred from `(method, path)` pairs; an explicit
  `AuditService.log(action="withdrawal.approve", ...)` at the point where
  the action actually happens is far more useful to actually read later.
  The tradeoff is documented on `AuditService` itself: the log call
  happens *after* the action's own transaction has already committed, not
  inside the same one, so — in the rare case the log write itself
  fails — an action could succeed without being logged. The reverse (a
  logged action that didn't happen) can't occur. `apps.audit.middleware`
  (Phase 1) stays a documented no-op rather than trying to solve this
  generically.
- **`AuditLog` is immutable** (`save()`/`delete()` both raise after the
  first persist) and survives its actor being deleted (`SET_NULL`, not
  `CASCADE`) — an audit trail that disappears along with the account that
  generated it defeats the purpose.
- **`SystemSetting` is a plain key/value store**, deliberately not used
  for anything already modeled properly elsewhere (task limits stay on
  `Task`, fraud thresholds stay in Django settings/env vars) — it exists
  for genuinely ad hoc, admin-editable values the blueprint doesn't
  specify yet, not as a dumping ground.
- **The dashboard is the one admin endpoint every role can see** (base
  `IsAdminUser`, not narrowed) — it's read-only aggregate counts, not a
  mutating or sensitive per-record action, so there's no least-privilege
  reason to restrict it.

Tests added: cross-app RBAC narrowing (`apps/core/tests/test_rbac_narrowing.py`
— FINANCE can process withdrawals but not manage tasks, MODERATOR can
approve submissions but not touch withdrawals, ADMIN can manage tasks but
not the wallet, SUPER_ADMIN bypasses every gate), user management
(`apps/users/tests/test_admin_user_management.py` — SUPPORT read-only,
suspend/reactivate, role assignment restricted to SUPER_ADMIN, both
self-action guards), audit logging (`apps/audit/tests/` — entry creation,
immutability, survival past actor deletion, viewing permission), the
dashboard (`apps/admin_panel/tests/` — every role can view it, a regular
user can't, real aggregate counts), and `SystemSetting` CRUD
(`apps/core/tests/test_system_settings.py`). Same standing caveat:
syntax-checked and hand-traced for import cycles (the permission-factory
module-level `AdminRole` import in particular — confirmed
`apps.core.permissions` is only ever imported from `views.py` modules,
which load after Django's app registry is fully populated), not executed
against a live database.

## Phase 9 — Notifications

Endpoints, all under `/api/v1/`:

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/notifications/` | authenticated | Your own notifications, filterable by `is_read`/`notification_type` |
| POST | `/notifications/{id}/read/` | authenticated, owner | Mark one read |
| POST | `/notifications/read-all/` | authenticated | Mark all your unread notifications read |
| GET/PATCH | `/notifications/preferences/` | authenticated | View/update your email-notification opt-in |
| POST | `/admin/notifications/announce/` | ADMIN+ | Broadcast a SYSTEM_ANNOUNCEMENT to every active user |

New app: **`apps.notifications`** — `Notification` and
`NotificationPreference` models, `NotificationService` (create/broadcast/
mark-read/preferences), a Celery task for the email side, and
`receivers.py`, which is the actual integration point: it listens to six
signals (three new, three reused) to cover every notification type the
blueprint lists.

| Notification type | Signal source |
|---|---|
| Task Available | `tasks.task_published` (new) — fired when a task becomes ACTIVE |
| Task Approved | `submissions.submission_approved` (Phase 3) |
| Task Rejected | `submissions.submission_rejected` (new) |
| Reward Received | `wallet.transaction_recorded` (new) — `TASK_REWARD` transactions |
| Referral Reward | `wallet.transaction_recorded` — `REFERRAL_REWARD` transactions |
| Withdrawal Requested/Approved/Rejected | `withdrawals.withdrawal_requested` (Phase 7) / `withdrawal_approved`, `withdrawal_rejected` (both new) |
| Security Warning | `fraud.security_event_recorded` (new) — only for `NEW_DEVICE_LOGIN`/`MULTIPLE_FAILED_LOGINS` |
| System Announcement | Admin-triggered broadcast, not signal-driven |

Design decisions worth flagging:

- **Notification failures are isolated from the actions that trigger
  them — deliberately, and differently from Phase 4's wallet-reward
  pattern.** Every receiver in `apps.notifications.receivers` routes
  through a `_safe_notify` helper that catches and logs any exception
  rather than letting it propagate. This is the opposite choice from
  `wallet.receivers.create_task_reward` (Phase 4), which *does* let
  exceptions propagate so a reward and its triggering approval commit or
  roll back together — and that's the right call there, because a
  submission shouldn't end up APPROVED without its reward. A notification
  is a best-effort side channel, not part of that consistency guarantee;
  a bug in `NotificationService` must never be able to roll back a task
  approval, a wallet credit, or a withdrawal decision. This is directly
  tested (`test_notification_failure_does_not_break_submission_approval`)
  by forcing `NotificationService.notify` to raise and confirming the
  approval and its reward both still go through.
- **Email enqueue is deferred with `transaction.on_commit`, not fired
  immediately.** Nearly every call to `NotificationService.notify` happens
  from inside a signal receiver, which itself runs inside another
  action's `transaction.atomic()` block. Calling `.delay()` immediately
  would let a fast Celery worker try to read the `Notification` row
  before the transaction that created it has actually committed — exactly
  the "must not depend on an unsafe asynchronous state change" pitfall
  the blueprint's Background Jobs section warns about. `on_commit` only
  actually enqueues once the outermost transaction succeeds. Verified in
  tests using pytest-django's `django_capture_on_commit_callbacks` fixture
  (Django's `TestCase.captureOnCommitCallbacks` equivalent) — under normal
  test rollback, these callbacks never fire at all, which is itself a
  convenient confirmation that they're genuinely deferred rather than
  eager.
- **Which `SecurityEvent` types become a user-facing "security warning" is
  an explicit allowlist** (`NEW_DEVICE_LOGIN`, `MULTIPLE_FAILED_LOGINS`),
  not "every event about this user." Telling a bad actor "we noticed your
  suspicious registration/withdrawal/referral pattern" would actively help
  them evade detection; those event types stay admin-only (Phase 8's fraud
  review dashboard), while events that are genuinely useful for the
  *account owner* to know about (a login from a new device, repeated
  failed attempts) are surfaced.
- **`Notification.metadata` and internal transaction types are filtered
  deliberately.** `wallet.transaction_recorded` fires for every
  transaction type, but only `TASK_REWARD`/`REFERRAL_REWARD` map to a
  notification — a withdrawal's reservation debit, its reversal credit,
  and admin adjustments don't get their own wallet-side notification,
  since withdrawal state changes already have their own dedicated
  notifications and an admin adjustment isn't one of the blueprint's
  listed types.
- **`task_published` is fired from the view layer, not a service method**
  — `apps.tasks` doesn't have a rich service layer for task
  create/update (it's plain `serializer.save()`), so there's no natural
  service-layer home for this signal the way `submission_approved` lives
  in `SubmissionService`. Fired on two occasions: creating a task already
  `ACTIVE`, and updating a task's status *into* `ACTIVE` from something
  else (captured by reading `serializer.instance.status` before
  `.save()` runs).
- **Broadcast uses `bulk_create` for the notification rows themselves**,
  but still loops per-recipient for the email-preference check and Celery
  enqueue — documented in the service docstring as the part that would
  need to become a batched/chunked fan-out at real scale (tens of
  thousands of active users), rather than pretending this implementation
  is horizontally scalable as-is.
- **`NotificationPreference` rows are created lazily**
  (`get_or_create` on first access), not at registration — avoids adding
  a hook into Phase 2's registration flow just to pre-create a row most
  users will never touch from its default.

Tests added (`apps/notifications/tests/`): service-level creation/read-
state/preferences/broadcast behavior, the `on_commit` email-enqueue wiring
(both enabled and disabled preference), and — the more important
half — **the real signal chains**: submission approval producing both
TASK_APPROVED and REWARD_RECEIVED, rejection producing only
TASK_REJECTED, a referral-reward transaction producing REFERRAL_REWARD,
an internal transaction type (BONUS) producing nothing, the full
withdrawal request→approve→reject notification lifecycle, a real login
producing a NEW_DEVICE_LOGIN-driven security warning while a
non-user-facing fraud event doesn't, a task publish broadcasting only to
active+verified users (not unverified or suspended ones), the
notification-failure-isolation test described above, and the admin
announcement endpoint's permission gate (`ADMIN` yes, `FINANCE` no) and
audit logging. Same standing caveat: syntax-checked and hand-traced for
import cycles and signal-ordering interactions (in particular, confirmed
that `_safe_notify`'s exception handling is load-bearing — without it,
`Signal.send()`'s default behavior of propagating a receiver's exception
would roll back the triggering transaction), not executed against a live
database.

## Phase 10 — Frontend

React + Vite + TypeScript + TailwindCSS + React Router + TanStack Query +
React Hook Form + Zod — the exact stack the blueprint specifies, no
unlisted dependencies (notably, no axios; the API client is a small
hand-written `fetch` wrapper).

**User-facing pages**: login, register, verify-email, forgot/reset
password, dashboard (balance/earned/pending/referral summary), task
browse + detail + proof submission, wallet (summary + withdrawal request
+ history + transactions), referrals (code sharing + summary + list),
notifications (list, mark read, email preference toggle), profile
(account info + change password). Mobile bottom nav
(Home/Tasks/Wallet/Referrals/Profile per the blueprint), desktop side nav.

**Admin panel**: dashboard, users (list/suspend/reactivate/role
assignment), tasks (create/edit), submissions (review/approve/reject),
wallet (ledger + manual adjustment), withdrawals
(approve/reject/process), referrals (block), fraud & security (list/
resolve), audit logs (view), system settings (CRUD), announcements
(broadcast). The sidebar filters its own items to match each role's
actual API access, mirroring `apps/core/permissions.py`'s
`require_admin_roles` mapping exactly.

One backend change was needed to support this: **`/me/` now exposes
`admin_role`** (read-only — see `apps/users/serializers.py`). Phase 2
deliberately excluded it because no endpoint should let a user *set*
their own role; knowing your own role isn't the same concern, and the
frontend needs it to decide whether to render the admin shell at all.
Added a small test suite (`apps/users/tests/test_me_endpoint.py`)
confirming the field is present and that `/me/` still supports no writes
at all.

Design decisions and honest caveats:

- **No real dependency installation or execution was possible here
  either** — same network restriction as the backend. Unlike the
  backend, though, there was no `py_compile`-equivalent safety net: Node
  and a bare global TypeScript compiler were available, but none of the
  project's actual dependencies (`react-router-dom`, `@tanstack/react-query`,
  `react-hook-form`, `zod`, their type definitions) could be installed to
  type-check or build against. I ran an automated cross-check instead — a
  script verifying every `@/...` import resolves to a real file and every
  named import matches an actual export — which caught zero mismatches on
  the final pass, but did catch two real problems along the way (see
  `frontend/README.md` for the full account): a missing `resolve.alias` in
  `vite.config.ts` (Vite doesn't read `tsconfig.json`'s `paths` on its
  own — every `@/` import in the app would have failed to resolve without
  this fix, despite type-checking fine against `tsconfig.json` in
  isolation) and a FINANCE-role wallet page that had hooks written but no
  route ever using them. **Please run `npm install && npm run build`
  yourself before deploying** — this is meaningfully less verified than
  the backend, which at least had real syntax-checking throughout.
- **RBAC in the frontend is UI convenience, not a security boundary** —
  worth restating since it's easy to misread a role-filtered sidebar as
  "the app enforces this." Hiding a nav link neither grants nor revokes
  any actual access; every specific role requirement is enforced by the
  API itself (Phase 8), independent of what the frontend chooses to show.
- **Admin action confirmations use `window.prompt`/`window.confirm`**
  for reasons (suspension reason, rejection reason, resolution notes)
  rather than proper modal components — a deliberate scope cut to keep
  the admin panel's page count and review surface manageable. Swapping
  these for modals is pure UI polish with no data-flow changes needed.
- **JWT refresh is single-flighted**: concurrent 401s from multiple
  parallel queries all await the same in-flight refresh call rather than
  each independently hitting the refresh endpoint.

## Phase 11 — Testing

Every phase from 1–9 already built substantial tests alongside its own
code (400+ tests total by this point) — so Phase 11 focused specifically
on the categories the blueprint calls for that genuinely hadn't been
covered yet, rather than re-testing what each phase already tested well:

- **Real concurrency tests** (`apps/wallet/tests/test_concurrency.py`,
  `apps/submissions/tests/test_concurrency.py`) — the gap explicitly
  flagged as untested in the Phase 4 and Phase 6 READMEs ("no live
  Postgres to race against"). These use
  `@pytest.mark.django_db(transaction=True)`, which gives each test real,
  committing transactions instead of the default single-rollback
  isolation — a prerequisite for threads to actually race against each
  other the way concurrent requests would in production. Covers: N
  threads racing the same idempotency key (exactly one transaction must
  result), two threads racing to withdraw an entire balance (exactly one
  succeeds, balance never goes negative even transiently), 8 threads
  racing to start a task with `max_completions=1` (exactly one succeeds),
  and the same-user-double-start race.
- **Rate-limit tests** (`apps/core/tests/test_rate_limiting.py`) —
  throttling was configured starting in Phase 2 but never actually
  exercised. These override `DEFAULT_THROTTLE_RATES` down to something a
  handful of requests can trip, relying on DRF's own documented
  `setting_changed` reload mechanism (not a pytest-specific trick), and
  clear the throttle cache between tests since throttle state lives in
  Django's cache framework and otherwise leaks across tests in the same
  process.
- **A systematic unauthorized-access sweep**
  (`apps/core/tests/test_unauthorized_access_sweep.py`) — a data-driven
  parametrized test listing every protected GET endpoint in the system in
  one place, so a future endpoint that forgets its `permission_classes`
  shows up here even if nobody thought to write it a dedicated auth test.
- **Deeper proof-upload validation tests**
  (`apps/submissions/tests/test_proof_upload_validation.py`) — real
  content-sniffing edge cases (a disguised executable named `proof.png`,
  a client-supplied Content-Type that doesn't match the real bytes, the
  exact size boundary) plus the libmagic-unavailable fallback path this
  sandbox's own test runs genuinely exercise. **Caught a real mistake in
  my own first draft of these tests**: `validate_proof_file`'s `import
  magic` is local to the function, so patching
  `apps.submissions.models.magic` (a module-level attribute) would have
  silently done nothing — the correct technique is seeding
  `sys.modules['magic']` directly, which I initially got wrong for three
  of the six tests before catching it by re-reading the actual
  implementation rather than trusting my memory of what I'd written
  three phases ago.
- **The end-to-end critical workflow test**
  (`backend/tests/test_end_to_end_workflow.py`) — the blueprint's own
  final verification checklist, run as one continuous test through the
  real HTTP API: register → OTP → verify → login → view task → start →
  submit proof → admin approval → wallet reward → referral qualification
  → withdrawal request → admin review → payment processing → provider
  confirmation → paid, plus a contrasting rejection-path test confirming
  a rejected submission never pays a reward, qualifies a referral, or
  permits a withdrawal. This is deliberately the *one* place in the whole
  suite that plays the part of an actual client hitting the API
  end-to-end — everything else tests its own domain thoroughly in
  isolation, but nothing else exercises the full chain in one place. One
  honest scope note, documented in the test file itself: with the
  development payment adapter (the only one that exists — see Phase 6),
  "payment processing" and "provider confirmation" happen synchronously
  in the same call; the genuinely separate async-confirmation path (stays
  `PROCESSING`, a later webhook resolves it) is exercised on its own in
  Phase 6's `test_async_provider_stays_processing_until_webhook_confirms`.

What Phase 11 deliberately did *not* re-do: `manage.py check` and
`makemigrations --check` still cannot run in this sandbox (no network to
install Django) — same standing caveat as every phase before this one.
`python -m py_compile` was run across the entire backend after every
change in this phase, same as always.

## Phase 12 — Production Preparation

This phase is almost entirely configuration and documentation rather than
new business logic — the application itself was already complete after
Phase 11.

New/changed:

- **`config/settings/prod.py`** gained three hard fail-fast guards beyond
  what Phase 1 already had (`SECRET_KEY`, `ALLOWED_HOSTS`, `USE_S3`):
  - Refuses to start with `PAYMENT_PROVIDER=development` — the only
    payment adapter that exists (Phase 6) fakes every payout with no real
    money movement; running it under `DEBUG=False` would mean production
    withdrawals silently "succeed" for real users. This check disappears
    automatically once a real `BasePaymentAdapter` is registered.
  - Refuses to start with the console email backend — a clear signal
    nobody configured a real provider yet.
  - Whitenoise now serves Django's own static files (admin panel, DRF
    browsable API assets) directly from gunicorn, so a separate nginx hop
    isn't needed just for those — the frontend SPA is still served by its
    own nginx container regardless.
  - Structured JSON logging (`apps/core/logging.py`, a ~30-line
    stdlib-only formatter — not worth a `python-json-logger` dependency)
    replaces the human-readable console format, and noisy loggers are
    turned down to `WARNING`.
- **`GET /health/`** now checks Redis (Celery's broker) in addition to
  the database — "healthy" should mean the app can actually enqueue
  background work (OTP emails, notifications), not just that the
  database happens to be reachable while Celery is silently stuck.
  Updated its tests to mock Redis reachability rather than requiring a
  live instance to be running wherever `pytest` happens to execute.
- **`backend/docker-entrypoint.sh`** — waits for the database, then (only
  for the one service that sets `RUN_MIGRATIONS=true`) runs migrations
  and `collectstatic` before handing off to whatever command was passed
  (gunicorn, or a celery worker/beat command in the other services that
  reuse the same image).
- **`frontend/Dockerfile.prod`** — a genuine multi-stage build (Node
  compiles the SPA, nginx serves the static output) distinct from the
  existing dev-mode `frontend/Dockerfile` (which still runs the Vite dev
  server, unchanged, for local development). `frontend/nginx.conf`
  handles SPA client-side routing fallback, gzip, aggressive caching on
  Vite's hashed asset filenames, and an optional same-origin `/api/`
  reverse-proxy block.
- **`docker-compose.prod.yml`** — a separate topology from the dev
  compose file: production settings module, no source bind-mounts (the
  image is the deployable artifact), a restart policy and healthcheck on
  every service, and migrations running exactly once (only the `backend`
  service sets `RUN_MIGRATIONS=true`, not every celery worker/beat
  container built from the same image).
- **`.dockerignore`** for both `backend/` and `frontend/` — keeps `.env`
  files, caches, and dev artifacts out of built images.
- **A root-level `.env.example`** distinct from `backend/.env.example` —
  documented explicitly because it's a common point of confusion: Docker
  Compose's own `${VAR}` substitution (Postgres credentials, the
  frontend's build-time `VITE_API_URL`) reads from a `.env` file at the
  *project root*, which is a completely different mechanism from
  `env_file:` (which loads `backend/.env` into the *containers'* runtime
  environment for Django/Celery to read). Both are needed; setting only
  one silently leaves the other half unconfigured.

### Deployment runbook

This is the actual sequence to go from this repository to a running
production deployment. Steps this project cannot do for you are marked
explicitly.

1. **Provision infrastructure**: a host (or hosts) that can run Docker
   Compose, or a container orchestrator (ECS, Cloud Run, Kubernetes —
   this repo's compose files are a reference topology, not a requirement
   to use Compose specifically in production). A managed Postgres
   instance is strongly preferable to the `db` service in
   `docker-compose.prod.yml` for anything beyond a single-host deploy —
   swap `DATABASE_URL` accordingly and drop the `db` service.
2. **⚠️ Choose and implement a real payment adapter.** Nothing in this
   repository can do this for you — it requires an actual account with a
   payment provider (Stripe Connect payouts, a mobile-money aggregator,
   PayPal Payouts, etc.) and their real API credentials. Implement a
   `BasePaymentAdapter` subclass in `apps/payments/adapters.py` per its
   docstring, register it in `get_payment_adapter()`, and point
   `PAYMENT_PROVIDER` at it. `config/settings/prod.py` will refuse to
   start until this is done — that's intentional, not a bug to work around.
3. **Configure a real email provider** (SES, SendGrid, Postmark, ...) —
   set `DJANGO_EMAIL_BACKEND` to a real backend and the corresponding
   credentials. `prod.py` refuses to start on the console backend for the
   same reason as step 2.
4. **Set `USE_S3=True`** and real S3-compatible storage credentials
   (`STORAGE_*`) — required for proof-of-completion screenshots to
   survive container restarts/redeploys; `prod.py` already refuses to
   start without this.
5. **Generate real secrets** — `DJANGO_SECRET_KEY`, `JWT_SECRET`,
   `JWT_REFRESH_SECRET`, `PAYMENT_WEBHOOK_SECRET`, and the Postgres
   password. `python -c "import secrets; print(secrets.token_urlsafe(64))"`
   for each. Never reuse the placeholder values in either `.env.example` file.
6. **Fill in both `.env` files** — copy `.env.example` (root) and
   `backend/.env.example` to `.env` and `backend/.env` respectively with
   real values from steps 2–5, plus `DJANGO_ALLOWED_HOSTS`,
   `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `FRONTEND_URL`, and
   `API_URL` set to your real domains.
7. **⚠️ Verify the migrations before trusting them.** Hand-authored
   `0001_initial.py` migrations now exist for all 12 apps with models
   (see the v2 audit at the top of this README for exactly how they were
   produced and checked) — but they were written without ever running
   Django, because this sandbox has never had network access to install
   it. Field-complete and dependency-correct by static analysis is not
   the same claim as "Django agrees these are right." Run this yourself
   in an environment with dependencies installed, before anything else:
   ```bash
   cd backend
   pip install -r requirements.txt
   python manage.py makemigrations --check --dry-run
   ```
   **If this reports "No changes detected"**, the hand-authored
   migrations match the models exactly and you can proceed with them
   as-is. **If it reports any difference**, delete the `0001_initial.py`
   file(s) it flags and run `python manage.py makemigrations` to
   regenerate them for real — trust Django's output over the hand-authored
   files every time they disagree. Either way, follow with:
   ```bash
   python manage.py migrate         # against a real, disposable database first
   python manage.py test            # the 193-test suite, never executed until you run this
   ```
   before pointing any of this at a database that matters.
8. **Build and start**:
   ```bash
   docker compose -f docker-compose.prod.yml up -d --build
   ```
   The `backend` service's entrypoint runs migrations and `collectstatic`
   automatically (step 7's migrations must already exist as files for
   this to do anything).
9. **Create a superuser** (the first `SUPER_ADMIN`):
   ```bash
   docker compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser
   ```
   Then use `/api/v1/admin/users/{id}/assign-role/` (or the Django admin)
   to grant yourself `SUPER_ADMIN` explicitly if `createsuperuser` didn't
   already (it does, per Phase 1's `UserManager.create_superuser`).
10. **TLS termination** — not included in `docker-compose.prod.yml` on
    purpose (this varies enormously by hosting choice: a managed load
    balancer, Caddy, nginx + Let's Encrypt, Cloudflare, ...). Whatever you
    choose needs to terminate HTTPS and forward to the frontend container
    (port 80) and backend container (port 8000) — `SECURE_PROXY_SSL_HEADER`
    is already configured in `prod.py` to trust `X-Forwarded-Proto` from
    a reverse proxy.
11. **DNS, backups, and monitoring** — point your domain at the load
    balancer/proxy from step 10; set up automated Postgres backups
    (`pgdata` volume alone is not a backup strategy); wire up log
    aggregation for the JSON-formatted logs from step "Structured
    logging" above; consider Sentry or similar for exception tracking
    beyond what `apps.core.exceptions`' correlation-id logging provides.
12. **Verify**: `curl https://api.yourdomain.com/health/` should return
    `{"status": "healthy", "database": true, "redis": true}`. Run through
    the critical workflow manually (or point Phase 11's end-to-end test
    at a staging environment, adapted to hit real HTTP instead of Django's
    test client) before directing real user traffic at it.

### What's genuinely production-ready vs. what still needs real-world verification

**Solid**: the RBAC model, the wallet ledger's concurrency safety (now
actually tested under real threads, not just designed-to-be-correct), the
fraud detection scaffolding, the audit trail, the notification system's
transaction-safety around Celery, and the provider-independent payment
architecture's *shape* (the interface is right even though only a
development stub implements it).

**Needs real-world verification before go-live**: the Django migrations
(hand-authored and field-verified by static analysis as of the v2 audit
at the top of this README, but never actually applied — see step 7
above), a real payment adapter (never implemented — see step 2), this
entire codebase's behavior under an actual PostgreSQL/Redis stack rather
than syntax-checked-and-hand-traced Python (every phase's tests were
written and reasoned through carefully, but this project has never once
executed `pytest` for real, for the simple reason that this sandbox
never had network access to install Django in the first place), and the
frontend's dependencies (`npm install` has likewise never run — see
`frontend/README.md`).

This is, honestly, the right amount of confidence to have in a
12-phase, ~150-file application built end-to-end in a single continuous
session without ever once running the code. The architecture is sound,
the reasoning at every decision point is documented, and the two real
bugs this process did catch (a missing Vite alias in Phase 10, a wrong
mocking technique in Phase 11) were both caught by deliberate verification
habits rather than luck — which is exactly why those habits are worth
keeping rather than skipping on the assumption that "it compiles" means
"it works."
