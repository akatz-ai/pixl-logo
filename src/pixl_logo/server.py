"""FastAPI server for the Pixl Web Editor."""

import re
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

from .renderer import (
    ColorScheme,
    GradientType,
    PixelStyle,
    RenderConfig,
    Style,
    render_text,
    calculate_text_dimensions,
)

app = FastAPI(
    title="Pixl Logo Editor",
    description="Web-based editor for pixl-logo pixel art",
    version="0.1.0",
)


# =============================================================================
# Pydantic Models for API
# =============================================================================


class ColorsModel(BaseModel):
    """Color configuration."""

    primary: str = "#FFFFFF"
    secondary: str = "#888888"
    shadow: str = "#333333"
    background: str | None = None
    rainbow_colors: list[str] = Field(default_factory=list)


class RenderConfigModel(BaseModel):
    """Render configuration for API requests."""

    pixel_size: int = Field(default=8, ge=1, le=50)
    gap: int = Field(default=2, ge=0, le=20)
    letter_spacing: int = Field(default=1, ge=0, le=20)
    padding: int = Field(default=20, ge=0, le=100)
    shadows: int = Field(default=2, ge=0, le=5)
    shadow_offset: int = Field(default=4, ge=1, le=20)
    style: str = "block"
    pixel_style: str = "rounded"
    gradient: str = "none"
    smart_shapes: bool = True
    stroke_width: float = Field(default=1.0, ge=0.1, le=10.0)
    border_radius: float = Field(default=0.0, ge=0.0, le=20.0)
    colors: ColorsModel = Field(default_factory=ColorsModel)


class AnimationConfigModel(BaseModel):
    """Animation configuration for API requests."""

    preset: str = "wave"
    duration: float = Field(default=2.0, ge=0.5, le=10.0)
    fps: int = Field(default=15, ge=5, le=60)
    loop_mode: str = "loop"
    intensity: float = Field(default=1.0, ge=0.1, le=3.0)


class GifConfigModel(BaseModel):
    """GIF export configuration."""

    scale: float = Field(default=1.0, ge=0.25, le=4.0)
    quality: int = Field(default=85, ge=1, le=100)


class RenderRequest(BaseModel):
    """Request body for /api/render."""

    text: str = Field(min_length=1, max_length=100)
    config: RenderConfigModel = Field(default_factory=RenderConfigModel)


class PreviewFramesRequest(BaseModel):
    """Request body for /api/preview-frames."""

    text: str = Field(min_length=1, max_length=100)
    config: RenderConfigModel = Field(default_factory=RenderConfigModel)
    animation: AnimationConfigModel = Field(default_factory=AnimationConfigModel)
    frame_count: int = Field(default=30, ge=2, le=120)


class ExportGifRequest(BaseModel):
    """Request body for /api/export/gif."""

    text: str = Field(min_length=1, max_length=100)
    config: RenderConfigModel = Field(default_factory=RenderConfigModel)
    animation: AnimationConfigModel = Field(default_factory=AnimationConfigModel)
    gif: GifConfigModel = Field(default_factory=GifConfigModel)


class ParseSvgRequest(BaseModel):
    """Request body for /api/parse-svg."""

    svg: str


class RenderResponse(BaseModel):
    """Response for /api/render."""

    svg: str
    width: int
    height: int


class PreviewFramesResponse(BaseModel):
    """Response for /api/preview-frames."""

    frames: list[str]
    frame_duration_ms: float


class ParseSvgResponse(BaseModel):
    """Response for /api/parse-svg."""

    success: bool
    text: str | None = None
    config: dict | None = None
    error: str | None = None


# =============================================================================
# Helper Functions
# =============================================================================


def _model_to_render_config(model: RenderConfigModel) -> RenderConfig:
    """Convert Pydantic model to RenderConfig dataclass."""
    colors = ColorScheme(
        primary=model.colors.primary,
        secondary=model.colors.secondary,
        shadow=model.colors.shadow,
        background=model.colors.background,
        rainbow_colors=model.colors.rainbow_colors if model.colors.rainbow_colors else [
            "#FF0000", "#FF7F00", "#FFFF00", "#00FF00", "#00AAFF", "#0066FF", "#8B00FF"
        ],
    )

    return RenderConfig(
        pixel_size=model.pixel_size,
        gap=model.gap,
        letter_spacing=model.letter_spacing,
        padding=model.padding,
        shadows=model.shadows,
        shadow_offset=model.shadow_offset,
        style=Style(model.style),
        pixel_style=PixelStyle(model.pixel_style),
        gradient=GradientType(model.gradient),
        smart_shapes=model.smart_shapes,
        stroke_width=model.stroke_width,
        border_radius=model.border_radius,
        colors=colors,
    )


def _parse_svg_metadata(svg_content: str) -> dict[str, Any] | None:
    """Parse metadata from a pixl-logo SVG string."""
    # Extract the CLI command from <desc> tag
    desc_match = re.search(r'<desc>pixl-logo \| [^|]+ \| (.+?)</desc>', svg_content)
    if not desc_match:
        return None

    cli_cmd = desc_match.group(1)
    params: dict[str, Any] = {}

    # Extract text (first quoted argument after 'generate')
    text_match = re.search(r'generate\s+"([^"]+)"', cli_cmd)
    if text_match:
        params['text'] = text_match.group(1)
    else:
        return None

    # Extract other parameters
    param_patterns = {
        'pixel_size': (r'--size\s+(\d+)', int),
        'gap': (r'--gap\s+(\d+)', int),
        'letter_spacing': (r'--letter-spacing\s+(\d+)', int),
        'shadows': (r'--shadows\s+(\d+)', int),
        'shadow_offset': (r'--shadow-offset\s+(\d+)', int),
        'style': (r'--style\s+(\w+)', str),
        'gradient': (r'--gradient\s+(\w+)', str),
        'padding': (r'--padding\s+(\d+)', int),
        'stroke_width': (r'--stroke-width\s+([\d.]+)', float),
        'border_radius': (r'--border-radius\s+([\d.]+)', float),
        'pixel_style': (r'--pixel-style\s+(\w+)', str),
        'primary': (r'--primary\s+([#\w]+)', str),
        'secondary': (r'--secondary\s+([#\w]+)', str),
        'shadow_color': (r'--shadow-color\s+([#\w]+)', str),
        'background': (r'--background\s+([#\w]+|none)', str),
    }

    config: dict[str, Any] = {}
    colors: dict[str, Any] = {}

    for key, (pattern, type_fn) in param_patterns.items():
        match = re.search(pattern, cli_cmd)
        if match:
            value = type_fn(match.group(1))
            if key in ('primary', 'secondary', 'shadow_color', 'background'):
                if key == 'shadow_color':
                    colors['shadow'] = value
                elif key == 'background' and value == 'none':
                    colors['background'] = None
                else:
                    colors[key] = value
            else:
                config[key] = value

    # Check for --no-smart-shapes
    config['smart_shapes'] = '--no-smart-shapes' not in cli_cmd

    # Set defaults for missing values
    config.setdefault('pixel_size', 8)
    config.setdefault('gap', 2)
    config.setdefault('letter_spacing', 1)
    config.setdefault('padding', 20)
    config.setdefault('shadows', 2)
    config.setdefault('shadow_offset', 4)
    config.setdefault('style', 'block')
    config.setdefault('pixel_style', 'rounded')
    config.setdefault('gradient', 'none')
    config.setdefault('stroke_width', 1.0)
    config.setdefault('border_radius', 0.0)

    colors.setdefault('primary', '#FFFFFF')
    colors.setdefault('secondary', '#888888')
    colors.setdefault('shadow', '#333333')
    colors.setdefault('background', None)
    colors.setdefault('rainbow_colors', [])

    config['colors'] = colors

    return {'text': params['text'], 'config': config}


# =============================================================================
# API Endpoints
# =============================================================================


@app.get("/", response_class=HTMLResponse)
async def serve_editor():
    """Serve the editor HTML page."""
    template_path = Path(__file__).parent / "templates" / "editor.html"
    if not template_path.exists():
        raise HTTPException(status_code=500, detail="Editor template not found")
    return template_path.read_text()


@app.post("/api/render", response_model=RenderResponse)
async def render(request: RenderRequest):
    """Generate SVG from parameters."""
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    try:
        config = _model_to_render_config(request.config)
        svg = render_text(request.text, config)

        # Calculate dimensions
        width, height = calculate_text_dimensions(request.text, config)
        width += 2 * config.padding
        height += 2 * config.padding

        return RenderResponse(svg=svg, width=int(width), height=int(height))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/preview-frames", response_model=PreviewFramesResponse)
async def preview_frames(request: PreviewFramesRequest):
    """Generate animation preview frames."""
    try:
        from .animation import AnimationConfig, AnimationPreset, LoopMode, generate_frame
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="Animation requires 'pillow' and 'cairosvg'. Install with: pip install 'pixl-logo[animate]'"
        )

    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    try:
        render_config = _model_to_render_config(request.config)
        anim_config = AnimationConfig(
            preset=AnimationPreset(request.animation.preset),
            duration=request.animation.duration,
            fps=request.animation.fps,
            loop_mode=LoopMode(request.animation.loop_mode),
            intensity=request.animation.intensity,
        )

        frames = []
        frame_count = request.frame_count

        for i in range(frame_count):
            frame_time = i / max(1, frame_count - 1)
            svg = generate_frame(request.text, render_config, anim_config, frame_time)
            frames.append(svg)

        frame_duration_ms = (request.animation.duration * 1000) / frame_count

        return PreviewFramesResponse(frames=frames, frame_duration_ms=frame_duration_ms)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/export/gif")
async def export_gif(request: ExportGifRequest):
    """Generate and return GIF file."""
    try:
        from .animation import AnimationConfig, AnimationPreset, GifConfig, LoopMode, generate_gif
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="Animation requires 'pillow' and 'cairosvg'. Install with: pip install 'pixl-logo[animate]'"
        )

    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    try:
        render_config = _model_to_render_config(request.config)
        anim_config = AnimationConfig(
            preset=AnimationPreset(request.animation.preset),
            duration=request.animation.duration,
            fps=request.animation.fps,
            loop_mode=LoopMode(request.animation.loop_mode),
            intensity=request.animation.intensity,
        )
        gif_config = GifConfig(
            scale=request.gif.scale,
            quality=request.gif.quality,
        )

        # Generate GIF to bytes buffer
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.gif', delete=False) as f:
            temp_path = f.name

        generate_gif(request.text, render_config, anim_config, gif_config, temp_path)

        # Read the generated GIF
        gif_bytes = Path(temp_path).read_bytes()
        Path(temp_path).unlink()  # Clean up temp file

        # Create safe filename
        safe_text = re.sub(r'[^a-zA-Z0-9]', '-', request.text)[:20]
        filename = f"pixl-{safe_text}.gif"

        return Response(
            content=gif_bytes,
            media_type="image/gif",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/metadata")
async def get_metadata():
    """Return all available options for dropdowns."""
    from .animation import list_animation_presets

    # Theme definitions (same as CLI)
    themes = {
        "default": {
            "primary": "#FFFFFF",
            "secondary": "#888888",
            "shadow": "#333333",
            "background": None,
            "rainbow_colors": [],
        },
        "claude": {
            "primary": "#D97706",
            "secondary": "#F59E0B",
            "shadow": "#1F2937",
            "background": "#0F172A",
            "rainbow_colors": [],
        },
        "ocean": {
            "primary": "#06B6D4",
            "secondary": "#0EA5E9",
            "shadow": "#164E63",
            "background": "#0C4A6E",
            "rainbow_colors": [],
        },
        "forest": {
            "primary": "#22C55E",
            "secondary": "#10B981",
            "shadow": "#14532D",
            "background": "#052E16",
            "rainbow_colors": [],
        },
        "sunset": {
            "primary": "#F43F5E",
            "secondary": "#FB923C",
            "shadow": "#4C1D35",
            "background": "#1C1917",
            "rainbow_colors": ["#F43F5E", "#FB7185", "#FB923C", "#FBBF24", "#FDE047"],
        },
        "neon": {
            "primary": "#A855F7",
            "secondary": "#EC4899",
            "shadow": "#581C87",
            "background": "#0F0F23",
            "rainbow_colors": ["#EC4899", "#A855F7", "#6366F1", "#06B6D4", "#22D3EE"],
        },
        "mono": {
            "primary": "#E5E7EB",
            "secondary": "#9CA3AF",
            "shadow": "#374151",
            "background": "#111827",
            "rainbow_colors": [],
        },
        "retro": {
            "primary": "#FBBF24",
            "secondary": "#F59E0B",
            "shadow": "#78350F",
            "background": "#1C1917",
            "rainbow_colors": ["#FBBF24", "#FB923C", "#F97316", "#EF4444", "#DC2626"],
        },
        "cyberpunk": {
            "primary": "#22D3EE",
            "secondary": "#F0ABFC",
            "shadow": "#164E63",
            "background": "#020617",
            "rainbow_colors": ["#22D3EE", "#818CF8", "#C084FC", "#F0ABFC", "#FB7185"],
        },
        "matrix": {
            "primary": "#22C55E",
            "secondary": "#4ADE80",
            "shadow": "#052E16",
            "background": "#000000",
            "rainbow_colors": [],
        },
        "fire": {
            "primary": "#EF4444",
            "secondary": "#FBBF24",
            "shadow": "#450A0A",
            "background": "#0C0A09",
            "rainbow_colors": ["#FBBF24", "#F97316", "#EF4444", "#DC2626", "#991B1B"],
        },
    }

    pixel_styles = [
        {"value": "rounded", "label": "Rounded", "description": "Smart corners with smooth edges"},
        {"value": "diamond", "label": "Diamond", "description": "Rhombus shapes with pointed ends"},
        {"value": "organic", "label": "Organic", "description": "Blob-like with wavy edges"},
        {"value": "isometric", "label": "Isometric", "description": "3D isometric cubes"},
        {"value": "neon", "label": "Neon", "description": "Thin glowing lines"},
        {"value": "dots", "label": "Dots", "description": "Circular dots"},
        {"value": "slash", "label": "Slash", "description": "Diagonal slash marks"},
        {"value": "brick", "label": "Brick", "description": "Offset brick pattern"},
        {"value": "circuit", "label": "Circuit", "description": "Circuit board traces"},
        {"value": "pixel", "label": "Pixel", "description": "Classic sharp squares"},
    ]

    render_styles = [
        {"value": "block", "label": "Block", "description": "Solid filled pixels"},
        {"value": "outline", "label": "Outline", "description": "Borders only"},
        {"value": "hybrid", "label": "Hybrid", "description": "Outline with semi-transparent fill"},
    ]

    gradients = [
        {"value": "none", "label": "None", "description": "Single color"},
        {"value": "linear", "label": "Linear", "description": "Left-to-right gradient"},
        {"value": "rainbow", "label": "Rainbow", "description": "Full spectrum colors"},
    ]

    animation_presets_raw = list_animation_presets()
    animation_presets = [
        {"value": name, "label": name.replace("_", " ").title(), "description": desc}
        for name, desc in animation_presets_raw.items()
    ]

    loop_modes = [
        {"value": "loop", "label": "Loop", "description": "Continuous playback"},
        {"value": "bounce", "label": "Bounce", "description": "Forward then reverse"},
        {"value": "once", "label": "Once", "description": "Single playback"},
    ]

    return {
        "themes": themes,
        "pixel_styles": pixel_styles,
        "render_styles": render_styles,
        "gradients": gradients,
        "animation_presets": animation_presets,
        "loop_modes": loop_modes,
    }


@app.post("/api/parse-svg", response_model=ParseSvgResponse)
async def parse_svg(request: ParseSvgRequest):
    """Extract configuration from existing pixl-logo SVG."""
    try:
        result = _parse_svg_metadata(request.svg)
        if result is None:
            return ParseSvgResponse(
                success=False,
                error="Could not parse SVG metadata. Make sure this is a pixl-logo generated SVG."
            )
        return ParseSvgResponse(
            success=True,
            text=result['text'],
            config=result['config'],
        )
    except Exception as e:
        return ParseSvgResponse(success=False, error=str(e))
