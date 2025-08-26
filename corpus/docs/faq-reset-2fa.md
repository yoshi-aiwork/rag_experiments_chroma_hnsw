---
title: How do I reset 2FA for a user?
doc_id: faq-seed-2fa
product_area: auth
audience: admin
last_updated: 2025-08-01
---

Admins can reset two-factor authentication (2FA) from **Admin Console → Users → Security**. Click **Reset 2FA**.
The user will be required to re-enroll at next login using an authenticator app or SMS (if enabled).

**Edge cases**
- If SSO is enabled, ensure your IdP policy allows step-up auth.
- API users must create new tokens after a reset.
