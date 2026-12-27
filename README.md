# How many visitors can a small Django server handle?

A Django page with 1,000 images of 1 MB each, made to put a server under load. A script measures it on every pull request.

[![CI](https://github.com/Athaher-Sayem/demo-production/actions/workflows/ci.yml/badge.svg)](https://github.com/Athaher-Sayem/demo-production/actions/workflows/ci.yml)

## How it fits together

```mermaid
flowchart TD
    W[wrk: 50 visitors at once] --> G[gunicorn: workers and threads]
    G --> D[Django home page]
    D -->|connection kept open| P[(PostgreSQL)]
    G --> I[1 MB images]
    W --> R[Requests per second]
    CI[GitHub Actions, every pull request] --> W
```

## Results

50 visitors at the same time, 10 seconds for each row, on a GitHub machine with 4 processor cores that also runs PostgreSQL and the test program. No request failed.

| gunicorn setting | Home page, new connection each time | Home page, connection kept | 1 MB image |
|---|---|---|---|
| `--workers 1` (gunicorn's default) | 93 per second | 207 per second | 1,432 per second |
| `--workers 3` | 180 | 439 | 2,937 |
| `--workers 9` | 204 | 491 | 3,172 |
| `--workers 3 --threads 4` (used now) | 205 | 476 | 4,035 |

## What I learned

- **The database connection cost more than the page.** Django opens a new one for every visit by default. Keeping it (`CONN_MAX_AGE`) more than doubled the speed.
- **More workers help only up to the number of cores.** Nine workers are hardly faster than three, but need three times the memory.
- **In real life the network is the limit, not Python.** 1,432 images of 1 MB a second need more than 11 Gbit/s. A server with a 1 Gbit/s line sends about 120. One page shows up to 60 of these images, so smaller images would help visitors more than any server setting.

The numbers differ between runs and machines. Compare rows, not single values.

## Run it

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_loadtest     # makes about 1 GB of images, --images 100 for fewer
python manage.py runserver
python manage.py test
```

To measure on Linux, install [wrk](https://github.com/wg/wrk), set the variables below, run `migrate`, `seed_loadtest` and `collectstatic`, and then `sh loadtest.sh`.

## On a server

The Dockerfile works with CapRover (`captain-definition`) or plain Docker. Settings come from the environment:

| Variable | Meaning |
|---|---|
| `DJANGO_SETTINGS_MODULE` | `demo_project.production` |
| `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` | required |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` | the database |
| `DJANGO_HTTPS=1`, `DJANGO_CSRF_TRUSTED_ORIGINS` | when the site uses HTTPS |
| `WEB_CONCURRENCY`, `WEB_THREADS` | workers and threads, 3 and 4 by default |

## Licence

[MIT](LICENSE).
