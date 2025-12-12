import time
import os
import subprocess
import logging
import sys
from prometheus_client import start_http_server, Gauge
from librouteros import connect

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

import re

# Metrics
CPU_LOAD = Gauge('routeros_cpu_total', 'CPU load in percent', ['router', 'address'])
MEMORY_USED = Gauge('routeros_system_memory_used_bytes', 'Memory used in bytes', ['router', 'address'])
MEMORY_TOTAL = Gauge('routeros_system_memory_total_bytes', 'Total memory in bytes', ['router', 'address'])
UPTIME = Gauge('routeros_system_uptime_seconds', 'System uptime in seconds', ['router', 'address'])
RX_BYTES = Gauge('routeros_interface_rx_bytes', 'Interface RX bytes', ['router', 'address', 'name'])
TX_BYTES = Gauge('routeros_interface_tx_bytes', 'Interface TX bytes', ['router', 'address', 'name'])
RX_PACKETS = Gauge('routeros_interface_rx_packets', 'Interface RX packets', ['router', 'address', 'name'])
TX_PACKETS = Gauge('routeros_interface_tx_packets', 'Interface TX packets', ['router', 'address', 'name'])
INTERFACE_RUNNING = Gauge('routeros_interface_running', 'Interface running status (1=yes, 0=no)', ['router', 'address', 'name'])
INTERFACE_DISABLED = Gauge('routeros_interface_disabled', 'Interface disabled status (1=yes, 0=no)', ['router', 'address', 'name'])
STARLINK_PING = Gauge('starlink_ping_latency_ms', 'Ping latency to Starlink/Internet in ms', ['router', 'address', 'target'])
HOTSPOT_ACTIVE = Gauge('routeros_hotspot_active_users', 'Active hotspot users', ['router', 'address'])
PPPOE_ACTIVE = Gauge('routeros_pppoe_active', 'Active PPPoE sessions', ['router', 'address'])
NEIGHBOR_COUNT = Gauge('routeros_neighbor_count', 'Number of neighbors', ['router', 'address'])

def parse_uptime(uptime_str):
    """Parse Mikrotik uptime string (e.g., 1w2d3h4m5s) to seconds."""
    if not uptime_str:
        return 0
    
    # Handle simple seconds format if applicable
    if isinstance(uptime_str, (int, float)):
        return int(uptime_str)

    # Regex for w, d, h, m, s
    # Mikrotik format: 4w1d2h3m4s
    regex = r'((?P<w>\d+)w)?((?P<d>\d+)d)?((?P<h>\d+)h)?((?P<m>\d+)m)?((?P<s>\d+)s)?'
    match = re.match(regex, str(uptime_str))
    if not match:
        return 0
    
    parts = match.groupdict()
    seconds = 0
    if parts['w']: seconds += int(parts['w']) * 604800
    if parts['d']: seconds += int(parts['d']) * 86400
    if parts['h']: seconds += int(parts['h']) * 3600
    if parts['m']: seconds += int(parts['m']) * 60
    if parts['s']: seconds += int(parts['s'])
    return seconds

def ping_host(host):
    """Ping a host and return latency in ms, or 0 if failed."""
    try:
        # Use system ping command
        output = subprocess.check_output(['ping', '-c', '1', '-W', '1', host], stderr=subprocess.STDOUT)
        # Extract time=... ms
        match = re.search(r'time=([\d.]+)', output.decode('utf-8'))
        if match:
            return float(match.group(1))
    except Exception:
        pass
    return 0.0

def sanitize(text):
    """Sanitize text to ensure valid UTF-8, replacing invalid characters."""
    if text is None:
        return "unknown"
    try:
        if isinstance(text, bytes):
            return text.decode('utf-8', 'replace')
        return str(text).encode('utf-8', 'replace').decode('utf-8')
    except Exception:
        return "invalid_utf8"

import yaml

def load_config(config_file):
    with open(config_file, 'r') as f:
        config_content = f.read()
    
    # Substitute environment variables in the config
    # Replace ${VAR_NAME} with the actual environment variable value
    import re
    
    def replace_env_var(match):
        var_name = match.group(1)
        return os.getenv(var_name, match.group(0))  # Return original if not found
    
    # Match ${VAR} pattern
    config_content = re.sub(r'\$\{([A-Z_][A-Z0-9_]*)\}', replace_env_var, config_content)
    
    return yaml.safe_load(config_content)

def collect():
    config = load_config('/etc/mikrotik/config.yml')
    devices = config.get('devices', [])

    for device in devices:
        name = device.get('name')
        host = device.get('address')
        user = device.get('username')
        password = device.get('password')
        port = int(device.get('port', 8728))

        if not host or not user or not password:
            logging.error(f"Skipping device {name}: missing credentials")
            continue

        try:
            logging.info(f"Connecting to {name} ({host}:{port})")
            api = connect(username=user, password=password, host=host, port=port)
            
            # System Resource
            try:
                resources = list(api(cmd='/system/resource/print'))
                if resources:
                    res = resources[0]
                    CPU_LOAD.labels(router=name, address=host).set(res.get('cpu-load', 0))
                    total_mem = res.get('total-memory', 0)
                    free_mem = res.get('free-memory', 0)
                    MEMORY_USED.labels(router=name, address=host).set(total_mem - free_mem)
                    MEMORY_TOTAL.labels(router=name, address=host).set(total_mem)
                    UPTIME.labels(router=name, address=host).set(parse_uptime(res.get('uptime')))
            except Exception as e:
                logging.error(f"Error collecting system resources for {name}: {e}")

            # Interfaces
            try:
                interfaces = api(cmd='/interface/print')
                for iface in interfaces:
                    iname = sanitize(iface.get('name'))
                    if not iname: continue

                    RX_BYTES.labels(router=name, address=host, name=iname).set(int(iface.get('rx-byte', 0)))
                    TX_BYTES.labels(router=name, address=host, name=iname).set(int(iface.get('tx-byte', 0)))
                    RX_PACKETS.labels(router=name, address=host, name=iname).set(int(iface.get('rx-packet', 0)))
                    TX_PACKETS.labels(router=name, address=host, name=iname).set(int(iface.get('tx-packet', 0)))
                    
                    # Status metrics
                    running = 1 if iface.get('running') else 0
                    disabled = 1 if iface.get('disabled') else 0
                    INTERFACE_RUNNING.labels(router=name, address=host, name=iname).set(running)
                    INTERFACE_DISABLED.labels(router=name, address=host, name=iname).set(disabled)
            except Exception as e:
                logging.error(f"Error collecting interface stats for {name}: {e}")

            # Collect Ping (Starlink/Internet)
            # Pinging 8.8.8.8 as a proxy for internet connectivity
            latency = ping_host('8.8.8.8')
            STARLINK_PING.labels(router=name, address=host, target='8.8.8.8').set(latency)

            # Collect Hotspot Active Users
            try:
                hotspot = list(api(cmd='/ip/hotspot/active/print'))
                HOTSPOT_ACTIVE.labels(router=name, address=host).set(len(hotspot))
            except Exception as e:
                logging.error(f"Error collecting hotspot stats for {name}: {e}")
                HOTSPOT_ACTIVE.labels(router=name, address=host).set(0)

            # Collect PPPoE Active Sessions
            try:
                pppoe = list(api(cmd='/ppp/active/print'))
                PPPOE_ACTIVE.labels(router=name, address=host).set(len(pppoe))
            except Exception as e:
                logging.error(f"Error collecting PPPoE stats for {name}: {e}")
                PPPOE_ACTIVE.labels(router=name, address=host).set(0)

            # Collect Neighbor Count
            try:
                neighbors = list(api(cmd='/ip/neighbor/print'))
                NEIGHBOR_COUNT.labels(router=name, address=host).set(len(neighbors))
            except Exception as e:
                logging.error(f"Error collecting neighbor stats for {name}: {e}")
                NEIGHBOR_COUNT.labels(router=name, address=host).set(0)

            api.close()

        except Exception as e:
            logging.error(f"Connection failed to {name}: {e}")

if __name__ == '__main__':
    logging.info("Starting Custom Mikrotik Exporter on port 9436")
    start_http_server(9436)
    while True:
        collect()
        time.sleep(15)
