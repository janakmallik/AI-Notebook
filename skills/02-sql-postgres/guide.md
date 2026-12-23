The `psql` prompt is running **inside the Docker container**, not in your WSL shell. So `/home/janak/AI-Notebook/...` doesn't exist *inside the container* — the container's filesystem is separate. That's why "No such file or directory."

Two ways to fix, pick one:

**Option A — pipe from WSL shell (easiest):**
Exit `psql` (`\q`), then run from your WSL prompt:
```bash
docker exec -i ai-notebook-pg psql -U postgres -d ainotebook < ~/AI-Notebook/skills/02-sql-postgres/01a_sql_basics.sql
```
The `<` is done by *your* shell (WSL), which *can* see the file, and its contents get fed into `psql` inside the container.

**Option B — mount the folder into the container** (only needed if you want `\i` to work inside `psql`):
```bash
docker rm -f ai-notebook-pg
docker run -d --name ai-notebook-pg \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=ainotebook \
  -p 5432:5432 \
  -v ~/AI-Notebook/skills/02-sql-postgres:/sql \
  postgres:16
```
Then inside `psql`: `\i /sql/01a_sql_basics.sql`. Re-running this drops your existing container (fine — no data worth keeping yet).

Do **Option A** now — no container rebuild needed. `\q` to exit, then the `docker exec -i ... < ...` command. Tell me what it outputs.

---

