# Pixl Web Editor - Design Document

## Overview

A lightweight browser-based GUI editor for creating and editing pixl-logo pixel art. Launched via `pixl serve`, it provides real-time preview of SVG logos with full parameter control, animation preview, and export capabilities.

## Goals

1. **Real-time feedback** - See changes instantly as parameters are adjusted
2. **Full feature parity** - Expose ALL CLI parameters in the UI
3. **Lightweight** - Single HTML file, minimal dependencies, fast startup
4. **Intuitive** - Clean UI that doesn't require reading docs to use
5. **Export-ready** - Download SVG or animated GIF directly from browser

## Non-Goals (v1)

- Mobile-first design (desktop-focused for now)
- Multi-user collaboration
- Cloud storage/accounts
- Custom font upload

---

## Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              Browser                                     │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │                     Single HTML File                               │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐   │  │
│  │  │  Alpine.js  │  │  CSS        │  │  Inline JavaScript      │   │  │
│  │  │  (reactive) │  │  (styles)   │  │  (API calls, helpers)   │   │  │
│  │  └─────────────┘  └─────────────┘  └─────────────────────────┘   │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                   │                                      │
│                                   │ HTTP (fetch)                         │
│                                   ▼                                      │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         Python Backend (FastAPI)                         │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  GET  /                      → Serve HTML editor                 │   │
│  │  POST /api/render            → Return SVG string                 │   │
│  │  POST /api/preview-frames    → Return animation frame SVGs       │   │
│  │  POST /api/export/gif        → Return GIF binary                 │   │
│  │  GET  /api/metadata          → Return themes, styles, presets    │   │
│  │  POST /api/parse-svg         → Extract config from existing SVG  │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                    │                                    │
│                                    ▼                                    │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Existing pixl-logo modules                                      │   │
│  │  • renderer.py  → render_text(text, config) → SVG string        │   │
│  │  • animation.py → generate_frame() / generate_gif()             │   │
│  │  • fonts.py     → FONT_5X7 character maps                       │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
```

### Technology Stack

| Layer | Technology | Rationale |
|-------|------------|-----------|
| Backend | FastAPI | Async, fast, minimal boilerplate, auto OpenAPI docs |
| Frontend | Alpine.js | Reactive without build step, 15KB, declarative |
| Styling | Vanilla CSS | No build step, CSS variables for theming |
| HTTP | fetch API | Native, no axios needed |
| Color Picker | Native `<input type="color">` | Simple, works everywhere |

### File Structure (New)

```
src/pixl_logo/
├── cli.py              # Add 'serve' command
├── server.py           # NEW: FastAPI application
├── templates/
│   └── editor.html     # NEW: Single-file editor (HTML + CSS + JS)
├── renderer.py         # Unchanged
├── animation.py        # Unchanged
└── fonts.py            # Unchanged
```

---

## Backend API Design

### Base URL

```
http://localhost:{port}  (default: 8765)
```

### Endpoints

#### `GET /`

Serve the editor HTML page.

**Response:** HTML document

---

#### `POST /api/render`

Generate SVG from parameters.

**Request Body:**
```json
{
  "text": "HELLO",
  "config": {
    "pixel_size": 8,
    "gap": 2,
    "letter_spacing": 1,
    "padding": 20,
    "shadows": 2,
    "shadow_offset": 4,
    "style": "block",
    "pixel_style": "rounded",
    "gradient": "none",
    "smart_shapes": true,
    "stroke_width": 1.0,
    "border_radius": 0.0,
    "colors": {
      "primary": "#FFFFFF",
      "secondary": "#888888",
      "shadow": "#333333",
      "background": null,
      "rainbow_colors": []
    }
  }
}
```

**Response:**
```json
{
  "svg": "<svg xmlns=\"...\" ...>...</svg>",
  "width": 320,
  "height": 120
}
```

**Debouncing:** Client-side, 150ms

---

#### `POST /api/preview-frames`

Generate animation preview frames.

**Request Body:**
```json
{
  "text": "HELLO",
  "config": { ... },
  "animation": {
    "preset": "wave",
    "duration": 2.0,
    "fps": 15,
    "loop_mode": "loop",
    "intensity": 1.0
  },
  "frame_count": 30
}
```

**Response:**
```json
{
  "frames": [
    "<svg>...</svg>",
    "<svg>...</svg>",
    ...
  ],
  "frame_duration_ms": 66.67
}
```

**Notes:**
- `frame_count` can differ from actual GIF FPS for preview
- High-fi preview: use `duration * fps` frames
- Returns all frames at once (simpler than streaming)

---

#### `POST /api/export/gif`

Generate and return GIF file.

**Request Body:**
```json
{
  "text": "HELLO",
  "config": { ... },
  "animation": { ... },
  "gif": {
    "scale": 1.0,
    "quality": 85,
    "optimize": true
  }
}
```

**Response:** Binary GIF data with headers:
```
Content-Type: image/gif
Content-Disposition: attachment; filename="pixl-HELLO.gif"
```

**Notes:**
- May take 2-10 seconds depending on parameters
- Frontend shows progress indicator during generation

---

#### `GET /api/metadata`

Return all available options for dropdowns.

**Response:**
```json
{
  "themes": {
    "default": {
      "primary": "#FFFFFF",
      "secondary": "#888888",
      "shadow": "#333333",
      "background": null,
      "rainbow_colors": []
    },
    "claude": { ... },
    "ocean": { ... },
    ...
  },
  "pixel_styles": [
    {"value": "rounded", "label": "Rounded", "description": "Smart corners with smooth edges"},
    {"value": "diamond", "label": "Diamond", "description": "Rhombus shapes with pointed ends"},
    ...
  ],
  "render_styles": [
    {"value": "block", "label": "Block", "description": "Solid filled pixels"},
    {"value": "outline", "label": "Outline", "description": "Borders only"},
    {"value": "hybrid", "label": "Hybrid", "description": "Outline with semi-transparent fill"}
  ],
  "gradients": [
    {"value": "none", "label": "None", "description": "Single color"},
    {"value": "linear", "label": "Linear", "description": "Left-to-right gradient"},
    {"value": "rainbow", "label": "Rainbow", "description": "Full spectrum colors"}
  ],
  "animation_presets": [
    {"value": "wave", "label": "Wave", "description": "Sinusoidal wave motion"},
    {"value": "pulse", "label": "Pulse", "description": "Breathing scale effect"},
    ...
  ],
  "loop_modes": [
    {"value": "loop", "label": "Loop", "description": "Continuous playback"},
    {"value": "bounce", "label": "Bounce", "description": "Forward then reverse"},
    {"value": "once", "label": "Once", "description": "Single playback"}
  ]
}
```

---

#### `POST /api/parse-svg`

Extract configuration from existing pixl-logo SVG.

**Request Body:**
```json
{
  "svg": "<svg ...>...</svg>"
}
```

**Response:**
```json
{
  "success": true,
  "text": "HELLO",
  "config": { ... },
  "error": null
}
```

**Error Response:**
```json
{
  "success": false,
  "text": null,
  "config": null,
  "error": "Could not parse SVG metadata"
}
```

---

## Frontend Design

### UI Layout

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  ┌─ Header ───────────────────────────────────────────────────────────────┐ │
│  │  PIXL EDITOR                                     [Load SVG] [?] Help   │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─ Main Container ─────────────────────────────────────────────────────┐   │
│  │                                                                       │   │
│  │  ┌─ Preview Panel (Left, 60%) ──────┐  ┌─ Controls Panel (Right) ──┐ │   │
│  │  │                                   │  │                           │ │   │
│  │  │  ┌─ Text Input ────────────────┐ │  │  ┌─ Style Section ──────┐ │ │   │
│  │  │  │  [_______PIXL____________]  │ │  │  │ Theme      [▼ dropdown] │ │   │
│  │  │  └─────────────────────────────┘ │  │  │ Pixel Style [▼ dropdown] │ │   │
│  │  │                                   │  │  │ Render Style ○ ○ ○     │ │   │
│  │  │  ┌─ SVG Preview ───────────────┐ │  │  │ Gradient    [▼ dropdown] │ │   │
│  │  │  │                             │ │  │  │ □ Smart Shapes          │ │   │
│  │  │  │                             │ │  │  └─────────────────────────┘ │   │
│  │  │  │      [SVG RENDERED HERE]    │ │  │                           │ │   │
│  │  │  │                             │ │  │  ┌─ Dimensions ──────────┐ │ │   │
│  │  │  │                             │ │  │  │ Pixel Size  ──●── [8] │ │   │
│  │  │  │                             │ │  │  │ Gap         ──●── [2] │ │   │
│  │  │  │                             │ │  │  │ Letter Spc  ──●── [1] │ │   │
│  │  │  └─────────────────────────────┘ │  │  │ Padding     ──●── [20]│ │   │
│  │  │                                   │  │  └─────────────────────────┘ │   │
│  │  │  ┌─ Animation Preview ─────────┐ │  │                           │ │   │
│  │  │  │  [▶ Play]  ═══════●═══════  │ │  │  ┌─ Shadows ─────────────┐ │ │   │
│  │  │  │  Frame: 12/30               │ │  │  │ Layers    ──●── [2]   │ │   │
│  │  │  └─────────────────────────────┘ │  │  │ Offset    ──●── [4]   │ │   │
│  │  │                                   │  │  └─────────────────────────┘ │   │
│  │  │  ┌─ Export Buttons ────────────┐ │  │                           │ │   │
│  │  │  │  [Download SVG] [Export GIF]│ │  │  ┌─ Colors ──────────────┐ │ │   │
│  │  │  └─────────────────────────────┘ │  │  │ Primary   [■ #D97706] │ │   │
│  │  │                                   │  │  │ Secondary [■ #F59E0B] │ │   │
│  │  └───────────────────────────────────┘  │  │ Shadow    [■ #1F2937] │ │   │
│  │                                          │  │ Background[■ #0F172A] │ │   │
│  │                                          │  │ □ Transparent BG      │ │   │
│  │                                          │  └─────────────────────────┘ │   │
│  │                                          │                           │ │   │
│  │                                          │  ┌─ Fine Tuning ──────────┐ │   │
│  │                                          │  │ Stroke Width ──●── [1] │ │   │
│  │                                          │  │ Border Radius ──●── [0]│ │   │
│  │                                          │  └─────────────────────────┘ │   │
│  │                                          │                           │ │   │
│  │                                          │  ┌─ Animation ────────────┐ │   │
│  │                                          │  │ □ Enable Animation     │ │   │
│  │                                          │  │ ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄│ │   │
│  │                                          │  │ Preset    [▼ wave    ] │ │   │
│  │                                          │  │ Duration  ──●── [2.0]s │ │   │
│  │                                          │  │ FPS       ──●── [15]   │ │   │
│  │                                          │  │ Intensity ──●── [1.0]  │ │   │
│  │                                          │  │ Loop Mode [▼ loop    ] │ │   │
│  │                                          │  └─────────────────────────┘ │   │
│  │                                          │                           │ │   │
│  │                                          └───────────────────────────┘ │   │
│  └───────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Alpine.js Data Model

```javascript
Alpine.data('pixlEditor', () => ({
  // Text input
  text: 'PIXL',

  // Render config
  config: {
    pixel_size: 8,
    gap: 2,
    letter_spacing: 1,
    padding: 20,
    shadows: 2,
    shadow_offset: 4,
    style: 'block',
    pixel_style: 'rounded',
    gradient: 'none',
    smart_shapes: true,
    stroke_width: 1.0,
    border_radius: 0.0,
  },

  // Colors (separate for easier binding)
  colors: {
    primary: '#FFFFFF',
    secondary: '#888888',
    shadow: '#333333',
    background: '#000000',
  },
  transparentBg: true,

  // Theme selection
  selectedTheme: 'default',

  // Animation config
  animationEnabled: false,  // DEFAULT: false
  animation: {
    preset: 'wave',
    duration: 2.0,
    fps: 15,
    loop_mode: 'loop',
    intensity: 1.0,
  },

  // GIF config
  gif: {
    scale: 1.0,
    quality: 85,
  },

  // UI state
  svgContent: '',
  svgWidth: 0,
  svgHeight: 0,
  isLoading: false,
  isExporting: false,
  animationFrames: [],
  currentFrame: 0,
  isPlaying: false,

  // Metadata (loaded from server)
  metadata: {
    themes: {},
    pixel_styles: [],
    render_styles: [],
    gradients: [],
    animation_presets: [],
    loop_modes: [],
  },

  // Methods
  async init() { ... },
  async render() { ... },
  async loadAnimationFrames() { ... },
  async exportSvg() { ... },
  async exportGif() { ... },
  async loadSvgFile(file) { ... },
  applyTheme(themeName) { ... },
  playAnimation() { ... },
  pauseAnimation() { ... },
  debounce(fn, delay) { ... },
}))
```

### CSS Design Tokens

```css
:root {
  /* Colors - Dark theme matching pixl aesthetic */
  --bg-primary: #0f0f1a;
  --bg-secondary: #1a1a2e;
  --bg-tertiary: #252542;
  --bg-input: #16162a;

  --text-primary: #e5e5e5;
  --text-secondary: #a0a0b0;
  --text-muted: #606070;

  --accent-primary: #d97706;  /* Claude orange */
  --accent-hover: #f59e0b;
  --accent-active: #b45309;

  --border-color: #333355;
  --border-focus: #d97706;

  /* Spacing */
  --space-xs: 4px;
  --space-sm: 8px;
  --space-md: 16px;
  --space-lg: 24px;
  --space-xl: 32px;

  /* Typography */
  --font-mono: 'JetBrains Mono', 'Fira Code', monospace;
  --font-sans: system-ui, -apple-system, sans-serif;

  --text-xs: 11px;
  --text-sm: 13px;
  --text-base: 15px;
  --text-lg: 18px;

  /* Border radius */
  --radius-sm: 4px;
  --radius-md: 8px;
  --radius-lg: 12px;

  /* Shadows */
  --shadow-sm: 0 1px 2px rgba(0,0,0,0.3);
  --shadow-md: 0 4px 12px rgba(0,0,0,0.4);

  /* Transitions */
  --transition-fast: 100ms ease;
  --transition-normal: 200ms ease;
}
```

### Component Styles

#### Slider Controls

```css
.slider-control {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.slider-control label {
  flex: 0 0 100px;
  font-size: var(--text-sm);
  color: var(--text-secondary);
}

.slider-control input[type="range"] {
  flex: 1;
  height: 4px;
  background: var(--bg-tertiary);
  border-radius: 2px;
  appearance: none;
}

.slider-control input[type="range"]::-webkit-slider-thumb {
  appearance: none;
  width: 14px;
  height: 14px;
  background: var(--accent-primary);
  border-radius: 50%;
  cursor: pointer;
}

.slider-control .value {
  flex: 0 0 40px;
  text-align: right;
  font-family: var(--font-mono);
  font-size: var(--text-sm);
  color: var(--text-primary);
}
```

#### Color Picker

```css
.color-control {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.color-control label {
  flex: 0 0 100px;
}

.color-control input[type="color"] {
  width: 32px;
  height: 32px;
  border: 2px solid var(--border-color);
  border-radius: var(--radius-sm);
  padding: 0;
  cursor: pointer;
}

.color-control .hex-value {
  font-family: var(--font-mono);
  font-size: var(--text-sm);
  color: var(--text-secondary);
}
```

#### Dropdown Select

```css
.select-control select {
  width: 100%;
  padding: var(--space-sm) var(--space-md);
  background: var(--bg-input);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  font-size: var(--text-sm);
  cursor: pointer;
}

.select-control select:focus {
  outline: none;
  border-color: var(--border-focus);
}
```

#### Section Cards

```css
.control-section {
  background: var(--bg-secondary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: var(--space-md);
  margin-bottom: var(--space-md);
}

.control-section h3 {
  font-size: var(--text-sm);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
  margin-bottom: var(--space-md);
}
```

### Real-time Update Flow

```
User adjusts slider
        │
        ▼
Alpine.js @input handler
        │
        ▼
Debounce (150ms)
        │
        ▼
render() method called
        │
        ▼
POST /api/render with current state
        │
        ▼
Receive SVG string
        │
        ▼
Update svgContent (Alpine reactive)
        │
        ▼
DOM automatically updates via x-html
```

### Animation Preview Flow

```
User enables "Enable Animation" checkbox
        │
        ▼
animationEnabled = true
        │
        ▼
loadAnimationFrames() called
        │
        ▼
POST /api/preview-frames
        │
        ▼
Store frames in animationFrames[]
        │
        ▼
User clicks Play button
        │
        ▼
setInterval cycles currentFrame
        │
        ▼
SVG preview shows animationFrames[currentFrame]
```

---

## Parameter Reference

### Complete Parameter List

#### Render Config

| Parameter | Type | Range/Options | Default | UI Control |
|-----------|------|---------------|---------|------------|
| `pixel_size` | int | 4-24 | 8 | Slider |
| `gap` | int | 0-8 | 2 | Slider |
| `letter_spacing` | int | 0-10 | 1 | Slider |
| `padding` | int | 0-60 | 20 | Slider |
| `shadows` | int | 0-5 | 2 | Slider |
| `shadow_offset` | int | 1-12 | 4 | Slider |
| `style` | enum | block, outline, hybrid | block | Radio buttons |
| `pixel_style` | enum | (10 options) | rounded | Dropdown |
| `gradient` | enum | none, linear, rainbow | none | Dropdown |
| `smart_shapes` | bool | true/false | true | Checkbox |
| `stroke_width` | float | 0.5-4.0 | 1.0 | Slider |
| `border_radius` | float | 0.0-8.0 | 0.0 | Slider |

#### Colors

| Parameter | Type | Default | UI Control |
|-----------|------|---------|------------|
| `primary` | hex | #FFFFFF | Color picker |
| `secondary` | hex | #888888 | Color picker |
| `shadow` | hex | #333333 | Color picker |
| `background` | hex/null | null | Color picker + checkbox |
| `rainbow_colors` | hex[] | [] | (Advanced, future) |

#### Animation Config

| Parameter | Type | Range/Options | Default | UI Control |
|-----------|------|---------------|---------|------------|
| `preset` | enum | (10 options) | wave | Dropdown |
| `duration` | float | 0.5-5.0 | 2.0 | Slider |
| `fps` | int | 10-30 | 15 | Slider |
| `loop_mode` | enum | loop, bounce, once | loop | Dropdown |
| `intensity` | float | 0.3-2.0 | 1.0 | Slider |

#### GIF Config

| Parameter | Type | Range | Default | UI Control |
|-----------|------|-------|---------|------------|
| `scale` | float | 0.5-3.0 | 1.0 | Slider |
| `quality` | int | 50-100 | 85 | Slider |

### Pixel Styles Reference

| Style | Description |
|-------|-------------|
| `rounded` | Smart corners with quadratic bezier curves |
| `diamond` | Rhombus shapes with pointed ends |
| `organic` | Blob-like, wavy edges with flowing appearance |
| `isometric` | 3D cube effect with shaded faces |
| `neon` | Thin glowing lines, stroke-based |
| `dots` | Circular dots, size varies by context |
| `slash` | Diagonal slash marks |
| `brick` | Offset brick pattern with mortar gaps |
| `circuit` | Circuit board traces with nodes |
| `pixel` | Classic sharp squares, no smart shapes |

### Animation Presets Reference

| Preset | Description |
|--------|-------------|
| `wave` | Sinusoidal wave flowing through pixels |
| `pulse` | Breathing/scaling effect |
| `shimmer` | Random sparkle/twinkle |
| `cascade` | Letters appear one by one |
| `bounce` | Pixels bounce in from above |
| `glitch` | Digital distortion effect |
| `rainbow_flow` | Animated rainbow gradient |
| `typewriter` | Characters appear sequentially |
| `float` | Gentle floating/bobbing motion |
| `shake` | Rapid vibration effect |

---

## CLI Integration

### New `serve` Command

```bash
pixl serve [OPTIONS]

Options:
  --port, -p     Port to run server on (default: 8765)
  --host, -h     Host to bind to (default: 127.0.0.1)
  --no-browser   Don't auto-open browser
  --reload       Enable auto-reload for development
```

### Implementation

```python
@app.command()
def serve(
    port: Annotated[int, typer.Option("--port", "-p", help="Port number")] = 8765,
    host: Annotated[str, typer.Option("--host", "-h", help="Host to bind")] = "127.0.0.1",
    no_browser: Annotated[bool, typer.Option("--no-browser", help="Don't open browser")] = False,
    reload: Annotated[bool, typer.Option("--reload", help="Enable auto-reload")] = False,
) -> None:
    """Launch the web-based editor."""
    import uvicorn
    import webbrowser

    url = f"http://{host}:{port}"

    if not no_browser:
        # Open browser after short delay to let server start
        import threading
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    console.print(f"[green]Starting Pixl Editor at {url}[/green]")

    uvicorn.run(
        "pixl_logo.server:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )
```

---

## Feature: Load Existing SVG

### Flow

1. User clicks "Load SVG" button
2. File picker opens (accepts `.svg`)
3. File content read via FileReader API
4. POST to `/api/parse-svg` with SVG content
5. Server extracts metadata from `<desc>` tag and `data-pixl-*` attributes
6. Returns config object
7. UI populated with extracted values
8. Preview renders with loaded config

### SVG Metadata Extraction (Server-side)

```python
import re
from xml.etree import ElementTree

def parse_pixl_svg(svg_content: str) -> dict | None:
    """Extract pixl-logo config from SVG metadata."""

    # Try parsing data attributes
    root = ElementTree.fromstring(svg_content)

    config = {}

    # Extract data-pixl-* attributes
    for attr, value in root.attrib.items():
        if attr.startswith('data-pixl-'):
            key = attr.replace('data-pixl-', '').replace('-', '_')
            config[key] = value

    # Extract text from data attribute
    text = root.get('data-pixl-text', '')

    # Fallback: parse CLI command from desc
    desc = root.find('.//{http://www.w3.org/2000/svg}desc')
    if desc is not None and desc.text:
        # Parse: "pixl-logo | timestamp | pixl generate "TEXT" --option value ..."
        match = re.search(r'pixl generate "([^"]+)"(.*)$', desc.text)
        if match:
            text = text or match.group(1)
            cli_args = match.group(2)
            # Parse CLI args into config dict
            config.update(parse_cli_args(cli_args))

    return {'text': text, 'config': config} if text else None
```

---

## Error Handling

### Backend Errors

| Error | HTTP Code | Response |
|-------|-----------|----------|
| Invalid text (empty) | 400 | `{"error": "Text cannot be empty"}` |
| Invalid parameter value | 400 | `{"error": "pixel_size must be between 1 and 50"}` |
| GIF generation failed | 500 | `{"error": "Failed to generate GIF: ..."}` |
| SVG parse failed | 400 | `{"error": "Could not parse SVG metadata"}` |

### Frontend Error Display

```html
<div x-show="error" class="error-banner" x-text="error"></div>
```

Errors display as a dismissible banner below the header.

---

## Performance Considerations

### Debouncing

All parameter changes debounced at 150ms to prevent excessive API calls during slider dragging.

### Animation Frame Caching

- Frames cached in `animationFrames[]` array
- Only regenerated when render config or animation config changes
- Frame cycling uses simple index increment (no re-rendering)

### SVG Size

- SVG strings can be 10-100KB depending on complexity
- Direct string injection via `innerHTML` (fast)
- No image conversion needed for preview

### GIF Export

- May take 2-10 seconds
- Show loading spinner with "Generating..." message
- Consider progress callback for large GIFs (future)

---

## Future Enhancements (Out of Scope for v1)

1. **Project Files (`.pixl`)** - Save/load editor state as JSON
2. **Undo/Redo** - History stack for parameter changes
3. **Preset Manager** - Save custom themes/configs
4. **Rainbow Color Editor** - Visual editor for custom rainbow gradients
5. **Keyboard Shortcuts** - Quick export, undo, preset switching
6. **Responsive Layout** - Mobile/tablet support
7. **Batch Export** - Multiple formats/sizes at once
8. **Copy to Clipboard** - Copy SVG directly
9. **Embed Code** - Generate `<img>` or `<svg>` embed snippets

---

## Dependencies

### New Python Dependencies

```toml
[project.optional-dependencies]
serve = [
    "fastapi>=0.109.0",
    "uvicorn[standard]>=0.27.0",
]

# Full install with all features
all = [
    "pillow>=10.0.0",
    "cairosvg>=2.7.0",
    "fastapi>=0.109.0",
    "uvicorn[standard]>=0.27.0",
]
```

### Frontend Dependencies (CDN)

```html
<!-- Alpine.js from CDN -->
<script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></script>
```

No build step required.

---

## Security Considerations

1. **Input Validation** - Validate all parameters server-side
2. **SVG Sanitization** - When loading external SVGs, strip script tags
3. **Local Only** - Default bind to 127.0.0.1, not 0.0.0.0
4. **No File System Access** - Editor doesn't read/write files directly (except via export download)

---

## Testing Strategy

### Backend Tests

```python
# test_server.py
def test_render_endpoint():
    response = client.post("/api/render", json={
        "text": "TEST",
        "config": {...}
    })
    assert response.status_code == 200
    assert "<svg" in response.json()["svg"]

def test_invalid_text():
    response = client.post("/api/render", json={
        "text": "",
        "config": {...}
    })
    assert response.status_code == 400
```

### Manual Testing Checklist

- [ ] All sliders update preview in real-time
- [ ] Theme dropdown applies correct colors
- [ ] Color pickers override theme colors
- [ ] Animation preview plays smoothly
- [ ] SVG download contains correct content
- [ ] GIF export produces valid animated GIF
- [ ] Load SVG populates all controls correctly
- [ ] Transparent background toggle works
- [ ] All pixel styles render correctly
- [ ] All animation presets work

---

## Implementation Phases

### Phase 1: Core Editor (MVP)

- [x] Design document (this file)
- [ ] `server.py` with FastAPI endpoints
- [ ] `editor.html` with Alpine.js reactive UI
- [ ] `pixl serve` CLI command
- [ ] All render parameters exposed
- [ ] Real-time SVG preview
- [ ] SVG download

### Phase 2: Animation Support

- [ ] Animation parameter controls
- [ ] High-fidelity animation preview
- [ ] GIF export with progress indicator
- [ ] Frame scrubbing slider

### Phase 3: Polish

- [ ] Load existing SVG files
- [ ] Improved error handling
- [ ] Help tooltips for parameters
- [ ] Keyboard shortcuts (Cmd+S to export)
- [ ] Responsive layout improvements

---

## Appendix: Full API Request/Response Examples

### Render Request

```bash
curl -X POST http://localhost:8765/api/render \
  -H "Content-Type: application/json" \
  -d '{
    "text": "HELLO",
    "config": {
      "pixel_size": 10,
      "gap": 2,
      "letter_spacing": 1,
      "padding": 20,
      "shadows": 2,
      "shadow_offset": 4,
      "style": "block",
      "pixel_style": "rounded",
      "gradient": "rainbow",
      "smart_shapes": true,
      "stroke_width": 1.0,
      "border_radius": 0.0,
      "colors": {
        "primary": "#D97706",
        "secondary": "#F59E0B",
        "shadow": "#1F2937",
        "background": "#0F172A",
        "rainbow_colors": []
      }
    }
  }'
```

### Render Response

```json
{
  "svg": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 420 140\" width=\"420\" height=\"140\" data-pixl-text=\"HELLO\" data-pixl-generated=\"2024-01-15T10:30:00Z\" data-pixl-pixel-size=\"10\" data-pixl-gap=\"2\" data-pixl-style=\"rounded\" data-pixl-gradient=\"rainbow\" data-pixl-shadows=\"2\"><desc>pixl-logo | 2024-01-15T10:30:00Z | pixl generate \"HELLO\" --size 10 --gap 2 --gradient rainbow --theme default</desc><rect width=\"100%\" height=\"100%\" fill=\"#0F172A\"/><!-- shadow layers --><!-- main content --></svg>",
  "width": 420,
  "height": 140
}
```

### Preview Frames Request

```bash
curl -X POST http://localhost:8765/api/preview-frames \
  -H "Content-Type: application/json" \
  -d '{
    "text": "PIXL",
    "config": { ... },
    "animation": {
      "preset": "wave",
      "duration": 2.0,
      "fps": 15,
      "loop_mode": "loop",
      "intensity": 1.0
    },
    "frame_count": 30
  }'
```

### Preview Frames Response

```json
{
  "frames": [
    "<svg><!-- frame 0 --></svg>",
    "<svg><!-- frame 1 --></svg>",
    "...",
    "<svg><!-- frame 29 --></svg>"
  ],
  "frame_duration_ms": 66.67
}
```
