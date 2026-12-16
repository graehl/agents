---
name: compliance
disable-model-invocation: true
description: One-time pre-public-release legal/regulatory compliance audit for a web or mobile app with server-stored user accounts/data (sole-proprietorship baseline). Invoke manually via /compliance right before public launch; never run mid-development.
---

# Public-Release Compliance Audit (Sole Proprietorship)

Engineering compliance audit (not legal advice) for shipping a web or mobile app
with server-stored user accounts/data operated as a sole proprietorship.

**Cadence:** Run **once** before public release, and re-run only when crossing a
new feature gate (turning on paid subscriptions, public/shared user uploads,
commercial/marketing email, or third-party session replay/analytics). Never
trigger mid-development.

**Posture:** Inspect actual code, templates, dependencies, billing config,
upload visibility, and legal pages. Report only applicable concrete gaps with
`path:line` evidence and minimal sole-proprietor remedies. Mark untriggered
domains `N/A` with the gate reason; do not pad with enterprise checklists.

## Applicability & Payment-Gating Matrix

| Domain | Payment-gated? | Actual trigger | Reasonable sole-prop safety |
| --- | --- | --- | --- |
| [**COPPA**](https://www.ftc.gov/business-guidance/resources/complying-coppa-frequently-asked-questions) (age gate) | No — triggered by *commercial purpose* (16 CFR § 312.2: paid, ads, IAP, affiliate, or commercial tie; only pure non-commercial hobby/nonprofit exempt) | Child-directed, **mixed-audience** (FTC multi-factor test), or **actual knowledge** of a `<13` user (e.g., collecting birthdate without blocking `<13`) | General-audience apps need **no** federal age gate: state 13+ in ToS, do **not** collect birthdate unless neutrally gating `<13` before storing PII, and delete promptly if actual knowledge arises. Mixed-audience apps can screen neutrally before collection or protect all users as children. |
| **GDPR** (webfonts / external CDNs) | No — Art. 3(2) covers *free* apps targeting or monitoring EU/EEA users; **no** small-business exemption for lawful basis | Dynamic font/asset loads (`fonts.googleapis.com`, etc.) transmit visitor IPs to third parties without consent (LG München I `3 O 17493/20`) | Self-host all fonts (`@fontsource/*`, `next/font` self-hosted, local WOFF2) and static assets. Zero-cost fix that removes the mass-demand-letter vector even when EU targeting is borderline. |
| **CIPA** (session replay / input capture) | No revenue floor. For covered claims, [§ 637.2](https://california.public.law/codes/penal_code_section_637.2) provides the greater of $5,000 or triple actual damages. | Third-party session replay, chat widgets, or form-capture pixels streaming inputs/communications without prior all-party consent (Cal. Penal Code § 631/632) | **Best:** remove third-party session replay entirely. If kept: block script loading/init until affirmative opt-in ("Reject All" must block), mask all inputs/text (`maskAllInputs`, `maskAllText`), and verify vendor processor-only DPA. |
| [**CAN-SPAM**](https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business) (marketing email) | No for commercial mail (even on free apps); **exempt** for purely transactional/relationship mail | Any email whose *primary purpose* is commercial/promotional (newsletters, upsells, re-engagement, or transactional mail polluted with promos) | Keep transactional mail (auth, receipts, security alerts) strictly non-promotional. For commercial mail: working no-login unsubscribe (honored ≤10 business days, valid ≥30 days) + valid postal address (**USPS P.O. Box or CMRA PMB allowed** under 16 CFR § 316.2(p)—no home address needed). |
| **CA ARL (AB 2863) & ROSCA** (auto-renewal) | **YES** — strictly gated on paid auto-renewing subscriptions, continuous service, or free-to-paid trials (exempt: free apps, one-time purchases) | Recurring billing offered to CA consumers ([§ 17602](https://law.justia.com/codes/california/code-bpc/division-7/part-3/chapter-1/article-9/section-17602/) amendments apply to contracts entered into, amended or extended on or after July 1, 2025) | Clear renewal terms directly adjacent to checkout button; **separate** express affirmative consent (not bundled in ToS); retain consent proof for at least three years or one year after termination, whichever is longer; retainable confirmation email; frictionless online click-to-cancel (remains visible beside any retention offer). Native App Store / Play IAP handle checkout/cancel; Stripe Checkout needs explicit config. |
| **DMCA § 512(c)** (designated agent) | No (free or paid) — **gated on user uploads shown or shared to other users / the public** | Hosting user-uploaded content visible to others without an active USCO registration forfeits the monetary-damages safe harbor | Register at `dmca.copyright.gov` ([$6 per filing, renew within three years of the last designation or update](https://copyright.gov/dmca-directory/faq.html)), publish matching agent info on site, adopt repeat-infringer policy. **Privacy tradeoff:** USCO requires the *service provider's* real physical street address (no P.O. Box/CMRA without rare safety waiver), exposing a sole prop's home address unless using an LLC/office (the *agent's* mailing address may be a P.O. Box). |
| **CalOPPA & Mobile Stores** (adjunct) | No (free or paid) | Collecting PII (email, IP, device ID) from CA users → conspicuous Privacy Policy; mobile apps with accounts → user-initiated account/data deletion (Apple/Google) | Link `/privacy` conspicuously in app/footer/store listing; provide working in-app or web account+data deletion for mobile apps. |

### Explicit Non-Triggers (Avoid False Positives)

- **CCPA/CPRA:** For a for-profit sole proprietor doing business in California
  who determines how and why consumers’ personal information is processed,
  check [Civil Code § 1798.140(d)(1)](https://law.justia.com/codes/california/code-civ/division-3/part-4/title-1-81-5/section-1798-140/).
  Any one of these qualifies the business under that provision.
  - Prior calendar year gross revenue **exceeds** the [CPPA threshold](https://cppa.ca.gov/regulations/cpi_adjustment.html)
    ($26,625,000 in 2025–2026 and $28,488,750 in 2027–2028).
  - It buys, sells or shares the personal information of at least 100,000
    California consumers or households annually, alone or in combination.
  - At least 50% of annual revenue comes from selling or sharing consumers’
    personal information.
  Check coverage and actual sale or sharing before flagging missing opt-out flows.
- **Strictly private uploads:** User data stored solely for the uploading user
  (never publicly served or shared with other users) does not warrant a DMCA
  safe-harbor blocker.

## Audit Procedure

### 1. Establish Feature Gates

Inspect the repo first (ask the user only if genuinely ambiguous):

- **Platform:** web, iOS/Android mobile, or both?
- **Audience & monetization:** general vs child/mixed-audience; free non-commercial, free commercial (ads/upsells), one-time payments, or auto-renewing subscriptions / free-to-paid trials?
- **User uploads:** none, strictly private to uploader, or visible/shareable to other users?
- **Outbound email:** none, transactional only, or commercial/marketing/newsletters?
- **Third-party client scripts:** session replay, chat widgets, ad pixels, external font/asset CDNs?

### 2. Inspect Codebase per Applicable Domain

1. **COPPA (Signup & Age Handling)**
   - Inspect registration/onboarding forms, user schemas, and ToS (`signup`, `register`, `birthdate`, `dob`, `age`, `terms`).
   - **Blocker** if personal information is collected from children under 13 without required COPPA protections. For primarily child-directed services, an age screen alone is insufficient. For mixed audiences, verify a neutral screen before collection or protections for everyone. For general audiences, check how the service handles actual knowledge of an under-13 user.
   - **Advisory** if: general-audience app lacks a 13+ eligibility statement in ToS or an operational deletion path for actual-knowledge reports.

2. **GDPR (Webfonts & External IP-Leaking Assets)**
   - Search HTML, CSS, templates, mobile WebViews, and build configs for `fonts.googleapis.com`, `fonts.gstatic.com`, `use.typekit.net`, `fonts.bunny.net`, `cdn.jsdelivr.net`, `cdnjs.cloudflare.com`, `unpkg.com`, `gravatar.com`.
   - **Blocker** if fonts or non-essential third-party assets load dynamically from external CDNs without prior consent (especially Google Fonts).
   - **Remedy:** bundle fonts locally (`@fontsource/*`, `next/font` local/self-hosted, or static WOFF2 in app assets).

3. **CIPA (Session Replay, Chat Widgets & Input Capture)**
   - Search dependencies, lockfiles, HTML, JS/TS, and mobile configs for `fullstory`, `hotjar`, `logrocket`, `clarity.ms`, `posthog` (check `disable_session_recording`), `@sentry/replay` / `replayIntegration`, `browser-rum` (`startSessionReplayRecording`), `smartlook`, `mouseflow`, `heap`, `inspectlet`, `intercom`, `drift`, `crisp`, `fbq`/`fbevents`, `ttq`.
   - **Blocker** if any third-party session replay, chat widget, or form-capture pixel initializes before affirmative opt-in consent, or records unmasked inputs/keystrokes.
   - **Remedy:** remove third-party replay (preferred for sole prop), or gate initialization strictly behind opt-in consent where "Reject All" prevents loading, enable `maskAllInputs` + `maskAllText`, and confirm processor-only vendor terms.

4. **CAN-SPAM (Outbound Email)**
   - Locate mailers and templates (`nodemailer`, `resend`, `sendgrid`, `postmark`, `ses`, `mailgun`, `smtp`, `emails/`, `templates/`).
   - Classify each template as transactional vs commercial.
   - **Blocker** if any commercial/marketing/newsletter/re-engagement template lacks (a) a working no-login unsubscribe link (and `List-Unsubscribe` header where supported) or (b) a valid physical postal address (note: USPS P.O. Box or CMRA PMB is valid).
   - **Blocker/Advisory** if a transactional template (receipt, login, alert) embeds promotional upsells that could flip its primary purpose to commercial.

5. **California ARL (AB 2863) & ROSCA *(only if paid subscriptions / free-to-paid trials)***
   - Locate checkout/subscribe UI, billing routes, and payment provider configs (`stripe`, `checkout.sessions.create`, `subscription`, `trial`, `cancel`, `billing`).
   - If exclusively Apple App Store / Google Play IAP: verify no off-store web subscription bypasses native disclosures/cancellation; mark native flows `PASS (platform-handled)`.
   - If custom checkout or Stripe Checkout:
     - **Blocker** if recurring price, billing frequency, continuous-until-canceled notice, or trial conversion terms are missing next to the checkout button.
     - **Blocker** if express affirmative consent to auto-renewal is not **separate** from general ToS, or if proof of consent (timestamp + terms version) is not persisted for the longer of three years or one year after termination.
     - **Blocker** if online subscribers lack a direct online click-to-cancel path (or if retention offers obscure/hide the cancel button).
     - **Advisory** if post-purchase confirmation email omits renewal terms + cancel instructions, or annual/long-trial (>31d) renewal reminders are missing.

6. **DMCA § 512(c) *(only if user uploads are shown/shared to other users)***
   - Locate upload handlers and storage buckets (`multer`, `s3`, `r2`, `gcs`, `upload`, `avatar`, `attachment`) and verify whether uploaded assets are reachable by anyone other than the uploader.
   - If public/peer-visible:
     - **Blocker (Safe-Harbor Risk)** if no `/dmca` / copyright takedown notice page or repeat-infringer policy exists in ToS, or if no USCO agent registration is tracked.
     - Always surface the **sole-proprietor address tradeoff**: USCO requires a real street address for the service provider (no P.O. Box/CMRA without a safety waiver), though the designated agent's address can be a P.O. Box. Remind the owner of the **$6 / 3-year renewal** cycle.

7. **CalOPPA & Mobile Account Deletion (Adjunct)**
   - Verify a conspicuous `/privacy` route/link exists whenever user accounts/PII are collected.
   - If shipping to Apple App Store or Google Play with user accounts, verify a working account + data deletion flow exists (**Blocker** for store review).

## Output Format

1. **Gate Summary:** One short line stating the detected app profile (platform, monetization, uploads, email, replay).
2. **Audit Table:** `Domain | Status (PASS / BLOCKER / ADVISORY / N/A) | Summary`.
3. **Findings:** Only `BLOCKER` and `ADVISORY` items, each with:
   - `path:line` evidence (or confirmed absence),
   - exact legal/platform trigger,
   - minimal sole-proprietor fix (clearly separating **code edits** from **external owner actions** like P.O. Box/CMRA setup, USCO DMCA registration, or Stripe Dashboard config).
4. Omit empty categories. Do not write untracked marker files unless asked.
