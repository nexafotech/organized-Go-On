# Zoho Catalyst TLS Certificate & Key Rotation Inquiry Email

Send this email to Zoho Catalyst Support (`support@zohocatalyst.com` or via the Zoho Catalyst Console support portal) **before** shipping the SPKI-pinned Android release build.

Once Catalyst replies, paste the date and full response into [`docs/CATALYST_CONFIRMATION.md`](./CATALYST_CONFIRMATION.md) and follow the decision tree in [`docs/CERT_PINNING.md`](./CERT_PINNING.md).

---

**Subject:** Request for TLS Certificate & Leaf Key Rotation Behavior on Catalyst AppSail (`goonapi.catalystappsail.in` / Custom Domain)

**Body:**

```text
Hello Zoho Catalyst Support Team,

We host our college attendance API on Zoho Catalyst AppSail at:
- Managed AppSail domain: https://goonapi.catalystappsail.in
- Planned / custom API domain (if applicable): <CUSTOM_API_DOMAIN_OR_N/A>
- Catalyst Project / App Name: <YOUR_CATALYST_PROJECT_NAME>

Our native Android mobile application enforces TLS SubjectPublicKeyInfo (SPKI)
public-key pinning against the API leaf certificate. Because an unannounced leaf
public key change would block mobile clients from connecting, could you please
confirm in writing the following five points?

1. Renewal Cadence:
   How often is the TLS leaf certificate renewed on *.catalystappsail.in
   (and on Catalyst AppSail custom domains), e.g., every 60 or 90 days?

2. Private / Public Key Reuse vs Rotation:
   During automated certificate renewal, does Catalyst reuse the existing
   private/public key pair (keeping the leaf SPKI SHA-256 hash identical), OR
   is a brand-new key pair generated on every renewal?

3. Custom Domain & Customer-Supplied Certificates:
   If we attach a custom domain (for example api.<our-college-domain>), can we
   upload our own TLS certificate and private key (so we control the leaf SPKI
   key and standby backup key across renewals), or use our own TLS termination
   in front of AppSail?

4. Advance Notice SLA:
   If a managed key pair or CA chain on *.catalystappsail.in must change outside
   normal custom-cert control, how many days/weeks of advance email notice do
   project owners receive before the new key goes live?

5. Emergency / Out-of-Cycle Changes:
   Is there a status feed or notification mailing list we should subscribe to
   for urgent TLS certificate or load-balancer key rotations?

Thank you for confirming these details so we can finalize our production
mobile security configuration.

Best regards,
<YOUR_NAME>
<INSTITUTION_NAME>
<CATALYST_ACCOUNT_EMAIL>
```
