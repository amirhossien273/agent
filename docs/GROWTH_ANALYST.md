# Growth Analyst (Google Analytics 4 and Search Console)

## Setup

1. Enable the Google Analytics Data API and Search Console API in Google Cloud.
2. Use a dedicated service account and grant it Viewer access to the relevant GA4
   property and read-only access to the selected Search Console property. Only
   read-only API scopes are requested.
3. In Webo's Growth Analyst → Google connection, enter the numeric GA4 property
   ID and/or Search Console property (exact URL prefix or matching domain), plus
   the service account JSON key. Never send this key in chat or commit it to Git.
   The server encrypts the private key and email using the application's existing
   encryption key; credentials are not returned by the API or sent to the AI.
   Disconnecting removes stored credentials but preserves historical reports.

Official integration references:
[GA4 Data API](https://developers.google.com/analytics/devguides/reporting/data/v1),
[Search Analytics](https://developers.google.com/webmaster-tools/v1/searchanalytics/query),
[Google service accounts](https://developers.google.com/identity/protocols/oauth2/service-account).

## Model and boundaries

- GrowthConnection stores the selected per-site property IDs and encrypted
  service-account credential. Changes require manager permission.
- GrowthReport stores a bounded, date-stamped snapshot for the current time
  window and its equivalent prior window. Search data: clicks, impressions,
  CTR and average position; GA4: sessions, active users and key events. A key
  event is not automatically a customer or a purchase. No data is shown as
  unavailable rather than a fabricated zero.
- Totals are separately queried, not summed from a top-page sample. Page
  reports are explicitly limited to 100 top rows per source per period. Search
  Console may omit rows; page drops are only compared where a corresponding
  prior row exists. Window ends three days before the collection date to allow
  reporting delays. The deterministic analysis surfaces total change and page
  declines based on actual numbers.
- Agent.kind=growth has one allowed tool, collect_growth_report. The tool uses
  fixed Google HTTPS endpoints, per-site URL/hostname filtering, limited
  concurrent requests and read-only scopes. No WordPress writes.
- Content strategist automatically reads the most recent stored same-site growth
  report, or the exact report produced within a workflow. It receives limited
  findings and totals, not the credential; the strategy stores its report ID.
- Process manager: enable the optional performance stage to refresh the snapshot
  on a one-time or recurring workflow before strategy generation. Existing
  approvals are unchanged. Repeated UI reads use the stored snapshot, not Google.

## Deployment

Upgrade to Alembic revision 0008_growth_analytics, restart backend, worker, and
frontend. A running worker is required. Actual Google API access is contingent
on API enablement and the service account's assigned property permissions.
Tests use synthetic API responses, not a customer's Google account.

## CSV-first, without any Google connection

Direct connectivity is optional. The main Growth Analyst screen accepts UTF-8
page-report CSV exports. Select source and the actual start/end dates. A second
CSV from the immediately preceding equal-length period is optional.

- Search Console **Pages** export: Top pages, Clicks, Impressions, CTR, Position.
- GA4 **Landing page** report: Landing page, Sessions, Active users, Key events.
- Validated CSV snapshots are stored in GrowthImport (revision 0009_growth_csv);
  GrowthReport links to the import. Re-uploading identical data for the same
  source/date range deduplicates. No raw CSV is retained. URL query strings are
  excluded; duplicate page paths are rejected rather than silently merged.
- CSV results reflect exported rows, not independently verified property totals.
  Non-additive active-user totals are omitted unless explicitly exported.
  Missing comparison data is not treated as zero; single-period reports still
  identify leading pages and potential CTR opportunities.
- The manager's growth step defaults to the latest saved CSV. It does not need
  a service account. To obtain new performance data, upload a new file.
- API: multipart POST /api/v1/growth/imports?website_id=... with source, start,
  end, current, and optional previous files; GET /growth/imports/latest;
  POST /growth/reports with import_id for analysis. Each file is limited to 2 MB
  and 10000 rows, and snapshots retain up to 100 top rows per period.
