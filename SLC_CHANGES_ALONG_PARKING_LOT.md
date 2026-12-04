# SLC Changes Along with Parking Lot

### Driver Override During SLC Confirmation and Driver Override — IMPLEMENTED
**All cases applied only when Speed Limit Controller toggle is ON.**

---

#### 1 Cruise Not Engaged + Confirm Toggle OFF

- Cruise not engaged, toggle OFF, limit 55 → UI Sign: 55 MPH, Max/HUD: N/A, Banner: No.
   - Limit changes 55→70 → UI Sign: 70 MPH, Max/HUD: N/A, Banner: No.

**Behavior:** Cruise not engaged → no UI Max/HUD (cruise not set). Speed limit sign shows new limit immediately. No confirmation banner regardless of diff size.

---

#### 2 Cruise Engaged + Confirm Toggle OFF — No Driver Override

- Cruise engaged, toggle OFF, engage at limit 55 → UI Sign: 55 MPH, Max/HUD: 55 MPH, Banner: No.
   - Limit changes 55→70 (over 10 MPH) → UI Sign: 70 MPH, Max/HUD: 70 MPH (auto-applied), Banner: No.

**Behavior:** Toggle OFF → all changes auto-apply with no confirmation banner, regardless of diff size. UI Max follows slc_candidate.

---

#### 3 Cruise Engaged + Confirm Toggle OFF — Driver Override Active (+/-)

- Driver presses `+` 5x → cruise 75 MPH (limit 55) → UI Sign: 55 MPH, Max/HUD: 75 MPH (driver override), Banner: No.
   - Limit changes 55→80 (over 10 MPH) while override active → UI Sign: 80 MPH, Max/HUD: 75 MPH (override held), Banner: **Yes**.
     - `+` Accept → override cleared, Max/HUD: 80 MPH.
       - Limit changes 80→70 (10 MPH) → UI Sign: 70 MPH, Max/HUD: 70 MPH (auto-applied, toggle OFF).
     - `-` Deny → override stays, Max/HUD: 75 MPH (held).
       - Limit changes 80→70 (10 MPH) → UI Sign: 70 MPH, Max/HUD: 75 MPH (override held), Banner: **Yes** (override active forces banner).

**Behavior:** Driver override via `+`/`-`: driver's set speed becomes an override that can exceed slc_value. Override persists until accept/deny/timeout. Override active → ANY speed limit change triggers confirmation banner regardless of diff size or toggle state. Accept clears override and sets cruise to new limit. Deny keeps override active at override speed.

---

#### 4 Cruise Engaged + Confirm Toggle ON — No Driver Override

- Cruise engaged, toggle ON, engage at limit 45 → UI Sign: 45 MPH, Max/HUD: 45 MPH, Banner: No.
   - Limit changes 45→50 (10 MPH or less) → UI Sign: 50 MPH, Max/HUD: 50 MPH (auto-applied), Banner: No.
   - Limit changes 50→70 (over 10 MPH) → UI Sign: 70 MPH, Max/HUD: 50 MPH (gated), Banner: **Yes**.
     - `+` Accept → Max/HUD: 70 MPH.
       - Limit changes 70→75 (10 MPH or less) → UI Sign: 75 MPH, Max/HUD: 75 MPH (auto-applied).
     - `-` Deny → Max/HUD: 50 MPH.
       - Limit changes 70→75 (10 MPH or less) → UI Sign: 75 MPH, Max/HUD: 75 MPH (auto-applied after deny clears gate).

**Behavior:** Toggle ON → changes 10 MPH or less auto-apply with no banner; changes over 10 MPH require confirmation prompt. During prompt, UI Max stays gated at old confirmed limit while speed limit sign shows new limit immediately. Accept applies new limit; Deny keeps old limit.

---

#### 5 Cruise Engaged + Confirm Toggle ON — Driver Override Active (+/-)

- Driver presses `+` 5x → cruise 75 MPH (limit 70) → UI Sign: 70 MPH, Max/HUD: 75 MPH (driver override), Banner: No.
   - Limit changes 70→80 (10 MPH) while override active → UI Sign: 80 MPH, Max/HUD: 75 MPH (override held), Banner: **Yes** (override active forces banner).
     - `+` Accept → override cleared, Max/HUD: 80 MPH.
       - Limit changes 80→70 (10 MPH) → UI Sign: 70 MPH, Max/HUD: 70 MPH (auto-applied, toggle ON, diff 10 MPH or less).
     - `-` Deny → override stays, Max/HUD: 75 MPH (held).
       - Limit changes 80→70 (10 MPH) → UI Sign: 70 MPH, Max/HUD: 75 MPH (override held), Banner: **Yes** (override active).
   - Waiting (no action) while override active → UI Sign: Latest limit, Max/HUD: Override speed (held), Banner: **Yes**.
     - `+` Accept → Max/HUD: new limit.
     - `-` Deny → Max/HUD: override (held).
   - Timeout (30s) while override active → UI Sign: Latest limit, Max/HUD: Override speed (held), Banner: **Yes → Deny**.
     - Timeout → Deny → Max/HUD: override (held).

**Behavior:** Driver override via `+`/`-`: driver's set speed becomes an override that can exceed slc_value. Override active → ANY speed limit change triggers confirmation banner regardless of diff size > 10 MPH or confirm toggle state. Accept clears override and sets cruise to new limit. Deny keeps override active at override speed. Timeout (30s) → same as deny → override stays active.

---

#### Summary Rules

1. **Driver override via `+`/`-` buttons**: Driver's set speed becomes an override that can exceed slc_value. Override persists until accept/deny/timeout.
2. **Banner trigger when override active**: ANY speed limit change triggers confirmation banner (regardless of diff size > 10 MPH or confirm toggle state).
3. **Banner trigger when no override**: Confirmation only when toggle ON **and** diff > 10 MPH; otherwise auto-applies.
4. **Accept**: Driver override cleared, cruise set to new limit.
5. **Deny**: Driver override stays active, cruise stays at override speed.
6. **Timeout (30s)**: Same as deny → override stays active.

---

## Visual Diagrams

### Diagram 1: Cruise Not Engaged + Confirm Toggle OFF

```mermaid
flowchart TD
    classDef default fill:#e6ffe6,stroke:#4da64d,stroke-width:2px,rx:8,ry:8
    classDef banner fill:#ffe6e6,stroke:#cc4d4d,stroke-width:2px,rx:8,ry:8
    classDef normal fill:#e6ffe6,stroke:#4da64d,stroke-width:2px,rx:8,ry:8

    D1A["Cruise Not Engaged<br>Limit: 55 MPH"] -->|Toggle OFF| D1B["UI Sign: 55 MPH<br>Max/HUD: N/A<br>Banner: No"]
    D1B -->|Limit change<br>55 to 70| D1C[UI Sign: 70 MPH<br>Max/HUD: N/A<br>Banner: No]

    class D1A,D1B,D1C normal
```

---

### Diagram 2: Cruise Engaged + Confirm Toggle OFF — No Driver Override

```mermaid
flowchart TD
    classDef default fill:#e6ffe6,stroke:#4da64d,stroke-width:2px,rx:8,ry:8
    classDef banner fill:#ffe6e6,stroke:#cc4d4d,stroke-width:2px,rx:8,ry:8
    classDef normal fill:#e6ffe6,stroke:#4da64d,stroke-width:2px,rx:8,ry:8

    D2A["Cruise Engaged<br>Limit: 55 MPH"] -->|Toggle OFF| D2B[UI Sign: 55 MPH<br>Max/HUD: 55 MPH<br>Banner: No]
    D2B -->|Limit change<br>55 to 70 over 10 MPH| D2C[UI Sign: 70 MPH<br>Max/HUD: 70 MPH<br>Banner: No<br>Auto-applied]

    class D2A,D2B,D2C normal
```

---

### Diagram 3: Cruise Engaged + Confirm Toggle OFF — Driver Override Active

```mermaid
flowchart TD
    classDef default fill:#e6ffe6,stroke:#4da64d,stroke-width:2px,rx:8,ry:8
    classDef banner fill:#ffe6e6,stroke:#cc4d4d,stroke-width:2px,rx:8,ry:8
    classDef normal fill:#e6ffe6,stroke:#4da64d,stroke-width:2px,rx:8,ry:8
    classDef override fill:#ffe6cc,stroke:#ffa64d,stroke-width:2px,rx:8,ry:8

    D3A["Driver presses +<br>Cruise: 75 MPH<br>Limit: 55 MPH"] -->|Toggle OFF| D3B[UI Sign: 55 MPH<br>Max/HUD: 75 MPH<br>Banner: No<br>Driver Override]
    D3B -->|Limit change<br>55 to 80 over 10 MPH| D3C[UI Sign: 80 MPH<br>Max/HUD: 75 MPH<br>Banner: Yes<br>Override Held]
    D3C -->|+ Accept| D3D[Override Cleared<br>Max/HUD: 80 MPH]
    D3C -->|- Deny| D3E[Override Stays<br>Max/HUD: 75 MPH]
    D3D -->|Limit change<br>80 to 70 10 MPH| D3F[UI Sign: 70 MPH<br>Max/HUD: 70 MPH<br>Banner: No]
    D3E -->|Limit change<br>80 to 70 10 MPH| D3G[UI Sign: 70 MPH<br>Max/HUD: 75 MPH<br>Banner: Yes]

    class D3C,D3G banner
    class D3D,D3E,D3F normal
    class D3A override
```

---

### Diagram 4: Cruise Engaged + Confirm Toggle ON — No Driver Override

```mermaid
flowchart TD
    classDef default fill:#e6ffe6,stroke:#4da64d,stroke-width:2px,rx:8,ry:8
    classDef banner fill:#ffe6e6,stroke:#cc4d4d,stroke-width:2px,rx:8,ry:8
    classDef normal fill:#e6ffe6,stroke:#4da64d,stroke-width:2px,rx:8,ry:8
    classDef gated fill:#ffffe6,stroke:#e6e64d,stroke-width:2px,rx:8,ry:8

    D4A["Cruise Engaged<br>Limit: 45 MPH"] -->|Toggle ON| D4B[UI Sign: 45 MPH<br>Max/HUD: 45 MPH<br>Banner: No]
    D4B -->|Limit change<br>45 to 50 10 MPH or less| D4C[UI Sign: 50 MPH<br>Max/HUD: 50 MPH<br>Banner: No<br>Auto-applied]
    D4C -->|Limit change<br>50 to 70 over 10 MPH| D4D[UI Sign: 70 MPH<br>Max/HUD: 50 MPH<br>Banner: Yes<br>Gated]
    D4D -->|+ Accept| D4E[Max/HUD: 70 MPH]
    D4D -->|- Deny| D4F[Max/HUD: 50 MPH]
    D4E -->|Limit change<br>70 to 75 10 MPH or less| D4G[UI Sign: 75 MPH<br>Max/HUD: 75 MPH<br>Banner: No]
    D4F -->|Limit change<br>70 to 75 10 MPH or less| D4H[UI Sign: 75 MPH<br>Max/HUD: 75 MPH<br>Banner: No]

    class D4D banner
    class D4C gated
    class D4E,D4F,D4G,D4H normal
    class D4A normal
```

---

### Diagram 5: Cruise Engaged + Confirm Toggle ON — Driver Override Active

```mermaid
flowchart TD
    classDef default fill:#e6ffe6,stroke:#4da64d,stroke-width:2px,rx:8,ry:8
    classDef banner fill:#ffe6e6,stroke:#cc4d4d,stroke-width:2px,rx:8,ry:8
    classDef normal fill:#e6ffe6,stroke:#4da64d,stroke-width:2px,rx:8,ry:8
    classDef override fill:#ffe6cc,stroke:#ffa64d,stroke-width:2px,rx:8,ry:8
    classDef waiting fill:#e6e6ff,stroke:#b3b3ff,stroke-width:2px,rx:8,ry:8

    D5A["Driver presses +<br>Cruise: 75 MPH<br>Limit: 70 MPH"] -->|Toggle ON| D5B[UI Sign: 70 MPH<br>Max/HUD: 75 MPH<br>Banner: No<br>Driver Override]
    D5B -->|Limit change<br>70 to 80 10 MPH| D5C[UI Sign: 80 MPH<br>Max/HUD: 75 MPH<br>Banner: Yes<br>Override Held]
    D5C -->|+ Accept| D5D[Override Cleared<br>Max/HUD: 80 MPH]
    D5C -->|- Deny| D5E[Override Stays<br>Max/HUD: 75 MPH]
    D5D -->|Limit change<br>80 to 70 10 MPH| D5F[UI Sign: 70 MPH<br>Max/HUD: 70 MPH<br>Banner: No]
    D5E -->|Limit change<br>80 to 70 10 MPH| D5G[UI Sign: 70 MPH<br>Max/HUD: 75 MPH<br>Banner: Yes]
    D5B -->|No action Waiting| D5H[UI Sign: Latest Limit<br>Max/HUD: Override Held<br>Banner: Yes]
    D5H -->|+ Accept| D5I[Max/HUD: New Limit]
    D5H -->|- Deny| D5J[Max/HUD: Override Held]
    D5H -->|Timeout 30s| D5K[Banner: Yes to Deny<br>Max/HUD: Override Held]

    class D5C,D5G banner
    class D5D,D5E,D5F,D5I,D5J,D5K normal
    class D5H waiting
    class D5A override
```