"""SVG rendering engine for pixel-block logos.

This module handles all the rendering logic including:
- Smart pixel shape detection (corners, end caps, line segments)
- Shadow/layer effects
- True lolcat-style gradient support (colors based on absolute position)
- Multiple styles (block, outline, hybrid)
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

from .fonts import FONT_5X7, get_char_map, get_font_dimensions


class Style(str, Enum):
    """Rendering style for pixels."""

    BLOCK = "block"  # Solid filled blocks
    OUTLINE = "outline"  # Just borders
    HYBRID = "hybrid"  # Outline with semi-transparent fill


class GradientType(str, Enum):
    """Type of gradient to apply."""

    NONE = "none"  # Single color
    LINEAR = "linear"  # Two-color gradient
    RAINBOW = "rainbow"  # Full spectrum lolcat-style gradient


class PixelStyle(str, Enum):
    """Visual style for rendering pixels."""

    ROUNDED = "rounded"  # Smooth rounded corners (default)
    DIAMOND = "diamond"  # Rhombus/diamond shapes with pointed ends
    ORGANIC = "organic"  # Blob-like with wavy edges
    ISOMETRIC = "isometric"  # 3D isometric cubes
    NEON = "neon"  # Thin glowing lines
    DOTS = "dots"  # Circular dots
    SLASH = "slash"  # Diagonal slash marks
    BRICK = "brick"  # Offset brick pattern with mortar
    CIRCUIT = "circuit"  # Circuit board traces with nodes
    PIXEL = "pixel"  # Classic sharp pixel art (no smart shapes)


class PixelShape(str, Enum):
    """Shape classification for smart pixel rendering."""

    # Isolated pixel (no neighbors)
    ISOLATED = "isolated"

    # End caps (one neighbor) - rounded on opposite end
    END_N = "end_n"  # Neighbor to south, cap facing north
    END_S = "end_s"
    END_E = "end_e"
    END_W = "end_w"

    # Corners (two adjacent neighbors) - rounded on exposed corner
    CORNER_NE = "corner_ne"  # Neighbors to south and west
    CORNER_NW = "corner_nw"
    CORNER_SE = "corner_se"
    CORNER_SW = "corner_sw"

    # Line segments (two opposite neighbors)
    LINE_H = "line_h"  # Horizontal line
    LINE_V = "line_v"  # Vertical line

    # T-junctions (three neighbors)
    T_N = "t_n"  # Open to north
    T_S = "t_s"
    T_E = "t_e"
    T_W = "t_w"

    # Cross (four neighbors)
    CROSS = "cross"

    # Inner corner (diagonal consideration) - special L-shaped fills
    INNER_NE = "inner_ne"
    INNER_NW = "inner_nw"
    INNER_SE = "inner_se"
    INNER_SW = "inner_sw"

    # Default fallback
    BLOCK = "block"


@dataclass
class ColorScheme:
    """Color configuration for the logo."""

    primary: str = "#FFFFFF"  # Main color (for NONE gradient)
    secondary: str = "#888888"  # Secondary color (for LINEAR gradient)
    shadow: str = "#333333"  # Shadow color
    background: str | None = None  # Optional background color

    # Rainbow colors (customizable)
    rainbow_colors: list[str] = field(
        default_factory=lambda: [
            "#FF0000",  # Red
            "#FF7F00",  # Orange
            "#FFFF00",  # Yellow
            "#00FF00",  # Green
            "#00AAFF",  # Cyan
            "#0066FF",  # Blue
            "#8B00FF",  # Violet
        ]
    )


@dataclass
class RenderConfig:
    """Configuration for rendering the logo."""

    pixel_size: int = 8  # Size of each pixel block
    gap: int = 2  # Gap between pixels
    letter_spacing: int = 1  # Extra spacing between letters (in pixels units)
    shadows: int = 2  # Number of shadow layers (0-5)
    shadow_offset: int = 4  # Offset for each shadow layer in pixels
    style: Style = Style.BLOCK
    gradient: GradientType = GradientType.NONE
    colors: ColorScheme = field(default_factory=ColorScheme)
    stroke_width: float = 1.0  # Width of outline stroke
    border_radius: float = 0.0  # Corner radius for pixels (0 = square)
    padding: int = 20  # Padding around the logo
    smart_shapes: bool = True  # Enable smart shape detection
    pixel_style: PixelStyle = PixelStyle.ROUNDED  # Visual style for pixels


def _generate_cli_command(text: str, config: RenderConfig) -> str:
    """Generate the CLI command that would reproduce this image.

    Args:
        text: The rendered text
        config: The configuration used

    Returns:
        CLI command string
    """
    parts = ["pixl", "generate", f'"{text}"']

    # Only include non-default values
    defaults = RenderConfig()

    if config.pixel_size != defaults.pixel_size:
        parts.append(f"--size {config.pixel_size}")
    if config.gap != defaults.gap:
        parts.append(f"--gap {config.gap}")
    if config.letter_spacing != defaults.letter_spacing:
        parts.append(f"--letter-spacing {config.letter_spacing}")
    if config.shadows != defaults.shadows:
        parts.append(f"--shadows {config.shadows}")
    if config.shadow_offset != defaults.shadow_offset:
        parts.append(f"--shadow-offset {config.shadow_offset}")
    if config.style != defaults.style:
        parts.append(f"--style {config.style.value}")
    if config.gradient != defaults.gradient:
        parts.append(f"--gradient {config.gradient.value}")
    if config.stroke_width != defaults.stroke_width:
        parts.append(f"--stroke-width {config.stroke_width}")
    if config.border_radius != defaults.border_radius:
        parts.append(f"--border-radius {config.border_radius}")
    if config.padding != defaults.padding:
        parts.append(f"--padding {config.padding}")
    if config.smart_shapes != defaults.smart_shapes:
        parts.append("--no-smart-shapes" if not config.smart_shapes else "--smart-shapes")
    if config.pixel_style != defaults.pixel_style:
        parts.append(f"--pixel-style {config.pixel_style.value}")

    # Color options
    if config.colors.primary != defaults.colors.primary:
        parts.append(f"--primary {config.colors.primary}")
    if config.colors.secondary != defaults.colors.secondary:
        parts.append(f"--secondary {config.colors.secondary}")
    if config.colors.shadow != defaults.colors.shadow:
        parts.append(f"--shadow-color {config.colors.shadow}")
    if config.colors.background != defaults.colors.background:
        if config.colors.background is None:
            parts.append("--background none")
        else:
            parts.append(f"--background {config.colors.background}")
    if config.colors.rainbow_colors != defaults.colors.rainbow_colors:
        parts.append(f'--rainbow-colors "{",".join(config.colors.rainbow_colors)}"')

    return " ".join(parts)


def _generate_metadata_elements(text: str, config: RenderConfig, cli_cmd: str) -> str:
    """Generate SVG metadata using desc element.

    Args:
        text: The rendered text
        config: The configuration used
        cli_cmd: The CLI command to regenerate

    Returns:
        SVG desc element string
    """
    timestamp = datetime.now(timezone.utc).isoformat()

    # Use <desc> element - standard SVG metadata that viewers handle well
    metadata = f'  <desc>pixl-logo | {timestamp} | {cli_cmd}</desc>'

    return metadata


def _generate_data_attrs(text: str, config: RenderConfig) -> str:
    """Generate data-* attributes for the SVG element.

    Args:
        text: The rendered text
        config: The configuration used

    Returns:
        String of data attributes
    """
    attrs = [
        f'data-pixl-text="{text}"',
        f'data-pixl-generated="{datetime.now(timezone.utc).isoformat()}"',
        f'data-pixl-pixel-size="{config.pixel_size}"',
        f'data-pixl-gap="{config.gap}"',
        f'data-pixl-style="{config.pixel_style.value}"',
        f'data-pixl-gradient="{config.gradient.value}"',
        f'data-pixl-shadows="{config.shadows}"',
    ]
    return " ".join(attrs)


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert hex color to RGB tuple."""
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    """Convert RGB tuple to hex color."""
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _interpolate_color(color1: str, color2: str, t: float) -> str:
    """Interpolate between two colors. t=0 gives color1, t=1 gives color2."""
    r1, g1, b1 = _hex_to_rgb(color1)
    r2, g2, b2 = _hex_to_rgb(color2)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return _rgb_to_hex((r, g, b))


def _get_gradient_color(
    x: float, total_width: float, config: RenderConfig
) -> str:
    """Get the color at position x based on gradient type (lolcat-style)."""
    if config.gradient == GradientType.NONE:
        return config.colors.primary

    # Normalize position to 0-1
    t = x / total_width if total_width > 0 else 0
    t = max(0, min(1, t))

    if config.gradient == GradientType.LINEAR:
        return _interpolate_color(config.colors.primary, config.colors.secondary, t)

    elif config.gradient == GradientType.RAINBOW:
        colors = config.colors.rainbow_colors
        if len(colors) < 2:
            return colors[0] if colors else config.colors.primary

        # Find which segment we're in
        segment_count = len(colors) - 1
        scaled = t * segment_count
        segment_idx = min(int(scaled), segment_count - 1)
        segment_t = scaled - segment_idx

        return _interpolate_color(colors[segment_idx], colors[segment_idx + 1], segment_t)

    return config.colors.primary


def _classify_pixel(
    char_map: list[list[int]], row: int, col: int
) -> PixelShape:
    """Classify a pixel based on its neighbors to determine optimal shape."""
    if not char_map[row][col]:
        return PixelShape.BLOCK

    rows = len(char_map)
    cols = len(char_map[0]) if char_map else 0

    # Check cardinal neighbors
    n = row > 0 and char_map[row - 1][col]  # North
    s = row < rows - 1 and char_map[row + 1][col]  # South
    e = col < cols - 1 and char_map[row][col + 1]  # East
    w = col > 0 and char_map[row][col - 1]  # West

    # Check diagonal neighbors for inner corner detection
    ne = row > 0 and col < cols - 1 and char_map[row - 1][col + 1]
    nw = row > 0 and col > 0 and char_map[row - 1][col - 1]
    se = row < rows - 1 and col < cols - 1 and char_map[row + 1][col + 1]
    sw = row < rows - 1 and col > 0 and char_map[row + 1][col - 1]

    neighbor_count = sum([n, s, e, w])

    # Isolated pixel
    if neighbor_count == 0:
        return PixelShape.ISOLATED

    # End caps (one neighbor)
    if neighbor_count == 1:
        if s:
            return PixelShape.END_N
        if n:
            return PixelShape.END_S
        if w:
            return PixelShape.END_E
        if e:
            return PixelShape.END_W

    # Two neighbors
    if neighbor_count == 2:
        # Line segments
        if n and s:
            return PixelShape.LINE_V
        if e and w:
            return PixelShape.LINE_H

        # Outer corners (two adjacent neighbors)
        if s and e:
            return PixelShape.CORNER_NW  # Open to NW
        if s and w:
            return PixelShape.CORNER_NE  # Open to NE
        if n and e:
            return PixelShape.CORNER_SW  # Open to SW
        if n and w:
            return PixelShape.CORNER_SE  # Open to SE

    # T-junctions (three neighbors)
    if neighbor_count == 3:
        if not n:
            return PixelShape.T_N
        if not s:
            return PixelShape.T_S
        if not e:
            return PixelShape.T_E
        if not w:
            return PixelShape.T_W

    # Four neighbors - check for inner corners
    if neighbor_count == 4:
        # Inner corners occur when we have all cardinal neighbors
        # but missing a diagonal (creates a notch effect)
        if not ne:
            return PixelShape.INNER_NE
        if not nw:
            return PixelShape.INNER_NW
        if not se:
            return PixelShape.INNER_SE
        if not sw:
            return PixelShape.INNER_SW
        return PixelShape.CROSS

    return PixelShape.BLOCK


def _generate_gradient_defs(
    config: RenderConfig, _total_width: float
) -> tuple[str, str]:
    """Generate SVG gradient definitions (kept for compatibility but not used for rainbow)."""
    if config.gradient == GradientType.NONE:
        return "", f'fill="{config.colors.primary}"'

    # For rainbow, we now use per-pixel coloring, so no gradient def needed
    if config.gradient == GradientType.RAINBOW:
        return "", 'fill="inherit"'

    gradient_id = "logo-gradient"

    if config.gradient == GradientType.LINEAR:
        defs = f"""
  <defs>
    <linearGradient id="{gradient_id}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" style="stop-color:{config.colors.primary};stop-opacity:1" />
      <stop offset="100%" style="stop-color:{config.colors.secondary};stop-opacity:1" />
    </linearGradient>
  </defs>"""
        return defs, f'fill="url(#{gradient_id})"'

    return "", f'fill="{config.colors.primary}"'


def _get_style_attrs(
    config: RenderConfig,
    color: str,
    is_shadow: bool,
    shadow_layer: int,
) -> tuple[str, str, str]:
    """Get style attributes for rendering.

    Returns:
        Tuple of (fill_color, opacity_attr, style_attr)
    """
    if is_shadow:
        fill_color = config.colors.shadow
        opacity = 0.3 + (shadow_layer * 0.15)
        opacity = min(opacity, 0.8)
        opacity_attr = f' fill-opacity="{opacity:.2f}"'
    else:
        fill_color = color
        opacity_attr = ""

    if config.style == Style.OUTLINE:
        stroke_color = config.colors.shadow if is_shadow else color
        style_attr = f'fill="none" stroke="{stroke_color}" stroke-width="{config.stroke_width}"'
        if is_shadow:
            style_attr += f' stroke-opacity="{0.3 + shadow_layer * 0.15:.2f}"'
    elif config.style == Style.HYBRID:
        if is_shadow:
            style_attr = f'fill="{fill_color}"{opacity_attr}'
        else:
            style_attr = f'fill="{fill_color}" fill-opacity="0.7" stroke="{color}" stroke-width="{config.stroke_width}"'
    else:  # BLOCK
        style_attr = f'fill="{fill_color}"{opacity_attr}'

    return fill_color, opacity_attr, style_attr


# =============================================================================
# PIXEL STYLE: ROUNDED (default)
# =============================================================================

def _render_rounded(
    x: float, y: float, size: float, shape: PixelShape, style_attr: str
) -> str:
    """Render pixel with smooth rounded corners based on shape context."""
    r = size * 0.4  # Radius proportional to pixel size

    if shape == PixelShape.ISOLATED:
        return f'    <rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="{r:.1f}" {style_attr}/>'

    elif shape == PixelShape.END_N:
        path = (
            f"M {x:.1f},{y + r:.1f} "
            f"Q {x:.1f},{y:.1f} {x + r:.1f},{y:.1f} "
            f"L {x + size - r:.1f},{y:.1f} "
            f"Q {x + size:.1f},{y:.1f} {x + size:.1f},{y + r:.1f} "
            f"L {x + size:.1f},{y + size:.1f} "
            f"L {x:.1f},{y + size:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.END_S:
        path = (
            f"M {x:.1f},{y:.1f} "
            f"L {x + size:.1f},{y:.1f} "
            f"L {x + size:.1f},{y + size - r:.1f} "
            f"Q {x + size:.1f},{y + size:.1f} {x + size - r:.1f},{y + size:.1f} "
            f"L {x + r:.1f},{y + size:.1f} "
            f"Q {x:.1f},{y + size:.1f} {x:.1f},{y + size - r:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.END_E:
        path = (
            f"M {x:.1f},{y:.1f} "
            f"L {x + size - r:.1f},{y:.1f} "
            f"Q {x + size:.1f},{y:.1f} {x + size:.1f},{y + r:.1f} "
            f"L {x + size:.1f},{y + size - r:.1f} "
            f"Q {x + size:.1f},{y + size:.1f} {x + size - r:.1f},{y + size:.1f} "
            f"L {x:.1f},{y + size:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.END_W:
        path = (
            f"M {x + r:.1f},{y:.1f} "
            f"L {x + size:.1f},{y:.1f} "
            f"L {x + size:.1f},{y + size:.1f} "
            f"L {x + r:.1f},{y + size:.1f} "
            f"Q {x:.1f},{y + size:.1f} {x:.1f},{y + size - r:.1f} "
            f"L {x:.1f},{y + r:.1f} "
            f"Q {x:.1f},{y:.1f} {x + r:.1f},{y:.1f}"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.CORNER_NW:
        path = (
            f"M {x:.1f},{y + r:.1f} "
            f"Q {x:.1f},{y:.1f} {x + r:.1f},{y:.1f} "
            f"L {x + size:.1f},{y:.1f} "
            f"L {x + size:.1f},{y + size:.1f} "
            f"L {x:.1f},{y + size:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.CORNER_NE:
        path = (
            f"M {x:.1f},{y:.1f} "
            f"L {x + size - r:.1f},{y:.1f} "
            f"Q {x + size:.1f},{y:.1f} {x + size:.1f},{y + r:.1f} "
            f"L {x + size:.1f},{y + size:.1f} "
            f"L {x:.1f},{y + size:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.CORNER_SW:
        path = (
            f"M {x:.1f},{y:.1f} "
            f"L {x + size:.1f},{y:.1f} "
            f"L {x + size:.1f},{y + size:.1f} "
            f"L {x + r:.1f},{y + size:.1f} "
            f"Q {x:.1f},{y + size:.1f} {x:.1f},{y + size - r:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.CORNER_SE:
        path = (
            f"M {x:.1f},{y:.1f} "
            f"L {x + size:.1f},{y:.1f} "
            f"L {x + size:.1f},{y + size - r:.1f} "
            f"Q {x + size:.1f},{y + size:.1f} {x + size - r:.1f},{y + size:.1f} "
            f"L {x:.1f},{y + size:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.T_N:
        path = (
            f"M {x:.1f},{y + r:.1f} "
            f"Q {x:.1f},{y:.1f} {x + r:.1f},{y:.1f} "
            f"L {x + size - r:.1f},{y:.1f} "
            f"Q {x + size:.1f},{y:.1f} {x + size:.1f},{y + r:.1f} "
            f"L {x + size:.1f},{y + size:.1f} "
            f"L {x:.1f},{y + size:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.T_S:
        path = (
            f"M {x:.1f},{y:.1f} "
            f"L {x + size:.1f},{y:.1f} "
            f"L {x + size:.1f},{y + size - r:.1f} "
            f"Q {x + size:.1f},{y + size:.1f} {x + size - r:.1f},{y + size:.1f} "
            f"L {x + r:.1f},{y + size:.1f} "
            f"Q {x:.1f},{y + size:.1f} {x:.1f},{y + size - r:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.T_E:
        path = (
            f"M {x:.1f},{y:.1f} "
            f"L {x + size - r:.1f},{y:.1f} "
            f"Q {x + size:.1f},{y:.1f} {x + size:.1f},{y + r:.1f} "
            f"L {x + size:.1f},{y + size - r:.1f} "
            f"Q {x + size:.1f},{y + size:.1f} {x + size - r:.1f},{y + size:.1f} "
            f"L {x:.1f},{y + size:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.T_W:
        path = (
            f"M {x + r:.1f},{y:.1f} "
            f"L {x + size:.1f},{y:.1f} "
            f"L {x + size:.1f},{y + size:.1f} "
            f"L {x + r:.1f},{y + size:.1f} "
            f"Q {x:.1f},{y + size:.1f} {x:.1f},{y + size - r:.1f} "
            f"L {x:.1f},{y + r:.1f} "
            f"Q {x:.1f},{y:.1f} {x + r:.1f},{y:.1f}"
        )
        return f'    <path d="{path}" {style_attr}/>'

    # Default: rectangles for lines, cross, inner corners
    return f'    <rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" {style_attr}/>'


# =============================================================================
# PIXEL STYLE: DIAMOND (rhombus shapes)
# =============================================================================

def _render_diamond(
    x: float, y: float, size: float, shape: PixelShape, style_attr: str
) -> str:
    """Render pixel as diamond/rhombus shapes with pointed ends."""
    cx, cy = x + size / 2, y + size / 2  # Center
    h = size / 2  # Half size

    if shape == PixelShape.ISOLATED:
        # Full diamond
        path = f"M {cx:.1f},{y:.1f} L {x + size:.1f},{cy:.1f} L {cx:.1f},{y + size:.1f} L {x:.1f},{cy:.1f} Z"
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.END_N:
        # Pointed top, flat bottom
        path = f"M {cx:.1f},{y:.1f} L {x + size:.1f},{cy:.1f} L {x + size:.1f},{y + size:.1f} L {x:.1f},{y + size:.1f} L {x:.1f},{cy:.1f} Z"
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.END_S:
        # Flat top, pointed bottom
        path = f"M {x:.1f},{y:.1f} L {x + size:.1f},{y:.1f} L {x + size:.1f},{cy:.1f} L {cx:.1f},{y + size:.1f} L {x:.1f},{cy:.1f} Z"
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.END_E:
        # Flat left, pointed right
        path = f"M {x:.1f},{y:.1f} L {cx:.1f},{y:.1f} L {x + size:.1f},{cy:.1f} L {cx:.1f},{y + size:.1f} L {x:.1f},{y + size:.1f} Z"
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.END_W:
        # Pointed left, flat right
        path = f"M {cx:.1f},{y:.1f} L {x + size:.1f},{y:.1f} L {x + size:.1f},{y + size:.1f} L {cx:.1f},{y + size:.1f} L {x:.1f},{cy:.1f} Z"
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.CORNER_NW:
        # Pointed NW corner
        path = f"M {x:.1f},{cy:.1f} L {cx:.1f},{y:.1f} L {x + size:.1f},{y:.1f} L {x + size:.1f},{y + size:.1f} L {x:.1f},{y + size:.1f} Z"
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.CORNER_NE:
        # Pointed NE corner
        path = f"M {x:.1f},{y:.1f} L {cx:.1f},{y:.1f} L {x + size:.1f},{cy:.1f} L {x + size:.1f},{y + size:.1f} L {x:.1f},{y + size:.1f} Z"
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.CORNER_SW:
        # Pointed SW corner
        path = f"M {x:.1f},{y:.1f} L {x + size:.1f},{y:.1f} L {x + size:.1f},{y + size:.1f} L {cx:.1f},{y + size:.1f} L {x:.1f},{cy:.1f} Z"
        return f'    <path d="{path}" {style_attr}/>'

    elif shape == PixelShape.CORNER_SE:
        # Pointed SE corner
        path = f"M {x:.1f},{y:.1f} L {x + size:.1f},{y:.1f} L {x + size:.1f},{cy:.1f} L {cx:.1f},{y + size:.1f} L {x:.1f},{y + size:.1f} Z"
        return f'    <path d="{path}" {style_attr}/>'

    elif shape in (PixelShape.T_N, PixelShape.T_S, PixelShape.T_E, PixelShape.T_W):
        # T-junctions get a slight diamond indent
        indent = size * 0.15
        if shape == PixelShape.T_N:
            path = f"M {x:.1f},{y + indent:.1f} L {cx:.1f},{y:.1f} L {x + size:.1f},{y + indent:.1f} L {x + size:.1f},{y + size:.1f} L {x:.1f},{y + size:.1f} Z"
        elif shape == PixelShape.T_S:
            path = f"M {x:.1f},{y:.1f} L {x + size:.1f},{y:.1f} L {x + size:.1f},{y + size - indent:.1f} L {cx:.1f},{y + size:.1f} L {x:.1f},{y + size - indent:.1f} Z"
        elif shape == PixelShape.T_E:
            path = f"M {x:.1f},{y:.1f} L {x + size - indent:.1f},{y:.1f} L {x + size:.1f},{cy:.1f} L {x + size - indent:.1f},{y + size:.1f} L {x:.1f},{y + size:.1f} Z"
        else:  # T_W
            path = f"M {x + indent:.1f},{y:.1f} L {x + size:.1f},{y:.1f} L {x + size:.1f},{y + size:.1f} L {x + indent:.1f},{y + size:.1f} L {x:.1f},{cy:.1f} Z"
        return f'    <path d="{path}" {style_attr}/>'

    # Default: rectangle for internal pieces
    return f'    <rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" {style_attr}/>'


# =============================================================================
# PIXEL STYLE: ORGANIC (blob-like with wavy edges)
# =============================================================================

def _render_organic(
    x: float, y: float, size: float, shape: PixelShape, style_attr: str
) -> str:
    """Render pixel with organic, blob-like shapes using cubic beziers."""
    import math
    # Use cubic beziers for smoother, more organic curves
    cx, cy = x + size / 2, y + size / 2
    r = size * 0.5
    wave = size * 0.12  # Wave amplitude

    if shape == PixelShape.ISOLATED:
        # Organic blob (slightly irregular circle)
        path = (
            f"M {cx:.1f},{y + wave:.1f} "
            f"C {x + size - wave:.1f},{y:.1f} {x + size:.1f},{y + wave:.1f} {x + size - wave:.1f},{cy:.1f} "
            f"C {x + size:.1f},{y + size - wave:.1f} {x + size - wave:.1f},{y + size:.1f} {cx:.1f},{y + size - wave:.1f} "
            f"C {x + wave:.1f},{y + size:.1f} {x:.1f},{y + size - wave:.1f} {x + wave:.1f},{cy:.1f} "
            f"C {x:.1f},{y + wave:.1f} {x + wave:.1f},{y:.1f} {cx:.1f},{y + wave:.1f} Z"
        )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape in (PixelShape.END_N, PixelShape.END_S, PixelShape.END_E, PixelShape.END_W):
        # End caps with organic bulge
        if shape == PixelShape.END_N:
            path = (
                f"M {x:.1f},{y + size:.1f} "
                f"L {x:.1f},{cy:.1f} "
                f"C {x:.1f},{y:.1f} {x + size:.1f},{y:.1f} {x + size:.1f},{cy:.1f} "
                f"L {x + size:.1f},{y + size:.1f} Z"
            )
        elif shape == PixelShape.END_S:
            path = (
                f"M {x:.1f},{y:.1f} "
                f"L {x + size:.1f},{y:.1f} "
                f"L {x + size:.1f},{cy:.1f} "
                f"C {x + size:.1f},{y + size:.1f} {x:.1f},{y + size:.1f} {x:.1f},{cy:.1f} Z"
            )
        elif shape == PixelShape.END_E:
            path = (
                f"M {x:.1f},{y:.1f} "
                f"L {cx:.1f},{y:.1f} "
                f"C {x + size:.1f},{y:.1f} {x + size:.1f},{y + size:.1f} {cx:.1f},{y + size:.1f} "
                f"L {x:.1f},{y + size:.1f} Z"
            )
        else:  # END_W
            path = (
                f"M {cx:.1f},{y:.1f} "
                f"L {x + size:.1f},{y:.1f} "
                f"L {x + size:.1f},{y + size:.1f} "
                f"L {cx:.1f},{y + size:.1f} "
                f"C {x:.1f},{y + size:.1f} {x:.1f},{y:.1f} {cx:.1f},{y:.1f} Z"
            )
        return f'    <path d="{path}" {style_attr}/>'

    elif shape in (PixelShape.CORNER_NW, PixelShape.CORNER_NE, PixelShape.CORNER_SW, PixelShape.CORNER_SE):
        # Corners with organic curve
        if shape == PixelShape.CORNER_NW:
            path = (
                f"M {x:.1f},{y + size:.1f} "
                f"L {x:.1f},{cy:.1f} "
                f"C {x:.1f},{y:.1f} {cx:.1f},{y:.1f} {x + size:.1f},{y:.1f} "
                f"L {x + size:.1f},{y + size:.1f} Z"
            )
        elif shape == PixelShape.CORNER_NE:
            path = (
                f"M {x:.1f},{y:.1f} "
                f"C {cx:.1f},{y:.1f} {x + size:.1f},{y:.1f} {x + size:.1f},{cy:.1f} "
                f"L {x + size:.1f},{y + size:.1f} "
                f"L {x:.1f},{y + size:.1f} Z"
            )
        elif shape == PixelShape.CORNER_SW:
            path = (
                f"M {x:.1f},{y:.1f} "
                f"L {x + size:.1f},{y:.1f} "
                f"L {x + size:.1f},{y + size:.1f} "
                f"C {cx:.1f},{y + size:.1f} {x:.1f},{y + size:.1f} {x:.1f},{cy:.1f} Z"
            )
        else:  # CORNER_SE
            path = (
                f"M {x:.1f},{y:.1f} "
                f"L {x + size:.1f},{y:.1f} "
                f"L {x + size:.1f},{cy:.1f} "
                f"C {x + size:.1f},{y + size:.1f} {cx:.1f},{y + size:.1f} {x:.1f},{y + size:.1f} Z"
            )
        return f'    <path d="{path}" {style_attr}/>'

    # Default: slightly rounded rectangle for internal pieces
    r_small = size * 0.15
    return f'    <rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="{r_small:.1f}" {style_attr}/>'


# =============================================================================
# PIXEL STYLE: ISOMETRIC (3D cube effect)
# =============================================================================

def _render_isometric(
    x: float, y: float, size: float, shape: PixelShape, style_attr: str, color: str, is_shadow: bool
) -> str:
    """Render pixel as 3D isometric cube."""
    # Calculate isometric points
    # Top face (rhombus)
    top_path = (
        f"M {x + size/2:.1f},{y:.1f} "
        f"L {x + size:.1f},{y + size * 0.25:.1f} "
        f"L {x + size/2:.1f},{y + size * 0.5:.1f} "
        f"L {x:.1f},{y + size * 0.25:.1f} Z"
    )

    # Right face (parallelogram)
    right_path = (
        f"M {x + size:.1f},{y + size * 0.25:.1f} "
        f"L {x + size:.1f},{y + size * 0.75:.1f} "
        f"L {x + size/2:.1f},{y + size:.1f} "
        f"L {x + size/2:.1f},{y + size * 0.5:.1f} Z"
    )

    # Left face (parallelogram)
    left_path = (
        f"M {x:.1f},{y + size * 0.25:.1f} "
        f"L {x + size/2:.1f},{y + size * 0.5:.1f} "
        f"L {x + size/2:.1f},{y + size:.1f} "
        f"L {x:.1f},{y + size * 0.75:.1f} Z"
    )

    if is_shadow:
        # Shadows are just the top face
        return f'    <path d="{top_path}" {style_attr}/>'

    # For isometric, use simple fill with different opacities for 3D effect
    # Don't use style_attr to avoid duplicate fill-opacity issues
    elements = []
    elements.append(f'    <path d="{left_path}" fill="{color}" fill-opacity="0.6"/>')
    elements.append(f'    <path d="{right_path}" fill="{color}" fill-opacity="0.8"/>')
    elements.append(f'    <path d="{top_path}" fill="{color}"/>')

    return "\n".join(elements)


# =============================================================================
# PIXEL STYLE: NEON (thin glowing lines)
# =============================================================================

def _render_neon(
    x: float, y: float, size: float, shape: PixelShape, style_attr: str, color: str, is_shadow: bool
) -> str:
    """Render pixel as thin neon-style lines with glow effect."""
    cx, cy = x + size / 2, y + size / 2
    inset = size * 0.25  # How much to inset the lines
    stroke_w = size * 0.15

    if is_shadow:
        # Shadows create a glow effect (wider, more transparent)
        glow_attr = f'fill="none" stroke="{color}" stroke-width="{stroke_w * 2:.1f}" stroke-opacity="0.3" stroke-linecap="round"'
    else:
        glow_attr = f'fill="none" stroke="{color}" stroke-width="{stroke_w:.1f}" stroke-linecap="round"'

    if shape == PixelShape.ISOLATED:
        # Dot/circle
        return f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{size * 0.25:.1f}" {glow_attr.replace("fill=\"none\"", f"fill=\"{color}\"")}/>'

    elif shape == PixelShape.LINE_V:
        return f'    <line x1="{cx:.1f}" y1="{y:.1f}" x2="{cx:.1f}" y2="{y + size:.1f}" {glow_attr}/>'

    elif shape == PixelShape.LINE_H:
        return f'    <line x1="{x:.1f}" y1="{cy:.1f}" x2="{x + size:.1f}" y2="{cy:.1f}" {glow_attr}/>'

    elif shape == PixelShape.END_N:
        path = f"M {cx:.1f},{y + inset:.1f} L {cx:.1f},{y + size:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.END_S:
        path = f"M {cx:.1f},{y:.1f} L {cx:.1f},{y + size - inset:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.END_E:
        path = f"M {x:.1f},{cy:.1f} L {x + size - inset:.1f},{cy:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.END_W:
        path = f"M {x + inset:.1f},{cy:.1f} L {x + size:.1f},{cy:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.CORNER_NW:
        path = f"M {x + inset:.1f},{cy:.1f} Q {cx:.1f},{cy:.1f} {cx:.1f},{y + inset:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.CORNER_NE:
        path = f"M {cx:.1f},{y + inset:.1f} Q {cx:.1f},{cy:.1f} {x + size - inset:.1f},{cy:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.CORNER_SW:
        path = f"M {x + inset:.1f},{cy:.1f} Q {cx:.1f},{cy:.1f} {cx:.1f},{y + size - inset:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.CORNER_SE:
        path = f"M {cx:.1f},{y + size - inset:.1f} Q {cx:.1f},{cy:.1f} {x + size - inset:.1f},{cy:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.T_N:
        path = f"M {x:.1f},{cy:.1f} L {x + size:.1f},{cy:.1f} M {cx:.1f},{y + inset:.1f} L {cx:.1f},{cy:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.T_S:
        path = f"M {x:.1f},{cy:.1f} L {x + size:.1f},{cy:.1f} M {cx:.1f},{cy:.1f} L {cx:.1f},{y + size - inset:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.T_E:
        path = f"M {cx:.1f},{y:.1f} L {cx:.1f},{y + size:.1f} M {cx:.1f},{cy:.1f} L {x + size - inset:.1f},{cy:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.T_W:
        path = f"M {cx:.1f},{y:.1f} L {cx:.1f},{y + size:.1f} M {x + inset:.1f},{cy:.1f} L {cx:.1f},{cy:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    elif shape == PixelShape.CROSS:
        path = f"M {x:.1f},{cy:.1f} L {x + size:.1f},{cy:.1f} M {cx:.1f},{y:.1f} L {cx:.1f},{y + size:.1f}"
        return f'    <path d="{path}" {glow_attr}/>'

    # Default: cross pattern
    path = f"M {x:.1f},{cy:.1f} L {x + size:.1f},{cy:.1f} M {cx:.1f},{y:.1f} L {cx:.1f},{y + size:.1f}"
    return f'    <path d="{path}" {glow_attr}/>'


# =============================================================================
# PIXEL STYLE: DOTS (circular dots)
# =============================================================================

def _render_dots(
    x: float, y: float, size: float, shape: PixelShape, style_attr: str
) -> str:
    """Render pixel as circular dots."""
    cx, cy = x + size / 2, y + size / 2

    # Size varies based on shape context
    if shape == PixelShape.ISOLATED:
        r = size * 0.45
    elif shape in (PixelShape.END_N, PixelShape.END_S, PixelShape.END_E, PixelShape.END_W):
        r = size * 0.4
    elif shape in (PixelShape.CORNER_NW, PixelShape.CORNER_NE, PixelShape.CORNER_SW, PixelShape.CORNER_SE):
        r = size * 0.38
    else:
        r = size * 0.35

    return f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" {style_attr}/>'


# =============================================================================
# PIXEL STYLE: SLASH (diagonal marks)
# =============================================================================

def _render_slash(
    x: float, y: float, size: float, shape: PixelShape, style_attr: str, color: str
) -> str:
    """Render pixel as diagonal slash marks."""
    stroke_w = size * 0.2
    slash_attr = f'fill="none" stroke="{color}" stroke-width="{stroke_w:.1f}" stroke-linecap="round"'

    # Extract fill-opacity if present in style_attr
    if "fill-opacity" in style_attr:
        import re
        match = re.search(r'fill-opacity="([^"]+)"', style_attr)
        if match:
            slash_attr += f' stroke-opacity="{match.group(1)}"'

    inset = size * 0.15

    if shape == PixelShape.ISOLATED:
        # Single slash
        return f'    <line x1="{x + inset:.1f}" y1="{y + size - inset:.1f}" x2="{x + size - inset:.1f}" y2="{y + inset:.1f}" {slash_attr}/>'

    elif shape in (PixelShape.LINE_V, PixelShape.END_N, PixelShape.END_S):
        # Vertical double slash
        return (
            f'    <line x1="{x + inset:.1f}" y1="{y + size * 0.6:.1f}" x2="{x + size * 0.4:.1f}" y2="{y + size * 0.1:.1f}" {slash_attr}/>\n'
            f'    <line x1="{x + size * 0.6:.1f}" y1="{y + size * 0.9:.1f}" x2="{x + size - inset:.1f}" y2="{y + size * 0.4:.1f}" {slash_attr}/>'
        )

    elif shape in (PixelShape.LINE_H, PixelShape.END_E, PixelShape.END_W):
        # Horizontal double slash
        return (
            f'    <line x1="{x + size * 0.1:.1f}" y1="{y + size * 0.4:.1f}" x2="{x + size * 0.4:.1f}" y2="{y + inset:.1f}" {slash_attr}/>\n'
            f'    <line x1="{x + size * 0.6:.1f}" y1="{y + size - inset:.1f}" x2="{x + size * 0.9:.1f}" y2="{y + size * 0.6:.1f}" {slash_attr}/>'
        )

    # Default: single slash
    return f'    <line x1="{x + inset:.1f}" y1="{y + size - inset:.1f}" x2="{x + size - inset:.1f}" y2="{y + inset:.1f}" {slash_attr}/>'


# =============================================================================
# PIXEL STYLE: BRICK (offset brick pattern)
# =============================================================================

def _render_brick(
    x: float, y: float, size: float, shape: PixelShape, style_attr: str, row: int, col: int
) -> str:
    """Render pixel as offset brick with mortar gap."""
    mortar = size * 0.08  # Mortar gap

    # Offset every other row
    offset = (size * 0.3) if row % 2 == 1 else 0

    # Calculate brick bounds with mortar
    bx = x + mortar / 2
    by = y + mortar / 2
    bw = size - mortar
    bh = size - mortar

    rx = size * 0.1  # Rounded corners

    return f'    <rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="{rx:.1f}" {style_attr}/>'


# =============================================================================
# PIXEL STYLE: CIRCUIT (circuit board traces)
# =============================================================================

def _render_circuit(
    x: float, y: float, size: float, shape: PixelShape, style_attr: str, color: str, is_shadow: bool
) -> str:
    """Render pixel as circuit board traces with nodes."""
    cx, cy = x + size / 2, y + size / 2
    trace_w = size * 0.15
    node_r = size * 0.12

    trace_attr = f'fill="none" stroke="{color}" stroke-width="{trace_w:.1f}"'
    node_attr = f'fill="{color}"'

    if is_shadow:
        opacity = "0.4"
        trace_attr += f' stroke-opacity="{opacity}"'
        node_attr += f' fill-opacity="{opacity}"'

    elements = []

    # Add node at center for endpoints and junctions
    if shape in (PixelShape.ISOLATED, PixelShape.END_N, PixelShape.END_S, PixelShape.END_E, PixelShape.END_W,
                 PixelShape.CORNER_NW, PixelShape.CORNER_NE, PixelShape.CORNER_SW, PixelShape.CORNER_SE,
                 PixelShape.T_N, PixelShape.T_S, PixelShape.T_E, PixelShape.T_W, PixelShape.CROSS):
        elements.append(f'    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{node_r:.1f}" {node_attr}/>')

    # Draw traces based on connections
    if shape == PixelShape.LINE_V or shape in (PixelShape.END_N, PixelShape.END_S):
        elements.append(f'    <line x1="{cx:.1f}" y1="{y:.1f}" x2="{cx:.1f}" y2="{y + size:.1f}" {trace_attr}/>')
    elif shape == PixelShape.LINE_H or shape in (PixelShape.END_E, PixelShape.END_W):
        elements.append(f'    <line x1="{x:.1f}" y1="{cy:.1f}" x2="{x + size:.1f}" y2="{cy:.1f}" {trace_attr}/>')
    elif shape == PixelShape.CORNER_NW:
        elements.append(f'    <path d="M {cx:.1f},{y:.1f} L {cx:.1f},{cy:.1f} L {x:.1f},{cy:.1f}" {trace_attr}/>')
    elif shape == PixelShape.CORNER_NE:
        elements.append(f'    <path d="M {cx:.1f},{y:.1f} L {cx:.1f},{cy:.1f} L {x + size:.1f},{cy:.1f}" {trace_attr}/>')
    elif shape == PixelShape.CORNER_SW:
        elements.append(f'    <path d="M {x:.1f},{cy:.1f} L {cx:.1f},{cy:.1f} L {cx:.1f},{y + size:.1f}" {trace_attr}/>')
    elif shape == PixelShape.CORNER_SE:
        elements.append(f'    <path d="M {x + size:.1f},{cy:.1f} L {cx:.1f},{cy:.1f} L {cx:.1f},{y + size:.1f}" {trace_attr}/>')
    elif shape == PixelShape.T_N:
        elements.append(f'    <line x1="{x:.1f}" y1="{cy:.1f}" x2="{x + size:.1f}" y2="{cy:.1f}" {trace_attr}/>')
        elements.append(f'    <line x1="{cx:.1f}" y1="{y:.1f}" x2="{cx:.1f}" y2="{cy:.1f}" {trace_attr}/>')
    elif shape == PixelShape.T_S:
        elements.append(f'    <line x1="{x:.1f}" y1="{cy:.1f}" x2="{x + size:.1f}" y2="{cy:.1f}" {trace_attr}/>')
        elements.append(f'    <line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx:.1f}" y2="{y + size:.1f}" {trace_attr}/>')
    elif shape == PixelShape.T_E:
        elements.append(f'    <line x1="{cx:.1f}" y1="{y:.1f}" x2="{cx:.1f}" y2="{y + size:.1f}" {trace_attr}/>')
        elements.append(f'    <line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x + size:.1f}" y2="{cy:.1f}" {trace_attr}/>')
    elif shape == PixelShape.T_W:
        elements.append(f'    <line x1="{cx:.1f}" y1="{y:.1f}" x2="{cx:.1f}" y2="{y + size:.1f}" {trace_attr}/>')
        elements.append(f'    <line x1="{x:.1f}" y1="{cy:.1f}" x2="{cx:.1f}" y2="{cy:.1f}" {trace_attr}/>')
    elif shape == PixelShape.CROSS:
        elements.append(f'    <line x1="{x:.1f}" y1="{cy:.1f}" x2="{x + size:.1f}" y2="{cy:.1f}" {trace_attr}/>')
        elements.append(f'    <line x1="{cx:.1f}" y1="{y:.1f}" x2="{cx:.1f}" y2="{y + size:.1f}" {trace_attr}/>')
    else:
        # Inner pieces - just traces
        elements.append(f'    <line x1="{x:.1f}" y1="{cy:.1f}" x2="{x + size:.1f}" y2="{cy:.1f}" {trace_attr}/>')
        elements.append(f'    <line x1="{cx:.1f}" y1="{y:.1f}" x2="{cx:.1f}" y2="{y + size:.1f}" {trace_attr}/>')

    return "\n".join(elements) if elements else f'    <rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" {style_attr}/>'


# =============================================================================
# PIXEL STYLE: PIXEL (classic sharp squares)
# =============================================================================

def _render_pixel_classic(
    x: float, y: float, size: float, style_attr: str
) -> str:
    """Render pixel as classic sharp-edged square (no smart shapes)."""
    return f'    <rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" {style_attr}/>'


# =============================================================================
# MAIN RENDER DISPATCHER
# =============================================================================

def _render_smart_pixel(
    x: float,
    y: float,
    config: RenderConfig,
    color: str,
    shape: PixelShape,
    is_shadow: bool = False,
    shadow_layer: int = 0,
    row: int = 0,
    col: int = 0,
) -> str:
    """Render a pixel using the selected pixel style.

    Args:
        x: X coordinate
        y: Y coordinate
        config: Render configuration
        color: The fill color for this pixel
        shape: The classified shape type
        is_shadow: Whether this is a shadow pixel
        shadow_layer: Which shadow layer (0 = darkest/furthest)
        row: Row index (for styles that vary by position)
        col: Column index (for styles that vary by position)

    Returns:
        SVG element string(s)
    """
    size = config.pixel_size
    _, _, style_attr = _get_style_attrs(config, color, is_shadow, shadow_layer)

    # Dispatch to style-specific renderer
    pixel_style = config.pixel_style

    if pixel_style == PixelStyle.PIXEL or not config.smart_shapes:
        return _render_pixel_classic(x, y, size, style_attr)

    elif pixel_style == PixelStyle.ROUNDED:
        return _render_rounded(x, y, size, shape, style_attr)

    elif pixel_style == PixelStyle.DIAMOND:
        return _render_diamond(x, y, size, shape, style_attr)

    elif pixel_style == PixelStyle.ORGANIC:
        return _render_organic(x, y, size, shape, style_attr)

    elif pixel_style == PixelStyle.ISOMETRIC:
        return _render_isometric(x, y, size, shape, style_attr, color, is_shadow)

    elif pixel_style == PixelStyle.NEON:
        return _render_neon(x, y, size, shape, style_attr, color, is_shadow)

    elif pixel_style == PixelStyle.DOTS:
        return _render_dots(x, y, size, shape, style_attr)

    elif pixel_style == PixelStyle.SLASH:
        return _render_slash(x, y, size, shape, style_attr, color)

    elif pixel_style == PixelStyle.BRICK:
        return _render_brick(x, y, size, shape, style_attr, row, col)

    elif pixel_style == PixelStyle.CIRCUIT:
        return _render_circuit(x, y, size, shape, style_attr, color, is_shadow)

    # Default fallback
    return _render_rounded(x, y, size, shape, style_attr)


def _render_pixel(
    x: float,
    y: float,
    config: RenderConfig,
    fill_attr: str,
    is_shadow: bool = False,
    shadow_layer: int = 0,
) -> str:
    """Legacy render function for compatibility. Use _render_smart_pixel for new code."""
    size = config.pixel_size

    if is_shadow:
        fill_attr = f'fill="{config.colors.shadow}"'
        opacity = 0.3 + (shadow_layer * 0.15)
        opacity = min(opacity, 0.8)
        fill_attr += f' fill-opacity="{opacity:.2f}"'

    style_attrs = ""

    if config.style == Style.BLOCK:
        style_attrs = fill_attr
    elif config.style == Style.OUTLINE:
        style_attrs = (
            f'fill="none" stroke="{config.colors.primary if not is_shadow else config.colors.shadow}" '
            f'stroke-width="{config.stroke_width}"'
        )
        if is_shadow:
            style_attrs += f' stroke-opacity="{0.3 + shadow_layer * 0.15:.2f}"'
    elif config.style == Style.HYBRID:
        if is_shadow:
            style_attrs = f'{fill_attr}'
        else:
            style_attrs = (
                f'{fill_attr} fill-opacity="0.7" '
                f'stroke="{config.colors.primary}" stroke-width="{config.stroke_width}"'
            )

    rx_attr = f' rx="{config.border_radius}"' if config.border_radius > 0 else ""

    return f'    <rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" {style_attrs}{rx_attr}/>'


def _render_character_smart(
    char_map: list[list[int]],
    start_x: float,
    start_y: float,
    config: RenderConfig,
    total_width: float,
    content_start_x: float,
    is_shadow: bool = False,
    shadow_layer: int = 0,
) -> list[str]:
    """Render a single character with smart shapes and global gradient colors.

    Args:
        char_map: 2D array of 1s and 0s
        start_x: Starting X coordinate
        start_y: Starting Y coordinate
        config: Render configuration
        total_width: Total width of content for gradient calculation
        content_start_x: X position where content starts (for gradient calculation)
        is_shadow: Whether rendering shadow
        shadow_layer: Shadow layer index

    Returns:
        List of SVG elements
    """
    elements = []
    unit = config.pixel_size + config.gap

    for row_idx, row in enumerate(char_map):
        for col_idx, active in enumerate(row):
            if active:
                x = start_x + (col_idx * unit)
                y = start_y + (row_idx * unit)

                # Calculate global position for gradient color
                relative_x = x - content_start_x
                color = _get_gradient_color(relative_x, total_width, config)

                # Classify the pixel shape
                shape = _classify_pixel(char_map, row_idx, col_idx)

                elements.append(
                    _render_smart_pixel(
                        x, y, config, color, shape, is_shadow, shadow_layer,
                        row=row_idx, col=col_idx
                    )
                )

    return elements


def _render_character(
    char_map: list[list[int]],
    start_x: float,
    start_y: float,
    config: RenderConfig,
    fill_attr: str,
    is_shadow: bool = False,
    shadow_layer: int = 0,
) -> list[str]:
    """Render a single character from its pixel map (legacy).

    Args:
        char_map: 2D array of 1s and 0s
        start_x: Starting X coordinate
        start_y: Starting Y coordinate
        config: Render configuration
        fill_attr: Fill attribute for pixels
        is_shadow: Whether rendering shadow
        shadow_layer: Shadow layer index

    Returns:
        List of SVG rect elements
    """
    rects = []
    unit = config.pixel_size + config.gap

    for row_idx, row in enumerate(char_map):
        for col_idx, active in enumerate(row):
            if active:
                x = start_x + (col_idx * unit)
                y = start_y + (row_idx * unit)
                rects.append(
                    _render_pixel(x, y, config, fill_attr, is_shadow, shadow_layer)
                )

    return rects


def calculate_text_dimensions(
    text: str, config: RenderConfig, font: dict | None = None
) -> tuple[float, float]:
    """Calculate the total dimensions needed to render text.

    Args:
        text: Text to render
        config: Render configuration
        font: Font dictionary (defaults to FONT_5X7)

    Returns:
        Tuple of (width, height) in pixels
    """
    if font is None:
        font = FONT_5X7

    char_width, char_height = get_font_dimensions(font)
    unit = config.pixel_size + config.gap

    # Calculate character dimensions in actual pixels
    char_pixel_width = char_width * unit - config.gap
    char_pixel_height = char_height * unit - config.gap

    # Calculate total width
    num_chars = len(text)
    letter_gap = config.letter_spacing * (config.pixel_size + config.gap)
    total_width = (num_chars * char_pixel_width) + ((num_chars - 1) * letter_gap)

    # Account for shadows
    shadow_extra = config.shadows * config.shadow_offset

    return total_width + shadow_extra, char_pixel_height + shadow_extra


def render_text(
    text: str,
    config: RenderConfig | None = None,
    font: dict | None = None,
) -> str:
    """Render text as an SVG pixel-block logo.

    Args:
        text: Text to render
        config: Render configuration (uses defaults if None)
        font: Font dictionary (defaults to FONT_5X7)

    Returns:
        Complete SVG string
    """
    if config is None:
        config = RenderConfig()
    if font is None:
        font = FONT_5X7

    char_width, _ = get_font_dimensions(font)
    unit = config.pixel_size + config.gap

    # Calculate dimensions
    content_width, content_height = calculate_text_dimensions(text, config, font)
    # Subtract shadow extra from content_width for gradient calculation
    shadow_extra = config.shadows * config.shadow_offset
    gradient_width = content_width - shadow_extra

    total_width = content_width + (2 * config.padding)
    total_height = content_height + (2 * config.padding)

    # Generate CLI command and data attributes for metadata
    cli_cmd = _generate_cli_command(text, config)
    data_attrs = _generate_data_attrs(text, config)

    # Start building SVG
    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_width:.0f} {total_height:.0f}" '
        f'width="{total_width:.0f}" height="{total_height:.0f}" {data_attrs}>',
        _generate_metadata_elements(text, config, cli_cmd),
    ]

    # Add background if specified
    if config.colors.background:
        svg_parts.append(
            f'  <rect width="100%" height="100%" fill="{config.colors.background}"/>'
        )

    # Calculate character layout
    char_pixel_width = char_width * unit - config.gap
    letter_gap = config.letter_spacing * unit

    # Content start position for gradient calculations
    content_start_x = float(config.padding)

    # Render shadow layers first (back to front)
    for shadow_layer in range(config.shadows - 1, -1, -1):
        layer_offset = (config.shadows - shadow_layer) * config.shadow_offset
        current_x = config.padding + layer_offset
        current_y = config.padding + layer_offset

        for char in text:
            char_map = get_char_map(char, font)
            if char_map:
                elements = _render_character_smart(
                    char_map,
                    current_x,
                    current_y,
                    config,
                    gradient_width,
                    content_start_x,
                    is_shadow=True,
                    shadow_layer=shadow_layer,
                )
                svg_parts.extend(elements)
            current_x += char_pixel_width + letter_gap

    # Render main text layer (on top)
    current_x = float(config.padding)
    current_y = float(config.padding)

    svg_parts.append("  <g>")

    for char in text:
        char_map = get_char_map(char, font)
        if char_map:
            elements = _render_character_smart(
                char_map,
                current_x,
                current_y,
                config,
                gradient_width,
                content_start_x,
                is_shadow=False,
            )
            svg_parts.extend(elements)
        current_x += char_pixel_width + letter_gap

    svg_parts.append("  </g>")
    svg_parts.append("</svg>")

    return "\n".join(svg_parts)


def render_to_file(
    text: str,
    output_path: str,
    config: RenderConfig | None = None,
    font: dict | None = None,
) -> None:
    """Render text and save to an SVG file.

    Args:
        text: Text to render
        output_path: Path to save SVG file
        config: Render configuration
        font: Font dictionary
    """
    svg_content = render_text(text, config, font)
    with open(output_path, "w") as f:
        f.write(svg_content)
