---
title: Set up SSO with Okta
doc_id: howto-seed-okta
product_area: auth
audience: admin
last_updated: 2025-07-20
---

**Prerequisites**: Okta admin privileges.
1. Create an OIDC app in Okta.
2. Copy **Client ID** and **Client Secret**.
3. In Acme, go to **Auth → SSO** and paste credentials.
4. Add the exact redirect URI shown in the UI.
5. Test and enable.

**Gotchas**
- Redirect URI must match exactly (including trailing slash).
- Clock skew > 5 minutes can cause login loops.
