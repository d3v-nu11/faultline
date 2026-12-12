import platform
import socket


def get_os():
    return platform.system()


def get_environment():
    """Identify WSL without claiming other Linux installations are physical."""
    operating_system = get_os()
    if operating_system == "Windows":
        return "Windows"
    if operating_system == "Linux":
        release = platform.release().lower()
        if "microsoft" in release or "wsl" in release:
            return "WSL"
        return "Linux (non-WSL detected)"
    return None


def get_hostname():
    return platform.node()


def get_ip_address():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as connection:
            connection.connect(("1.1.1.1", 80))
            return connection.getsockname()[0]

    except OSError:
        return "Unable to determine"