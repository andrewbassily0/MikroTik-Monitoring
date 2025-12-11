# MikroTik Monitoring Stack

A comprehensive Docker-based monitoring solution designed for MikroTik RouterOS infrastructure with dual time-series database support (Prometheus & InfluxDB), real-time metrics collection, alerting capabilities, and pre-configured Grafana dashboards.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Components](#components)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation & Setup](#installation--setup)
- [Configuration Details](#configuration-details)
- [Metrics Collected](#metrics-collected)
- [Dashboards](#dashboards)
- [Alerting Rules](#alerting-rules)
- [Network Architecture](#network-architecture)
- [Accessing Services](#accessing-services)
- [Troubleshooting](#troubleshooting)
- [Security Considerations](#security-considerations)
- [Scaling & Customization](#scaling--customization)
- [Roadmap & Known Issues](#roadmap--known-issues)

---

## 🎯 Overview

This monitoring stack provides comprehensive observability for MikroTik RouterOS devices with the following capabilities:

- **Real-time metrics collection** from multiple MikroTik routers via RouterOS API
- **Dual database architecture**: Prometheus for alerting/short-term metrics + InfluxDB for long-term retention
- **Pre-built Grafana dashboards** for single-router and multi-router views
- **Automated alerting** for CPU, interfaces, connectivity, and more
- **Network connectivity monitoring** via ICMP probes (Blackbox Exporter)
- **Container & host metrics** via cAdvisor and Node Exporter
- **Fully containerized** with Docker Compose for easy deployment

**Current Status**: Production-ready with multi-router support, dual database backend, and comprehensive metrics collection.

---

## 🏗 Architecture

### Data Flow

```
MikroTik Routers (API:8728)
    ↓
Custom MikroTik Exporter (Python) → Prometheus Metrics (port 9436)
    ↓
Prometheus (scrapes every 15s) → Evaluates alerts
    ↓
    ├─→ Grafana (visualization)
    └─→ Telegraf (remote_write) → InfluxDB v2 (long-term storage)

Blackbox Exporter → ICMP probes → Prometheus
Node Exporter → Host metrics → Prometheus
cAdvisor → Container metrics → Prometheus
```

### Database Strategy

- **Prometheus**: 15-day retention (default), optimized for queries and alerting
- **InfluxDB v2**: 30-day retention (configurable), optimized for historical analysis and downsampling

---

## 🧩 Components

| Component | Image/Build | Purpose | Port(s) |
|-----------|------------|---------|---------|
| **Prometheus** | `prom/prometheus:latest` | Time-series database, scraping, alerting | 9090 |
| **Grafana** | `grafana/grafana-oss:latest` | Visualization & dashboards | 3001 (mapped to 3000 internal) |
| **Custom MikroTik Exporter** | Built from `./exporters/custom_mikrotik` | Collects metrics from MikroTik devices via API | 9436 (host mode) |
| **Node Exporter** | `prom/node-exporter:latest` | Linux host system metrics | 9100 |
| **Blackbox Exporter** | `prom/blackbox-exporter:latest` | ICMP/TCP probing for network monitoring | 9115 |
| **cAdvisor** | `gcr.io/cadvisor/cadvisor:latest` | Docker container performance metrics | 8080 |
| **InfluxDB v2** | `influxdb:2.7` | Long-term metrics storage | 8086 |
| **Telegraf** | `telegraf:1.28` | Prometheus → InfluxDB bridge | 1234 (HTTP listener) |

**Network**: All services (except MikroTik Exporter) run on a dedicated `monitoring` bridge network.

---

## 📁 Project Structure

```
project/
├── docker-compose.yml              # Main orchestration file
├── README.md                       # This file
├── DNS_SETUP_GUIDE.md             # Guide for domain/DNS configuration
│
├── prometheus/
│   ├── prometheus.yml             # Scrape configs, targets, remote_write
│   └── alerts.yml                 # Alerting rules (MikroTik, Blackbox)
│
├── grafana/
│   ├── provisioning/
│   │   ├── datasources/
│   │   │   └── datasource.yml     # Auto-provision Prometheus & InfluxDB
│   │   └── dashboards/
│   │       └── all.yaml           # Dashboard provider config
│   └── dashboards/
│       ├── dashboard_all_mikrotik.json      # Multi-router overview
│       ├── dashboard_mikrotik_single.json   # Single router detailed view
│       ├── dashboard_mikrotik_template.json # Template dashboard
│       └── dashboard_root.json              # Root/home dashboard
│
├── exporters/
│   ├── custom_mikrotik/
│   │   ├── Dockerfile             # Python 3.9-slim based
│   │   ├── exporter.py            # Main exporter logic (librouteros)
│   │   └── requirements.txt       # prometheus_client, librouteros, PyYAML
│   ├── mikrotik_exporter/
│   │   └── config.yml             # Router credentials & addresses
│   ├── blackbox/
│   │   └── blackbox.yml           # ICMP/TCP probe modules
│   └── starlink_exporter/
│       └── config.yml             # (Reserved for future Starlink support)
│
└── telegraf/
    └── telegraf.conf              # Prometheus remote_write receiver → InfluxDB
```

---

## ✅ Prerequisites

### System Requirements
- **OS**: Linux (Ubuntu 20.04+, Debian 11+, or similar)
- **Docker Engine**: 24.0+
- **Docker Compose**: v2.x (Compose file format 3.9)
- **RAM**: Minimum 4GB recommended
- **Disk**: 20GB+ for metrics storage (depends on retention settings)
- **CPU**: 2+ cores recommended

### Network Requirements
- **Access to MikroTik RouterOS API** (TCP port 8728) from the Docker host
- Firewalls must allow:
  - Docker host → MikroTik devices (port 8728)
  - External access to Grafana (port 3001) if accessing from outside
  - ICMP echo (ping) for Blackbox Exporter targets

### MikroTik Configuration
Each MikroTik router must have:
1. **API service enabled**: `/ip service enable api`
2. **User account** with API access (e.g., username `prometheus`, password `prometheus`)
3. **Network connectivity** from Docker host to router IP address

---

## 🚀 Installation & Setup

### Step 1: Clone/Download Project
```bash
cd /home/andrew/Khamsat/Mikrotech\ project\ last/project
```

### Step 2: Configure MikroTik Devices

Edit `exporters/mikrotik_exporter/config.yml`:

```yaml
devices:
  - name: mikrotik_00
    address: 192.168.194.196
    port: 8728
    username: prometheus
    password: prometheus
  
  - name: mikrotik_R65
    address: 10.0.0.2
    port: 8728
    username: prometheus
    password: prometheus
  
  # Add more routers as needed
```

**Important**: Replace IP addresses, usernames, and passwords with your actual MikroTik credentials.

### Step 3: Configure Prometheus Targets (Optional)

Edit `prometheus/prometheus.yml` to adjust:
- **Scrape intervals** (default: 15s)
- **Blackbox ping targets** (currently: 8.8.8.8, starlink.com, 10.0.0.1, etc.)
- **MikroTik exporter address** (default: `172.17.0.1:9436` - Docker bridge IP)

### Step 4: Launch the Stack

```bash
docker compose up -d
```

### Step 5: Verify Services

```bash
# Check all containers are running
docker compose ps

# View logs
docker compose logs -f

# Check specific service
docker compose logs mikrotik-exporter
```

### Step 6: Access Services

- **Grafana**: http://localhost:3001 (credentials: `admin` / `admin`)
- **Prometheus**: http://localhost:9090
- **InfluxDB**: http://localhost:8086 (no UI by default, use Grafana or CLI)

---

## ⚙️ Configuration Details

### MikroTik Exporter (`exporters/custom_mikrotik/exporter.py`)

**Collected Metrics**:
- System resources (CPU, memory, uptime)
- Interface statistics (RX/TX bytes, packets, running status, disabled status)
- Hotspot active users
- PPPoE active sessions
- IP neighbors count
- Internet connectivity (ping to 8.8.8.8)

**API Connection**: Uses `librouteros` Python library to connect via RouterOS API (port 8728).

**Scrape Interval**: Internally collects every 15 seconds (hardcoded in `exporter.py`).

**Network Mode**: Runs in `host` mode to access local network MikroTik devices.

### Prometheus Configuration

**Global Settings**:
```yaml
scrape_interval: 15s
evaluation_interval: 15s
```

**Scrape Jobs**:
1. `mikrotik`: Scrapes custom exporter at `172.17.0.1:9436`
2. `node`: Scrapes Node Exporter for host metrics
3. `blackbox_ping`: ICMP probes to defined targets
4. `cadvisor`: Container metrics

**Remote Write**: Configured to send all metrics to Telegraf at `http://telegraf:1234/receive`.

### Grafana Configuration

**Datasources** (auto-provisioned):
- **Prometheus** (default): `http://prometheus:9090`
- **InfluxDB**: `http://influxdb:8086` with Flux query language

**Dashboards**:
- Located in `grafana/dashboards/`
- Auto-loaded into "Mikrotik" folder
- Updates reflected within 30 seconds (configured in `provisioning/dashboards/all.yaml`)

**Default Credentials**:
- Username: `admin`
- Password: `admin`
- **⚠️ Change immediately after first login for production!**

### InfluxDB Configuration

**Organization**: `mikrotik-monitoring`
**Bucket**: `metrics`
**Retention**: 30 days (configurable via environment variable)
**Token**: `mikrotik-monitoring-token-change-this-in-production`

**⚠️ Security Warning**: Change the default token in production environments!

### Telegraf Configuration

**Input**: HTTP listener on port 1234 accepting Prometheus remote_write format
**Output**: InfluxDB v2 at `http://influxdb:8086`

**Queue Configuration**:
- Capacity: 10,000 metrics
- Max shards: 5
- Batch size: 5,000 samples per send

---

## 📊 Metrics Collected

### MikroTik Router Metrics

| Metric Name | Type | Labels | Description |
|-------------|------|--------|-------------|
| `routeros_cpu_total` | Gauge | router, address | CPU load percentage |
| `routeros_system_memory_used_bytes` | Gauge | router, address | Memory used in bytes |
| `routeros_system_memory_total_bytes` | Gauge | router, address | Total memory in bytes |
| `routeros_system_uptime_seconds` | Gauge | router, address | System uptime in seconds |
| `routeros_interface_rx_bytes` | Gauge | router, address, name | Interface received bytes |
| `routeros_interface_tx_bytes` | Gauge | router, address, name | Interface transmitted bytes |
| `routeros_interface_rx_packets` | Gauge | router, address, name | Interface received packets |
| `routeros_interface_tx_packets` | Gauge | router, address, name | Interface transmitted packets |
| `routeros_interface_running` | Gauge | router, address, name | Interface running status (1=yes, 0=no) |
| `routeros_interface_disabled` | Gauge | router, address, name | Interface disabled status (1=yes, 0=no) |
| `routeros_hotspot_active_users` | Gauge | router, address | Active hotspot users |
| `routeros_pppoe_active` | Gauge | router, address | Active PPPoE sessions |
| `routeros_neighbor_count` | Gauge | router, address | Number of IP neighbors |
| `starlink_ping_latency_ms` | Gauge | router, address, target | Ping latency to target (currently 8.8.8.8) |

### Additional Metrics

- **Node Exporter**: CPU, memory, disk, network stats from Docker host
- **Blackbox Exporter**: ICMP probe latency, success/failure rates
- **cAdvisor**: Per-container CPU, memory, network, disk usage

---

## 📈 Dashboards

### Available Dashboards

1. **dashboard_all_mikrotik.json**
   - Overview of all MikroTik routers
   - CPU, memory, interface status across fleet
   - Useful for NOC/monitoring teams

2. **dashboard_mikrotik_single.json**
   - Detailed view for a single router
   - Interface-level graphs
   - Hotspot/PPPoE session counts
   - Historical trends

3. **dashboard_mikrotik_template.json**
   - Template dashboard for creating new views
   - Variable-based router selection

4. **dashboard_root.json**
   - Home/landing dashboard
   - High-level system status

### Customizing Dashboards

1. Edit JSON files in `grafana/dashboards/`
2. Changes auto-reload within 30 seconds
3. Alternatively, edit in Grafana UI and export JSON

---

## 🚨 Alerting Rules

Defined in `prometheus/alerts.yml`:

### Active Alert Rules

| Alert Name | Condition | Duration | Severity | Description |
|------------|-----------|----------|----------|-------------|
| `MikrotikCPUHigh` | `routeros_cpu_total > 80` | 5m | warning | CPU above 80% for 5+ minutes |
| `MikrotikInterfaceDown` | `routeros_interface_running == 0` | 3m | critical | Interface reported down for 3+ minutes |
| `StarlinkOffline` | `starlink_dish_state == 0` | 2m | critical | Starlink terminal offline (currently disabled) |
| `HighBlackboxLatency` | `avg(probe_duration_seconds) > 0.250` | 5m | warning | ICMP latency >250ms for 5+ minutes |

### Alert Delivery

**Current Status**: Alerts are evaluated by Prometheus but **not yet configured for delivery**.

**To Enable Alert Delivery**:
1. Configure Alertmanager (not currently in stack)
2. Add `alerting` section to `prometheus/prometheus.yml`
3. Set up notification channels (email, Slack, PagerDuty, etc.)

---

## 🌐 Network Architecture

### Network Topology

The monitoring system tracks the following MikroTik devices organized by their network topology:

```
┌─────────────────────────────────────────────────────────────────┐
│                    MikroTik Network Topology                     │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│  Site Pairs (Connected Sites)                                    │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  • R65 (10.0.0.2) ←──────→ R70 (10.0.0.1)                       │
│    [mikrotik_R65]           [mikrotik_R70]                      │
│                                                                  │
│  • Router 57 (192.168.66.1) ←──────→ Router 62 (192.168.194.62) │
│    [mikrotik_57]                      [mikrotik_62]             │
│                                                                  │
│  • Router 63 (192.168.194.63) ←────→ Router 64 (192.168.64.1)   │
│    [mikrotik_63]                      [mikrotik_64]             │
│                                                                  │
│  • Router 58 (192.168.194.58) ←────→ Router 59 (192.168.77.1)   │
│    [mikrotik_58]                      [mikrotik_59]             │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│  Standalone Sites                                                │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  • Router 00 (192.168.194.196) - [mikrotik_00]                  │
│    ZeroTier IP - Main monitoring endpoint                       │
│                                                                  │
│  • Router 70 (10.0.70.1) - [mikrotik_70]                        │
│    Currently offline/unreachable                                │
│                                                                  │
│  • Router 00967772245000 (192.168.194.250)                      │
│    [mikrotik_00967772245000] - Location TBD                     │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘

Total Devices: 11 MikroTik Routers
Active: 9 devices returning metrics
Offline: 1 device (mikrotik_70)
```

### Docker Networks

**monitoring** (bridge network):
- Prometheus, Grafana, Node Exporter, Blackbox Exporter, cAdvisor, InfluxDB, Telegraf

**host** network mode:
- MikroTik Exporter (requires direct access to MikroTik devices on local network)

### Port Mappings

| Service | Container Port | Host Port | Protocol |
|---------|---------------|-----------|----------|
| Prometheus | 9090 | 9090 | HTTP |
| Grafana | 3000 | 3001 | HTTP |
| MikroTik Exporter | 9436 | 9436 | HTTP (host mode) |
| Node Exporter | 9100 | 9100 | HTTP |
| Blackbox Exporter | 9115 | 9115 | HTTP |
| cAdvisor | 8080 | 8080 | HTTP |
| InfluxDB | 8086 | 8086 | HTTP |
| Telegraf | 1234 | 1234 | HTTP (internal) |

### IP Address Considerations

- **Docker Bridge IP**: `172.17.0.1` (default Docker bridge gateway)
  - Used in Prometheus config to scrape MikroTik Exporter in host mode
  - May vary on different systems - check with: `ip addr show docker0`

---

## 🌍 Accessing Services

### Local Access

- Grafana: http://localhost:3001
- Prometheus: http://localhost:9090
- InfluxDB: http://localhost:8086

### Remote Access

See `DNS_SETUP_GUIDE.md` for detailed instructions on:
- Setting up DNS A records
- Configuring reverse proxy (Nginx/Caddy)
- SSL/TLS certificate setup (Let's Encrypt)
- Port forwarding for external access

**Public IP Address**: `197.43.33.132` (as documented in DNS_SETUP_GUIDE.md)

---

## 🔧 Troubleshooting

### Common Issues

#### 1. MikroTik Exporter Can't Connect to Routers

**Symptoms**: No metrics in Grafana, exporter logs show connection errors

**Solutions**:
```bash
# Check exporter logs
docker compose logs mikrotik-exporter

# Verify API is enabled on MikroTik
# From MikroTik CLI:
/ip service print

# Test connectivity from Docker host
telnet <mikrotik-ip> 8728

# Verify credentials in config.yml
cat exporters/mikrotik_exporter/config.yml
```

#### 2. Prometheus Not Scraping Targets

**Symptoms**: Targets show as "down" in Prometheus UI (http://localhost:9090/targets)

**Solutions**:
```bash
# Check Prometheus config syntax
docker compose exec prometheus promtool check config /etc/prometheus/prometheus.yml

# Verify network connectivity
docker compose exec prometheus wget -O- http://mikrotik-exporter:9436/metrics

# For host-mode services, verify Docker bridge IP
ip addr show docker0
```

#### 3. Grafana Shows "No Data"

**Solutions**:
1. Verify Prometheus datasource is healthy (Grafana → Configuration → Data Sources)
2. Check Prometheus has data: http://localhost:9090/graph
3. Verify dashboard queries match your metric names
4. Check time range selector in dashboard (top-right)

#### 4. InfluxDB Connection Issues

**Symptoms**: Telegraf logs show write errors, InfluxDB data missing

**Solutions**:
```bash
# Check InfluxDB health
curl http://localhost:8086/health

# Verify token in telegraf.conf matches InfluxDB init token
grep token telegraf/telegraf.conf

# Check Telegraf logs
docker compose logs telegraf
```

### Debugging Commands

```bash
# Restart specific service
docker compose restart <service-name>

# View real-time logs
docker compose logs -f <service-name>

# Exec into container
docker compose exec <service-name> sh

# Check metrics endpoint
curl http://localhost:9436/metrics  # MikroTik Exporter
curl http://localhost:9090/metrics  # Prometheus
curl http://localhost:9100/metrics  # Node Exporter

# Validate Prometheus config
docker compose exec prometheus promtool check config /etc/prometheus/prometheus.yml

# Validate alert rules
docker compose exec prometheus promtool check rules /etc/prometheus/alerts.yml
```

---

## 🔒 Security Considerations

### Current Security Posture

⚠️ **This setup is configured for development/testing. For production, implement the following:**

1. **Change Default Credentials**:
   - Grafana: `admin/admin` → Change immediately
   - InfluxDB token: Update in `docker-compose.yml` and `telegraf.conf`
   - MikroTik API users: Use strong passwords

2. **Network Isolation**:
   - Run behind firewall
   - Restrict access to Grafana/Prometheus ports
   - Use VPN or SSH tunneling for remote access

3. **SSL/TLS**:
   - Configure HTTPS for Grafana (reverse proxy)
   - Use secure connections to MikroTik API (TLS API on port 8729)

4. **MikroTik API Permissions**:
   - Create dedicated monitoring user with read-only permissions
   - Restrict API access by IP address

5. **Container Security**:
   - Run containers as non-root users
   - Enable Docker security features (AppArmor, SELinux)
   - Regularly update images for security patches

6. **Secrets Management**:
   - Use Docker secrets or external vault (HashiCorp Vault, etc.)
   - Don't commit credentials to version control

---

## 📈 Scaling & Customization

### Adding More MikroTik Routers

1. Edit `exporters/mikrotik_exporter/config.yml`:
   ```yaml
   devices:
     - name: new_router
       address: 10.0.0.100
       port: 8728
       username: prometheus
       password: strong_password
   ```

2. Restart MikroTik Exporter:
   ```bash
   docker compose restart mikrotik-exporter
   ```

3. Metrics will automatically appear in Grafana (no Prometheus config change needed)

### Adding Custom Metrics to Exporter

Edit `exporters/custom_mikrotik/exporter.py`:

1. Define new Prometheus metric:
   ```python
   NEW_METRIC = Gauge('routeros_new_metric', 'Description', ['router', 'address'])
   ```

2. Collect data in `collect()` function:
   ```python
   result = api(cmd='/some/mikrotik/command/print')
   NEW_METRIC.labels(router=name, address=host).set(result[0].get('value'))
   ```

3. Rebuild and restart:
   ```bash
   docker compose up -d --build mikrotik-exporter
   ```

### Adding Blackbox Targets

Edit `prometheus/prometheus.yml` under `blackbox_ping` job:

```yaml
static_configs:
  - targets:
      - 8.8.8.8
      - 1.1.1.1
      - your-new-target.com
```

Reload Prometheus config:
```bash
curl -X POST http://localhost:9090/-/reload
# OR restart: docker compose restart prometheus
```

### Adjusting Retention Periods

**Prometheus**:
Add to `docker-compose.yml` under `prometheus` command:
```yaml
- --storage.tsdb.retention.time=30d
- --storage.tsdb.retention.size=50GB
```

**InfluxDB**:
Change in `docker-compose.yml` environment:
```yaml
DOCKER_INFLUXDB_INIT_RETENTION: 90d
```

---

## 🗺 Roadmap & Known Issues

### Planned Features
- [ ] Alertmanager integration for alert delivery
- [ ] Starlink metrics collection (exporters/starlink_exporter is prepared but disabled)
- [ ] SSL/TLS setup automation (Let's Encrypt)
- [ ] Nginx reverse proxy configuration
- [ ] Multi-tenancy support
- [ ] Backup/restore scripts for dashboards and configs
- [ ] Automated testing framework

### Known Issues
1. **Starlink Exporter**: Currently disabled/not implemented
   - Config files exist but service not active in `docker-compose.yml`
   - Placeholder metrics in `alerts.yml`

2. **MikroTik Exporter Network Mode**:
   - Uses `host` network mode (required for local MikroTik access)
   - Cannot use Docker DNS/service discovery
   - Prometheus must target `172.17.0.1:9436` (Docker bridge IP)

3. **Grafana Default Credentials**:
   - Hardcoded `admin/admin` in `docker-compose.yml`
   - Should use environment variable or secrets

4. **No Alerting Delivery**:
   - Alerts are evaluated but not sent anywhere
   - Requires Alertmanager setup

5. **InfluxDB Security**:
   - Default token exposed in config files
   - Should use Docker secrets in production

### Contributing
To add features or fix issues, modify the relevant configuration files and test thoroughly before deploying to production.

---

## 📝 Quick Reference

### Essential Commands

```bash
# Start all services
docker compose up -d

# Stop all services
docker compose down

# View logs
docker compose logs -f

# Restart specific service
docker compose restart <service-name>

# Rebuild custom exporter
docker compose up -d --build mikrotik-exporter

# Remove all data (⚠️ destructive)
docker compose down -v
```

### Key Files to Modify

| Task | File to Edit |
|------|-------------|
| Add/remove routers | `exporters/mikrotik_exporter/config.yml` |
| Change scrape targets | `prometheus/prometheus.yml` |
| Modify alert rules | `prometheus/alerts.yml` |
| Add dashboard | `grafana/dashboards/<name>.json` |
| Change InfluxDB retention | `docker-compose.yml` (INFLUXDB env vars) |
| Modify exporter logic | `exporters/custom_mikrotik/exporter.py` |

### Default Ports

| 3001 | Grafana UI |
| 9090 | Prometheus UI |
| 9436 | MikroTik Exporter metrics |
| 8086 | InfluxDB API |

---

## 📞 Support & Documentation

- **MikroTik RouterOS API**: https://help.mikrotik.com/docs/display/ROS/API
- **Prometheus Docs**: https://prometheus.io/docs/
- **Grafana Docs**: https://grafana.com/docs/
- **InfluxDB v2 Docs**: https://docs.influxdata.com/influxdb/v2/
- **Docker Compose Reference**: https://docs.docker.com/compose/

---

**Project Version**: 1.0  
**Last Updated**: November 2025  
**Maintained By**: Andrew  
**License**: Not specified (add LICENSE file if needed)
