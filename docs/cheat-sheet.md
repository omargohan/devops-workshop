# Cheat sheet: every command, in order

Placeholders: YOURDOMAIN (the site hostname), VM_USER and YOUR_VM_IP for the VM.
Check docs/requirements.md the night before.

## 0. Setup (done before the session)

    gh repo clone omargohan/devops-workshop && cd devops-workshop
    (cd api && npm ci)   # needed for npm test on a fresh clone

## 1. Git (0:05)

    git checkout -b feature/add-pr-demo
    echo "Shipped by PR." >> README.md
    git add README.md && git commit -m "docs: demo PR"
    git push -u origin feature/add-pr-demo
    gh pr create --fill
    gh pr checks --watch   # if "no checks reported", wait a few seconds and rerun
    gh pr merge --squash --delete-branch
    # merging runs CI on main; if green, deploy.yml follows (fails until the VM and secrets are set up, section 5)

## 2. Docker (0:15)

    docker compose build
    docker compose up -d
    docker compose ps
    curl -s http://localhost:8080/api/health
    xdg-open http://localhost:8080   # macOS: open
    # layers story:
    docker history workshop-app:dev | head -5
    # change an API description in api/index.js, then:
    docker compose build       # note: only later layers re-run
    git checkout -- api/index.js   # undo, so it is not committed in block 4

## 3. Testing (0:40)

    cd api && npm test && cd ..
    # break it live: edit api/test/api.test.mjs, change ['?name=Omar', 'Omar'] to ['?name=Omar', 'Omr']
    (cd api && npm test)   # red
    git checkout -- api/test/api.test.mjs
    (cd api && npm test)   # green

## 4. GitHub Actions CI (0:50)

    # open .github/workflows/ci.yml and walk through it while you explain
    git checkout main && git pull

    # watch the pipeline go red, then green:
    sed -i "s/'Omar'\]/'Omr']/" api/test/api.test.mjs
    git commit -am "break the test on purpose" && git push
    gh run watch    # red: the test gate did its job

    git revert --no-edit HEAD && git push
    gh run watch    # green: test, build, trivy scan, push to ghcr.io
    # a green run on main also starts deploy.yml
    # ci keeps only the newest image version in ghcr.io; older ones are deleted

## 5. Deploy: Ubuntu + Traefik (1:15)

    # GitHub secrets: from the laptop, in the repo folder, once per repo
    # (do it before the session so the earlier merges can deploy)
    # Dedicated Actions key, never your personal key; do not print private contents
    ssh-keygen -t ed25519 -f ~/.ssh/workshop_deploy -N '' -C workshop-actions   # skip if it exists
    ssh-copy-id -i ~/.ssh/workshop_deploy.pub VM_USER@YOUR_VM_IP
    gh secret set SSH_HOST --body "YOUR_VM_IP"
    gh secret set SSH_USER --body "VM_USER"
    gh secret set SSH_PRIVATE_KEY < ~/.ssh/workshop_deploy

    # VM setup
    ssh VM_USER@YOUR_VM_IP
    sudo apt update && sudo apt install -y docker.io docker-compose-v2  # if not preinstalled
    sudo usermod -aG docker $USER   # deploy.yml runs docker without sudo
    exit                            # log in again so the group applies
    ssh VM_USER@YOUR_VM_IP
    mkdir -p ~/workshop/traefik && cd ~/workshop
    # these downloads need a public repo; if private, run from the laptop clone instead:
    #   scp deploy/traefik/traefik.yml VM_USER@YOUR_VM_IP:workshop/traefik/
    #   scp deploy/docker-compose.prod.yml VM_USER@YOUR_VM_IP:workshop/
    curl -fsSL https://raw.githubusercontent.com/omargohan/devops-workshop/main/deploy/traefik/traefik.yml -o traefik/traefik.yml
    curl -fsSL https://raw.githubusercontent.com/omargohan/devops-workshop/main/deploy/docker-compose.prod.yml -o docker-compose.prod.yml
    nano traefik/traefik.yml   # replace you@example.com with your acme email
    # the ghcr.io/omargohan/workshop-app package must exist (CI pushed it) and be public
    export DOMAIN=YOURDOMAIN
    echo "DOMAIN=$DOMAIN" > .env   # compose reads this on every redeploy
    docker compose -f docker-compose.prod.yml up -d
    curl -I https://YOURDOMAIN   # first certificate takes ~30 seconds

## 6. Security (1:30)

    # history of the earlier two-image setup (separate api and web images):
    # its first scan showed 21 findings (api 13, web 8): 1 CRITICAL in npm bundled
    # with node:22-alpine, the rest HIGH in npm's bundled deps and alpine libs.
    # npm audit stayed clean: none of it was our code, it was all the base images.
    # to reproduce a dirty state with today's single image: remove the two CVE fix
    # lines from the Dockerfile runtime stage (counts depend on current base images)
    docker build -t workshop-app:dirty .
    trivy image --severity CRITICAL,HIGH --ignore-unfixed workshop-app:dirty

    trivy image --severity CRITICAL,HIGH --ignore-unfixed ghcr.io/omargohan/workshop-app:latest
    # how to read it: SEVERITY column, CVE id (link to advisory), FIXED IN version
    # clean them (same recipe every time: read FIXED IN, upgrade, rebuild, rescan):
    #   Dockerfile runtime stage, before USER node:
    #     RUN apk upgrade --no-cache                  # alpine libssl/libcrypto CVEs
    #     RUN rm -rf /usr/local/lib/node_modules/npm  # drops npm's bundled CVEs, runtime never runs npm
    # git checkout -- Dockerfile, rebuild, rescan to zero: absence of a Total line = clean
    # the CI gate uses the same flags, --exit-code 1, so a regression fails the build
    # secrets: deploy.yml reads SSH_HOST, SSH_USER, SSH_PRIVATE_KEY (commands in section 5)
    gh secret list   # names only, values can never be read back

## 7. Automation / CD (1:40)

Share https://YOURDOMAIN. Click to vote for couscous, brik, lablabi, ojja or
slata mechouia. Repeats allowed; results poll every 2s. Photo credits in footer.
API alternative (casts a vote, run BEFORE the snapshot):

    curl -fsS https://YOURDOMAIN/api/votes -H 'Content-Type: application/json' -d '{"dish":"brik"}'

    # secrets are set; successful CI on main triggers deploy.yml
    # First collect live votes, then ask the audience to stop voting and snapshot:
    # Audience instruction only; there is no application/admin pause feature.
    curl -fsS https://YOURDOMAIN/api/results > /tmp/poll-before.json
    git checkout main && git pull
    git commit --allow-empty -m "deploy me"
    git push
    EXPECTED_SHA=$(git rev-parse HEAD)  # full pushed commit, keep for finale
    gh run watch   # pick ci: test, build, scan, push image
    gh run list --limit 3   # once ci is green, the deploy run appears
    gh run watch   # pick deploy: ssh, pull, up -d
    # deploy only pulls images; after changing docker-compose.prod.yml, copy it to the VM

## 8. Finale (1:50)

    sleep 20   # give the new container a moment: right after a deploy requests can 504
    scripts/smoke-test.sh https://YOURDOMAIN
    curl -fsS https://YOURDOMAIN/api/results > /tmp/poll-after.json
    diff -u /tmp/poll-before.json /tmp/poll-after.json  # equal while votes paused
    curl -fsS https://YOURDOMAIN/api/health
    test "$(curl -fsS https://YOURDOMAIN/api/health | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])')" = "$EXPECTED_SHA"
    # CI-built health version must equal the pushed SHA; dev is for local default builds.
    # CI build arg becomes baked ENV; compose need not set APP_VERSION. No UI version display.
    # Check successful CI/CD Actions logs / image digests too; equal counts prove persistence.
    # Same compose project, poll-data volume: recreate the container, retain votes.
    # Single app writer, atomic JSON; no public reset. Never down -v.
    # then Q&A

## 9. Reset the poll between rehearsals (operator only)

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
