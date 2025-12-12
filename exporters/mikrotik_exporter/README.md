# MikroTik Exporter Configuration

## Setup Instructions

### 1. Environment Variables

Copy the example environment file and update with your actual credentials:

```bash
cd exporters/mikrotik_exporter
cp .env.example .env
```

### 2. Edit `.env` file

Update the `.env` file with your actual MikroTik credentials and IP addresses:

```bash
# MikroTik Credentials
MIKROTIK_USERNAME=your_username
MIKROTIK_PASSWORD=your_password
MIKROTIK_PORT=8728

# Device IP Addresses
MIKROTIK_00_IP=192.168.194.196
MIKROTIK_R65_IP=10.0.0.2
# ... etc
```

### 3. Configuration File

The `config.yml` file uses environment variable substitution. Variables are referenced using `${VAR_NAME}` syntax:

```yaml
devices:
  - name: mikrotik_00
    address: ${MIKROTIK_00_IP}
    port: ${MIKROTIK_PORT}
    username: ${MIKROTIK_USERNAME}
    password: ${MIKROTIK_PASSWORD}
```

### 4. Security Notes

- **Never commit the `.env` file** to version control (it's already in `.gitignore`)
- The `.env.example` file is safe to commit and serves as a template
- Keep credentials secure and rotate them regularly
- Use strong passwords for production environments

### 5. Restart the Exporter

After updating the `.env` file, restart the mikrotik-exporter container:

```bash
docker compose restart mikrotik-exporter
```

## Adding New Devices

1. Add the device IP to `.env`:
   ```
   MIKROTIK_NEW_DEVICE_IP=192.168.1.100
   ```

2. Add the device to `config.yml`:
   ```yaml
   - name: mikrotik_new_device
     address: ${MIKROTIK_NEW_DEVICE_IP}
     port: ${MIKROTIK_PORT}
     username: ${MIKROTIK_USERNAME}
     password: ${MIKROTIK_PASSWORD}
   ```

3. Restart the exporter:
   ```bash
   docker compose restart mikrotik-exporter
   ```
