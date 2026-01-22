# Adamantium Grid - Start & Debug Manual

## 1) One command to run

From the repo root:

```powershell
.\launch_grid.ps1
```

If PowerShell blocks scripts in this session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\launch_grid.ps1
```

## 2) What success looks like

The script will print:

- `SYSTEM ONLINE: http://localhost:3000` (admin)
- `DRIVER ONLINE: http://localhost:3001`
- `CUSTOMER ONLINE: http://localhost:3002`

## 3) If it fails

Note: Depending on your Docker Desktop version, you may have either:

- `docker-compose` (v1)
- `docker compose` (v2)

Use whichever works on your machine. The `launch_grid.ps1` script supports both.

Quick checks:

```powershell
docker-compose version
docker compose version
```

If `docker compose version` prints `compose is not a docker command`, enable/install Docker Compose v2 (recommended) or install `docker-compose` v1.

### A) "Docker failed to start"

Run:

```powershell
docker ps
```

If it is empty, common causes:

- Docker Desktop is not running
- Docker Desktop cannot access WSL2 (Windows)
- Compose failed to build images

Try:

```powershell
docker-compose up -d --build
```

Or:

```powershell
docker compose up -d --build
```

Then inspect build/start errors:

```powershell
docker-compose logs --tail 200
```

Or:

```powershell
docker compose logs --tail 200
```

### B) "Containers running but localhost:3000 is unreachable"

Tail the admin logs:

```powershell
docker-compose logs -f admin-web
```

Or:

```powershell
docker compose logs -f admin-web
```

Also verify port mappings:

```powershell
docker-compose ps
```

Or:

```powershell
docker compose ps
```

And confirm nothing else is already using the port:

```powershell
netstat -ano | findstr :3000
```

If another process is using the port, stop that process (or change the compose port mapping).

### C) Driver/customer unreachable

Driver (3001):

```powershell
docker-compose logs -f driver-web
netstat -ano | findstr :3001
```

Or:

```powershell
docker compose logs -f driver-web
netstat -ano | findstr :3001
```

Customer (3002):

```powershell
docker-compose logs -f customer-web
netstat -ano | findstr :3002
```

Or:

```powershell
docker compose logs -f customer-web
netstat -ano | findstr :3002
```

## 4) Remote API reachability check (cloud backend)

Your containers build using an API base URL via the `API_BASE_URL` environment variable (see `docker-compose.yml`).

### Check basic network reachability (host + port)

Replace `<API_HOST>` with the hostname or IP of your backend:

```powershell
Test-NetConnection -ComputerName <API_HOST> -Port 8000
```

### Check HTTP reachability

Replace `<API_BASE_URL>` with your configured base (example: `http(s)://<API_HOST>:8000/api/v1`):

```powershell
curl.exe -sS -I "<API_BASE_URL>/"
```

If you cannot reach the API from your browser either, the cloud backend is down/unreachable; the local Docker stack can still start, but app screens that depend on API data will fail.

## 5) If you need to rebuild with a different API base URL

In the same PowerShell session, set the env var and rebuild:

```powershell
$env:API_BASE_URL = "<API_BASE_URL>"
docker-compose up -d --build
```

Or:

```powershell
$env:API_BASE_URL = "<API_BASE_URL>"
docker compose up -d --build
```
