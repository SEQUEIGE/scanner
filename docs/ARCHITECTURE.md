# Kenings Chat — architecture

A WhatsApp-familiar messenger for Kenings employees, built on the Matrix
protocol instead of a custom chat backend. The rationale: real-time
messaging, E2E encryption, offline sync, multi-device support, and media
handling are hard, well-solved problems — Synapse (the reference Matrix
homeserver) and Element (its client) solve them already. The only code this
project owns is the "make it Kenings" layer: branding, the employee
directory, department channels, and admin provisioning.

## Components

| Layer | What it is | Why not build it |
|---|---|---|
| Homeserver | [Synapse](https://github.com/element-hq/synapse), Dockerized | Message storage, delivery, E2E encryption (Olm/Megolm), federation control, admin API — years of hardening |
| Client | [Element Web](https://github.com/element-hq/element-web), rebranded via `element-config/config.json` | Chat UI, read receipts, typing indicators, presence, voice notes, media/file sharing, threads, reactions all exist already |
| Mobile | Element X (iOS/Android), rebrand in Phase 3 | Same reasoning — native offline sync and push are the hard part |
| Directory sync | `scripts/sync_employees.py` (custom, this repo) | The one thing Matrix doesn't know about: who's an employee |
| DB | PostgreSQL | Synapse's supported production datastore |
| SSO (Phase 2) | Delegate to Keycloak/Azure AD via OIDC | Don't build auth |

## Feature map (WhatsApp feel → Matrix concept)

- 1:1 and group chats, read receipts, typing indicators, online/last-seen → native Matrix/Element
- Voice notes, photos, video, file sharing → native Element (Matrix media repo)
- Message bubbles, reactions, replies/threads → native Element, themed via `custom_themes` in `config.json`
- "Status" broadcast channel → a Matrix room where only admins have send power (`power_levels` state event)
- Department/project channels → Matrix rooms, grouped into a **Space** per department (Matrix's folder-of-rooms concept)
- Employee directory & search → Matrix's built-in user directory, populated by the sync script
- E2E encryption → on by default per-room
- Retention / compliance export → Synapse's retention policy + Admin API room export

## Data model

There isn't one to design — Matrix already defines users, rooms, events,
and room state, and Postgres stores it. The only "business" data this
project introduces is the employee↔account mapping, and that's kept as
source-of-truth in the HR export itself (`data/employees.sample.csv` is a
stand-in). `sync_employees.py` derives a stable Matrix user ID
(`@emp-<employee_id>:server`) from the employee ID rather than the name, so
logins survive legal name changes.

## What's scaffolded here vs. what's a real deployment decision

Scaffolded (dev-ready):
- `docker-compose.yml` — Postgres + Synapse + Element Web, single-command local spin-up
- `synapse/homeserver-overrides.yaml` — registration disabled, no federation, 2yr retention default
- `element-config/config.json` — WhatsApp-adjacent color theme, guest/3rd-party login disabled
- `scripts/sync_employees.py` — CSV → Matrix account provisioning/deactivation

Deliberately left as decisions for whoever owns rollout (not guessed at
here, since they depend on Kenings' actual infra):
- **TLS + reverse proxy** — this compose file is HTTP-only, for local dev. Production needs Caddy/nginx in front with a real cert.
- **SSO provider** — OIDC via Keycloak or Azure AD, whichever Kenings already runs for other internal tools.
- **Push notifications** — Sygnal + FCM/APNs, needed once mobile (Phase 3) ships.
- **HR integration trigger** — cron job, webhook from the HR system, or SCIM, depending on what the HR platform supports.
- **Retention/legal-hold policy** — the 2-year default in the overrides file is a placeholder, not a compliance decision.

## Tradeoff we're explicitly taking

Theming Element only gets you WhatsApp-*adjacent*, not pixel-identical —
Element's navigation model (room list + spaces) differs from WhatsApp's
flat chat list. Getting closer would mean forking the client, which
reintroduces exactly the maintenance burden this design is trying to avoid.
The bet here is that a familiar color/bubble language plus real chat
functionality is enough for adoption, and isn't worth owning a client fork
for.

## Suggested rollout phases

1. **Pilot** (this scaffold): self-hosted Synapse + Element Web, manual CSV-driven user provisioning, single "General" space with a few department rooms.
2. **SSO**: wire Element's OIDC login to Kenings' existing identity provider; retire password-based Matrix accounts.
3. **Mobile**: rebrand Element X, stand up Sygnal for push.
4. **HR automation**: replace the CSV with a real feed (SCIM if the HR system supports it, otherwise a scheduled export + webhook) so joiners/leavers are handled same-day.

## Running the pilot locally

```
cp .env.example .env   # set a real POSTGRES_PASSWORD
docker compose up -d
# Synapse:    http://localhost:8008
# Element Web: http://localhost:8080
```

Create the first admin manually (Synapse doesn't accept self-registration
per the overrides config):

```
docker compose exec synapse register_new_matrix_user \
  -c /data/homeserver.yaml http://localhost:8008
```

Then generate an admin access token in Element (Settings → Help & About →
Access Token) and use it as `SYNAPSE_ADMIN_TOKEN` for
`scripts/sync_employees.py`.
