# Minadayo Roadways — Design System

> **Source:** Extracted from Google Stitch project `projects/9969097133871137983` ("Home")  
> **Design Theme:** Civic Flow  
> **Device Target:** Mobile-first (390px viewport)  
> **Last Updated:** 2026-06-05

---

## Table of Contents

1. [Brand Identity](#1-brand-identity)
2. [Color Palette](#2-color-palette)
3. [Typography](#3-typography)
4. [Spacing & Layout](#4-spacing--layout)
5. [Border Radius](#5-border-radius)
6. [Elevation & Shadows](#6-elevation--shadows)
7. [Iconography](#7-iconography)
8. [Components](#8-components)
9. [Screen Inventory & Layout Patterns](#9-screen-inventory--layout-patterns)
10. [Interaction & Animation](#10-interaction--animation)
11. [Tailwind CSS Configuration](#11-tailwind-css-configuration)

---

## 1. Brand Identity

| Property         | Value                                                            |
|------------------|------------------------------------------------------------------|
| **App Name**     | Minadayo                                                         |
| **Brand Style**  | Corporate Modern — civic reliability with a warm human touch     |
| **Personality**  | "The Reliable Guide" — professional, organized, and welcoming    |
| **Target Users** | Urban commuters and intercity travelers (Ethiopian market)       |
| **Currency**     | ETB (Ethiopian Birr)                                             |

### Brand Narrative
The design system blends organic curves (mirroring the "M" and leaf motifs of the logo) with a structured grid to evoke:
- **"Diversified Growth"** — multifaceted transit options, reflected in the palette's warmth.
- **"Unified Spirit"** — a cohesive, easy-to-navigate interface.
- **Premium Transit Experience** — generous whitespace and sophisticated tonal layering over utilitarian clutter.

---

## 2. Color Palette

### 2.1 Primary Colors

| Token                     | Hex Value   | Usage                                                       |
|---------------------------|-------------|-------------------------------------------------------------|
| `primary`                 | `#003637`   | Primary actions, nav bars, text headings, key branding      |
| `on-primary`              | `#ffffff`   | Text/icons on primary backgrounds                           |
| `primary-container`       | `#1a4d4e`   | Active nav items, pressed states, container fills           |
| `on-primary-container`    | `#8cbdbd`   | Text/icons on primary-container backgrounds                 |
| `primary-fixed`           | `#baecec`   | Fixed light teal — status chips, highlight pills            |
| `primary-fixed-dim`       | `#9ecfd0`   | Dimmed variant for "Boarding Soon" badges                   |
| `on-primary-fixed`        | `#002020`   | Dark text on primary-fixed surfaces                         |
| `on-primary-fixed-variant`| `#1b4e4f`   | Variant text on primary-fixed surfaces                      |
| `inverse-primary`         | `#9ecfd0`   | Used in dark-mode contexts or inverted surfaces             |

### 2.2 Secondary Colors (Warm Copper)

| Token                      | Hex Value   | Usage                                                       |
|----------------------------|-------------|-------------------------------------------------------------|
| `secondary`                | `#8c4f10`   | CTAs, selected seats, prices, key action highlights         |
| `on-secondary`             | `#ffffff`   | Text/icons on secondary backgrounds                         |
| `secondary-container`      | `#fdad67`   | Express badge backgrounds, chips, promo accents             |
| `on-secondary-container`   | `#763f00`   | Text on secondary-container                                 |
| `secondary-fixed`          | `#ffdcc2`   | Light peach — subtle accents                                |
| `secondary-fixed-dim`      | `#ffb77b`   | Dimmed variant                                              |
| `on-secondary-fixed`       | `#2e1500`   | Dark text on secondary-fixed                                |
| `on-secondary-fixed-variant`| `#6d3a00`  | Variant dark text                                           |

### 2.3 Tertiary Colors (Muted Sand)

| Token                       | Hex Value   | Usage                                                      |
|-----------------------------|-------------|------------------------------------------------------------|
| `tertiary`                  | `#352f23`   | Muted text, icon color for occupancy icons                 |
| `on-tertiary`               | `#ffffff`   | Text/icons on tertiary backgrounds                         |
| `tertiary-container`        | `#4c4538`   | Seat icon containers (occupied state)                      |
| `on-tertiary-container`     | `#bdb2a2`   | Text/icons on tertiary-container                           |
| `tertiary-fixed`            | `#ede1d0`   | Light warm sand — subtle background accents                |
| `tertiary-fixed-dim`        | `#d0c5b5`   | Dimmed warm sand                                           |
| `on-tertiary-fixed`         | `#201b10`   | Dark text on tertiary-fixed                                |
| `on-tertiary-fixed-variant` | `#4d4639`   | Variant dark text                                          |

### 2.4 Surface & Background (Neutral Off-White / Bone)

| Token                       | Hex Value   | Usage                                                      |
|-----------------------------|-------------|------------------------------------------------------------|
| `background`                | `#faf9f7`   | Page / screen background                                   |
| `on-background`             | `#1a1c1b`   | Primary text on background                                 |
| `surface`                   | `#faf9f7`   | Card/component base surface                                |
| `surface-bright`            | `#faf9f7`   | Brighter surface state                                     |
| `surface-dim`               | `#dadad8`   | Dimmed surface (inactive overlays)                         |
| `surface-container-lowest`  | `#ffffff`   | Pure white — lifted cards, inputs, seat buttons            |
| `surface-container-low`     | `#f4f3f1`   | Subtle background shift — hover states, sections           |
| `surface-container`         | `#efeeec`   | Standard container — icon backgrounds, filter chips        |
| `surface-container-high`    | `#e9e8e6`   | Higher-elevation containers — avatar backgrounds           |
| `surface-container-highest` | `#e3e2e0`   | Divider lines, highest-contrast container                  |
| `surface-variant`           | `#e3e2e0`   | Borders, dividers, structural lines                        |
| `surface-tint`              | `#366667`   | Tinted overlay for depth effects                           |
| `on-surface`                | `#1a1c1b`   | Primary text on surface                                    |
| `on-surface-variant`        | `#404848`   | Secondary/muted text — timestamps, labels                  |

### 2.5 Inverse Colors (Dark Mode Support)

| Token                | Hex Value   | Usage                          |
|----------------------|-------------|--------------------------------|
| `inverse-surface`    | `#2f3130`   | Dark-mode surface              |
| `inverse-on-surface` | `#f1f1ef`   | Text on dark surfaces          |

### 2.6 Outline Colors

| Token              | Hex Value   | Usage                                            |
|--------------------|-------------|--------------------------------------------------|
| `outline`          | `#707978`   | Placeholder text, muted labels, trip time text   |
| `outline-variant`  | `#c0c8c8`   | Subtle borders on cards, dividers, seat outlines |

### 2.7 Semantic / Functional Colors

| Token               | Hex Value   | Usage                         |
|---------------------|-------------|-------------------------------|
| `error`             | `#ba1a1a`   | Error states, destructive actions |
| `on-error`          | `#ffffff`   | Text on error backgrounds     |
| `error-container`   | `#ffdad6`   | Error container backgrounds   |
| `on-error-container`| `#93000a`   | Text on error-container       |

### 2.8 Color Hierarchy Summary

```
Deep Teal (Primary) ── Authority, stability, core navigation
Warm Copper (Secondary) ── Energy, CTAs, prices, urgency
Muted Sand (Tertiary) ── Bridge, warmth, secondary info
Off-White/Bone (Surface) ── Premium calm base, breathing room
```

---

## 3. Typography

### 3.1 Font Family

| Role         | Font Family | Google Fonts URL                                                |
|--------------|-------------|------------------------------------------------------------------|
| **All text** | Manrope     | `https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700` |

> **Rationale:** Manrope's geometric yet humanist characteristics reflect "Unified Spirit" through consistent stroke weights and "Diversified Growth" through its modern legibility at all sizes.

### 3.2 Type Scale

| Token                  | Size  | Line Height | Weight | Letter Spacing | Usage                                             |
|------------------------|-------|-------------|--------|----------------|---------------------------------------------------|
| `headline-lg`          | 32px  | 40px        | 700    | -0.02em        | Major section titles (desktop)                    |
| `headline-lg-mobile`   | 26px  | 32px        | 700    | -0.02em        | Page titles on mobile ("Select Trip", "Your trip is booked!") |
| `headline-md`          | 24px  | 32px        | 600    | —              | App name in TopAppBar, trip times (08:30 AM)      |
| `headline-sm`          | 20px  | 28px        | 600    | —              | Trip destination names, seat numbers, prices      |
| `body-lg`              | 18px  | 28px        | 400    | —              | Primary body content                              |
| `body-md`              | 16px  | 24px        | 400    | —              | Route descriptions, passenger details, general text |
| `body-sm`              | 14px  | 20px        | 400    | —              | Timestamps, stop counts, secondary descriptors    |
| `label-md`             | 12px  | 16px        | 600    | 0.05em         | Category chips, badge labels, metadata fields (UPPERCASE) |
| `label-sm`             | 10px  | 14px        | 500    | —              | Duration labels ("35 min"), seat count micro-copy |

### 3.3 Typography Rules

1. **Headlines** use Bold (700) or Semi-Bold (600) with slight negative letter-spacing for confident hierarchy.
2. **Body Text** uses Regular (400) for legibility in route descriptions and booking details.
3. **Labels** use Semi-Bold (600) with increased letter-spacing and **UPPERCASE** styling to differentiate from body content.
4. **Prices** and **seat numbers** displayed in `headline-sm` or `headline-md` to draw the eye.
5. **Tab labels** in the bottom navigation use `label-md`.

---

## 4. Spacing & Layout

### 4.1 Spacing Tokens

| Token            | Value   | Usage                                                             |
|------------------|---------|-------------------------------------------------------------------|
| `unit`           | 4px     | Base unit — smallest increment                                    |
| `stack-sm`       | 8px     | Tight stacking — between label and value, icon + text            |
| `stack-md`       | 16px    | Standard vertical rhythm between related elements                 |
| `stack-lg`       | 32px    | Section separation — between distinct content blocks             |
| `gutter-mobile`  | 16px    | Horizontal gap between cards in lists/grids                      |
| `margin-mobile`  | 20px    | Side margin — all primary content uses `px-margin-mobile`        |
| `inset-squish`   | 8px 16px| Button/chip padding (vertical: 8px, horizontal: 16px)            |
| `inset-stretch`  | 16px 12px| Input / extended inset padding                                   |

### 4.2 Layout Structure

**All screens are mobile-first, targeted at a 390px (780px @2x) viewport.**

```
┌─────────────────────────────────────────────────────┐
│  TopAppBar  (sticky, z-40)                          │  h: ~56-64px
│  ─ Menu icon │ App name ("Minadayo") │ Profile avatar│
├─────────────────────────────────────────────────────┤
│                                                     │
│  Main Content Canvas  (flex-col, overflow-y-auto)   │
│  ─ px-margin-mobile (20px each side)                │
│  ─ pb-24 to clear bottom nav                        │
│                                                     │
│  Sections separated by mt-stack-lg (32px)           │
│  Cards have gap-gutter-mobile (16px) between them   │
│                                                     │
├─────────────────────────────────────────────────────┤
│  BottomNavBar  (fixed, z-50)                        │  h: 80px (h-20)
│  ─ Home │ My Trips │ Wallet │ Profile               │
│  ─ Shadow: 0 -4px 12px rgba(0,54,55,0.08)           │
└─────────────────────────────────────────────────────┘
```

### 4.3 Grid System

- **Single column** (full-width): Primary content feed.
- **2-column grid**: Quick shortcut buttons (Home / Work), ticket details grid.
- **4-column grid**: Seat map layout (with aisle column spacer).
- **Horizontal scroll**: Promotions carousel, filter chips — uses `overflow-x-auto no-scrollbar`.

### 4.4 Minimum Touch Target
All interactive elements (buttons, nav items, chips) must be **minimum 44×44px**.

---

## 5. Border Radius

| Token     | Value      | Usage                                                          |
|-----------|------------|----------------------------------------------------------------|
| `DEFAULT` | 0.25rem (4px) | Smallest — badge/chip labels (`.rounded`)                  |
| `lg`      | 0.5rem (8px)  | Standard — most buttons, input fields, small cards         |
| `xl`      | 0.75rem (12px)| Trip/seat cards, search bar, action sheets                 |
| `2xl`     | 1.5rem (24px) | Boarding pass card, large bottom sheets (applied inline)   |
| `[48px]`  | 48px          | Bus shape wrapper outer radius                             |
| `[64px]`  | 64px          | Bus shape wrapper top cap radius                           |
| `full`    | 9999px        | All pill-shaped elements: nav pills, filter chips, icon circles |

---

## 6. Elevation & Shadows

Visual hierarchy is achieved through **tonal surface layering** + **ambient soft shadows**.

### 6.1 Shadow Tokens

| Level       | Shadow Value                                 | Used On                                       |
|-------------|----------------------------------------------|-----------------------------------------------|
| **sm**      | `shadow-sm` (Tailwind default)               | TopAppBar, quick shortcut cards               |
| **card**    | `0 2px 8px rgba(0,54,55,0.04)`              | Subtle recent-trips cards                     |
| **card-md** | `0 4px 16px rgba(0,54,55,0.06)`             | Standard trip result cards                    |
| **card-lg** | `0 8px 32px rgba(0,54,55,0.08)`             | Boarding pass / confirmation card             |
| **express** | `0 8px 24px rgba(140,79,16,0.12)`           | Express trip card (copper-tinted shadow)      |
| **selected**| `0 4px 12px rgba(140,79,16,0.25)`           | Selected seat button (copper-tinted shadow)   |
| **bottom-bar** | `0 -4px 12px rgba(0,54,55,0.08)`        | Bottom navigation bar (upward)                |
| **action-bar** | `-8px 24px rgba(0,54,55,0.06)`          | Fixed bottom action bar (Select Seat screen)  |
| **primary-btn** | `0 4px 12px rgba(0,54,55,0.16)`        | Primary (teal) CTA buttons                    |
| **secondary-btn** | `0 4px 16px rgba(140,79,16,0.2)`    | Secondary (copper) CTA buttons                |

### 6.2 Surface Layer Stack

```
background (#faf9f7) ← Page base
  └── surface-container-low (#f4f3f1) ← Section backgrounds, hover
       └── surface-container (#efeeec) ← Icon containers, inactive chips
            └── surface-container-high (#e9e8e6) ← Avatar backgrounds
                 └── surface-container-highest (#e3e2e0) ← Dividers, borders
                      └── surface-container-lowest (#ffffff) ← Lifted cards, inputs
```

---

## 7. Iconography

| Library              | Font                      | Import URL                                                         |
|----------------------|---------------------------|--------------------------------------------------------------------|
| **Material Symbols** | Material Symbols Outlined | `https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1` |

### 7.1 Icon Usage Rules

- **Default state:** `FILL: 0` (outlined)
- **Active/filled state:** `FILL: 1` — used for the active bottom nav item and check_circle on confirmation
- **Icon size:** 24px default; `text-[14px]` for badge icons; `text-[18px]` for list item icons; `text-[32px]` for driver area icon; `text-[120px]` for QR code placeholder
- **Icon color:** Matches semantic role — `text-primary`, `text-secondary`, `text-on-surface-variant`, `text-outline-variant`

### 7.2 Icons Used Per Screen

| Screen            | Key Icons                                                              |
|-------------------|------------------------------------------------------------------------|
| Home              | `menu`, `search`, `home`, `work`, `directions_bus`, `train`, `chevron_right`, `person` |
| Select Trip       | `menu`, `bolt`, `arrow_forward`, `airline_seat_recline_normal`, `group` |
| Select Seat       | `arrow_back`, `directions_run`, `person`                              |
| Confirmation      | `close`, `check_circle`, `directions_bus`, `download`, `qr_code_2`   |

---

## 8. Components

### 8.1 TopAppBar

```
bg: surface | sticky top-0 | z-40 | shadow-sm
Height: ~56px (py-4 = 16px padding each side)
Layout: flex justify-between items-center px-margin-mobile

├── Menu Button
│   class: text-primary hover:bg-surface-container-low p-2 rounded-full
│   icon: menu (24px outlined)
│
├── App Title "Minadayo"
│   class: font-headline-md text-headline-md font-bold text-primary
│
└── Avatar Button
    class: w-8 h-8 rounded-full border-2 border-primary
```

### 8.2 Bottom Navigation Bar

```
bg: surface | fixed bottom-0 | z-50 | h-20
Shadow: 0 -4px 12px rgba(0,54,55,0.08)
Layout: flex justify-around items-center

Tabs: Home | My Trips | Wallet | Profile

Active Tab:
  class: bg-primary-container text-on-primary-container rounded-full px-5 py-1
  icon: FILL 1

Inactive Tab:
  class: text-on-surface-variant
  icon: FILL 0
```

### 8.3 Search Bar ("Where to?")

```
Container:
  class: bg-surface-container-lowest rounded-xl shadow-[0_4px_12px_rgba(0,54,55,0.06)]
  class: p-2 flex items-center border border-surface-variant
  Focus: border-primary ring-1 ring-primary
  Hover: border-primary

Icon: search (FILL 1), color: text-primary, padding: p-3
Input:
  class: flex-1 bg-transparent border-none focus:ring-0
  class: font-headline-sm text-headline-sm text-on-surface
  placeholder color: text-outline
  height: h-12
```

### 8.4 Trip Result Card

**Standard card:**
```
class: bg-surface-container-lowest rounded-xl p-4
shadow: 0 4px 16px rgba(0,54,55,0.06)
border: border border-outline-variant/20
Press: active:scale-[0.98] cursor-pointer

Internal layout (flex justify-between items-center):
├── Departure time (headline-md)
├── Route connector (dots + dashed line + stops label)
└── Arrival time (headline-md)

Divider: h-px bg-surface-container-highest (my-4)

Footer (flex justify-between):
├── Seat count (icon + label-md)
└── Price (headline-sm text-primary = 25 ETB)
```

**Express card (highlighted):**
```
border: border-[1.5px] border-secondary
shadow: 0 8px 24px rgba(140,79,16,0.12)
Badge: bg-secondary-container text-on-secondary-container
Price: text-secondary
Decorative blur: absolute bg-secondary-container/20 rounded-full blur-xl
```

### 8.5 Filter Chips

```
Active chip:
  class: bg-primary text-on-primary font-label-md text-label-md
  class: px-4 py-2 rounded-full shadow-sm

Inactive chip:
  class: bg-surface-container text-on-surface-variant
  class: px-4 py-2 rounded-full border border-outline-variant/30
  Hover: hover:bg-surface-container-high

Both: whitespace-nowrap active:scale-95 transition-transform
```

### 8.6 Seat Buttons (44×44px)

```
Available:
  class: w-11 h-11 rounded-lg bg-surface-container-lowest
  class: border-2 border-primary text-primary
  Hover: hover:bg-primary-container hover:text-on-primary-container
  Press: active:scale-95

Occupied:
  class: w-11 h-11 rounded-lg bg-primary text-on-primary
  class: opacity-90 cursor-not-allowed

Selected (copper):
  class: w-11 h-11 rounded-lg bg-secondary border-2 border-secondary text-on-secondary
  shadow: 0 4px 12px rgba(140,79,16,0.25)
  Press: active:scale-95

Legend:
  Available = white + teal border
  Occupied  = solid teal fill
  Selected  = solid copper fill + copper shadow
```

### 8.7 Primary CTA Button

```
class: w-full bg-primary text-on-primary
class: py-4 rounded-full font-label-md text-label-md uppercase tracking-wider
shadow: 0 4px 12px rgba(0,54,55,0.16)
Hover: hover:bg-primary-container hover:text-on-primary-container
Press: active:scale-[0.98]
```

### 8.8 Secondary CTA Button (Confirm Seat)

```
class: w-full bg-secondary text-on-secondary
class: font-headline-sm text-headline-sm py-4 rounded-xl
shadow: 0 4px 16px rgba(140,79,16,0.2)
Press: active:scale-[0.98]
Trailing icon: arrow_forward
```

### 8.9 Outline/Ghost Button (Return to Home)

```
class: w-full bg-transparent border-2 border-outline text-on-surface-variant
class: py-3.5 rounded-full font-label-md text-label-md uppercase tracking-wider
Hover: hover:border-secondary hover:text-secondary hover:bg-secondary/5
Press: active:scale-[0.98]
```

### 8.10 Boarding Pass / Ticket Card

```
Container:
  class: bg-surface-container-lowest rounded-[24px]
  shadow: 0 8px 32px rgba(0,54,55,0.08)
  border: border border-surface-container-highest
  overflow: hidden

Header Section (route):
  bg: bg-primary text-on-primary
  Decorative dot-grid: radial-gradient(circle at 2px 2px, white 1px, transparent 0), 24px repeat
  From/To cities in headline-md font-bold

Perforation Divider:
  Dashed border: border-t-2 border-dashed border-outline-variant
  Notch circles: w-6 h-6 bg-background rounded-full (mask technique)

Details Grid: grid-cols-2 gap-y-stack-md
  Labels: label-md text-on-surface-variant UPPERCASE tracking-wide
  Values: headline-sm text-on-background

QR Section: w-48 h-48 bg-surface-container-low rounded-xl p-3
  Icon: qr_code_2 at 120px
```

### 8.11 Promotions Carousel Card

```
Container: snap-center shrink-0 w-72 h-40 rounded-xl overflow-hidden shadow-sm
Layout: relative (absolute positioned text over image)

Image: absolute inset-0 object-cover
Gradient: bg-gradient-to-t from-black/70 to-transparent (readability overlay)

Badge: bg-secondary text-on-secondary font-label-md uppercase px-2 py-1 rounded-sm
Title: text-white font-headline-sm
```

### 8.12 Quick Shortcut Buttons

```
class: flex-1 bg-surface-container-lowest border border-surface-variant
class: rounded-xl p-4 flex items-center gap-3 shadow-sm
Hover: hover:bg-surface-container-low

Icon container: w-10 h-10 rounded-full
  Home: bg-primary-container/20 text-primary
  Work: bg-secondary-container/20 text-secondary

Text:
  Title: font-headline-sm text-on-surface
  Subtitle: font-body-sm text-on-surface-variant (e.g. "25 mins")
```

### 8.13 Minimal Sub-page Header (Back-arrow style)

```
Used on: Select Seat, Confirmation
class: flex items-center px-margin-mobile py-4 bg-surface sticky top-0 z-10 shadow-sm
Back button: p-2 -ml-2 rounded-full hover:bg-surface-container-low active:scale-95
Title: font-headline-md ml-2
```

---

## 9. Screen Inventory & Layout Patterns

| Screen              | ID                               | Dimensions    | Layout Pattern                                               |
|---------------------|----------------------------------|---------------|--------------------------------------------------------------|
| Splash Screen       | `00c7e16552c740d395283ab3cfe87d53` | 390×884px   | Centered brand mark + loading indicator                      |
| Home                | `794a66b2bda44d7581b97e6c374955a4` | 390×884px   | TopAppBar + Carousel + Search + Shortcuts + Recent Trips + BottomNav |
| Home (Animated)     | `d4e8caeeea934109911eb150b0a4fcdc` | 390×884px   | Same as Home with entrance animations                        |
| Select Trip         | `cfb9a63e718940ecaa3dabf142dc4bf7` | 390×884px   | TopAppBar + Context Header + Filter Chips + Trip Card Feed   |
| Select Trip (Anim.) | `21a56add2d504c2eb7e7197eb44c7c67` | 390×884px   | Same with card-entrance animations                           |
| Select Seat         | `e439cdc0f4db489dabd5beb47628f825` | 390×884px   | Back-header + Context + Legend + Bus Canvas + Fixed Action Bar |
| Select Seat (Anim.) | `5e35209257864704b84cb9bf6558e6a5` | 390×884px   | Same with seat selection animation                           |
| Confirmation        | `0d71eb5c46e94e6590ac3fd25cc19e9c` | 390×1051px  | Minimal Header + Success Hero + Boarding Pass Card + Actions |
| Confirmation (Anim.)| `56286961b953482c8298136f7c29ec42` | 390×927px   | Same with success animation                                  |
| Profile Manager     | `abe3739a33f9458b933d22a7e8924490` | 390×1084px  | User info header + settings list + account actions           |

### 9.1 Booking Flow (Screen Sequence)

```
Splash Screen
     │
     ▼
Home  ──(search / browse)──▶  Select Trip
                                   │
                                   ▼
                              Select Seat
                                   │
                                   ▼
                              Confirmation  ──▶  Home / Profile
```

---

## 10. Interaction & Animation

### 10.1 Micro-interactions

| Element               | Interaction                        | CSS Implementation                           |
|-----------------------|------------------------------------|----------------------------------------------|
| All buttons           | Press scale-down                   | `active:scale-95` or `active:scale-[0.98]`   |
| Cards (trip results)  | Press scale-down                   | `active:scale-[0.98]`                        |
| Nav tabs              | Scale bounce                       | `active:scale-95 transition-transform duration-150` |
| Icon hover (top bar)  | Tonal background reveal            | `hover:bg-surface-container-low rounded-full` |
| Seat selection        | Color transition + shadow reveal   | `transition-all duration-200` + class swap via JS |
| Bottom action bar     | Sticky with upward shadow          | `fixed bottom-0` + `-8px upward box-shadow`  |
| Confirmation icon     | Hover scale grow                   | `hover:scale-105 transition-transform duration-500` |
| Link/button hover     | `transition-colors duration-200`   | Global pattern across all interactive elements |

### 10.2 Scrolling

- **Promotions carousel:** `overflow-x-auto snap-x snap-mandatory` with `no-scrollbar` class
- **Filter chips:** `overflow-x-auto no-scrollbar`
- **Main pages:** `overflow-y-auto` with `pb-24` (clears bottom nav)
- **Sticky headers:** All top bars use `sticky top-0 z-40` with `shadow-sm` backdrop

### 10.3 Focus States

```
Focus ring: focus:ring-2 focus:ring-primary focus:ring-offset-2
Input focus: focus-within:border-primary focus-within:ring-1 focus-within:ring-primary
```

### 10.4 Selection State (Text)

```
Selection color: selection:bg-primary-container selection:text-on-primary-container
(Seat screen uses: selection:bg-secondary-container selection:text-on-secondary-container)
```

---

## 11. Tailwind CSS Configuration

The complete Tailwind config extracted from the Stitch project, ready to use in `tailwind.config.js`:

```javascript
/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: "class",
  content: ["./src/**/*.{js,jsx,ts,tsx,html}"],
  theme: {
    extend: {
      colors: {
        // Primary (Deep Teal)
        "primary":                   "#003637",
        "on-primary":                "#ffffff",
        "primary-container":         "#1a4d4e",
        "on-primary-container":      "#8cbdbd",
        "primary-fixed":             "#baecec",
        "primary-fixed-dim":         "#9ecfd0",
        "on-primary-fixed":          "#002020",
        "on-primary-fixed-variant":  "#1b4e4f",
        "inverse-primary":           "#9ecfd0",

        // Secondary (Warm Copper)
        "secondary":                 "#8c4f10",
        "on-secondary":              "#ffffff",
        "secondary-container":       "#fdad67",
        "on-secondary-container":    "#763f00",
        "secondary-fixed":           "#ffdcc2",
        "secondary-fixed-dim":       "#ffb77b",
        "on-secondary-fixed":        "#2e1500",
        "on-secondary-fixed-variant":"#6d3a00",

        // Tertiary (Muted Sand)
        "tertiary":                  "#352f23",
        "on-tertiary":               "#ffffff",
        "tertiary-container":        "#4c4538",
        "on-tertiary-container":     "#bdb2a2",
        "tertiary-fixed":            "#ede1d0",
        "tertiary-fixed-dim":        "#d0c5b5",
        "on-tertiary-fixed":         "#201b10",
        "on-tertiary-fixed-variant": "#4d4639",

        // Surface & Background
        "background":                "#faf9f7",
        "on-background":             "#1a1c1b",
        "surface":                   "#faf9f7",
        "surface-bright":            "#faf9f7",
        "surface-dim":               "#dadad8",
        "surface-container-lowest":  "#ffffff",
        "surface-container-low":     "#f4f3f1",
        "surface-container":         "#efeeec",
        "surface-container-high":    "#e9e8e6",
        "surface-container-highest": "#e3e2e0",
        "surface-variant":           "#e3e2e0",
        "surface-tint":              "#366667",
        "on-surface":                "#1a1c1b",
        "on-surface-variant":        "#404848",

        // Inverse
        "inverse-surface":           "#2f3130",
        "inverse-on-surface":        "#f1f1ef",

        // Outline
        "outline":                   "#707978",
        "outline-variant":           "#c0c8c8",

        // Error
        "error":                     "#ba1a1a",
        "on-error":                  "#ffffff",
        "error-container":           "#ffdad6",
        "on-error-container":        "#93000a",
      },

      borderRadius: {
        "DEFAULT": "0.25rem",  //  4px
        "lg":      "0.5rem",   //  8px
        "xl":      "0.75rem",  // 12px
        "full":    "9999px",
      },

      spacing: {
        "unit":           "4px",
        "stack-sm":       "8px",
        "stack-md":       "16px",
        "stack-lg":       "32px",
        "gutter-mobile":  "16px",
        "margin-mobile":  "20px",
        "inset-squish":   "8px 16px",
        "inset-stretch":  "16px 12px",
      },

      fontFamily: {
        "body-lg":          ["Manrope", "sans-serif"],
        "body-md":          ["Manrope", "sans-serif"],
        "body-sm":          ["Manrope", "sans-serif"],
        "label-sm":         ["Manrope", "sans-serif"],
        "label-md":         ["Manrope", "sans-serif"],
        "headline-sm":      ["Manrope", "sans-serif"],
        "headline-md":      ["Manrope", "sans-serif"],
        "headline-lg":      ["Manrope", "sans-serif"],
        "headline-lg-mobile": ["Manrope", "sans-serif"],
      },

      fontSize: {
        "body-lg":           ["18px", { lineHeight: "28px", fontWeight: "400" }],
        "body-md":           ["16px", { lineHeight: "24px", fontWeight: "400" }],
        "body-sm":           ["14px", { lineHeight: "20px", fontWeight: "400" }],
        "label-sm":          ["10px", { lineHeight: "14px", fontWeight: "500" }],
        "label-md":          ["12px", { lineHeight: "16px", letterSpacing: "0.05em", fontWeight: "600" }],
        "headline-sm":       ["20px", { lineHeight: "28px", fontWeight: "600" }],
        "headline-md":       ["24px", { lineHeight: "32px", fontWeight: "600" }],
        "headline-lg":       ["32px", { lineHeight: "40px", letterSpacing: "-0.02em", fontWeight: "700" }],
        "headline-lg-mobile":["26px", { lineHeight: "32px", letterSpacing: "-0.02em", fontWeight: "700" }],
      },
    },
  },
  plugins: [],
}
```

### 11.1 Required Google Fonts Link Tags

```html
<!-- Manrope (all weights used: 400, 500, 600, 700) -->
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&display=swap" rel="stylesheet" />

<!-- Material Symbols Outlined (variable weight + fill) -->
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />
```

### 11.2 Base CSS Reset

```css
/* Material Symbols setup */
.material-symbols-outlined {
  font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}
.material-symbols-outlined.fill {
  font-variation-settings: 'FILL' 1, 'wght' 400, 'GRAD' 0, 'opsz' 24;
}

/* Hide scrollbar for horizontal carousels */
.no-scrollbar::-webkit-scrollbar { display: none; }
.no-scrollbar {
  -ms-overflow-style: none;
  scrollbar-width: none;
}

/* Mobile min-height to prevent layout collapse */
body {
  min-height: max(884px, 100dvh);
}
```

---

## Appendix: Screenshot URLs (Stitch CDN)

| Screen              | Screenshot URL                                                    |
|---------------------|-------------------------------------------------------------------|
| Home                | `https://lh3.googleusercontent.com/aida/AP1WRLsu_72VV1WW5BAXjOF92Qhb9qUzlt1wHgkX8P3O3FiRZJJD65tN9sZkngDo1NRzQPXdbEjXohxVr5VLjfzmGikIC0gj_Vq-Il5xQF2VHx7kcayB0_TfZdG-dXu-pVdO0E2l4lL5g8ukwDh90FCFn4q1hyi5AdxZGHemUulLtUSxmZt2euwIAlFgY2d5aqSpX9k12OF0HM0GJqeVOPqSB44_2c62KFgh4ckF8RVbKr2JSoqzxiv_Kbj-Gw` |
| Select Trip         | `https://lh3.googleusercontent.com/aida/AP1WRLu8s5sTUMpi3jiVoCr_1IZBdYU7l9JztQVOGNVbfXGxe17VM6hUbjdOrCTcHjtzDZB5xi5b9rHu7SATrZrYrSIxxI5__lijmk3F9ZaoTpREjGKy8o8BMItfOPLqdVcFFYtT68sRnMhAU2vQ4xMEcGxmeP-8FcXvnW39kt0YHNeMmATI0Av97bTwW0MPiTsEQNyPwN0LtdhmVGu0yUG2ngZSWmkgMCv4qOZ3C8C9FduPglilGEJghIYfmGE` |
| Select Seat         | `https://lh3.googleusercontent.com/aida/AP1WRLs5o6yOOty7VU6ogWXEiHNNKOGjOtQTe_Wklz2p4cww5iOhWt1W-9HZzOauIXNOqRUBRUAJd8N82Nff9TEzefnEE6x_xW_NbFMw38Tbmi5VWX6AaBcb4-BZo2W06Z6HhPiF6--itBGB1lFF9yFZ20qBj80IOEIqoO4mwjIPluG1dOMMIM3E8P-wUdyU_TuwXEUT_ccVvmUtty6A4pm_y0dgzq8taAm-xInmIbT-Ya0Y1VysxZ9uwBIY3kc` |
| Confirmation        | `https://lh3.googleusercontent.com/aida/AP1WRLt8cIHG2ejkNKJL8QFj23jqCH6Uva0TM9xS0ICLyBhmDZkcck-x-W8sidypbnoaZfPtSBy9__iVCpwE4JnHM8tZarszwRizc6-wPQZy0_d3zb4xo15GrYk9NCF4y9eeTkIim5yyyayG3WlpwbWbvRDMdNUwAIs8gXDLPaaKykR_noKLjGW3HM21gGdCWyTxdED69mM78yjvXD9JUz1L1SF-aC_jXHzkt4y4VsWj2QKSTLwoFB8sIqxAQQ` |
| Profile Manager     | `https://lh3.googleusercontent.com/aida/AP1WRLsrShPxaNj549rKE0MsGa0Hf11HqUsU4_co7iW0Tp0CBTHeZfR3MvTntZCx6uRhXsM3ITmHm1I8soDUUPAfYyZG65TuY54ud02ojnxAptjY7jI3Pm669tWX1Flc-0IVkK4lRCxhBByMFhns6RR_XcME2yi1el665PfCEl9AJKb_033OjsWUBLnII_Mw4C77cxSplP-kcLpIts3WeaOUxjRNXWdrS38PFrIEpz6ERzSUZ7oS0Vn9i_xRAFU` |

---

*This document was auto-generated from the Google Stitch MCP on 2026-06-05. Re-run extraction after any Stitch project updates.*
