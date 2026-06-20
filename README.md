# Lumina — Simple Library Management System

A beginner-friendly Django 5 project for managing a small library:
books, categories, members borrowing books, and a dashboard with totals.

Built with:
- **Django 5** (function-based views, Django Forms, built-in auth)
- **SQLite** (the default database, no setup needed)
- **Tailwind CSS** (loaded via CDN — no Node.js or build step required)
- **Chart.js** (loaded via CDN, used only for the dashboard charts)
- **Vanilla HTML/JS** (no frameworks, no AJAX, no API)

---

## 1. Project structure

```
librarysystem/        ← Django project settings (the "control room")
    settings.py
    urls.py            ← includes library.urls
    wsgi.py

library/               ← our one app, with all the library logic
    models.py           ← Category, Book, Borrowing
    forms.py            ← ModelForms for each model
    views.py             ← function-based views (login, dashboard, CRUD)
    urls.py             ← all app routes
    admin.py            ← registers models with /admin/

templates/library/     ← all HTML templates
    base.html           ← sidebar layout, shared by every page
    login.html
    dashboard.html
    category_list.html / category_form.html / category_confirm_delete.html
    book_list.html / book_form.html / book_confirm_delete.html
    borrowing_list.html / borrowing_form.html

static/
    css/custom.css      ← a couple of small extra styles
    js/                 ← (kept empty — no custom JS needed for this app)

locale/                 ← translation files (English / French / Malagasy)
    fr/LC_MESSAGES/django.po / django.mo
    mg/LC_MESSAGES/django.po / django.mo

media/                  ← uploaded images (book covers, category images)
                          created automatically the first time someone
                          uploads an image; not included in this zip

manage.py
requirements.txt
Procfile               ← used by Render/Railway to run the app
runtime.txt            ← tells the host which Python version to use
```

---

## 2. Running it locally

```bash
# 1. Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create the database tables
python manage.py migrate

# 4. Create an admin user (you'll use this to log in)
python manage.py createsuperuser

# 5. Run the development server
python manage.py runserver
```

Now open **http://127.0.0.1:8000/** in your browser.
You'll be sent to the login page — log in with the superuser you just created.

The Django admin site is also available at **http://127.0.0.1:8000/admin/**
if you ever want to edit data directly.

---

## 3. How the app is organized (for learning)

- **`models.py`** — defines the 3 database tables: `Category`, `Book`,
  `Borrowing`. Each `Book` belongs to a `Category` (ForeignKey). Each
  `Borrowing` belongs to a `Book`.

- **`forms.py`** — one `ModelForm` per model. ModelForms automatically
  build a form from a model's fields, and `form.is_valid()` /
  `form.save()` handle validation and saving for us.

- **`views.py`** — every page is a plain Python **function**, e.g.:

  ```python
  @login_required
  def book_list(request):
      books = Book.objects.all()
      return render(request, 'library/book_list.html', {'books': books})
  ```

  Create/Edit views all follow the same pattern:
  1. If the form was submitted (`request.method == 'POST'`), validate
     and save it.
  2. Otherwise, just show an empty (or pre-filled) form.

- **`urls.py`** (inside `library/`) — maps URLs like `/books/` or
  `/books/add/` to the view functions above.

- **Templates** — every page `{% extends 'library/base.html' %}`, which
  contains the sidebar and top bar. Pages only need to fill in the
  `{% block content %}` part.

- **Authentication** — we use Django's *built-in* `LoginView` and
  `LogoutView`. We didn't write our own login logic; we just pointed
  Django at our own template (`login.html`) and protected every page
  with the `@login_required` decorator.

---

## 4. Multi-language support (English / Français / Malagasy)

The app supports 3 languages out of the box using **Django's built-in
i18n system** — no extra packages needed.

A small language dropdown is shown in the sidebar (and on the login
page). Picking a language posts to Django's built-in `/i18n/setlang/`
view, which remembers your choice in the session/cookie for the rest of
your visit.

### How it works (for learning)

- **`settings.py`** — `LocaleMiddleware` is added to `MIDDLEWARE`, and
  `LANGUAGES` lists the 3 languages we support. Django doesn't ship a
  built-in translation for Malagasy, so we declare it ourselves.
- **Templates** — every piece of text is wrapped in `{% trans "..." %}`
  (or `{% blocktrans %}` for text with a variable inside), e.g.:
  ```html
  {% load i18n %}
  <h1>{% trans "Dashboard" %}</h1>
  ```
- **Python code** (`views.py`, `forms.py`, `models.py`) — text is
  wrapped with `gettext` / `gettext_lazy`, e.g.:
  ```python
  from django.utils.translation import gettext as _
  messages.success(request, _('Book added successfully.'))
  ```
- **`locale/`** — this folder holds the actual translations:
  ```
  locale/
      fr/LC_MESSAGES/django.po   ← French translations (editable text file)
      fr/LC_MESSAGES/django.mo   ← compiled version Django actually reads
      mg/LC_MESSAGES/django.po   ← Malagasy translations
      mg/LC_MESSAGES/django.mo
  ```
  (English needs no `.po` file — it's just the original text written
  directly in the code/templates.)

### Adding or fixing a translation

1. Open `locale/fr/LC_MESSAGES/django.po` (or `locale/mg/...`) in any
   text editor.
2. Find the `msgid "..."` line (the original English text) and edit
   the `msgstr "..."` line right below it (the translation).
3. Re-compile the translations so Django picks up your changes:
   ```bash
   python manage.py compilemessages
   ```
4. Restart the server.

### Adding a brand new piece of text

1. Wrap it in `{% trans "..." %}` in templates, or `_('...')` in Python
   (don't forget `{% load i18n %}` at the top of the template, or
   `from django.utils.translation import gettext as _` in Python).
2. Regenerate the translation files so Django finds the new text:
   ```bash
   python manage.py makemessages -l fr
   python manage.py makemessages -l mg
   ```
3. Fill in the new `msgstr "..."` lines in both `.po` files.
4. Compile again:
   ```bash
   python manage.py compilemessages
   ```

> **Note:** `makemessages` and `compilemessages` require the `gettext`
> system tool. On Ubuntu/Debian: `sudo apt install gettext`. On
> deployment hosts like Render/Railway you generally don't need this —
> just commit the already-compiled `.mo` files (they're small binary
> files) along with your code, since they're already built.

---

## 5. Book covers and category images

Both `Book` and `Category` have an optional image field (`cover` and
`image`). They use Django's `ImageField`, which needs the **Pillow**
library (already in `requirements.txt`) to process images.

### How it works (for learning)

- **`models.py`** — `ImageField(upload_to='books/', blank=True, null=True)`.
  `upload_to` is the sub-folder inside `media/` where files get saved.
  `blank=True, null=True` makes the image **optional**.
- **`settings.py`** — `MEDIA_URL` and `MEDIA_ROOT` tell Django where
  uploaded files live on disk, and what URL prefix serves them
  (`/media/...`).
- **`urls.py`** (project-level) — while `DEBUG=True`, Django itself
  serves files from `MEDIA_ROOT` so `<img src="...">` tags work without
  any extra setup.
- **Forms/templates** — any `<form>` with a file input **must** include
  `enctype="multipart/form-data"`, and the view must pass
  `request.FILES` to the form (in addition to `request.POST`):
  ```python
  form = BookForm(request.POST, request.FILES, instance=book)
  ```
  If you forget either of these two things, the file silently never
  gets uploaded.

### In production
Like SQLite, locally-stored uploaded files are **not safe on most free
hosts** (Render/Railway wipe the filesystem on redeploy). For a real
production app, you'd store uploads in something like Amazon S3 or
Cloudinary instead. For a class project / demo, local storage is fine.

---

## 6. Demo / test credentials on the login page

Since other people (a teacher, classmates, reviewers) need to test the
app without asking you for a password, the login page shows a small
box with a working username and password.

These come from two environment variables, with safe defaults if you
don't set them:

| Variable        | Default       |
|------------------|---------------|
| `DEMO_USERNAME`  | `admin`       |
| `DEMO_PASSWORD`  | `admin12345`  |

**Important:** this box only *displays* text — it does not create the
user account for you. You still need to create that account yourself
with `createsuperuser` (locally) using the **same** username/password,
so what's shown on the screen actually works:

```bash
python manage.py createsuperuser
# when asked for a username, type: admin
# when asked for a password, type: admin12345
```

If you ever deploy this for real users (not just a demo/class project),
remove the credentials box from `templates/library/login.html` — it's
only meant for testing.

---

## 7. Dark mode

A sun/moon button in the sidebar (and on the login page) switches
between light and dark themes. The very first time someone visits, the
theme follows their **operating system** preference; after that, their
choice is remembered.

### How it works (for learning)

- Tailwind's CDN build supports dark mode through a `dark:` class
  prefix, e.g. `class="bg-white dark:bg-gray-800"`. We configured
  `darkMode: 'class'` so it's controlled by adding/removing a `dark`
  class on `<html>`, rather than only following the OS automatically.
- A tiny script at the very top of `<head>` (in `base.html`) runs
  *before* the page is drawn, so there's no flash of the wrong theme:
  ```js
  if (localStorage.getItem('theme') === 'dark' ||
      (!localStorage.getItem('theme') &&
       window.matchMedia('(prefers-color-scheme: dark)').matches)) {
      document.documentElement.classList.add('dark');
  }
  ```
- The toggle button just flips the `dark` class and saves the choice:
  ```js
  document.documentElement.classList.toggle('dark');
  localStorage.setItem('theme', ...);
  ```
- This is plain vanilla JavaScript — no library, no build step.

---

## 8. Dashboard charts

The dashboard shows 3 charts, drawn with **Chart.js** (loaded from a
CDN, just like Tailwind):

1. **Books per Category** — a bar chart.
2. **Borrowings - Last 7 Days** — a line chart showing daily activity.
3. **Top 5 Most Borrowed Books** — a horizontal bar chart (only shown
   once at least one borrowing has been recorded).

### How it works (for learning)

All the numbers are calculated in plain Python/Django, **on the
server**, inside the `dashboard` view in `views.py`:

```python
categories_qs = Category.objects.annotate(book_count=Count('books'))
category_labels = [c.name for c in categories_qs]
category_counts = [c.book_count for c in categories_qs]
```

These Python lists are converted to JSON with `json.dumps(...)` and
passed to the template, where a small `<script>` block reads them as
normal JavaScript arrays and hands them to Chart.js:

```html
<script>
new Chart(document.getElementById('categoryChart'), {
    type: 'bar',
    data: {
        labels: {{ category_labels|safe }},
        datasets: [{ data: {{ category_counts|safe }} }]
    }
});
</script>
```

There's no AJAX and no API endpoint here — the chart data is simply
embedded directly into the HTML page when Django renders it, and
Chart.js draws it once the page loads.

---

## 9. Deploying for free on Render or Railway

This project is ready to deploy as-is. Both Render and Railway can build
it automatically once you push it to GitHub.

### Environment variables to set on the host
| Variable        | Value                                   |
|------------------|------------------------------------------|
| `SECRET_KEY`     | any long random string                   |
| `DEBUG`          | `False`                                   |
| `DEMO_USERNAME`  | (optional) username shown on login page  |
| `DEMO_PASSWORD`  | (optional) password shown on login page  |

### Render
1. Push this project to a GitHub repository.
2. Create a new **Web Service** on Render, connect your repo.
3. Build command: `pip install -r requirements.txt && python manage.py migrate`
4. Start command: `gunicorn librarysystem.wsgi`
5. Add the environment variables above.

### Railway
1. Push this project to a GitHub repository.
2. Create a new project on Railway, deploy from your repo.
3. Railway auto-detects the `Procfile`. It will run `migrate` and then
   start `gunicorn` automatically.
4. Add the environment variables above.

### Important note about SQLite in production
SQLite is great for *learning* and for small/low-traffic apps, but most
free hosts (Render, Railway) use an **ephemeral filesystem** — meaning
your `db.sqlite3` file can be wiped whenever the app restarts or
redeploys. For a real class project demo this is fine. If you later want
your data to persist permanently, swap to a hosted PostgreSQL database
(Render and Railway both offer a free Postgres add-on) and update the
`DATABASES` setting in `settings.py`.

After your first deploy, create an admin user on the live site by
running this once (Render: "Shell" tab, Railway: "Run a command"):

```bash
python manage.py createsuperuser
```

---

## 10. Quick feature checklist

- [x] Login / Logout (Django built-in auth)
- [x] Demo credentials visible on the login page (for testers)
- [x] Categories: Create, List, Edit, Delete (with optional image)
- [x] Books: Create, List, Edit, Delete (with optional cover image)
- [x] Borrowing: Create, List
- [x] Dashboard with totals (books, categories, borrowings)
- [x] Dashboard charts: books per category, borrowings over time, top books
- [x] Dark mode (toggle button + automatic OS detection)
- [x] Tailwind CSS styling, responsive sidebar layout
- [x] Multi-language UI: English, Français, Malagasy
- [x] Simple, well-commented, beginner-friendly code
