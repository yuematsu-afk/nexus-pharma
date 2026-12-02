# Analytics setup

This site uses GA4 measurement ID `G-N707M7ND10`.

## 1. Add a GA4 measurement ID

1. Create a GA4 property in Google Analytics.
2. Add a Web data stream for `https://nexus-pharma.sasa-eru.com/`.
3. Copy the measurement ID, such as `G-ABC123DE45`.
4. Paste it into `assets/analytics.js`.

```js
var GA_MEASUREMENT_ID = '';
```

Example:

```js
var GA_MEASUREMENT_ID = 'G-ABC123DE45';
```

When the ID is blank, no GA4 script is loaded and no external tracking request is sent.

## 2. Events included

- `page_view`
- CTA clicks to `#contact`
- Clicks to `members.html`
- Clicks to `anonymous-consult.html`
- Clicks to `sale-readiness-diagnosis.html`
- Clicks on `.btn`, `.btn-primary`, and `.nav-cta`
- `form_start` once per form per page load when a visible field is edited
- `generate_lead` after Web3Forms confirms success on the home and professionals forms
- `form_error` for validation, service and network failures on those forms
- Home-page explicitly marked CTA buttons are tracked by their existing inline handler only

Lead events include `form_id` and `lead_type` to distinguish owner consultation from
professional referrals. No field values (names, email addresses, phone numbers or
message bodies) are added by these form events. Do not place personal information
in URLs or UTM parameters, because page URLs are part of the analytics payload.
If GA4 enhanced measurement also records form interactions, disable its form
interaction option before treating custom `form_start` counts as a unique funnel.
Mark `generate_lead` as a key event in the GA4 property and verify it in DebugView.
Browser blocking and consent settings can prevent analytics delivery; reconcile
lead counts with actual received inquiries rather than assuming exact equality.

The event payload also includes:

- `page_location`
- `page_path`
- `page_title`
- `utm_source`
- `utm_medium`
- `utm_campaign`
- `utm_term`
- `utm_content`

## 3. Search Console

Register the site in Google Search Console:

- Property: `https://nexus-pharma.sasa-eru.com/`
- Sitemap: `https://nexus-pharma.sasa-eru.com/sitemap.xml`

If Google asks for an HTML tag verification, add the issued `google-site-verification` meta tag to the `<head>` of the public pages.

## 4. First metrics to watch

- Organic Search clicks
- Search queries
- Impressions
- Average position
- Views by page
- CTA clicks
- Form submissions
- Consultations by UTM source and campaign

## 5. Privacy note

The private owner insight pages (`owner-insight-*.html`) are intentionally excluded from this analytics script.
