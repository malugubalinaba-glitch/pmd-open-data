# PMD Open Data

PMD Open Data is a Tanzania-first research commons for students, researchers, and developers to discover, preview, save, cite, and download datasets. Visitors can browse published data; researchers can bookmark it; contributors submit CSVs or original-publisher links; reviewers approve or request changes.

## Architecture and layout

The backend is a Django project under `backend/` with a PostgreSQL-ready data model and session-authenticated DRF API. The frontend is a React/TypeScript/Vite app under `frontend/`, using a Vite `/api/` proxy so Django session cookies and CSRF remain same-origin during local development. API contract: [docs/openapi.yaml](docs/openapi.yaml).

The catalog model separates stable `Dataset` records from immutable, citable `DatasetVersion` records. Versions carry metadata, column definitions, bounded previews, a hosted CSV or external URL, review audit fields, and publication status. `DownloadEvent` counts only successful hosted CSV responses. Trending uses seven local calendar days in `Africa/Dar_es_Salaam`, with deterministic count/id ordering.

## Fedora local setup

```bash
sudo dnf install python3 python3-devel postgresql postgresql-server
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
createdb pmd_open_data                 # or use the PostgreSQL settings in .env
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver 8001
```

The database starts empty and is ready for real accounts and dataset submissions. Create an administrator with `.venv/bin/python manage.py createsuperuser`; demo data is not loaded automatically.

`DATABASE_URL` selects PostgreSQL; if omitted, local development falls back to `db.sqlite3`. `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `MEDIA_ROOT`, and `MAX_UPLOAD_MB` are supported. Uploaded files are kept in `media/` and are ignored by Git. For a real deployment set `DJANGO_DEBUG=0`, a strong secret, allowed hosts, secure proxy settings, and PostgreSQL credentials.

Create an admin with `.venv/bin/python manage.py createsuperuser`; manage users, roles, topics, regions, datasets, versions, and events at `/admin/`. Roles are researcher (default), contributor, and reviewer. Staff users have admin-level API review access.

## API examples

```bash
curl -c cookies.txt http://localhost:8001/api/v1/auth/me/
curl 'http://localhost:8001/api/v1/datasets/?topic=fishing&region=mwanza&q=Victoria'
curl http://localhost:8001/api/v1/datasets/lake-victoria-fish-landings/versions/1/preview/
curl -OJ http://localhost:8001/api/v1/datasets/lake-victoria-fish-landings/versions/1/download/
```

Unsafe session requests require the `csrftoken` cookie and matching `X-CSRFToken` header. Registration and login create a Django session. Error responses use `{ "error": { "code": "...", "message": "..." } }`; catalog responses use `count`, `page`, `page_size`, and `results`. The version endpoint is the citation target; old published versions remain available. A hosted download returns CSV and records activity, while an external catalog entry returns its `external_url` without counting a hosted download.

## Demo data and verification

For local development only, the optional `seed_demo` command can create fictional starter records; do not run it for a fresh or production catalog. Run tests with:

```bash
.venv/bin/python manage.py test catalog
```

The test suite covers combined filters, per-user saves, hosted download/trending behavior, unpublished-file protection, older published versions, CSV submission, and review permissions. The primary smoke query is `topic=fishing&region=mwanza&q=Victoria`; it returns the Lake Victoria fish landings record after seeding.

## Repository layout

```text
backend/config/       Django settings, URLs, WSGI
backend/catalog/      models, API, admin, seed command, tests
docs/openapi.yaml     frontend contract
frontend/             React/TypeScript researcher experience
```

## Frontend experience

The signed-in researcher journey starts with trending hosted-download signals, then topic browsing, then a searchable catalog. Filters are reflected in the URL, so a query such as `?topic=fishing&region=mwanza&q=Victoria` survives a detail-page return and is shareable. The dataset page keeps the selected version in view for preview, citation, and download. Tables scroll inside their panel on narrow screens.

Run the frontend in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Set `VITE_API_BASE_URL` only when the API is not served through the default Vite proxy; for example, create `frontend/.env.local` with `VITE_API_BASE_URL=/api/v1`. The production build is `npm run build`, and the lightweight UI contract checks are `npm test`.

### Design research

Before implementation I reviewed [Dribbble's data dashboard search](https://dribbble.com/search/data-dashboard-ui), [data UI search](https://dribbble.com/search/data%20ui), and [dataset UI search](https://dribbble.com/search/dataset-ui). These are inspiration references only; PMD uses original layout, CSS, and no downloaded Dribbble assets.

Three decisions came from that review:

1. Keep a metric-first reading order: trending is the first signed-in content, with the reporting period and an honest empty state visible.
2. Treat filters and topics as navigation, not decoration: topic chips are selectable, filters are compact, and their state is stored in the URL.
3. Keep wide data usable: preview tables live in a horizontally scrollable panel, with units directly under column names and download/citation actions adjacent to the selected version.

The interface uses a restrained navy, teal, and paper palette, a strong Manrope display face, and no third-party imagery. The layouts are designed for 360px Android screens, 768px tablets, and 1440px laptops. Design previews are included here: [desktop dashboard](docs/screenshots/dashboard-desktop.svg) and [mobile dataset page](docs/screenshots/dataset-mobile.svg). The live UI is the source of truth.

## Implemented versus future plans

Implemented now: session login/registration/logout, required profile registration with nationality and a complete country/calling-code selector, country-aware international phone normalization, username-or-email login, private account editing with email verification requests, researcher bookmarks, notifications, viewed/downloaded history, password and notification settings, trending hosted CSV downloads, topic and region filters, URL-persisted catalog search, exact version preview/citation/download, external publisher links, contributor CSV/link submissions, reviewer queue and decisions, responsive table handling, and Django admin role/topic/region management.

### Account and signed-in dashboard previews

Registration is ordered for fast completion, defaults to Tanzania (+255), and keeps each password visibility toggle independent. The signed-in workspace uses a persistent desktop sidebar and a keyboard-dismissible mobile drawer.

![Registration page](docs/screenshots/registration-desktop.svg)

![Signed-in dashboard](docs/screenshots/signed-in-dashboard.svg)

The backend tests cover registration fields and duplicate handling, mismatched passwords, Tanzania and already-international phone numbers, email login, password hashing, and account isolation for profile, notifications, history, and bookmarks. Run them with `.venv/bin/python manage.py test catalog`; run the frontend checks with `cd frontend && npm test && npm run build`.

Future plans: richer citation export formats (BibTeX/RIS), saved searches, server-side notification emails, richer per-column validation feedback, production object storage, and a dedicated analytics history view.

