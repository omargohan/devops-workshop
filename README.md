# Ship It: From Laptop to Production in 2 Hours

A hands-on DevOps workshop. One repo holds everything: the demo app
(Vue 3 SPA served by a tiny Express API, one image), Dockerfile, GitHub Actions CI and CD, the
Ubuntu/Traefik deployment config, and all workshop docs.

## Quick start (local)

    git clone https://github.com/omargohan/devops-workshop
    cd devops-workshop
    docker compose up -d
    open http://localhost:8080

The API test runs with:

    cd api && npm test

## Tunisian food poll

Choose couscous, brik, lablabi, ojja or slata mechouia at the local URL above.
Repeat voting is deliberately allowed. There are no accounts or identity tracking.
Results refresh every two seconds; share the URL displayed on the page.
Click a dish card to vote, or POST JSON as below. Wikimedia Commons photographs
and CC BY-SA 4.0 author/source/license credits are in
`app/public/dishes/ATTRIBUTION.md`, linked by the UI footer.

```sh
# Casts one vote, unlike the read-only deployment smoke test:
curl -fsS http://localhost:8080/api/votes -H 'Content-Type: application/json' -d '{"dish":"brik"}'
```

### API

- `GET /api/dishes`: `{ "dishes": [{ "id": "brik", "name": "Brik", "description": "..." }, ...] }`.
- `POST /api/votes` with `Content-Type: application/json` and `{ "dish": "brik" }`:
  returns HTTP 201 and `{ "total": 1, "counts": { "couscous": 0, "brik": 1, "lablabi": 0, "ojja": 0, "slata-mechouia": 0 } }`.
- `GET /api/results`: same total/counts shape, including zero counts.
- Invalid JSON, extra fields or unknown dishes return 400; oversized bodies return 413;
  storage failures return 503 without incrementing in-memory counts.
- `GET /api/health` and `GET /api/greeting?name=Omar` remain available.

### Persistence and operator reset

Both compose files mount the `poll-data` named volume at `/app/data`, owned by
non-root `node`. The app writes `data/votes.json` relative to its working directory
(`/app/data/votes.json` in containers); `VOTES_FILE` overrides the path.
The named volume persists across container recreation with the same compose project.
Votes are serialized and saved with a synced temporary file followed by atomic
rename. Run exactly **one API process per storage file**, never scale replicas.
Missing storage starts at zero; malformed/invalid storage refuses startup and is
never silently overwritten. Preserve a backup before manually repairing corruption.
A lost HTTP response can mean a vote was saved even though the browser did not
receive confirmation. This informal poll does not deduplicate retries.

There is no public reset endpoint. For an intentional local reset, stop the app,
back up the file, remove only that file, then start the app again:

```sh
docker compose stop app
docker compose run --rm --no-deps --entrypoint sh app -c \
  'if [ -f /app/data/votes.json ]; then cp /app/data/votes.json /app/data/votes.backup.$(date +%s).json && rm /app/data/votes.json; fi'
docker compose up -d app
```

For production, use the same commands with `-f deploy/docker-compose.prod.yml`
(on the production host, with its existing project name and `.env`). Do not use
`down -v`, which also deletes unrelated compose volumes such as TLS certificates.
Backups stay in the volume until copied to independent storage. To recover, stop
the app and restore a validated backup to `votes.json` with ownership `node:node`.

### Reset the production poll (operator only)

There is no secret URL or reset API. SSH access to the VM is required. Ask the
audience to stop voting first; the site is briefly unavailable during the reset.
Run on the VM in `~/workshop`, using the existing compose project and `.env`:

```sh
cd ~/workshop
docker compose -f docker-compose.prod.yml stop app

docker compose -f docker-compose.prod.yml run --rm --no-deps \
  --entrypoint sh app -c \
  'if [ -f /app/data/votes.json ]; then
    cp /app/data/votes.json /app/data/votes.backup.$(date +%s).json &&
    rm /app/data/votes.json
  fi' &&
docker compose -f docker-compose.prod.yml up -d app

# Give the new container and Traefik a moment to catch up.
sleep 20
curl -fsS https://YOURDOMAIN/api/results
```

Replace `YOURDOMAIN` with the workshop domain. Expect `total: 0` and all five
counts zero, provided nobody has voted since restart. The backup remains in the
`poll-data` volume. If backup/removal fails, stop and investigate before starting
the app; do not delete the volume. Never run `docker compose down -v`, which
would also delete TLS certificate storage. Copy important backups off the VM.

### Verification

```sh
(cd api && npm test)
(cd app && npm run build)
docker compose config -q
DOMAIN=poll.example.test docker compose -f deploy/docker-compose.prod.yml config -q
docker compose build
```

API tests use temporary storage, never the runtime votes. They cover invalid
requests, concurrent increments, app restart, corrupt-file preservation and
write-failure recovery. After an authorized deployment, test the actual share
URL: load all five photos, vote, observe totals from another browser, recreate
the app container and confirm the same totals. CD pulls images but does not sync
compose configuration; copy production compose changes to the VM separately.

## Deploy

The VM runs `deploy/docker-compose.prod.yml` and `deploy/traefik/traefik.yml`
from `~/workshop` (full commands: docs/cheat-sheet.md, section 5). Set two values
there before the first start:

- `.env` next to the compose file, based on `deploy/.env.example`: `DOMAIN` is the
  public hostname Traefik routes to the app and requests a certificate for. Its DNS
  record must point to the VM. Compose refuses to start without it. Local
  development does not need it.
- `traefik/traefik.yml`: replace `you@example.com` with your own address, used for
  the Let's Encrypt account. Traefik does not read it from `.env`.

### GitHub secrets

`.github/workflows/deploy.yml` logs in to the VM using three repository secrets.
Without them, the deploy run fails.

| Secret | Value |
|---|---|
| `SSH_HOST` | the VM's IP or hostname |
| `SSH_USER` | the deploy user on the VM (in the `docker` group) |
| `SSH_PRIVATE_KEY` | the whole private key file of a dedicated deploy key |

Create the key and store the secrets from your laptop, inside the repo folder
(skip `ssh-keygen` if the key file already exists):

```sh
ssh-keygen -t ed25519 -f ~/.ssh/workshop_deploy -N '' -C workshop-actions
ssh-copy-id -i ~/.ssh/workshop_deploy.pub VM_USER@YOUR_VM_IP

gh secret set SSH_HOST --body "YOUR_VM_IP"
gh secret set SSH_USER --body "VM_USER"
gh secret set SSH_PRIVATE_KEY < ~/.ssh/workshop_deploy

gh secret list   # shows the names, never the values
```

If the VM only allows key logins and `ssh-copy-id` has no key that already works,
append the contents of `~/.ssh/workshop_deploy.pub` to `~/.ssh/authorized_keys`
of the deploy user instead.

In the web UI instead: repo **Settings → Secrets and variables → Actions → New
repository secret**. For the key, paste the whole file including the `BEGIN` and
`END` lines. Never commit the key. Rotate or remove it after the workshop.

## Where to look

| File | What it is |
|---|---|
| docs/cheat-sheet.md | every command the presenter types, in order |
| docs/requirements.md | what the laptop, the VM and GitHub need before the session |
| docs/architecture-app.html | how the app works (open in a browser) |
| docs/architecture-topology.html | system diagram (open in a browser) |
| docs/architecture-workflow.html | CI/CD pipeline diagram (open in a browser) |
| docs/presentation.pptx | the slide deck, edit it directly (running scripts/make_slides.py would overwrite it with the old design) |

## Presenter finale

Collect live votes, ask the audience to stop voting (no application pause feature),
snapshot `/api/results`, deploy, then compare
totals to prove retention. Smoke tests only read the web page, dishes/results and legacy
health/greeting endpoints, never cast votes. `/api/health` returns the deployed
image commit SHA for CI-built images (`dev` for local default builds). CI passes
`github.sha` as the Docker build argument; the Dockerfile bakes it into ENV, so
compose need not set it. Verify the health `version` equals the full pushed commit
SHA (`git rev-parse HEAD` after pushing), alongside successful CI/CD Actions logs
and deployed image digests. This is API version proof, not a UI version display.
The deliberate application bug scenario is deferred, no broken poll implemented.
