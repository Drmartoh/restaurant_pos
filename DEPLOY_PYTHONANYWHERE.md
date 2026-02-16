# Deploy Restaurant POS on PythonAnywhere

Follow these steps to get the app running on PythonAnywhere. Replace `YOUR_USERNAME` with your PythonAnywhere username (e.g. `shoppos`).

---

## 1. Get your code on PythonAnywhere

### Option A: Clone from GitHub (recommended)

1. Open a **Bash** console on PythonAnywhere (Dashboard → **Consoles** → **$ Bash**).
2. Create a folder and clone the repo:

   ```bash
   mkdir -p ~/django_projects
   cd ~/django_projects
   git clone https://github.com/Drmartoh/restaurant_pos.git
   cd restaurant_pos
   ```

   If you already cloned and just want to update:

   ```bash
   cd ~/django_projects/restaurant_pos
   git pull origin main
   ```

### Option B: Upload / extract a zip

If you don’t use Git, upload your project as a zip and extract it under your home directory (e.g. `~/django_projects/restaurant_pos`).

---

## 2. Create and use a virtualenv

In the same Bash console:

```bash
cd ~/django_projects/restaurant_pos
python3.10 -m venv venv
source venv/bin/activate
```

(Use `python3.10` or whatever Python version your account has; check **Dashboard → Account → Python version**.)

Install dependencies:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

If you get errors, try:

```bash
pip install Django django-environ django-htmx Pillow
```

---

## 3. Create and edit the `.env` file

Create a `.env` file in the project root (same folder as `manage.py`):

```bash
cd ~/django_projects/restaurant_pos
nano .env
```

Paste the following and **edit**:

- Replace `YOUR_USERNAME` with your PythonAnywhere username (e.g. `shoppos`).
- Replace `your-secret-key-here` with a long random string (e.g. from https://djecrety.ir/ or any password generator).

```env
DEBUG=False
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=YOUR_USERNAME.pythonanywhere.com
```

Save and exit (in nano: `Ctrl+O`, Enter, then `Ctrl+X`).

**Optional:** To use PostgreSQL instead of SQLite, add:

```env
DATABASE_URL=postgres://user:password@host/dbname
```

(You’d need a PostgreSQL database from PythonAnywhere Databases or an external service.)

---

## 4. Run migrations and create admin user

Still in the same console, with the virtualenv active:

```bash
cd ~/django_projects/restaurant_pos
source venv/bin/activate
python manage.py migrate
python manage.py createsuperuser
```

Enter username, email (optional), and password for the first Admin user.

Optional: collect static files (needed for the Web app to serve CSS/JS correctly):

```bash
python manage.py collectstatic --noinput
```

---

## 5. Create a Web app and point it to your project

1. Go to the **Web** tab on PythonAnywhere.
2. Click **Add a new web app** (or use an existing one).
3. Choose **Manual configuration** (not “Django” wizard).
4. Choose **Python 3.10** (or the version you used for the venv).
5. Click **Next** until the app is created.

---

## 6. Set the virtualenv in the Web tab

1. In the **Web** tab, find the **Virtualenv** section.
2. Enter the path to your venv:

   ```
   /home/YOUR_USERNAME/django_projects/restaurant_pos/venv
   ```

   (Replace `YOUR_USERNAME` with your username.)

3. Click the check mark to save. The green text should show that the virtualenv has been activated.

---

## 7. Edit the WSGI file

1. In the **Web** tab, open **Code** → **WSGI configuration file** (e.g. `/var/www/YOUR_USERNAME_pythonanywhere_com_wsgi.py`).
2. **Delete everything** in that file and replace with:

```python
import os
import sys

# Project root = folder that contains the pos package (where manage.py lives)
path = '/home/YOUR_USERNAME/django_projects/restaurant_pos'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'pos.settings'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

3. Replace **both** occurrences of `YOUR_USERNAME` with your real username.
4. Save the file.

---

## 8. Static files (CSS / JS)

1. In the **Web** tab, scroll to **Static files**.
2. Add a **URL**: `/static/`
3. **Directory**: `/home/YOUR_USERNAME/django_projects/restaurant_pos/staticfiles`
   (This is where `collectstatic` put the files.)
4. Save.

If you use Tailwind from CDN (as in this project’s base template), the app may work without extra static files, but adding `/static/` → `staticfiles` is recommended.

---

## 9. Media files (uploads: logo, favicon, product images)

1. In the **Web** tab, under **Static files**, add another mapping:
2. **URL**: `/media/`
3. **Directory**: `/home/YOUR_USERNAME/django_projects/restaurant_pos/media`
4. Save.

Create the folder if it doesn’t exist:

```bash
mkdir -p ~/django_projects/restaurant_pos/media
```

---

## 10. Reload the web app

In the **Web** tab, click the green **Reload** button for your domain.

---

## 11. Test the site

Open:

**https://YOUR_USERNAME.pythonanywhere.com/**

You should be redirected to the login page. Log in with the superuser you created. If you see “DisallowedHost”, add your domain to `ALLOWED_HOSTS` in `.env` and reload again.

---

## Quick checklist

- [ ] Code on PythonAnywhere (clone or upload)
- [ ] Virtualenv created and activated; `pip install -r requirements.txt`
- [ ] `.env` with `SECRET_KEY`, `ALLOWED_HOSTS=YOUR_USERNAME.pythonanywhere.com`, `DEBUG=False`
- [ ] `python manage.py migrate`
- [ ] `python manage.py createsuperuser`
- [ ] `python manage.py collectstatic --noinput` (optional but recommended)
- [ ] Web app: Manual config, Python 3.10
- [ ] Virtualenv path set in Web tab
- [ ] WSGI file points to project path and `pos.settings`
- [ ] Static files: `/static/` → `staticfiles`
- [ ] Media files: `/media/` → `media`
- [ ] Reload web app

---

## Troubleshooting

| Problem | What to do |
|--------|------------|
| **500 error** | Check **Web** tab → **Error log**; fix the error (often missing env, wrong path, or missing package). |
| **ModuleNotFoundError: django** | Virtualenv not set or wrong; re-enter path in Web → Virtualenv and reload. |
| **DisallowedHost** | Add `YOUR_USERNAME.pythonanywhere.com` to `ALLOWED_HOSTS` in `.env`, then reload. |
| **No such file: .env** | Create `.env` in project root (same folder as `manage.py`) with the variables above. |
| **Static/CSS not loading** | Run `collectstatic`, add `/static/` → `staticfiles` in Web tab, reload. |
| **Uploads (logo/favicon) 404** | Add `/media/` → `media` in Web tab; ensure `media` folder exists. |

After any change to code or `.env`, click **Reload** in the Web tab.
