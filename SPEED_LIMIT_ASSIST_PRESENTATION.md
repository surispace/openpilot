# Speed Limit Assist (SLC)

Your car reads the road's speed limit and sets cruise for you:

> **Cruise speed = posted limit + your offset**

On a 55 road with a +5 offset, it cruises at 60. Below is every case, with colored flow diagrams and a comma 3X-style screen so it is easy to picture.

> The screens below are styled HTML. For the full look, open this file in an HTML-capable Markdown viewer (or a browser export).

<style>
.c3x{max-width:660px;margin:16px auto;border-radius:20px;padding:16px 18px 18px;
  background:radial-gradient(140% 120% at 50% 0%,#16223a 0%,#0b1220 55%,#080d17 100%);
  box-shadow:0 18px 40px rgba(0,0,0,.5),inset 0 0 0 1px #26324c;
  font-family:ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif}
.c3x-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;
  color:#6f80a4;font-size:10px;letter-spacing:.18em;text-transform:uppercase}
.c3x-screen{position:relative;height:172px;border-radius:14px;overflow:hidden;border:1px solid #22304a;
  background:linear-gradient(180deg,#1b2740 0%,#101828 60%,#0b111d 100%)}
.c3x-road{position:absolute;left:50%;top:0;bottom:0;width:150px;transform:translateX(-50%);
  background:linear-gradient(180deg,#2b3a58 0%,#1a2438 100%);opacity:.35}
.c3x-line{position:absolute;left:50%;top:12px;bottom:12px;width:2px;transform:translateX(-50%);
  background:repeating-linear-gradient(180deg,#d9e2f2 0 10px,transparent 10px 20px);opacity:.5}
.c3x-stack{position:absolute;top:12px;left:14px;display:flex;flex-direction:column;gap:8px;align-items:flex-start}
.c3x-badge{min-width:96px;padding:7px 12px;border-radius:12px;text-align:center}
.c3x-label{font-size:9px;letter-spacing:.16em}
.c3x-num{font-size:24px;font-weight:800;line-height:1}
.c3x-max{background:#0b1424;border:1px solid #2ecc71;box-shadow:0 0 16px rgba(46,204,113,.25)}
.c3x-max .c3x-label{color:#7ff0b0}
.c3x-max .c3x-num{color:#2ecc71}
.c3x-max.blue{border-color:#3498db;box-shadow:0 0 16px rgba(52,152,219,.25)}
.c3x-max.blue .c3x-label{color:#9fd2ff}
.c3x-max.blue .c3x-num{color:#3498db}
.c3x-max.grey{border-color:#3a4660;box-shadow:none}
.c3x-max.grey .c3x-label{color:#8a97b5}
.c3x-max.grey .c3x-num{color:#8a97b5}
.c3x-max.amber{border-color:#f1c40f;box-shadow:0 0 16px rgba(241,196,15,.2)}
.c3x-max.amber .c3x-label{color:#ffe08a}
.c3x-max.amber .c3x-num{color:#f1c40f}
.c3x-limit{background:#f6f1e6;border:1px solid #c9b889;box-shadow:0 8px 18px rgba(0,0,0,.4)}
.c3x-limit .c3x-label{color:#8a7a52}
.c3x-limit .c3x-num{color:#161616;font-weight:900}
.c3x-override{font-size:9px;font-weight:700;letter-spacing:.12em;color:#9fd2ff;
  background:rgba(52,152,219,.18);border:1px solid #3498db;border-radius:999px;padding:2px 8px}
.c3x-banner{position:absolute;left:50%;bottom:12px;transform:translateX(-50%);width:min(80%,380px);
  padding:9px 14px;border-radius:12px;background:rgba(46,204,113,.18);
  border:1px solid rgba(46,204,113,.85);text-align:center;backdrop-filter:blur(6px)}
.c3x-banner b{display:block;font-size:12.5px;font-weight:700;color:#c8ffdf}
.c3x-banner span{font-size:11px;color:#e2ffee}
.c3x-note{position:absolute;left:14px;bottom:12px;font-size:10px;color:#8a97b5;letter-spacing:.06em}
</style>

---

## How to read the colors

| Color | Means |
|-------|-------|
| **GREEN** | Happens automatically; the "Speed Limit Changed" banner is green |
| **AMBER** | Waiting for your decision (flow diagram) |
| **RED** | You denied, or the car holds your speed |
| **BLUE** | Your own `+` / `-` override |
| **GREY** | Cruise is off |

## The words on the screen

- **LIMIT** — the real posted limit (your offset may be shown under it).
- **MAX** — the speed the car is actually holding (it sits **above** the limit sign).
- **Banner** — a prompt to **Accept** (`+`) or **Deny** (`-`).

### The comma 3X screen

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-badge c3x-max"><div class="c3x-label">MAX</div><div class="c3x-num">60</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">55</div></div>
    </div>
    <div class="c3x-banner"><b>Speed limit changed to 70</b><span>+ Accept&nbsp;&nbsp;&nbsp;- Deny</span></div>
  </div>
</div>

---

## Where these settings live

Everything is under **Settings → Driving Controls → GAS / BRAKE → Speed Limit Controller** (the setting is called "Speed Limit Controller"; this guide calls it Speed Limit Assist).

> Below, **SLC** is shorthand for **Settings → Driving Controls → GAS / BRAKE → Speed Limit Controller**.

| Setting | What it controls | Where exactly |
|---------|------------------|---------------|
| **Speed Limit Controller** | Master on/off for the feature | GAS / BRAKE → Speed Limit Controller |
| **Match Speed Limit on Engage** | SET uses the limit + offset (ON) or your current speed (OFF) | … → Speed Limit Changes |
| **Confirm New Speed Limits** → **Lower Limits** / **Higher Limits** | Ask before a lower / higher limit | … → Speed Limit Changes |
| **Speed Offsets** (1–7) | How far above/below the limit you drive | … → Speed Limit Offsets |
| **Show Speed Limit Offset** | Offset under the sign (ON) or added into the number (OFF) | … → Visual Settings |
| **Override Speed** | Gas-pedal speed behavior (**not** the `+` / `-` buttons) | … → Speed Limit Controller |

- The `+` / `-` override needs **no setting** — it is always available while engaged.
- The low-speed floor (25) is **built in**, not a setting.

---

## 1. Cruise off, the sign updates on its own

Cruise is off. The sign shows the limit and changes instantly. There is no MAX and no banner.

> **Settings used:** **SLC → Speed Limit Controller** ON (no MAX or banner while disengaged).

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif","fontSize":"13px","lineColor":"#8a97a8","primaryColor":"#f1f5fa","primaryTextColor":"#1f2937","primaryBorderColor":"#b0bec5","tertiaryColor":"#f7fafc","edgeLabelBackground":"#ffffff"},"themeCSS":".node rect,.node polygon,.node circle{rx:10;ry:10;stroke-width:2px;} .nodeLabel{font-weight:600;} .edgePath .path{stroke-width:2.2px;} .marker{fill:#8a97a8;} .node{filter:drop-shadow(0 2px 3px rgba(15,23,42,.18));}"}}%%
flowchart LR
  classDef default fill:#f1f5fa,stroke:#c3ced9,color:#1f2937
  A([Cruise OFF]) --> B[LIMIT 55]
  B --> C[Road limit becomes 70]
  C --> D[LIMIT 70 instantly<br/>no MAX, no banner]
  classDef grey fill:#e8ecf1,stroke:#9aa7b8,color:#2c3e50
  classDef green fill:#d4f5e2,stroke:#27ae60,color:#145a32
  class A grey
  class B,C,D green
```

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-badge c3x-max grey"><div class="c3x-label">MAX</div><div class="c3x-num">--</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">70</div></div>
    </div>
  </div>
</div>

---

## 2. Press SET to drive the limit

SET engages cruise at the **limit + your offset**. If there is no limit (or it is below 25), SET uses your current speed instead.

> **Settings used:** **SLC → Speed Limit Controller** ON; **SLC → Speed Limit Changes → Match Speed Limit on Engage** (ON = limit + offset, OFF = current speed); **SLC → Speed Limit Offsets**; **SLC → Visual Settings → Show Speed Limit Offset** only changes how the sign is drawn.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif","fontSize":"13px","lineColor":"#8a97a8","primaryColor":"#f1f5fa","primaryTextColor":"#1f2937","primaryBorderColor":"#b0bec5","tertiaryColor":"#f7fafc","edgeLabelBackground":"#ffffff"},"themeCSS":".node rect,.node polygon,.node circle{rx:10;ry:10;stroke-width:2px;} .nodeLabel{font-weight:600;} .edgePath .path{stroke-width:2.2px;} .marker{fill:#8a97a8;} .node{filter:drop-shadow(0 2px 3px rgba(15,23,42,.18));}"}}%%
flowchart LR
  classDef default fill:#f1f5fa,stroke:#c3ced9,color:#1f2937
  A([Cruise OFF<br/>LIMIT 55]) --> B([Press SET])
  B --> C{Match Speed Limit ON?}
  C -- Yes --> D[LIMIT 55<br/>MAX 55 + offset<br/>engaged]
  C -- No --> E[MAX = current speed<br/>engaged]
  classDef amber fill:#fdefc7,stroke:#e0b020,color:#7a5c00
  classDef green fill:#d4f5e2,stroke:#27ae60,color:#145a32
  class B amber
  class D,E green
```

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-badge c3x-max"><div class="c3x-label">MAX</div><div class="c3x-num">60</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">55</div></div>
    </div>
  </div>
</div>

---

## 3. Press RES to bring back your last speed

RES restores the speed you used last time and marks it as your override. A later limit change will ask you.

> **Settings used:** **SLC → Speed Limit Controller** ON. RES ignores **SLC → Speed Limit Changes → Match Speed Limit on Engage** — it always restores your last speed.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif","fontSize":"13px","lineColor":"#8a97a8","primaryColor":"#f1f5fa","primaryTextColor":"#1f2937","primaryBorderColor":"#b0bec5","tertiaryColor":"#f7fafc","edgeLabelBackground":"#ffffff"},"themeCSS":".node rect,.node polygon,.node circle{rx:10;ry:10;stroke-width:2px;} .nodeLabel{font-weight:600;} .edgePath .path{stroke-width:2.2px;} .marker{fill:#8a97a8;} .node{filter:drop-shadow(0 2px 3px rgba(15,23,42,.18));}"}}%%
flowchart LR
  classDef default fill:#f1f5fa,stroke:#c3ced9,color:#1f2937
  A([Cruise OFF<br/>last speed 45]) --> B([Press RES])
  B --> C{Previous speed?}
  C -- Yes --> D[LIMIT 55<br/>MAX 45 restored<br/>override active]
  C -- No --> E[Alert: Press Set to Engage]
  D --> F{Road limit changes?}
  F -- Yes --> G[Banner: + accept / - deny]
  classDef blue fill:#d6e9fb,stroke:#3498db,color:#1b4f72
  classDef red fill:#fbdcd8,stroke:#e74c3c,color:#7b241c
  classDef amber fill:#fdefc7,stroke:#e0b020,color:#7a5c00
  class D blue
  class E red
  class G amber
```

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-override">OVERRIDE</div>
      <div class="c3x-badge c3x-max blue"><div class="c3x-label">MAX</div><div class="c3x-num">45</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">55</div></div>
    </div>
  </div>
</div>

---

## 4. Confirm off, no override: it just follows

With confirmations off, every limit change applies automatically.

> **Settings used:** **SLC → Speed Limit Controller** ON; **SLC → Speed Limit Changes → Confirm New Speed Limits** **OFF** (both Lower Limits and Higher Limits off).

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif","fontSize":"13px","lineColor":"#8a97a8","primaryColor":"#f1f5fa","primaryTextColor":"#1f2937","primaryBorderColor":"#b0bec5","tertiaryColor":"#f7fafc","edgeLabelBackground":"#ffffff"},"themeCSS":".node rect,.node polygon,.node circle{rx:10;ry:10;stroke-width:2px;} .nodeLabel{font-weight:600;} .edgePath .path{stroke-width:2.2px;} .marker{fill:#8a97a8;} .node{filter:drop-shadow(0 2px 3px rgba(15,23,42,.18));}"}}%%
flowchart LR
  classDef default fill:#f1f5fa,stroke:#c3ced9,color:#1f2937
  A([Engaged at 55<br/>Confirm OFF]) --> B[Road limit 55 to 70]
  B --> C[MAX 70 automatically<br/>no banner]
  classDef green fill:#d4f5e2,stroke:#27ae60,color:#145a32
  class C green
```

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-badge c3x-max"><div class="c3x-label">MAX</div><div class="c3x-num">70</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">70</div></div>
    </div>
    <div class="c3x-banner"><b>Speed Limit Changed 70</b><span>auto-applied</span></div>
  </div>
</div>

---

## 5. Confirm off, you used `+` / `-`: your speed is held

Press `+` to go faster (or `-` to go slower). Your speed is held. Any limit change now asks you.

> **Settings used:** **SLC → Speed Limit Controller** ON; **SLC → Speed Limit Changes → Confirm New Speed Limits** **OFF**; **SLC → Speed Limit Offsets** set the limit+offset baseline. The `+` / `-` override itself has no setting.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif","fontSize":"13px","lineColor":"#8a97a8","primaryColor":"#f1f5fa","primaryTextColor":"#1f2937","primaryBorderColor":"#b0bec5","tertiaryColor":"#f7fafc","edgeLabelBackground":"#ffffff"},"themeCSS":".node rect,.node polygon,.node circle{rx:10;ry:10;stroke-width:2px;} .nodeLabel{font-weight:600;} .edgePath .path{stroke-width:2.2px;} .marker{fill:#8a97a8;} .node{filter:drop-shadow(0 2px 3px rgba(15,23,42,.18));}"}}%%
flowchart LR
  classDef default fill:#f1f5fa,stroke:#c3ced9,color:#1f2937
  A([Engaged at 55]) --> B([Press + up to 75])
  B --> C[LIMIT 55 / MAX 75<br/>override]
  C --> D[Road limit becomes 80]
  D --> E[Banner: + accept / - deny]
  E -- + --> F[Accept: override cleared<br/>MAX 80]
  E -- - --> G[Deny: keep MAX 75]
  classDef blue fill:#d6e9fb,stroke:#3498db,color:#1b4f72
  classDef amber fill:#fdefc7,stroke:#e0b020,color:#7a5c00
  classDef green fill:#d4f5e2,stroke:#27ae60,color:#145a32
  classDef red fill:#fbdcd8,stroke:#e74c3c,color:#7b241c
  class C blue
  class E amber
  class F green
  class G red
```

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-override">OVERRIDE</div>
      <div class="c3x-badge c3x-max blue"><div class="c3x-label">MAX</div><div class="c3x-num">75</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">80</div></div>
    </div>
    <div class="c3x-banner"><b>Speed limit changed to 80</b><span>+ Accept&nbsp;&nbsp;&nbsp;- Deny</span></div>
  </div>
</div>

You can also go **below** the limit. On a 30 road, pressing `-` to 24 keeps 24 (no banner until the limit changes).

---

## 6. Confirm on, no override: small changes pass, big ones ask

With confirmations on, a change of **10 or less** applies by itself. A bigger change shows the banner.

> **Settings used:** **SLC → Speed Limit Controller** ON; **SLC → Speed Limit Changes → Confirm New Speed Limits** **ON** → **Lower Limits** and/or **Higher Limits** (each direction is chosen separately). The 10-unit threshold is built in.

**Small change (10 or less) — auto-applied, green banner:**

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-badge c3x-max"><div class="c3x-label">MAX</div><div class="c3x-num">50</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">50</div></div>
    </div>
    <div class="c3x-banner"><b>Speed Limit Changed 50</b><span>auto-applied</span></div>
  </div>
</div>

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif","fontSize":"13px","lineColor":"#8a97a8","primaryColor":"#f1f5fa","primaryTextColor":"#1f2937","primaryBorderColor":"#b0bec5","tertiaryColor":"#f7fafc","edgeLabelBackground":"#ffffff"},"themeCSS":".node rect,.node polygon,.node circle{rx:10;ry:10;stroke-width:2px;} .nodeLabel{font-weight:600;} .edgePath .path{stroke-width:2.2px;} .marker{fill:#8a97a8;} .node{filter:drop-shadow(0 2px 3px rgba(15,23,42,.18));}"}}%%
flowchart LR
  classDef default fill:#f1f5fa,stroke:#c3ced9,color:#1f2937
  A([Engaged at 45<br/>Confirm ON]) --> B[Road limit changes]
  B --> C{Difference 10 or less?}
  C -- Yes --> D[Auto-apply<br/>no banner]
  C -- No --> E[Banner: + accept / - deny]
  E -- + --> F[Apply new limit]
  E -- - --> G[Keep old limit]
  E -- 30s --> G
  classDef green fill:#d4f5e2,stroke:#27ae60,color:#145a32
  classDef amber fill:#fdefc7,stroke:#e0b020,color:#7a5c00
  classDef red fill:#fbdcd8,stroke:#e74c3c,color:#7b241c
  class D,F green
  class E amber
  class G red
```

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-badge c3x-max amber"><div class="c3x-label">MAX</div><div class="c3x-num">50</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">70</div></div>
    </div>
    <div class="c3x-banner"><b>Big change to 70 - accept or deny?</b><span>+ Accept&nbsp;&nbsp;&nbsp;- Deny</span></div>
  </div>
</div>

Notice the MAX stays at 50 (amber) until you decide.

---

## 7. Confirm on, and you used `+` / `-`: it always asks

When you have your own override, **any** limit change asks you, no matter how small.

> **Settings used:** **SLC → Speed Limit Controller** ON; **SLC → Speed Limit Changes → Confirm New Speed Limits** **ON** (Lower/Higher as desired). The `+` / `-` override has no setting.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif","fontSize":"13px","lineColor":"#8a97a8","primaryColor":"#f1f5fa","primaryTextColor":"#1f2937","primaryBorderColor":"#b0bec5","tertiaryColor":"#f7fafc","edgeLabelBackground":"#ffffff"},"themeCSS":".node rect,.node polygon,.node circle{rx:10;ry:10;stroke-width:2px;} .nodeLabel{font-weight:600;} .edgePath .path{stroke-width:2.2px;} .marker{fill:#8a97a8;} .node{filter:drop-shadow(0 2px 3px rgba(15,23,42,.18));}"}}%%
flowchart LR
  classDef default fill:#f1f5fa,stroke:#c3ced9,color:#1f2937
  A([Override at 75<br/>limit 70]) --> B[Road limit changes]
  B --> C[Banner always<br/>+ accept / - deny]
  C -- + --> D[Accept: override cleared<br/>follow new limit]
  C -- - --> E[Deny: keep 75]
  C -- 30s --> E
  classDef blue fill:#d6e9fb,stroke:#3498db,color:#1b4f72
  classDef amber fill:#fdefc7,stroke:#e0b020,color:#7a5c00
  classDef green fill:#d4f5e2,stroke:#27ae60,color:#145a32
  classDef red fill:#fbdcd8,stroke:#e74c3c,color:#7b241c
  class A blue
  class C amber
  class D green
  class E red
```

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-override">OVERRIDE</div>
      <div class="c3x-badge c3x-max blue"><div class="c3x-label">MAX</div><div class="c3x-num">75</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">80</div></div>
    </div>
    <div class="c3x-banner"><b>Speed limit changed to 80</b><span>+ Accept&nbsp;&nbsp;&nbsp;- Deny</span></div>
  </div>
</div>

Wait 30 seconds and it is treated as **Deny** — you keep 75.

---

## 8. Brake or Cancel, then RES

Braking or Cancel turns cruise off. Your speed is remembered, and RES brings it back.

> **Settings used:** **SLC → Speed Limit Controller** ON. Cancel/brake and RES need no extra setting.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif","fontSize":"13px","lineColor":"#8a97a8","primaryColor":"#f1f5fa","primaryTextColor":"#1f2937","primaryBorderColor":"#b0bec5","tertiaryColor":"#f7fafc","edgeLabelBackground":"#ffffff"},"themeCSS":".node rect,.node polygon,.node circle{rx:10;ry:10;stroke-width:2px;} .nodeLabel{font-weight:600;} .edgePath .path{stroke-width:2.2px;} .marker{fill:#8a97a8;} .node{filter:drop-shadow(0 2px 3px rgba(15,23,42,.18));}"}}%%
flowchart LR
  classDef default fill:#f1f5fa,stroke:#c3ced9,color:#1f2937
  A([Engaged at 65<br/>override 75]) --> B([Brake / Cancel])
  B --> C[Cruise OFF<br/>MAX --<br/>75 remembered]
  C --> D([Press RES])
  D --> E[Cruise ON<br/>MAX 75 restored]
  classDef red fill:#fbdcd8,stroke:#e74c3c,color:#7b241c
  classDef grey fill:#e8ecf1,stroke:#9aa7b8,color:#2c3e50
  classDef green fill:#d4f5e2,stroke:#27ae60,color:#145a32
  class A red
  class C grey
  class E green
```

**After brake / Cancel**

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-badge c3x-max grey"><div class="c3x-label">MAX</div><div class="c3x-num">--</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">65</div></div>
    </div>
    <div class="c3x-note">cruise off - 75 saved for RES</div>
  </div>
</div>

**After RES**

<div class="c3x">
  <div class="c3x-top"><span>comma 3X</span><span>Speed Limit Assist</span></div>
  <div class="c3x-screen">
    <div class="c3x-road"></div><div class="c3x-line"></div>
    <div class="c3x-stack">
      <div class="c3x-badge c3x-max"><div class="c3x-label">MAX</div><div class="c3x-num">75</div></div>
      <div class="c3x-badge c3x-limit"><div class="c3x-label">LIMIT</div><div class="c3x-num">65</div></div>
    </div>
  </div>
</div>

---

## Accept, Deny, or wait

| Choice | Key | Result |
|--------|-----|--------|
| **Accept** | `+` | Take the new limit; your override is cleared |
| **Deny** | `-` | Keep your current speed |
| **Nothing** | 30 s | Treated as Deny |

---

## Why parking-lot limits are special

- Limits **below 25** are shown on the sign but **not auto-applied**.
- The car keeps the speed you set.
- This stops the car from suddenly slowing to 15 or 20 in a lot.

---

## What was achieved

| Feature | Result |
|---------|--------|
| Cruise follows the limit + offset | Done |
| SET uses the current limit | Done |
| RES brings back your last speed | Done |
| `+` / `-` override above or below the limit | Done |
| Confirmation banner with Accept / Deny / 30 s timeout | Done |
| Parking-lot limits below 25 handled safely | Done |
| Speed limit sign stays correct during override | Done |
| Automated checks | **54/54** and **10/10** passed |

---

## One-sentence summary

> Speed Limit Assist reads the road limit, sets your cruise to it plus your offset, keeps the sign honest, and lets you take over with `+` / `-` whenever you want.
