\# HRAssistant — Deployment Runbook (Form Trigger Only)



\## Purpose



Single-form submission in n8n writes CVs to `/data/cvs`, processes them, and publishes outputs to `/data/output`, served read‑only at `http://<VM-IP>/files/`.



\## Repository Contents



\* `docker-compose.yml` (n8n + Postgres + Caddy)

\* `Caddyfile` (serves `/files/\*` from `./data/output`)

\* `.env.template` (copy to `.env` and fill)

\* `workflow\_export.json` (n8n workflow: Form Trigger → Save → Processing → Exports)

\* `tests/` (sample CVs)



\## Prerequisites



\* Docker and Docker Compose installed

\* VM reachable on LAN (or a DNS entry later)

\* Open ports: \*\*5678\*\* (n8n UI + Form Trigger) and \*\*80\*\* (file downloads via Caddy)



---



\## 1) Environment File (`.env`)



Copy `.env.template` to `.env` and fill values. Minimal example for a LAN VM:



```env

\# n8n public URLs

N8N\_HOST=192.168.1.118

N8N\_PROTOCOL=http

WEBHOOK\_URL=http://192.168.1.118:5678

PUBLIC\_BASE\_URL=http://192.168.1.118



\# n8n UI security

N8N\_BASIC\_AUTH\_ACTIVE=true

N8N\_USER=admin

N8N\_PASS=change\_me\_strong

\# For HTTP-by-IP during LAN demo; set true when behind HTTPS

N8N\_SECURE\_COOKIE=false



\# Executions \& logs

EXECUTIONS\_DATA\_SAVE\_ON\_SUCCESS=none

EXECUTIONS\_DATA\_SAVE\_ON\_ERROR=all

N8N\_LOG\_LEVEL=info

N8N\_DIAGNOSTICS\_ENABLED=false

N8N\_PAYLOAD\_SIZE\_MAX=20mb



\# Timezone

GENERIC\_TIMEZONE=Europe/Lisbon



\# Postgres

POSTGRES\_PASSWORD=change\_me\_pg

```



\*\*Notes\*\*



\* Set `N8N\_SECURE\_COOKIE=true` only when you put n8n behind HTTPS.

\* `PUBLIC\_BASE\_URL` must match the host serving `/files` (Caddy on port 80 by default).



---



\## 2) Start Services



From the repository root:



```bash

docker compose up -d

docker compose ps

```



---



\## 3) Import and Activate the Workflow



1\. Open `http://<VM-IP>:5678` (basic auth with `N8N\_USER` / `N8N\_PASS`).

2\. Import `workflow\_export.json`.

3\. Open the \*\*Form Trigger\*\* node → copy the \*\*Production URL\*\*.

4\. Toggle the workflow \*\*Active (ON)\*\*.



---



\## 4) Quick Validation (2 Minutes)



1\. Open the Form URL and upload `tests/short.pdf`.

2\. Confirm files on disk:



&nbsp;  ```bash

&nbsp;  docker exec -it n8n sh -lc 'ls -la /data/cvs | head'

&nbsp;  docker exec -it n8n sh -lc 'ls -la /data/output | head'

&nbsp;  ```

3\. Check public files listing:



&nbsp;  \* `http://<VM-IP>/files/`

&nbsp;  \* `http://<VM-IP>/files/report/`

4\. In n8n → \*\*Executions\*\*, status should be \*\*Success\*\* (temporarily set `EXECUTIONS\_DATA\_SAVE\_ON\_SUCCESS=all` if needed).



---



\## 5) Share with Recruiters



\* Provide the \*\*Form Trigger Production URL\*\* for uploads.

\* Provide file browsing/download URLs:



&nbsp; \* Listing: `http://<VM-IP>/files/`

&nbsp; \* Reports: `http://<VM-IP>/files/report/`



---



\## 6) Optional Basic Auth on `/files`



Generate a bcrypt hash and enable auth in `Caddyfile`:



```bash

docker run --rm caddy caddy hash-password --plaintext "ChangeMe!"

```



In `Caddyfile`:



```caddyfile

:80 {

&nbsp;   encode gzip



&nbsp;   @files path /files/\*

&nbsp;   basicauth @files {

&nbsp;       recruiter JDJhJDEwJH...<BCRYPT\_HASH>...

&nbsp;   }



&nbsp;   handle\_path /files/\* {

&nbsp;       root \* /srv/output

&nbsp;       file\_server browse

&nbsp;   }

}

```



Restart Caddy:



```bash

docker compose restart caddy

```



---



\## 7) Operations \& Hardening



\* After UAT, set `EXECUTIONS\_DATA\_SAVE\_ON\_SUCCESS=none`.

\* Reduce logs when stable: `N8N\_LOG\_LEVEL=warn`.

\* Pin image tags when freezing a release (avoid `latest`).

\* Housekeeping: rotate/purge `./data/output` and `./postgres` regularly.

\* Consider an \*\*On Error\*\* workflow that logs to `/data/logs/errors\_YYYYMMDD.jsonl` and optionally sends a mail/Slack.



---



\## 8) Backup \& Restore



Database dump from host:



```bash

mkdir -p backups

docker exec -t postgres pg\_dump -U n8n -d n8n > backups/pg\_$(date +%F).sql

```



Workflow export: from n8n UI → \*\*Export\*\* and commit the JSON to the repo.



---



\## 9) Troubleshooting



\* \*\*Form shows secure cookie warning:\*\* running n8n over HTTP by IP; keep `N8N\_SECURE\_COOKIE=false` for LAN demo or move to HTTPS later.

\* \*\*/files 404:\*\* ensure Caddy is up, volume `./data/output:/srv/output:ro` is mounted, and use `http://<VM-IP>/files/` (port 80).

\* \*\*Extraction errors:\*\* verify extraction nodes read binary property `CV`; avoid re-reading from disk unless required.

\* \*\*Large uploads rejected:\*\* increase `N8N\_PAYLOAD\_SIZE\_MAX` in `.env` (and keep guards in the workflow).



---



\## 10) Cutover to Public DNS or HTTPS (Later)



\* Point DNS to the VM and set `PUBLIC\_BASE\_URL` to the DNS URL.

\* Put Caddy or another reverse proxy with TLS in front of n8n; switch `N8N\_PROTOCOL=https` and `N8N\_SECURE\_COOKIE=true`.

\* Optionally stop exposing port 5678 publicly and proxy only the Form and required endpoints.



---



\*\*Hand-off complete.\*\* This repo plus the `.env` file is sufficient to boot on a fresh VM, accept form uploads, and serve outputs under `/files/`.



