# VPS Deployment Guide with ZeroTier

## Prerequisites on VPS

### 1. Install Required Software
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo apt install docker-compose-plugin -y

# Install ZeroTier
curl -s https://install.zerotier.com | sudo bash

# Verify installations
docker --version
docker compose version
zerotier-cli --version
```

### 2. Join ZeroTier Network
```bash
# Join your ZeroTier network (replace NETWORK_ID with your actual network ID)
sudo zerotier-cli join <YOUR_ZEROTIER_NETWORK_ID>

# Check status
sudo zerotier-cli listnetworks

# Get your VPS's ZeroTier IP address
ip addr show | grep zt
```

**Important**: Go to ZeroTier Central (my.zerotier.com) and authorize the VPS in your network.

### 3. Verify ZeroTier Connectivity
```bash
# Test ping to one of your MikroTiks (use actual IP from your config)
ping -c 3 192.168.194.196
ping -c 3 10.0.0.2
ping -c 3 192.168.194.250

# If pings fail, check ZeroTier routing and firewall
```

---

## Transfer Project to VPS

### Option 1: Using Git (Recommended)
```bash
# On your local machine, initialize git if not already done
cd "/home/andrew/Khamsat/Mikrotech project last/project"
git init
git add .
git commit -m "Initial monitoring stack"

# Push to your repository (GitHub, GitLab, etc.)
git remote add origin <YOUR_REPO_URL>
git push -u origin main

# On VPS, clone the repository
git clone <YOUR_REPO_URL> monitoring-stack
cd monitoring-stack
```

### Option 2: Using SCP/RSYNC
```bash
# From your local machine
rsync -avz --progress \
  "/home/andrew/Khamsat/Mikrotech project last/project/" \
  user@vps-ip:~/monitoring-stack/

# Or using scp
scp -r "/home/andrew/Khamsat/Mikrotech project last/project" \
  user@vps-ip:~/monitoring-stack
```

### Option 3: Using Tar and Transfer
```bash
# On local machine
cd "/home/andrew/Khamsat/Mikrotech project last"
tar -czf monitoring-stack.tar.gz project/

# Transfer to VPS (use scp, or upload to cloud storage)
scp monitoring-stack.tar.gz user@vps-ip:~/

# On VPS
tar -xzf monitoring-stack.tar.gz
mv project monitoring-stack
cd monitoring-stack
```

---

## Configuration Changes Already Made

✅ **docker-compose.yml**: Changed `network_mode: host` → `bridge network`
✅ **prometheus.yml**: Changed target from `172.17.0.1:9436` → `mikrotik-exporter:9436`

**No other changes needed** since:
- MikroTik IP addresses remain the same via ZeroTier
- VPS will access them through ZeroTier network
- All configuration in `exporters/mikrotik_exporter/config.yml` stays as-is

---

## Deploy on VPS

### 1. Start the Stack
```bash
cd ~/monitoring-stack  # or wherever you placed the project

# Build and start all services
docker compose up -d

# Watch logs to verify everything starts correctly
docker compose logs -f

# Check specific services
docker compose logs mikrotik-exporter
docker compose logs prometheus
docker compose logs grafana
```

### 2. Verify Services are Running
```bash
# Check all containers
docker compose ps

# Should show all services as "running"
# - prometheus
# - grafana
# - mikrotik-exporter
# - node-exporter
# - blackbox-exporter
# - cadvisor
# - influxdb
# - telegraf
```

### 3. Test Connectivity

**Check MikroTik Exporter:**
```bash
# Verify exporter is collecting metrics
curl http://localhost:9436/metrics | grep routeros_cpu_total

# You should see metrics for all your MikroTiks:
# - mikrotik_00 (192.168.194.196)
# - mikrotik_R65 (10.0.0.2)
# - mikrotik_R70 (10.0.0.1)
# - mikrotik_70 (10.0.70.1)
# - mikrotik_00967772245000 (192.168.194.250)
# - mikrotik_62 (192.168.194.62)
# - mikrotik_57 (192.168.66.1)
```

**Check Prometheus:**
```bash
# Verify Prometheus is scraping
curl http://localhost:9090/api/v1/targets | python3 -m json.tool

# Or access via browser:
# http://VPS_IP:9090/targets
```

**Check Grafana:**
```bash
# Access Grafana via browser
# http://VPS_IP:3001
# Login: admin / admin
```

---

## Firewall Configuration

### On VPS (if using UFW)
```bash
# Enable firewall
sudo ufw enable

# Allow SSH (IMPORTANT - do this first!)
sudo ufw allow 22/tcp

# Allow Grafana (adjust based on your security needs)
sudo ufw allow 3001/tcp  # Grafana web interface

# Optional: Allow Prometheus (only if you need external access)
# sudo ufw allow 9090/tcp

# Allow ZeroTier
sudo ufw allow 9993/udp

# Check status
sudo ufw status
```

### Security Recommendations

**Option 1: ZeroTier Only Access (Most Secure)**
```bash
# Don't open port 3001 publicly
# Access Grafana via VPS's ZeroTier IP only
# http://<VPS_ZEROTIER_IP>:3001
```

**Option 2: Public Access with Reverse Proxy + SSL**
- Set up Nginx/Caddy with SSL certificate
- Use domain name from DNS_SETUP_GUIDE.md
- Proxy to Grafana on port 3001

**Option 3: Public Access (Less Secure)**
- Open port 3001
- Change Grafana admin password immediately
- Consider IP whitelisting

---

## Troubleshooting

### Issue: MikroTik Exporter Can't Connect to Routers

**Check ZeroTier routing:**
```bash
# Verify ZeroTier interface is up
ip addr show | grep zt

# Check routes
ip route | grep zt

# Test connectivity from VPS to each MikroTik
ping -c 3 192.168.194.196
ping -c 3 10.0.0.2
```

**Check container network:**
```bash
# Verify container can reach ZeroTier network
docker compose exec mikrotik-exporter ping -c 3 192.168.194.196

# Check exporter logs
docker compose logs mikrotik-exporter | grep -i error
```

### Issue: Prometheus Not Scraping

**Verify target:**
```bash
# Check if Prometheus can reach exporter
docker compose exec prometheus wget -O- http://mikrotik-exporter:9436/metrics
```

**Check Prometheus config:**
```bash
# Validate config
docker compose exec prometheus promtool check config /etc/prometheus/prometheus.yml

# Reload Prometheus
curl -X POST http://localhost:9090/-/reload
```

### Issue: No Data in Grafana

1. **Check Prometheus has data:**
   - Go to http://VPS_IP:9090
   - Run query: `routeros_cpu_total`
   - Verify results appear

2. **Check Grafana datasource:**
   - Configuration → Data Sources → Prometheus
   - Test connection
   - Should show "Data source is working"

3. **Check time range:**
   - Grafana dashboards have time picker (top-right)
   - Set to "Last 5 minutes" or "Last 1 hour"

---

## Post-Deployment Checklist

- [ ] All containers running (`docker compose ps`)
- [ ] MikroTik exporter collecting metrics from all devices
- [ ] Prometheus scraping successfully (check /targets)
- [ ] Grafana accessible and showing data
- [ ] InfluxDB receiving metrics from Telegraf
- [ ] Changed Grafana admin password
- [ ] Configured firewall rules
- [ ] Set up backups for:
  - `/var/lib/docker/volumes/` (Prometheus, Grafana, InfluxDB data)
  - Project configuration files

---

## Accessing Services After Deployment

### Via ZeroTier IP (Recommended for security)
```
Grafana:    http://<VPS_ZEROTIER_IP>:3001
Prometheus: http://<VPS_ZEROTIER_IP>:9090
InfluxDB:   http://<VPS_ZEROTIER_IP>:8086
```

### Via Public IP (if firewall allows)
```
Grafana:    http://<VPS_PUBLIC_IP>:3001
Prometheus: http://<VPS_PUBLIC_IP>:9090
```

### Via Domain (if DNS configured)
```
Grafana: https://grafana.yourdomain.com
```
(Requires reverse proxy setup - see DNS_SETUP_GUIDE.md)

---

## Backup Strategy

### Automated Backup Script
```bash
#!/bin/bash
# Save as ~/backup-monitoring.sh

BACKUP_DIR="/home/$USER/monitoring-backups"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Backup Docker volumes
docker run --rm \
  -v prometheus_data:/data \
  -v $BACKUP_DIR:/backup \
  alpine tar czf /backup/prometheus_${DATE}.tar.gz -C /data .

docker run --rm \
  -v grafana_data:/data \
  -v $BACKUP_DIR:/backup \
  alpine tar czf /backup/grafana_${DATE}.tar.gz -C /data .

docker run --rm \
  -v influxdb_data:/data \
  -v $BACKUP_DIR:/backup \
  alpine tar czf /backup/influxdb_${DATE}.tar.gz -C /data .

# Backup configs
tar czf $BACKUP_DIR/configs_${DATE}.tar.gz -C ~/monitoring-stack .

# Keep only last 7 days
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

echo "Backup completed: $DATE"
```

```bash
# Make executable
chmod +x ~/backup-monitoring.sh

# Add to crontab (daily at 2 AM)
crontab -e
# Add: 0 2 * * * /home/username/backup-monitoring.sh
```

---

## Updating the Stack

```bash
cd ~/monitoring-stack

# Pull latest changes (if using git)
git pull

# Rebuild and restart services
docker compose down
docker compose up -d --build

# Or just restart specific service
docker compose restart mikrotik-exporter
```

---

## Monitoring Stack Maintenance

### View Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f mikrotik-exporter

# Last 100 lines
docker compose logs --tail=100
```

### Restart Services
```bash
# All services
docker compose restart

# Specific service
docker compose restart grafana
```

### Update Images
```bash
# Pull latest images
docker compose pull

# Recreate containers with new images
docker compose up -d
```

### Clean Up
```bash
# Remove unused containers, images, networks
docker system prune -a

# Remove specific stopped containers
docker compose down
```

---

## Performance Tuning for VPS

### If VPS has limited resources:

**Adjust scrape intervals** (`prometheus/prometheus.yml`):
```yaml
global:
  scrape_interval: 30s  # Change from 15s to 30s
  evaluation_interval: 30s
```

**Reduce retention** (`docker-compose.yml`):
```yaml
prometheus:
  command:
    - --storage.tsdb.retention.time=7d  # Reduce from default 15d
    - --storage.tsdb.retention.size=10GB
```

**Reduce InfluxDB retention**:
```yaml
DOCKER_INFLUXDB_INIT_RETENTION: 7d  # Change from 30d
```

---

## Support & Resources

- **Project README**: See README.md for detailed component information
- **DNS Setup**: See DNS_SETUP_GUIDE.md for domain/SSL configuration
- **ZeroTier Docs**: https://docs.zerotier.com/
- **Docker Compose**: https://docs.docker.com/compose/

---

## Quick Command Reference

```bash
# Start stack
docker compose up -d

# Stop stack
docker compose down

# View logs
docker compose logs -f

# Restart service
docker compose restart <service-name>

# Check status
docker compose ps

# Update and restart
docker compose up -d --build

# Clean up
docker system prune -a
```
