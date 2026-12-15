# Deployment Guide — OCI Ubuntu (`linux/arm64`) + Caddy / Nginx HTTPS

This guide deploys **SPR Infra Homes ERP** in production/staging mode using [`docker-compose.prod.yml`](../docker-compose.prod.yml) and [`deploy/deploy.sh`](./deploy.sh) (one-command deployment modeled on Vlexa's OCI workflow).

Recommended staging VM on Oracle Cloud:
- **Compartment:** `spr-infra-erp`
- **Shape:** `VM.Standard.A1.Flex` (`1 OCPU`, `4 GB RAM`, `50 GB` boot volume)
- **OS:** Ubuntu 24.04 / 22.04 (`aarch64`)
- **OCI VCN Security List:** Open TCP `22` (your IP), `80`, and `443`. Keep `3000`, `8000`, `5432` closed publicly.

---

## 1. One-Command Deploy from Your Mac

1. Copy the local deploy config once (gitignored):
   ```bash
   cp deploy/deploy.env.example deploy/.env.deploy
   nano deploy/.env.deploy   # Set DEPLOY_HOST, DEPLOY_KEY (or keep oracle_cloud.key in parent dir), and optional APP_DOMAIN
   ```

2. Run deploy (automatically invokes [`deploy/setup_vm.sh`](./setup_vm.sh) to check/install missing VM dependencies before syncing):
   ```bash
   ./deploy/deploy.sh
   ```
   What `deploy.sh` automates:
   - Verifies your SSH key (`chmod 400`) and connection
   - Runs `setup_vm.sh` to check & install only missing requirements (`docker`, `compose`, `make`, `rsync`, `git`, `80`/`443` firewall rules, 2 GB swap)
   - Syncs clean code via `rsync` (excluding `.git`, local `.env`, `node_modules`, `.next`, `.venv`, `__pycache__`)
   - Generates `.env` on **first deploy only** (and preserves DB credentials/sessions on future deploys)
   - Builds and starts `postgres`, `backend`, `frontend`, and `caddy` (automatic HTTPS when `APP_DOMAIN` is set, or `:80` HTTP when blank)
   - Runs `alembic upgrade head` and verifies `/api/v1/health`

---

## 2. First-Time Only: Create Your Owner Account

Since `APP_ENV=production` disables default dev passwords, create the initial Owner user once after your first deploy:

```bash
ssh -i /path/to/key.key ubuntu@<VM_PUBLIC_IP>
cd ~/apps/spr-erp
sudo docker compose -f docker-compose.prod.yml exec backend \
  python -m app.db.create_owner --name "SPR Owner" --phone "9811000001"
```

---

## 3. Switching from IP (`http://<IP>`) to Domain HTTPS Later

Point your domain's DNS **`A` record** to `<VM_PUBLIC_IP>`, set `APP_DOMAIN=erp.yourdomain.com` (and optionally `APP_WWW_DOMAIN=www.erp.yourdomain.com` to redirect `www` → apex) in `deploy/.env.deploy`, and re-run:
```bash
./deploy/deploy.sh
```
Caddy automatically provisions and renews the Let's Encrypt SSL certificate.

*(If you ever prefer host Nginx instead of the `caddy` container, see [`deploy/nginx-spr-erp.conf`](./nginx-spr-erp.conf).)*

---

## 4. Daily Backups (PostgreSQL + Uploaded Media)

Make the backup script executable on the VM and add a nightly cron job (`crontab -e`):

```bash
chmod +x ~/apps/spr-erp/deploy/backup.sh
cd ~/apps/spr-erp && ./deploy/backup.sh
```

Cron entry (2:00 AM daily):
```cron
0 2 * * * cd /home/ubuntu/apps/spr-erp && ./deploy/backup.sh >> /home/ubuntu/backups/spr-erp/backup.log 2>&1
```
