# Quick VPS Setup After Git Pull

## Step 1: On Local Machine (Push to Git)

```bash
cd "/home/andrew/Khamsat/Mikrotech project last/project"

# Commit all files
git commit -m "Initial commit - MikroTik monitoring stack"

# Add your remote repository (replace with your actual repo URL)
git remote add origin https://github.com/yourusername/mikrotik-monitoring.git
# OR for GitLab:
# git remote add origin https://gitlab.com/yourusername/mikrotik-monitoring.git

# Push to remote
git push -u origin master
```

---

## Step 2: On VPS (Pull and Deploy)

### 1. Install Prerequisites
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
newgrp docker

# Install Docker Compose plugin
sudo apt install docker-compose-plugin -y

# Install ZeroTier
curl -s https://install.zerotier.com | sudo bash

# Join ZeroTier network (replace with your network ID)
sudo zerotier-cli join YOUR_ZEROTIER_NETWORK_ID

# Check ZeroTier status
sudo zerotier-cli listnetworks
```

**Important:** Go to https://my.zerotier.com and authorize the VPS in your network!

### 2. Verify ZeroTier Connectivity
```bash
# Check ZeroTier interface
ip addr show | grep zt

# Test connectivity to MikroTiks
ping -c 3 192.168.194.196
ping -c 3 10.0.0.2
ping -c 3 192.168.194.250
```

### 3. Clone and Deploy
```bash
# Clone the repository
git clone https://github.com/yourusername/mikrotik-monitoring.git
cd mikrotik-monitoring

# Start the stack
docker compose up -d

# Watch logs to verify everything works
docker compose logs -f
```

### 4. Verify Deployment
```bash
# Check all containers are running
docker compose ps

# Test MikroTik exporter
curl http://localhost:9436/metrics | grep routeros_cpu_total

# Check Prometheus targets
curl http://localhost:9090/api/v1/targets

# Access Grafana
# Open browser: http://VPS_IP:3001
# Login: admin / admin
# CHANGE PASSWORD IMMEDIATELY!
```

---

## Step 3: Security Setup

### Change Grafana Password
```bash
# Access Grafana at http://VPS_IP:3001
# Login with admin/admin
# It will prompt you to change password
```

### Configure Firewall
```bash
# Enable UFW
sudo ufw enable

# Allow SSH (IMPORTANT!)
sudo ufw allow 22/tcp

# Allow Grafana (or restrict to specific IPs)
sudo ufw allow 3001/tcp

# Allow ZeroTier
sudo ufw allow 9993/udp

# Check status
sudo ufw status
```

### Optional: Restrict Grafana to ZeroTier Only
```bash
# Don't allow port 3001 publicly
# Access only via: http://VPS_ZEROTIER_IP:3001
```

---

## Troubleshooting

### If MikroTik exporter shows connection errors:
```bash
# Check from inside container
docker compose exec mikrotik-exporter ping -c 3 192.168.194.196

# Check exporter logs
docker compose logs mikrotik-exporter | tail -50
```

### If Prometheus not scraping:
```bash
# Check Prometheus can reach exporter
docker compose exec prometheus wget -O- http://mikrotik-exporter:9436/metrics

# View Prometheus targets
# Browser: http://VPS_IP:9090/targets
```

### If no data in Grafana:
1. Check Prometheus has data: http://VPS_IP:9090
2. Query: `routeros_cpu_total`
3. Check time range in Grafana (top-right corner)

---

## Updating After Changes

### On local machine:
```bash
git add .
git commit -m "Updated configuration"
git push
```

### On VPS:
```bash
cd ~/mikrotik-monitoring
git pull
docker compose down
docker compose up -d --build
```

---

## Quick Commands Reference

```bash
# View all logs
docker compose logs -f

# View specific service logs
docker compose logs -f mikrotik-exporter

# Restart service
docker compose restart mikrotik-exporter

# Stop everything
docker compose down

# Start everything
docker compose up -d

# Rebuild and restart
docker compose up -d --build
```

---

## Access URLs

- **Grafana**: http://VPS_IP:3001 (or http://VPS_ZEROTIER_IP:3001)
- **Prometheus**: http://VPS_IP:9090
- **InfluxDB**: http://VPS_IP:8086

---

## Notes

✅ **All configuration files are already updated for VPS deployment**
✅ **No IP changes needed - MikroTiks accessible via ZeroTier**
✅ **Default credentials in config files - consider using environment variables for production**

For detailed information, see:
- `README.md` - Complete project documentation
- `VPS_DEPLOYMENT_GUIDE.md` - Detailed deployment guide
- `DNS_SETUP_GUIDE.md` - Domain/SSL setup
