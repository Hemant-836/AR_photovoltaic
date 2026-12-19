# Solar Solution Provider Website (Django)

A starter business website with:
- Home, About, Services, Products and Contact pages
- Customer enquiry form saved to the database
- Admin dashboard for managing enquiries and products
- Quotation PDFs stored as downloadable files (not written to local disk)
- Admin quick-action dashboard, approval status badges and financial summary
- Simple solar capacity/cost estimator (illustrative estimate only)

## Run locally

1. Install Python 3.10+.
2. Open a terminal in this project folder.
3. Create and activate a virtual environment:

   Windows:
   ```bash
   py -m venv venv
   venv\Scripts\activate
   ```

   macOS/Linux:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Create database tables:
   ```bash
   python manage.py migrate
   ```
6. Create an admin account:
   ```bash
   python manage.py createsuperuser
   ```
7. Start the website:
   ```bash
   python manage.py runserver
   ```

Open http://127.0.0.1:8000/ for the website and
http://127.0.0.1:8000/admin/ for the admin panel.

## Deploy to Render

The repository includes `render.yaml` and `build.sh`, so Render can build and
start the app without manual commands.

1. Push the project to GitHub/GitLab.
2. In Render, create a **Blueprint** from `render.yaml` (or, for an existing
   Web Service, set the commands below manually).
3. Build command: `bash build.sh`
4. Start command:
   `gunicorn solar_site.wsgi:application --bind 0.0.0.0:$PORT`
5. Environment variables:
   - `DATABASE_URL` – from the Render PostgreSQL database. If it is not set,
     the app falls back to local SQLite (not recommended in production).
   - `SECRET_KEY` – a long random value.
   - `DEBUG=False`
   - `PYTHON_VERSION=3.12`
   - `ALLOWED_HOSTS` – comma separated; `.onrender.com` is set by the blueprint.
     Add your custom domain here if you use one.
   - `CSRF_TRUSTED_ORIGINS` – comma separated, e.g.
     `https://your-app.onrender.com,https://www.yourdomain.com`
6. After the first deploy, create the admin account:
   `python manage.py createsuperuser` (use Render Shell).

> `build.sh` runs `collectstatic`. This is required because the site uses
> WhiteNoise with `CompressedManifestStaticFilesStorage`; without it every
> page fails with `Missing staticfiles manifest entry`.

> Quotation PDFs are generated automatically after saving a quotation and are
> served through a Django download view (no direct `/media/` URL needed).
> Files are stored in `MEDIA_ROOT/media/` locally; Render's filesystem is
> temporary, so configure S3/Cloudinary for MEDIA files if PDFs must survive
> restarts. Download links appear in the admin and on "Track Project".

## Before publishing

- Replace the sample company name, phone, email and address in `core/templates/core/base.html`.
- Add real product information and verified pricing in the admin panel.
- Configure `DEBUG=False`, a strong `SECRET_KEY`, `ALLOWED_HOSTS`, HTTPS and a production database.
- Add privacy/terms pages and spam protection to the enquiry form.
- Solar estimator values are rough examples, not a formal engineering quote. Have a qualified installer verify system sizing and costs.
