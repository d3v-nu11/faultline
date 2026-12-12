# Architecture

Faultline uses the Python standard library and platform-specific operating system utilities. The implementation lives in the `faultline/` package. The source directory remains directly executable through the compatibility entry point `main.py`. Legacy root-level modules alias the corresponding package modules so existing tests and source imports continue to work. The wheel and portable builder package the same implementation without bundling reports or unrelated project files.

```mermaid
flowchart TD
    A[CLI / main.py] --> B[Configuration collection]
    A --> C[Connectivity checks]
    A --> D[Performance and routing]
    B --> E[Platform backends]
    C --> E
    D --> E
    B --> F[Evidence collection]
    C --> F
    D --> F
    F --> G[Advanced diagnosis]
    G --> H[Terminal output]
    F --> I[Investigation record]
    G --> I
    I --> J{Private export?}
    J -->|Yes| K[Allowlist-based filtering]
    J -->|No| L[Report writers]
    K --> L
    L --> M[JSON / text / HTML]
    M --> N[History and comparison via JSON]
```

## Module boundaries

| Responsibility | Modules |
| --- | --- |
| CLI / orchestration / display | `cli`, `main`, `terminal_ui` |
| Environment and configuration | `system_info`, `adapters`, `subnet`, `dhcp`, `configuration`, `configuration_report` |
| Connectivity and measurements | `network`, `performance`, `route_trace` |
| Linux backends | `linux_adapters`, `linux_configuration`, `linux_network`, `linux_performance`, `linux_resolver`, `linux_route` |
| Diagnostic logic | `diagnosis`, `advanced_diagnosis` |
| Investigation lifecycle | `investigation`, `reporting`, `privacy`, `history`, `comparison`, `report_commands` |

## Evidence semantics

Boolean evidence uses three states: `True` (supported positive observation), `False` (observed negative result), `None` (unavailable or not established). A negative ICMP response alone does not prove the gateway is unreachable. External TCP, DNS and route results can supply independent supporting evidence. Confidence labels are rule-based descriptions, not calibrated probabilities.

Linux resolver data is distinguished from interface DNS configuration. `/etc/resolv.conf` may list a local stub or forwarding resolver rather than upstream DNS servers. Missing DHCP metadata does not establish that DHCP is disabled. On Linux the performance probes run concurrently; on Windows they run sequentially.

## Reports and compatibility

Schema version 1 records an investigation ID, UTC timestamp, tool version, mode, and diagnostic sections. JSON is the source for history and comparisons; text and HTML are human-readable exports. Optional fields may be unavailable in older reports or omitted by privacy filtering. Comparisons are observational, not controlled experiments. The report directory is selected at runtime by `FAULTLINE_REPORT_DIR`, or the source/installed/portable default documented in the README. Existing report files are not migrated automatically.
