# Local PostgreSQL operations

The development configuration in `docker-compose.yml` starts PostgreSQL 17 on `127.0.0.1:55432` with the named volume `clinicops_pgdata`. Its default credentials are development-only. `CLINICOPS_DATABASE_URL` can point the application and Alembic at a separately provisioned compatible local PostgreSQL database. The application uses the same URL in `postgresql://...` form; Alembic adapts it to the Python driver.

```bash
docker compose up -d postgres
.venv/bin/alembic upgrade head
.venv/bin/uvicorn clinicops.api:app --host 127.0.0.1 --port 8000
```

The migration creates synthetic datasets, sessions and appointments. Dataset creation is transactional and serialized across concurrent requests; the identity combines normalized configuration and generator version. GET endpoints do not mutate the database. The application does not offer a deletion endpoint. `CLINICOPS_MAX_DATASETS` is configurable and defaults to 20; when reached, existing datasets remain usable and a new dataset returns 409.

## Non-destructive recovery example

With the default local user and database, the following example dumps synthetic data outside the repository and restores it to a **new** database. Adjust credentials for a customized local setup. Confirm the target name does not already exist; `createdb` fails if it does. This procedure does not modify the original database.

```bash
docker compose exec -T postgres pg_dump -U clinicops --no-owner --no-privileges clinicops > /tmp/clinicops-synthetic-backup.sql
docker compose exec -T postgres createdb -U clinicops clinicops_recovered
docker compose exec -T postgres psql -U clinicops -d clinicops_recovered -v ON_ERROR_STOP=1 < /tmp/clinicops-synthetic-backup.sql
```

The initial migration intentionally disables destructive downgrade. To return to the previous application architecture, use the earlier committed code and its existing local synthetic exports; preserve PostgreSQL and the backup until the owner explicitly decides otherwise. No startup, migration or test command removes an existing volume. Real healthcare data needs a separately designed, authorized backup and security process.

The test suite starts a disposable PostgreSQL container with a dynamically assigned localhost port and its own temporary storage; it creates and restores to another database only inside that container. The container is removed after tests, without accessing the development volume.
