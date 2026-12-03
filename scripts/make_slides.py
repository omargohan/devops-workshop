#!/usr/bin/env python3
"""Generate docs/presentation.pptx for the Ship It DevOps workshop.

Reproducible: run from the repo root with only python-pptx installed.

    pip install python-pptx
    python scripts/make_slides.py

Self-check runs after generation (slide count == 26, file > 20 KB).
"""

import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ACCENT = RGBColor(0x1A, 0x4F, 0x8B)  # dark blue
INK = RGBColor(0x1F, 0x24, 0x30)     # near-black body text
GRAY = RGBColor(0x5A, 0x62, 0x72)    # subtitle / slide numbers
FONT = "Calibri"

TITLE_SIZE = Pt(30)
BODY_SIZE = Pt(20)
BREAK_SIZE = Pt(54)
TITLE_SLIDE_SIZE = Pt(40)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "docs", "presentation.pptx")
EXPECTED = 26


def set_bullet(par, char="\u2022"):
    """Force a visible round bullet (new Presentation() theme has none)."""
    pPr = par._p.get_or_add_pPr()
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        for el in pPr.findall(qn(tag)):
            pPr.remove(el)
    pPr.append(pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"}))
    pPr.append(pPr.makeelement(qn("a:buChar"), {"char": char}))


def style(par, size, color, bold=False, align=PP_ALIGN.LEFT, space_after=None):
    par.alignment = align
    if space_after is not None:
        par.space_after = space_after
    for run in par.runs:
        run.font.name = FONT
        run.font.size = size
        run.font.bold = bold
        run.font.color.rgb = color


def add_number(slide, num):
    box = slide.shapes.add_textbox(Inches(12.35), Inches(6.95), Inches(0.85), Inches(0.4))
    tf = box.text_frame
    tf.word_wrap = False
    par = tf.paragraphs[0]
    par.alignment = PP_ALIGN.RIGHT
    run = par.add_run()
    run.text = str(num)
    style(par, Pt(11), GRAY)


def content_slide(prs, num, title, bullets):
    slide = prs.slides.add_slide(prs.slide_layouts[1])  # Title and Content
    slide.shapes.title.text = title
    style(slide.shapes.title.text_frame.paragraphs[0], TITLE_SIZE, ACCENT, bold=True)
    title_ph = slide.shapes.title
    title_ph.left, title_ph.top = Inches(0.7), Inches(0.5)
    title_ph.width, title_ph.height = Inches(12.6), Inches(1.0)

    body = slide.placeholders[1]
    body.left, body.top = Inches(0.7), Inches(1.7)
    body.width, body.height = Inches(12.6), Inches(4.9)
    tf = body.text_frame
    tf.word_wrap = True
    for i, item in enumerate(bullets):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.text = item
        par.space_after = Pt(10)
        set_bullet(par)
        style(par, BODY_SIZE, INK)
    add_number(slide, num)
    return slide


def break_slide(prs, num, name):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank
    box = slide.shapes.add_textbox(Inches(1.0), Inches(2.85), Inches(12.0), Inches(1.9))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p1 = tf.paragraphs[0]
    p1.text = name
    style(p1, BREAK_SIZE, ACCENT, bold=True, align=PP_ALIGN.CENTER)
    p2 = tf.add_paragraph()
    p2.text = "back in 10 minutes"
    p2.space_before = Pt(14)
    style(p2, Pt(22), GRAY, align=PP_ALIGN.CENTER)
    add_number(slide, num)
    return slide


def title_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank
    title = slide.shapes.add_textbox(Inches(0.8), Inches(2.05), Inches(12.4), Inches(1.5))
    tf = title.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.text = "Ship It: From Laptop to Production in 2 Hours"
    style(p, TITLE_SLIDE_SIZE, ACCENT, bold=True, align=PP_ALIGN.CENTER)

    sub = slide.shapes.add_textbox(Inches(0.8), Inches(3.95), Inches(12.4), Inches(1.8))
    tf = sub.text_frame
    tf.word_wrap = True
    lines = [("A hands-on DevOps workshop", Pt(22)), ("Omar Alva", Pt(17)),
             ("github.com/omargohan/devops-workshop", Pt(17))]
    for i, (text, size) in enumerate(lines):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.text = text
        if i > 0:
            par.space_before = Pt(14)
        style(par, size, GRAY, align=PP_ALIGN.CENTER)
    add_number(slide, 1)
    return slide


# Single source of truth for the deck: edit this list, then run the script.
SLIDES = [
    ("Today", [
        "Git recap 10m",
        "Docker 15m",
        "Break 10m",
        "Testing 10m",
        "GitHub Actions 15m",
        "Break 10m",
        "Deploy: Ubuntu + Traefik 15m",
        "Security 10m",
        "Automation and CD 10m",
        "Wrap-up + Q&A 10m",
      ]),
    ("The promise", [
        "By the end, one merge to main ships to production",
        "One public repo holds everything: app, Docker, CI, CD, docs",
        "You watch, then replay at your own pace",
      ]),
    ("Git: the foundation", [
        "branch, commit, push",
        "PR = the conversation, review = the gate",
        "main is sacred: branch protection",
        "Demo: create a branch, open a PR, merge it",
      ]),
    ("Docker in one slide", [
        "image = template, container = running instance",
        "layers = the cache that makes builds fast",
        "Dockerfile = the recipe",
        "demo: build and run our app locally",
      ]),
    ("Our Dockerfile", [
        "stage 1: build the Vue app",
        "runtime: node 22, Express serves UI and API, non-root user",
        "multi-stage: builder throws away build tools",
      ]),
    ("What you will see", [
        "docker compose build",
        "docker compose up -d",
        "open http://localhost:8080",
        "change code, rebuild, the layers that changed are the only work repeated",
      ]),
    ("Break 1", []),
    ("Testing", [
        "CI only trusts what it can re-run",
        "API tests: votes, validation, concurrency and persistence; no framework",
        "node --test is in the standard library",
      ]),
    ("The test", [
        "start the app, call GET /api/health, assert status ok",
        "call GET /api/dishes, assert the five dish ids",
        "POST /api/votes with a dish, assert 201 and the count",
        "if it fails, main does not move",
      ]),
    ("GitHub Actions", [
        "workflow = YAML file in .github/workflows",
        "job = a runner (fresh VM), step = a command",
        "push to main is the trigger",
        "demo: watch the build go red, fix it, go green",
      ]),
    ("Where jobs run: the runner", [
        "every job gets a runner: a fresh VM GitHub spins up",
        "the runner is a small agent: takes steps, streams logs back",
        "we install nothing: hosted runners are wiped after every job",
        "self-hosted is possible: an agent on your own machine (expansion topic)",
      ]),
    ("Our CI pipeline", [
        "install, test, docker build",
        "trivy scans the image: CRITICAL and HIGH fail the build",
        "scan first, push after: nothing vulnerable gets published",
      ]),
    ("Break 2", []),
    ("The deploy target", [
        "an Ubuntu VM, Docker preinstalled",
        "why not a laptop: always on, reachable, boring",
        "we deploy with ssh from GitHub Actions",
      ]),
    ("Setting up the VM", [
        "create a normal user: sudo adduser deploy, then usermod -aG sudo deploy",
        "install docker: sudo apt update && sudo apt install -y docker.io docker-compose-v2",
        "trust the CI key: append the Actions public half to /home/deploy/.ssh/authorized_keys",
        "harden ssh: PermitRootLogin no, PasswordAuthentication no",
        "VM prerequisites in docs/requirements.md; deploy commands in cheat sheet",
      ]),
    ("Traefik", [
        "reverse proxy: one entry, port 443, many services",
        "routes by hostname",
        "TLS certificates from Let's Encrypt, automatic renewal",
        "containers announce their route with labels",
      ]),
    ("How domains work", [
        "a domain is a name in a global phone book: name in, IP address out",
        "devops-workshop.duckdns.org is the workshop's entry in that book",
        "the browser asks DNS for the IP, then connects to it on port 443",
        "the entry points at this VM, so the same URL works from any network",
      ]),
    ("The deploy path", [
        "merge to main: Actions builds the image",
        "image pushed to ghcr.io; verify anonymous pulls, make public only if private",
        "Actions ssh to the VM",
        "docker compose pull && up -d",
      ]),
    ("Security: the surface", [
        "secrets: never in git, only in Actions secrets",
        "images: CVEs live in base images, trivy finds them",
        "ports: only 22, 80, 443 open",
      ]),
    ("Reading a trivy report", [
        "SEVERITY: CRITICAL/HIGH/MEDIUM/LOW",
        "the CVE id links to the advisory",
        "FIXED IN: the version that solves it",
        "the fix is usually: bump the base image, rebuild",
      ]),
    ("Cleaning the findings", [
        "first scan of our earlier two-image setup: 21 findings, api 13 (1 CRITICAL), web 8",
        "all of them lived in the base images, npm audit stayed clean",
        "alpine libs: RUN apk upgrade in the Dockerfile",
        "npm ships 11 CVEs with node:22-alpine: the runtime never runs npm, so we drop it",
        "rebuild, rescan: zero findings, the CI gate stays green",
      ]),
    ("Secrets done right", [
        "Dedicated deployment key in Actions secrets, not your personal key",
        "gh secret set from your machine",
        "least privilege: one user, key-only ssh",
        "rotate after the workshop",
      ]),
    ("Automation and CD", [
        "merge to main = production",
        "GET /api/health: deployed image commit SHA in CI builds; dev in local default builds",
        "Verify health version equals pushed commit SHA; CI/CD logs and image digests corroborate",
      ]),
    ("The finale", [
        "Collect live votes: couscous, brik, lablabi, ojja, slata mechouia",
        "Click a card or POST /api/votes; repeats allowed; results poll every 2s",
        "Ask audience to stop voting (no app pause); snapshot; deploy; read-only smoke-test.sh",
        "Compare counts: single-writer atomic JSON in poll-data survives recreation",
        "Photo credits in footer; no public reset; deliberate bug demo deferred",
      ]),
    ("Take-home", [
        "github.com/omargohan/devops-workshop",
        "docs/cheat-sheet.md: every command from today",
        "docs/requirements.md: what you need beforehand",
        "replay it on any VM tonight",
      ]),
]


def build():
    slides = SLIDES

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    title_slide(prs)
    num = 2
    for title, bullets in slides:
        if title in ("Break 1", "Break 2"):
            break_slide(prs, num, title)
        else:
            content_slide(prs, num, title, bullets)
        num += 1
    prs.save(OUT)
    print(f"wrote {OUT} ({len(prs.slides.__iter__.__self__._sldIdLst)} slides declared)")


def self_check():
    size = os.path.getsize(OUT)
    assert size > 20480, f"output too small: {size} bytes"
    deck = Presentation(OUT)
    assert len(deck.slides) == EXPECTED, "unexpected slide count"
    for slide, (title, bullets) in zip(list(deck.slides)[1:], SLIDES):
        texts = [shape.text for shape in slide.shapes if shape.has_text_frame]
        combined = "\n".join(texts)
        assert title in combined, f"missing title: {title}"
        for bullet in bullets:
            assert bullet in combined, f"missing bullet: {bullet}"
    print(f"SELF-CHECK OK: {EXPECTED} slides, {size} bytes -> {OUT}")


if __name__ == "__main__":
    build()
    self_check()
