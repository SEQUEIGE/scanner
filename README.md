# Kenings Chat

A WhatsApp-familiar communication system for Kenings employees, built on
the Matrix protocol (Synapse + Element Web) instead of a custom chat
backend — see [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full
design discussion and rollout plan.

## Quick start

```
cp .env.example .env   # set a real POSTGRES_PASSWORD
docker compose up -d
```

- Homeserver (Synapse): http://localhost:8008
- Client (Element Web, Kenings-branded): http://localhost:8080

## Layout

- `docker-compose.yml` — Postgres + Synapse + Element Web
- `synapse/` — homeserver config overrides
- `element-config/` — client branding/theme
- `scripts/sync_employees.py` — provisions/deactivates Matrix accounts from an HR CSV export
- `data/employees.sample.csv` — sample input for the sync script
- `docs/ARCHITECTURE.md` — design rationale, feature map, tradeoffs, rollout phases
