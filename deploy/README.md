# Deployment Guide — OCI Ubuntu (`linux/arm64`) + Nginx HTTPS

This guide deploys **SPR Infra Homes ERP** in production/staging mode using [`docker-compose.prod.yml`](../docker-compose.prod.yml), host **Nginx**, and **Let's Encrypt** SSL.

Recommended staging VM on Oracle Cloud:
- **Compartment:** `spr-infra-erp` (separate from other workloads)
- **Shape:** `VM.Standard.A1.Flex` (`1 OCPU`, `4 GB RAM`, `50 GB` boot volume)
- **OS:** Ubuntu 24.04 / 22.04 (`aarch64`)
- **OCI VCN Security List:** Open TCP `22` (your IP), `80`, and `443`. Keep `3000`, `8000`, `5432` closed publicly.

---

## 1. One-Time VM Setup

SSH into your OCI VM and install Docker, Compose v2, Nginx, and Certbot:

```bash
sudo apt-get update && sudo apt-get install -y \
  git docker.io docker-compose-v2 nginx certbot python3-certbot-nginx iptables-persistent

sudo usermod -aG docker "$USER"

# Open ports 80 and 443 in OCI Ubuntu's default iptables
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo netfilter-persistent save
```

Log out and SSH back in once so `docker` runs without `sudo`.

---

## 2. Clone & Configure Environment

```bash
mkdir -p ~/apps && cd ~/apps
git clone <YOUR_GIT_REPO_URL> spr-erp
cd spr-erp

cp .env.prod.example .env
nano .env
```

Update at minimum:
- `POSTGRES_PASSWORD` (and matching password inside `DATABASE_URL`)
- `APP_SECRET_KEY` (generate with `openssl rand -hex 32`)
- `CORS_ORIGINS=https://erp.yourdomain.com`
- Leave `NEXT_PUBLIC_API_URL=` empty so the frontend uses same-origin `/api/v1/...` paths behind Nginx.

---

## 3. Build, Migrate & Create Initial Owner Account

```bash
# Build and start PostgreSQL, FastAPI backend, and Next.js runner
docker compose -f docker-compose.prod.yml up -d --build

# Apply Alembic migrations
docker compose -f docker-compose.prod.yml exec -T backend alembic upgrade head

# Create the first Owner account (APP_ENV=production skips dev seed users)
docker compose -f docker-compose.prod.yml exec backend \
  python -m app.db.create_owner --name "SPR Owner" --phone "9811000001"
```

*(Optional for staging demos only: if you want sample Ghaziabad projects/stages/materials, create dev/demo users or run `python -m app.db.seed` after creating accounts.)*

---

## 4. Configure Nginx & HTTPS

1. Point your domain's DNS **`A` record** (`erp.yourdomain.com`) to the OCI VM's public IP.
2. Install the Nginx site config and issue SSL:

```bash
sudo cp deploy/nginx-spr-erp.conf /etc/nginx/sites-available/spr-erp.conf
sudo nano /etc/nginx/sites-available/spr-erp.conf   # Replace erp.yourdomain.com

sudo ln -s /etc/nginx/sites-available/spr-erp.conf /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

sudo certbot --nginx -d erp.yourdomain.com
```

---

## 5. Redeploying Future Updates

```bash
cd ~/apps/spr-erp
git pull origin main
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec -T backend alembic upgrade head
```

---

## 6. Daily Backups (PostgreSQL + Uploaded Media)

Make the backup script executable and add a nightly cron job (`crontab -e`):

```bash
chmod +x ~/apps/spr-erp/deploy/backup.sh
# Run manually to test:
cd ~/apps/spr-erp && ./deploy/backup.sh
```

Cron entry (2:00 AM daily):
```cron
0 2 * * * cd /home/ubuntu/apps/spr-erp && ./deploy/backup.sh >> /home/ubuntu/backups/spr-erp/backup.log 2>&1
```
