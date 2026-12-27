# CampusOS Report Studio

Turn a completed website scan into a branded A4 PDF or an offline HTML editor. One installation serves many clients. The host system supplies an authorized scan, a client display name and an optional branding profile on each call. The renderer has no database and makes no requests to scanned websites.

Start with [the implementation brief](IMPLEMENT.md) if you are handing this project to an engineer or coding agent. All examples use fictional data.

## Run the demo

Use Python 3.10+ in a virtual environment. From the repository root run

```sh
python -m pip install '.[test]'
python -m playwright install chromium
python -m campusos_reports examples/scan.json --client "Demo College" --out studio.html
python -m campusos_reports examples/scan.json --client "Demo College" --profile examples/agency.json --out audit.pdf
python -m unittest -v
```

On a Linux server, install Chromium system dependencies during image setup. Playwright supplies a browser if there is no system `chromium`. Keep your server-side worker separate from the browser-facing application and limit concurrency.

## Give a customer the editor

Open the generated HTML in desktop Chrome or Edge. Enter the company and cover text, upload a PNG or JPEG logo, choose a palette, switch cover style and set the running footer. Review the pages using the arrows or contents links.

**Save profile** downloads just the display settings, including logo and custom text. The client name field is omitted. Use **Load profile** on another export or pass the saved file with `--profile`. Review custom text for client-specific names before reuse. **Print / Save PDF** uses the browser print dialog. Select A4, all pages, 100% scale, no margins and background graphics, with browser headers and footers disabled.

Treat HTML exports as confidential because they contain the underlying report. Use fictional data for a branding-only preview. A downloaded file can be edited locally. Generate official reports again on the server using the approved profile and stored scan.

## Backend API

```python
from campusos_reports import render_pdf, render_editor

pdf_bytes = render_pdf(payload, client=client.name, profile=stored_profile)
html_string = render_editor(payload, client=client.name, profile=stored_profile)
```

Both functions are synchronous. The PDF function creates a fresh Chromium instance for the job. Neither writes output to a shared filename. Use a background worker for an asynchronous web application. The CLI writes to the specified file.

- [Compact input](examples/scan.json) uses the website scan field names. Pass an integer launch score from 0 to 100, target, and a completed scan with an ISO timestamp including its time zone. Optional keys include summary, scope, retest, generated_at and comparison. Only a display-safe evidence summary is included. Raw results, credentials, user IDs and raw evidence objects are excluded.
- [Full report schema](campusos_reports/report.schema.json) describes the normalized v2 model. Use it for existing complete reports, including prompts, code examples and comparison statements. The supplied profile and client replace embedded branding. Layout hints are ignored. The report source reference, if supplied, belongs to the original document.
- [Agency profile](examples/agency.json) demonstrates white labeling. Set logo to CampusOS, an empty string for a text mark, or a PNG/JPEG data URL up to 3 MB and 10 megapixels. Omitted fields use CampusOS defaults. Fill all the sample fields for a fully custom client identity. Remote image URLs are rejected.

## Layout and limits

The report starts with a cover and linked contents, followed by the summary, priorities, comparison, scope and two pages per finding. Each contents and priorities page holds up to three findings. Findings retain input order. Missing comparison and retest records are labeled. Up to 100 findings are supported by the schema. Test large jobs against worker memory limits before rollout. Very long individual sections can exceed the fixed-page design. Handle a layout error and route it for review instead of silently removing details. There is no arbitrary PDF ingestion, tenant database, login service or hosted endpoint in this package.

## Assets

Inter is bundled under the [SIL Open Font License](campusos_reports/OFL.txt). CampusOS artwork and branding are provided for this private project. Keep real reports, uploaded logos, client profiles and credentials out of source control.

## Universal PDF references

[Outline](Universal-Outline.pdf) covers page order and integration. [Template](Universal-Template.pdf) illustrates field locations. The placeholders are visual labels. Use the JSON examples and schema as the actual input contract.
