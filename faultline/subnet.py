import ipaddress


def analyse_subnet(address, prefix):
    try:
        interface = ipaddress.IPv4Interface(
            f"{address}/{prefix}"
        )

        network = interface.network

        if network.prefixlen >= 31:
            first_host = network.network_address
            last_host = network.broadcast_address
            usable_hosts = network.num_addresses
        else:
            first_host = network.network_address + 1
            last_host = network.broadcast_address - 1
            usable_hosts = network.num_addresses - 2

        return {
            "address": str(interface.ip),
            "prefix": network.prefixlen,
            "subnet_mask": str(network.netmask),
            "wildcard_mask": str(network.hostmask),
            "network_address": str(network.network_address),
            "broadcast_address": str(network.broadcast_address),
            "first_host": str(first_host),
            "last_host": str(last_host),
            "total_addresses": network.num_addresses,
            "usable_hosts": usable_hosts,
            "link_local": interface.ip.is_link_local
        }

    except ValueError:
        return None