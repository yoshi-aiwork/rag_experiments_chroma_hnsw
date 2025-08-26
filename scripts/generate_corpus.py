#!/usr/bin/env python
import argparse, os, json, random, uuid, datetime, pathlib, textwrap

PRODUCT_AREAS = ["auth","projects","notifications","billing","integrations","search","api","security"]
AUDIENCE = ["admin","end_user","developer","support"]

FAQ_TEMPLATES = [
    ("How do I invite a teammate?", "To invite a teammate, go to **Workspace Settings → Members**. Click **Invite** and enter their email. Choose a role (Viewer, Member, Admin). Pending invites expire after 7 days."),
    ("How do I reset 2FA for a user?", "Admins can reset 2FA from **Admin Console → Users → Security**. Click **Reset 2FA**. The user will be prompted to re-enroll at next login."),
    ("What is the difference between Workspace and Project?", "A Workspace is the top-level container for billing and settings. Projects live inside a workspace and group issues, boards, and settings at a team level."),
    ("How do I export issues to CSV?", "Open a project, filter your issues, then click **Export → CSV**. Exports are emailed to you and expire after 24 hours."),
]

HOWTO_TEMPLATES = [
    ("Set up SSO with Okta", "Prerequisites: Okta admin privileges. Steps: 1) Create OIDC app in Okta. 2) Copy Client ID/Secret. 3) In Acme, go to **Auth → SSO**. 4) Paste credentials. 5) Test and enable. Gotchas: ensure redirect URI matches exactly."),
    ("Configure webhooks", "Navigate to **Integrations → Webhooks**. Add an endpoint and choose events (issue.created, comment.added). Verify with a secret header. Retries: exponential backoff for 24 hours."),
    ("Enable audit logging", "Admins can enable **Security → Audit Logs**. Logs contain actor, action, resource, and timestamp. Retention: 365 days on Business plan."),
]

TROUBLE_TEMPLATES = [
    ("Webhook 410 Gone errors", "Cause: endpoint responded with 410 indicating it was removed. Resolution: verify endpoint URL, rotate secret, and re-subscribe. Check provider docs for deprecation notices."),
    ("Email notifications not sending", "Check **Settings → Notifications**. Confirm SMTP configured or vendor status. See logs for bounces. Rate limits can delay batches up to 10 minutes."),
    ("SSO login loop", "Most common cause: clock skew > 5 minutes or wrong audience claim. Fix NTP sync and verify the `aud` claim matches the configured Client ID."),
]

RELEASE_NOTES = [
    ("2025-04: Search endpoint rate limits", "Increased search endpoint burst limits. Deprecated `v1beta` parameters. Added field `is_archived` in results."),
    ("2025-03: Project templates", "New project templates for Engineering and Design. Fixed flakey board drag-and-drop in Safari."),
]

PRICING_LIMITS = [
    ("Plans and limits", "Free: 3 seats. Pro: $10/seat. Business: SSO, audit logs. Attachments: up to 50MB per file. API: 600 requests/min per workspace."),
    ("Rate limits detail", "Global rate limit is token-bucket with a burst of 600 and refill of 10 requests/sec. 429 responses include `Retry-After` header."),
]

def make_doc(doc_id, title, body, product_area, audience, tags=None):
    return {
        "doc_id": doc_id,
        "title": title,
        "body": body,
        "metadata": {
            "product_area": product_area,
            "audience": audience,
            "version": f"{datetime.date.today().year}.{datetime.date.today().month:02d}",
            "last_updated": str(datetime.date.today()),
            "tags": tags or []
        }
    }

def synth_variations(base_title, base_body):
    # Simple synthetic variations by inserting examples and edge cases
    variants = []
    bullets = [
        "- Tip: admins can undo within 5 minutes.\n",
        "- Note: feature availability depends on plan tier.\n",
        "- Security: actions are logged in Audit Logs.\n",
    ]
    for i in range(3):
        vtitle = base_title
        vbody = base_body + "\n\n" + random.choice(bullets) + "FAQ: See also related articles."
        variants.append((vtitle, vbody))
    return variants

def write_markdown(doc, out_dir):
    fname = f"{doc['doc_id']}.md"
    front = [
        "---",
        f"title: {doc['title']}",
        f"doc_id: {doc['doc_id']}",
        f"product_area: {doc['metadata']['product_area']}",
        f"audience: {doc['metadata']['audience']}",
        f"last_updated: {doc['metadata']['last_updated']}",
        "---\n",
    ]
    content = "\n".join(front) + doc["body"] + "\n"
    with open(os.path.join(out_dir, fname), "w") as f:
        f.write(content)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="corpus/corpus.jsonl")
    ap.add_argument("--docs_dir", default="corpus/docs")
    ap.add_argument("--n", type=int, default=150)
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    os.makedirs(args.docs_dir, exist_ok=True)

    pool = []
    for t in FAQ_TEMPLATES:
        pool.append(("FAQ",) + t)
        pool.extend([("FAQ",)+v for v in synth_variations(*t)])
    for t in HOWTO_TEMPLATES:
        pool.append(("HOWTO",) + t)
        pool.extend([("HOWTO",)+v for v in synth_variations(*t)])
    for t in TROUBLE_TEMPLATES:
        pool.append(("TROUBLE",) + t)
        pool.extend([("TROUBLE",)+v for v in synth_variations(*t)])
    for t in RELEASE_NOTES:
        pool.append(("RELEASE",) + t)
    for t in PRICING_LIMITS:
        pool.append(("PRICING",) + t)

    random.shuffle(pool)

    docs = []
    with open(args.out, "w") as out:
        for i in range(args.n):
            kind, title, body = random.choice(pool)
            doc_id = f"{kind.lower()}-{uuid.uuid4().hex[:8]}"
            product_area = random.choice(PRODUCT_AREAS)
            audience = random.choice(AUDIENCE)
            doc = make_doc(doc_id, title, body, product_area, audience, tags=[kind.lower()])
            docs.append(doc)
            out.write(json.dumps(doc, ensure_ascii=False) + "\n")
            # Also emit a readable markdown copy
            write_markdown(doc, args.docs_dir)

    print(f"Wrote {len(docs)} docs to {args.out} and Markdown copies to {args.docs_dir}/")

if __name__ == "__main__":
    main()
