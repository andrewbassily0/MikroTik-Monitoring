# DNS Setup Guide for Grafana Access

## Step 1: Add DNS A Record

To make your Grafana accessible via a domain name, you need to add a DNS A record pointing to your server's IP address.

### Your Public IP Address (For DNS Record)
```
197.43.33.132
```

> [!IMPORTANT]
> This is your **public/global IP address** that should be used in your DNS A record for external access from the internet.

### DNS Configuration Steps

#### Option A: Using Your Domain Registrar (e.g., GoDaddy, Namecheap, Cloudflare)

1. **Log in to your domain registrar's control panel**

2. **Navigate to DNS Management** (might be called "DNS Settings", "DNS Records", or "Manage DNS")

3. **Add a new A Record** with these details:
   ```
   Type:     A
   Name:     grafana (or monitoring, or @ for root domain)
   Value:    192.168.1.14
   TTL:      3600 (or Auto)
   ```

4. **Examples for different scenarios:**

   | Desired URL | Record Name | Points To |
   |-------------|-------------|-----------|
   | `grafana.yourdomain.com` | `grafana` | `197.43.33.132` |
   | `monitoring.yourdomain.com` | `monitoring` | `197.43.33.132` |
   | `yourdomain.com` | `@` | `197.43.33.132` |

5. **Save the record**

#### Option B: Using Cloudflare (Recommended for additional features)

1. Log in to [Cloudflare Dashboard](https://dash.cloudflare.com)
2. Select your domain
3. Go to **DNS** → **Records**
4. Click **Add record**
5. Configure:
   - **Type**: A
   - **Name**: grafana (or your preferred subdomain)
   - **IPv4 address**: 197.43.33.132
   - **Proxy status**: 🟠 DNS only (turn OFF the orange cloud for now)
   - **TTL**: Auto
6. Click **Save**

### Step 2: Verify DNS Propagation

After adding the DNS record, it may take a few minutes to a few hours to propagate. You can check if it's working:

#### Using Command Line:
```bash
# Check if DNS is resolving
nslookup grafana.yourdomain.com

# Or using dig
dig grafana.yourdomain.com
```

#### Using Online Tools:
- [DNS Checker](https://dnschecker.org)
- [What's My DNS](https://www.whatsmydns.net)

Expected result: The DNS should resolve to `197.43.33.132`

### Step 3: Router/Firewall Configuration (Required for External Access)

For external access (from outside your local network), you need to forward ports:

1. **Log in to your router** (usually at `192.168.1.1` or `192.168.0.1`)

2. **Find Port Forwarding settings** (might be under "NAT", "Virtual Server", or "Applications")

3. **Add port forwarding rules:**

   | Service | External Port | Internal IP | Internal Port | Protocol |
   |---------|---------------|-------------|---------------|----------|
   | HTTP | 80 | 192.168.1.14 | 80 | TCP |
   | HTTPS | 443 | 192.168.1.14 | 443 | TCP |

4. **Save and apply** the settings

### Step 4: Test Current Access

Once DNS is configured, you can test access to Grafana:

**From Local Network:**
```
http://192.168.1.14:3001
```

**After DNS setup (before SSL):**
```
http://grafana.yourdomain.com:3001
```

**After full setup (with Nginx + SSL):**
```
https://grafana.yourdomain.com
```

---

## What's Your Domain Name?

Before proceeding with the Nginx and SSL setup, please provide:

1. **Your domain name** (e.g., `example.com`)
2. **Preferred subdomain** (e.g., `grafana`, `monitoring`, or none for root domain)

Once you've added the DNS record and it's propagated, we'll proceed with setting up Nginx reverse proxy and SSL certificates.

---

## Quick Reference

| Item | Value |
|------|-------|
| Public IP (for DNS) | `197.43.33.132` |
| Local Server IP | `192.168.1.14` |
| Current Grafana Port | `3001` |
| Ports to Forward | `80` (HTTP), `443` (HTTPS) |
| DNS Record Type | `A` |

---

## Next Steps

After DNS is configured:
1. ✅ DNS A record added
2. ⏳ Set up Nginx reverse proxy
3. ⏳ Configure SSL certificate
4. ⏳ Access Grafana via `https://your-domain.com`
