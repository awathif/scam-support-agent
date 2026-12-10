# Architecture

```mermaid
flowchart LR
    C["Customer in simulator"] --> S["Authenticated POST /message"]
    S --> L["Local classifier and case state"]
    L -->|"Language and intent tags"| M["Optional Luna intent advice"]
    M -->|"Validated intent or handover"| L
    L --> V["Case-scoped verification"]
    V <-->|"OTP plus two answers"| T["Simulator tool API"]
    V --> I["Masked investigation"]
    I <-->|"Read evidence"| T
    I --> P["Deterministic Annex A policy"]
    L -->|"Mandatory handover or standard reply"| R["Reply and staff summary"]
    P --> R
    P -->|"Permitted action"| T
    P -->|"Submit proposal"| T
    T -->|"Staff console"| H["Human reviewer"]
    H -->|"Recorded review"| B["Per-action stage rules"]
    B --> P
    S --> A["Hash chain and signed checkpoint"]
    P --> A
    R --> A
    B --> A
```
