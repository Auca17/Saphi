# Accounts: passwordless email-code sign-in

How `/entrar/` works, which limits apply, and why.

## Flow

1. `POST /entrar/` with an email → a random 6-digit code is stored as a
   salted hash (`EmailLoginCode`, one row per email, expires in 10 min)
   and emailed to the address. The response and timing are the same
   whether or not the email has an account, and whether or not that
   account is active — nothing leaks which emails are registered.
2. `POST /entrar/codigo/` with the code → on success the row is deleted
   (single use), the user is created if new, and a session cookie starts
   (HTTP-only, Secure, SameSite=Lax, 60 days).
3. Codes are single use: a correct guess deletes the row, and only a
   delete that removed exactly one row counts as success.

## Limits

| Budget | Value | Key | Reset by |
|---|---|---|---|
| Code requests per email | 5 / 15 min | normalized email | window expiry |
| Code requests per IP | 20 / hour | client IP | window expiry |
| Wrong codes per issued code | 5 (`MAX_ATTEMPTS`) | DB row | `issue()` (new code) |
| Verify submissions per email | 10 / hour | normalized email | window expiry — **not** `issue()` |
| Verify submissions per IP | 30 / hour | client IP | window expiry — **not** `issue()` |

Emails are normalized **for rate-limit keys only** (lowercased, stripped;
`gmail.com`/`googlemail.com` also drop dots and `+suffix` from the local
part). The stored account email keeps its original form. Keys are
SHA-256 digests, so cache keys stay short and safe.

Client IP: `REMOTE_ADDR`, or `X-Forwarded-For` counted **from the right**
up to `TRUSTED_PROXY_HOPS` trusted entries (env, default 0 = ignore XFF;
Render = 1). Entries are validated with `ipaddress`; anything invalid
falls back to `REMOTE_ADDR`.

Counters are fixed-window rows in `RateLimitCounter`, incremented
atomically with `F()` (shared across workers, survive restarts, same code
in tests and production). Django's `DatabaseCache` was rejected: its `incr`
re-arms the default timeout on every hit (a 300 s pause reset the budget)
and is not atomic. A fixed window allows up to 2× the limit across a
window boundary; accepted. `purge_login_codes` deletes expired counters.

## Threat model

- **Mail-bombing**: an attacker sprays `POST /entrar/` so a victim (or
  many addresses) gets flooded with code emails. Mitigated by the
  per-email and per-IP request budgets, the Gmail normalization, and
  spoof-resistant client-IP resolution.
- **Code guessing**: a 6-digit space over a 10-minute TTL. Mitigated by
  `MAX_ATTEMPTS` per code plus the per-email and per-IP verify budgets
  that survive re-issues, so fresh codes cannot reset the guessing
  budget.
- **User enumeration**: identical responses, timing and code issuance
  for existing, new and inactive accounts.
- **Session theft**: cookie flags above; codes are hashed at rest and
  never appear in logs or the email subject.
- **Concurrency**: attempt increments are atomic conditional UPDATEs;
  single use is enforced by deleting exactly one row.

## The lockout trade-off

The verify budgets are deliberately sticky: once an email burns 10
verify submissions in an hour, **nobody** can sign in with that email
until the window passes — including the legitimate owner. An attacker
who knows a victim's email can therefore cause a temporary lockout. We
accept this because the alternative (a per-code-only cap) lets the same
attacker reset the counter at will by requesting new codes, turning the
limit into theater. The window is short, code requests are themselves
rate-limited, and the message tells the user to wait a few minutes —
matching the prototype's "beginner on a phone" audience, where a clear
retry-later message beats a silent failure.
