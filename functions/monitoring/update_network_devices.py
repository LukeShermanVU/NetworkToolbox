import requests
import urllib3

# ===============================
# Configuration - EDIT THESE
# ===============================
LIBRENMS_URL = "https://pcl01librenms01.vuhl.root.mrc.local/"   # e.g., "http://librenms.local"
API_TOKEN = "27fe15d38bb698198ccc9edba54d9540"
OUTPUT_FILE = "resources/network_devices.txt"

# If your LibreNMS uses a self-signed cert and you want to skip validation:
VERIFY_SSL = False  # Set to True if you want proper SSL validation

# ===============================
# Script
# ===============================
def get_devices():
    headers = {
        "X-Auth-Token": API_TOKEN
    }
    devices_endpoint = f"{LIBRENMS_URL}/api/v0/devices"

    try:
        response = requests.get(devices_endpoint, headers=headers, timeout=10, verify=VERIFY_SSL)

        if response.status_code == 200:
            data = response.json()
            devices = data.get("devices", [])

            device_list = []
            for device in devices:
                hostname = device.get("hostname", "unknown")
                ip = device.get("ip", None) or device.get("ipAddress", None)

                if ip:  # only include if an IP is found
                    device_list.append((hostname, ip))

            # Save in Python list-of-tuples format
            with open(OUTPUT_FILE, "w") as f:
                f.write("[\n")
                for idx, (hostname, ip) in enumerate(device_list):
                    comma = "," if idx < len(device_list) - 1 else ""
                    f.write(f'    ("{hostname}", "{ip}"){comma}\n')
                f.write("]\n")

            print(f"✅ Saved {len(device_list)} devices to {OUTPUT_FILE}")
        else:
            print(f"⚠️ Failed to get devices: {response.status_code}")
            print(response.text)

    except requests.exceptions.RequestException as e:
        print(f"❌ Connection error: {e}")


if __name__ == "__main__":
    if not VERIFY_SSL:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    get_devices()
