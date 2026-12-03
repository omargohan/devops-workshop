# Requirements and pre-flight

Check these before the session.

## Presenter laptop (where the demo is typed)

- git, docker (+ compose plugin), node 20/22 LTS, npm, ssh, trivy installed
- docker daemon running; ssh key pair present
- outbound https to github.com and ghcr.io
- terminal font large enough for the back row (or tmux zoomed)
- hotspot tested as wifi fallback; re-run connectivity checks on the venue wifi
- use a dedicated Actions deployment key, not your personal key (see cheat sheet)

## Ubuntu VM (deploy target)

- Ubuntu 22.04 or 24.04 LTS, 2 vCPU, 2 GB RAM, 20 GB disk
- public IPv4; ports open: 22 (GitHub Actions runners need it), 80, 443
- non-root deploy user, key-only ssh (no passwords), tested from the laptop
- Docker + compose plugin preinstalled; deploy user in the docker group
- DNS: an A record pointing to the VM IP (verify: dig +short <hostname>)
- no unattended-upgrades reboot scheduled around the session

## GitHub (account omargohan)

- private repo: devops-workshop (attendees need to be granted access to clone it;
  Actions minutes count against the account quota)
- repo secrets: SSH_HOST, SSH_USER, SSH_PRIVATE_KEY (contents of the private key
  file); setup steps in README.md, "GitHub secrets"
- verify anonymous pulls for the package with a fresh Docker config:

      DOCKER_CONFIG=$(mktemp -d) docker pull ghcr.io/omargohan/workshop-app:latest

  If private, change package visibility to public in GitHub settings and repeat.
  Repository visibility does not establish package visibility.
- branch protection on main: require PR before merge (used in the Git block)

## TLS

- a publicly resolvable hostname with 80/443 reachable from the internet;
  a real subdomain or <IP>.nip.io both work for Let's Encrypt HTTP-01

## Venue and attendees

- projector/HDMI adapter tested; cheat sheet printed or on a second screen
- attendees need nothing during the session (viewers only); afterwards:
  a GitHub account, git and docker to replay at their own pace

## Reference versions (verified while building)

git 2.43, Docker 29 + Compose v5.8, Node 22, gh CLI 2.105, trivy installed;
Traefik v3.8; images: node:22-alpine, traefik:v3.8
