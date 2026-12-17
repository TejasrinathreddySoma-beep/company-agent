# Running with Docker Compose

```text
  browser  ->  localhost:8501
                    |
              +-----v-----+   HTTP   +-----------+   SQL   +------------+
              |    app    | -------> |    mcp    | ------> |  postgres  |
              | Streamlit |          | MCP server|         |     16     |
              +-----+-----+          +-----------+         +------------+
                    |
                    v
            Ollama on your machine (port 11434)
```

## Requirements

- Docker Desktop, running
- [Ollama](https://ollama.com) running on your machine, with `ollama pull llama3.1:8b`

## Start

```powershell
copy .env.example .env      # skip this if you already have a .env
docker compose up --build
```

Open http://localhost:8501. The first build takes a while, and the first question and first
voice recording download their models (cached in a volume after that).

The database tables and the 15 sample employees are created automatically.

## Everyday commands

| Task | Command |
|---|---|
| Start in the background | `docker compose up -d` |
| Check the three services | `docker compose ps` |
| Follow the logs | `docker compose logs -f` |
| Rebuild after a code change | `docker compose up --build` |
| Stop, keep the data | `docker compose down` |
| Stop, delete the data | `docker compose down -v` |

## Configuration

All settings come from `.env`; see `.env.example`. Compose builds its own `DATABASE_URL`, so a
`localhost` URL in your `.env` does not interfere. Changing `POSTGRES_PASSWORD` after the first
start needs `docker compose down -v`, because PostgreSQL sets the password when the volume is created.

## Notes

- Only the app is exposed, and only on `127.0.0.1`. PostgreSQL and the MCP server are internal.
- Ollama runs on the host so it can use your hardware and the models you already have.
- The Gmail and Calendar page is disabled in Docker, because it needs Google credentials from your machine.
- If port 8501 is taken, set `APP_PORT=8502` in `.env`.
