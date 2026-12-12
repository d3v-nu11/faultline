def diagnose(gateway_ok, internet_ok, dns_ok):

    if gateway_ok is True and internet_ok is True and dns_ok is True:
        return "No faults detected by the current tests."

    elif internet_ok is True and dns_ok is False:
        return (
            "Possible DNS resolution failure.\n"
            "Recommendation: Check configured DNS servers."
        )

    elif internet_ok is True and dns_ok is True:
        return (
            "External connectivity and DNS are working.\n"
            "Gateway may block ICMP or could not be tested."
        )

    elif gateway_ok is True and internet_ok is False:
        return (
            "Possible upstream connectivity issue.\n"
            "Recommendation: Check router and WAN connectivity."
        )

    elif gateway_ok is False and internet_ok is False:
        return (
            "Possible local network or routing issue.\n"
            "Recommendation: Check adapter and gateway configuration."
        )

    else:
        return (
            "Insufficient evidence to determine the fault.\n"
            "Recommendation: Perform additional diagnostics."
        )