"""Animation engine for pixl-logo GIF generation.

This module provides animation presets and frame generation for creating
animated GIF logos from pixel-art text.

Animation Types:
- wave: Sinusoidal wave pattern flowing through pixels
- pulse: Gentle breathing/scaling effect
- shimmer: Random sparkle/twinkle effect
- cascade: Letters appear one by one
- bounce: Pixels bounce into place
- glitch: Digital glitch/distortion effect
- rainbow_flow: Animated rainbow gradient
- typewriter: Characters type in sequentially
"""

import io
import math
from dataclasses import dataclass
from enum import Enum
from typing import Callable

from .renderer import (
    PixelShape,
    RenderConfig,
    _classify_pixel,
    _get_gradient_color,
    _get_style_attrs,
    _render_smart_pixel,
)


class AnimationPreset(str, Enum):
    """Available animation presets."""

    WAVE = "wave"  # Sinusoidal wave through pixels
    PULSE = "pulse"  # Breathing/scaling effect
    SHIMMER = "shimmer"  # Random sparkle effect
    CASCADE = "cascade"  # Letters appear one by one
    BOUNCE = "bounce"  # Pixels bounce into place
    GLITCH = "glitch"  # Digital glitch effect
    RAINBOW_FLOW = "rainbow_flow"  # Animated rainbow gradient
    TYPEWRITER = "typewriter"  # Characters type in
    FLOAT = "float"  # Gentle floating motion
    SHAKE = "shake"  # Rapid shake/vibration


class LoopMode(str, Enum):
    """How the animation should loop."""

    LOOP = "loop"  # Continuous loop
    BOUNCE = "bounce"  # Play forward then backward
    ONCE = "once"  # Play once then stop


@dataclass
class AnimationConfig:
    """Configuration for animation generation."""

    preset: AnimationPreset = AnimationPreset.WAVE
    duration: float = 2.0  # Total animation duration in seconds
    fps: int = 15  # Frames per second
    loop_mode: LoopMode = LoopMode.LOOP
    intensity: float = 1.0  # Animation intensity (0.5 = subtle, 2.0 = dramatic)
    delay: float = 0.0  # Delay before animation starts (for cascade effects)
    direction: str = "right"  # Direction for directional animations


@dataclass
class GifConfig:
    """Configuration for GIF output."""

    scale: float = 1.0  # Scale factor for output (1.0 = original size)
    quality: int = 85  # Quality (1-100, affects color quantization)
    optimize: bool = True  # Optimize GIF for smaller file size
    loop_count: int = 0  # 0 = infinite loop, n = loop n times
    background_color: str | None = None  # Background color for transparent areas


@dataclass
class PixelState:
    """State of a single pixel during animation."""

    x: float  # Current X position
    y: float  # Current Y position
    scale: float = 1.0  # Scale factor
    opacity: float = 1.0  # Opacity (0-1)
    rotation: float = 0.0  # Rotation in degrees
    color_shift: float = 0.0  # Color hue shift (0-1)
    visible: bool = True  # Whether pixel is visible
    offset_x: float = 0.0  # Additional X offset
    offset_y: float = 0.0  # Additional Y offset


def _ease_in_out_sine(t: float) -> float:
    """Smooth sine easing function."""
    return -(math.cos(math.pi * t) - 1) / 2


def _ease_out_bounce(t: float) -> float:
    """Bouncy easing function."""
    n1 = 7.5625
    d1 = 2.75
    if t < 1 / d1:
        return n1 * t * t
    elif t < 2 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    elif t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    else:
        t -= 2.625 / d1
        return n1 * t * t + 0.984375


def _ease_out_elastic(t: float) -> float:
    """Elastic easing function."""
    if t == 0 or t == 1:
        return t
    return pow(2, -10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi) / 3) + 1


# =============================================================================
# ANIMATION TRANSFORMERS
# =============================================================================


def _apply_wave(
    pixel: PixelState,
    t: float,
    pixel_x: float,
    pixel_y: float,
    total_width: float,
    total_height: float,
    config: AnimationConfig,
) -> PixelState:
    """Apply wave animation to a pixel."""
    # Wave parameters
    wave_speed = 2 * math.pi  # One full cycle per duration
    wave_length = total_width * 0.3  # Wave spans 30% of width
    amplitude = config.intensity * 3  # Vertical displacement

    # Calculate wave offset based on x position
    phase = (pixel_x / wave_length) * 2 * math.pi
    wave_offset = math.sin(wave_speed * t + phase) * amplitude

    pixel.offset_y = wave_offset
    return pixel


def _apply_pulse(
    pixel: PixelState,
    t: float,
    pixel_x: float,
    pixel_y: float,
    total_width: float,
    total_height: float,
    config: AnimationConfig,
) -> PixelState:
    """Apply pulse/breathing animation to a pixel."""
    # Gentle scale oscillation
    base_scale = 1.0
    scale_range = 0.1 * config.intensity

    # Smooth sine wave for breathing effect
    scale = base_scale + math.sin(t * 2 * math.pi) * scale_range
    pixel.scale = scale

    # Slight opacity variation
    pixel.opacity = 0.85 + 0.15 * math.sin(t * 2 * math.pi)
    return pixel


def _apply_shimmer(
    pixel: PixelState,
    t: float,
    pixel_x: float,
    pixel_y: float,
    total_width: float,
    total_height: float,
    config: AnimationConfig,
) -> PixelState:
    """Apply shimmer/sparkle animation to a pixel."""
    # Create pseudo-random sparkle based on position
    # Use position as seed for deterministic but varied phases
    seed = int(pixel_x * 7 + pixel_y * 13) % 100
    phase = (seed / 100) * 2 * math.pi

    # Use integer cycle counts for perfect looping (2, 4, 6 cycles)
    # Each pixel gets a different phase offset for sparkle variety
    sparkle = (
        math.sin(t * 4 * math.pi + phase) * 0.4 +
        math.sin(t * 6 * math.pi + phase * 2) * 0.3 +
        math.sin(t * 2 * math.pi + phase * 3) * 0.3
    )

    # More dramatic opacity range for visible effect
    base_opacity = 0.5
    opacity_range = 0.5 * config.intensity
    pixel.opacity = max(0.2, min(1.0, base_opacity + sparkle * opacity_range))

    # Add slight scale variation for extra pop
    pixel.scale = 0.95 + 0.1 * math.sin(t * 4 * math.pi + phase)

    return pixel


def _apply_cascade(
    pixel: PixelState,
    t: float,
    pixel_x: float,
    pixel_y: float,
    total_width: float,
    total_height: float,
    config: AnimationConfig,
    char_index: int = 0,
    total_chars: int = 1,
) -> PixelState:
    """Apply cascade animation - letters appear one by one."""
    # Each character gets a portion of the animation time
    char_duration = 0.7 / total_chars  # 70% for cascade, 30% for hold
    char_start = char_index * char_duration
    char_end = char_start + char_duration

    if t < char_start:
        pixel.visible = False
        pixel.opacity = 0
    elif t < char_end:
        # Animate in
        local_t = (t - char_start) / char_duration
        eased_t = _ease_out_bounce(local_t)
        pixel.opacity = eased_t
        pixel.offset_y = (1 - eased_t) * -20 * config.intensity
        pixel.scale = 0.5 + 0.5 * eased_t
    else:
        pixel.visible = True
        pixel.opacity = 1.0

    return pixel


def _apply_bounce(
    pixel: PixelState,
    t: float,
    pixel_x: float,
    pixel_y: float,
    total_width: float,
    total_height: float,
    config: AnimationConfig,
) -> PixelState:
    """Apply bounce animation - pixels bounce into place from above."""
    # Calculate delay based on position (diagonal wave from top-left)
    # Pixels closer to top-left appear first
    position_factor = (pixel_x / total_width) * 0.5 + (pixel_y / total_height) * 0.5
    delay = position_factor * 0.4  # Spread over 40% of animation

    # Normalize time after delay, clamped to 0-1
    if t < delay:
        adjusted_t = 0
    else:
        adjusted_t = min(1.0, (t - delay) / (0.5))  # Animation takes 50% of remaining time

    drop_distance = 40 * config.intensity

    if adjusted_t <= 0:
        # Not yet started - hidden above
        pixel.visible = False
        pixel.opacity = 0
        pixel.offset_y = -drop_distance
    elif adjusted_t < 1:
        # Bouncing in
        pixel.visible = True
        pixel.opacity = 1.0
        eased = _ease_out_bounce(adjusted_t)
        pixel.offset_y = (1 - eased) * -drop_distance
        pixel.scale = 0.5 + 0.5 * eased
    else:
        # Settled in place
        pixel.visible = True
        pixel.opacity = 1.0
        pixel.offset_y = 0
        pixel.scale = 1.0

    return pixel


def _apply_glitch(
    pixel: PixelState,
    t: float,
    pixel_x: float,
    pixel_y: float,
    total_width: float,
    total_height: float,
    config: AnimationConfig,
) -> PixelState:
    """Apply glitch/distortion animation."""
    # Pseudo-random glitch based on time and position
    seed = int(pixel_x * 100 + pixel_y * 1000 + t * 10000) % 1000

    # Occasional horizontal displacement
    glitch_chance = 0.1 * config.intensity
    if (seed % 100) / 100 < glitch_chance:
        pixel.offset_x = ((seed % 20) - 10) * config.intensity

    # Color shift glitch
    if (seed % 50) / 50 < glitch_chance * 0.5:
        pixel.color_shift = (seed % 100) / 100

    # Occasional visibility flicker
    if (seed % 200) / 200 < glitch_chance * 0.3:
        pixel.opacity = 0.3

    return pixel


def _apply_rainbow_flow(
    pixel: PixelState,
    t: float,
    pixel_x: float,
    pixel_y: float,
    total_width: float,
    total_height: float,
    config: AnimationConfig,
) -> PixelState:
    """Apply flowing rainbow animation."""
    # Shift the color based on position and time
    position_phase = pixel_x / total_width
    pixel.color_shift = (position_phase + t) % 1.0
    return pixel


def _apply_typewriter(
    pixel: PixelState,
    t: float,
    pixel_x: float,
    pixel_y: float,
    total_width: float,
    total_height: float,
    config: AnimationConfig,
    char_index: int = 0,
    total_chars: int = 1,
) -> PixelState:
    """Apply typewriter animation - characters appear with cursor effect."""
    # Each character gets equal time
    char_duration = 0.8 / total_chars
    char_start = char_index * char_duration

    if t < char_start:
        pixel.visible = False
        pixel.opacity = 0
    else:
        pixel.visible = True
        # Quick fade in
        local_t = min(1, (t - char_start) / 0.05)
        pixel.opacity = local_t

    return pixel


def _apply_float(
    pixel: PixelState,
    t: float,
    pixel_x: float,
    pixel_y: float,
    total_width: float,
    total_height: float,
    config: AnimationConfig,
) -> PixelState:
    """Apply gentle floating animation."""
    # Use position-based phase offsets for organic movement
    # Each pixel floats slightly differently based on position
    phase_x = (pixel_x / total_width) * 2 * math.pi
    phase_y = (pixel_y / total_height) * 2 * math.pi

    # Use integer cycle counts (1, 2) for perfect looping
    # Combine horizontal and vertical waves with different phases
    float_x = math.sin(t * 2 * math.pi + phase_x) * 2 * config.intensity
    float_y = (
        math.sin(t * 2 * math.pi + phase_y) * 2 * config.intensity +
        math.sin(t * 4 * math.pi + phase_x * 0.5) * 1.5 * config.intensity
    )

    pixel.offset_x = float_x
    pixel.offset_y = float_y
    return pixel


def _apply_shake(
    pixel: PixelState,
    t: float,
    pixel_x: float,
    pixel_y: float,
    total_width: float,
    total_height: float,
    config: AnimationConfig,
) -> PixelState:
    """Apply shake/vibration animation."""
    # High frequency shake
    shake_x = math.sin(t * 50 * math.pi) * 1.5 * config.intensity
    shake_y = math.cos(t * 50 * math.pi * 1.3) * 1.5 * config.intensity

    pixel.offset_x = shake_x
    pixel.offset_y = shake_y
    return pixel


# =============================================================================
# FRAME GENERATION
# =============================================================================


def _shift_color_hue(hex_color: str, shift: float) -> str:
    """Shift the hue of a hex color by a given amount (0-1)."""
    # Convert hex to RGB
    hex_color = hex_color.lstrip("#")
    r = int(hex_color[0:2], 16) / 255
    g = int(hex_color[2:4], 16) / 255
    b = int(hex_color[4:6], 16) / 255

    # RGB to HSV
    max_c = max(r, g, b)
    min_c = min(r, g, b)
    diff = max_c - min_c

    if diff == 0:
        h = 0
    elif max_c == r:
        h = ((g - b) / diff) % 6
    elif max_c == g:
        h = (b - r) / diff + 2
    else:
        h = (r - g) / diff + 4

    h = h / 6  # Normalize to 0-1
    s = 0 if max_c == 0 else diff / max_c
    v = max_c

    # Shift hue
    h = (h + shift) % 1.0

    # HSV to RGB
    i = int(h * 6)
    f = h * 6 - i
    p = v * (1 - s)
    q = v * (1 - f * s)
    t = v * (1 - (1 - f) * s)

    i = i % 6
    if i == 0:
        r, g, b = v, t, p
    elif i == 1:
        r, g, b = q, v, p
    elif i == 2:
        r, g, b = p, v, t
    elif i == 3:
        r, g, b = p, q, v
    elif i == 4:
        r, g, b = t, p, v
    else:
        r, g, b = v, p, q

    # Convert back to hex
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


def _render_animated_pixel(
    base_x: float,
    base_y: float,
    state: PixelState,
    config: RenderConfig,
    color: str,
    shape: PixelShape,
    is_shadow: bool = False,
    shadow_layer: int = 0,
    row: int = 0,
    col: int = 0,
) -> str | None:
    """Render a single animated pixel with transforms applied."""
    if not state.visible or state.opacity <= 0:
        return None

    # Apply position transforms
    x = base_x + state.offset_x
    y = base_y + state.offset_y

    # Apply color shift if any
    if state.color_shift > 0:
        color = _shift_color_hue(color, state.color_shift)

    # Get style attributes with opacity modification
    size = config.pixel_size
    fill_color, opacity_attr, style_attr = _get_style_attrs(config, color, is_shadow, shadow_layer)

    # Modify opacity
    if state.opacity < 1.0:
        if "fill-opacity" in style_attr:
            # Replace existing opacity
            import re
            match = re.search(r'fill-opacity="([^"]+)"', style_attr)
            if match:
                current_opacity = float(match.group(1))
                new_opacity = current_opacity * state.opacity
                style_attr = re.sub(r'fill-opacity="[^"]+"', f'fill-opacity="{new_opacity:.2f}"', style_attr)
        else:
            style_attr += f' fill-opacity="{state.opacity:.2f}"'

    # Apply scale via transform
    if state.scale != 1.0:
        cx = x + size / 2
        cy = y + size / 2
        # Scale around center
        transform = f' transform="translate({cx:.1f},{cy:.1f}) scale({state.scale:.2f}) translate({-cx:.1f},{-cy:.1f})"'
        # For now, apply scale by adjusting position and size
        scaled_size = size * state.scale
        x = x + (size - scaled_size) / 2
        y = y + (size - scaled_size) / 2
        # Create a modified config with scaled size
        scaled_config = RenderConfig(
            pixel_size=int(scaled_size),
            gap=config.gap,
            letter_spacing=config.letter_spacing,
            shadows=config.shadows,
            shadow_offset=config.shadow_offset,
            style=config.style,
            gradient=config.gradient,
            colors=config.colors,
            stroke_width=config.stroke_width,
            border_radius=config.border_radius,
            padding=config.padding,
            smart_shapes=config.smart_shapes,
            pixel_style=config.pixel_style,
        )
        return _render_smart_pixel(x, y, scaled_config, color, shape, is_shadow, shadow_layer, row, col)

    return _render_smart_pixel(x, y, config, color, shape, is_shadow, shadow_layer, row, col)


def generate_frame(
    text: str,
    render_config: RenderConfig,
    anim_config: AnimationConfig,
    frame_time: float,  # 0.0 to 1.0
    font: dict | None = None,
) -> str:
    """Generate a single animation frame as SVG.

    Args:
        text: Text to render
        render_config: Base render configuration
        anim_config: Animation configuration
        frame_time: Normalized time (0.0 = start, 1.0 = end)
        font: Font dictionary (defaults to FONT_5X7)

    Returns:
        SVG string for this frame
    """
    from .fonts import FONT_5X7, get_char_map, get_font_dimensions

    if font is None:
        font = FONT_5X7

    char_width, char_height = get_font_dimensions(font)
    unit = render_config.pixel_size + render_config.gap

    # Calculate dimensions
    char_pixel_width = char_width * unit - render_config.gap
    char_pixel_height = char_height * unit - render_config.gap
    letter_gap = render_config.letter_spacing * unit

    num_chars = len(text)
    content_width = (num_chars * char_pixel_width) + ((num_chars - 1) * letter_gap)
    shadow_extra = render_config.shadows * render_config.shadow_offset
    gradient_width = content_width

    total_width = content_width + shadow_extra + (2 * render_config.padding)
    total_height = char_pixel_height + shadow_extra + (2 * render_config.padding)

    # Animation transform function based on preset
    transform_map = {
        AnimationPreset.WAVE: _apply_wave,
        AnimationPreset.PULSE: _apply_pulse,
        AnimationPreset.SHIMMER: _apply_shimmer,
        AnimationPreset.BOUNCE: _apply_bounce,
        AnimationPreset.GLITCH: _apply_glitch,
        AnimationPreset.RAINBOW_FLOW: _apply_rainbow_flow,
        AnimationPreset.FLOAT: _apply_float,
        AnimationPreset.SHAKE: _apply_shake,
    }

    # Special handling for character-based animations
    char_based_anims = {AnimationPreset.CASCADE, AnimationPreset.TYPEWRITER}

    # Start building SVG
    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_width:.0f} {total_height:.0f}" '
        f'width="{total_width:.0f}" height="{total_height:.0f}">',
    ]

    # Add background if specified
    if render_config.colors.background:
        svg_parts.append(
            f'  <rect width="100%" height="100%" fill="{render_config.colors.background}"/>'
        )

    content_start_x = float(render_config.padding)

    # Render shadow layers first
    for shadow_layer in range(render_config.shadows - 1, -1, -1):
        layer_offset = (render_config.shadows - shadow_layer) * render_config.shadow_offset
        current_x = render_config.padding + layer_offset
        current_y = render_config.padding + layer_offset

        for char_idx, char in enumerate(text):
            char_map = get_char_map(char, font)
            if char_map:
                for row_idx, row in enumerate(char_map):
                    for col_idx, active in enumerate(row):
                        if active:
                            base_x = current_x + (col_idx * unit)
                            base_y = current_y + (row_idx * unit)

                            # Create pixel state and apply animation
                            state = PixelState(x=base_x, y=base_y)

                            if anim_config.preset in char_based_anims:
                                if anim_config.preset == AnimationPreset.CASCADE:
                                    state = _apply_cascade(
                                        state, frame_time, base_x, base_y,
                                        content_width, char_pixel_height, anim_config,
                                        char_idx, len(text)
                                    )
                                elif anim_config.preset == AnimationPreset.TYPEWRITER:
                                    state = _apply_typewriter(
                                        state, frame_time, base_x, base_y,
                                        content_width, char_pixel_height, anim_config,
                                        char_idx, len(text)
                                    )
                            elif anim_config.preset in transform_map:
                                state = transform_map[anim_config.preset](
                                    state, frame_time, base_x - content_start_x, base_y - render_config.padding,
                                    content_width, char_pixel_height, anim_config
                                )

                            relative_x = base_x - content_start_x
                            color = _get_gradient_color(relative_x, gradient_width, render_config)
                            shape = _classify_pixel(char_map, row_idx, col_idx)

                            elem = _render_animated_pixel(
                                base_x, base_y, state, render_config, color, shape,
                                is_shadow=True, shadow_layer=shadow_layer,
                                row=row_idx, col=col_idx
                            )
                            if elem:
                                svg_parts.append(elem)

                current_x += char_pixel_width + letter_gap

    # Render main text layer
    current_x = float(render_config.padding)
    current_y = float(render_config.padding)

    svg_parts.append("  <g>")

    for char_idx, char in enumerate(text):
        char_map = get_char_map(char, font)
        if char_map:
            for row_idx, row in enumerate(char_map):
                for col_idx, active in enumerate(row):
                    if active:
                        base_x = current_x + (col_idx * unit)
                        base_y = current_y + (row_idx * unit)

                        # Create pixel state and apply animation
                        state = PixelState(x=base_x, y=base_y)

                        if anim_config.preset in char_based_anims:
                            if anim_config.preset == AnimationPreset.CASCADE:
                                state = _apply_cascade(
                                    state, frame_time, base_x, base_y,
                                    content_width, char_pixel_height, anim_config,
                                    char_idx, len(text)
                                )
                            elif anim_config.preset == AnimationPreset.TYPEWRITER:
                                state = _apply_typewriter(
                                    state, frame_time, base_x, base_y,
                                    content_width, char_pixel_height, anim_config,
                                    char_idx, len(text)
                                )
                        elif anim_config.preset in transform_map:
                            state = transform_map[anim_config.preset](
                                state, frame_time, base_x - content_start_x, base_y - render_config.padding,
                                content_width, char_pixel_height, anim_config
                            )

                        relative_x = base_x - content_start_x
                        color = _get_gradient_color(relative_x, gradient_width, render_config)
                        shape = _classify_pixel(char_map, row_idx, col_idx)

                        elem = _render_animated_pixel(
                            base_x, base_y, state, render_config, color, shape,
                            is_shadow=False, row=row_idx, col=col_idx
                        )
                        if elem:
                            svg_parts.append(elem)

            current_x += char_pixel_width + letter_gap

    svg_parts.append("  </g>")
    svg_parts.append("</svg>")

    return "\n".join(svg_parts)


def generate_gif(
    text: str,
    render_config: RenderConfig,
    anim_config: AnimationConfig,
    gif_config: GifConfig,
    output_path: str,
    font: dict | None = None,
    progress_callback: Callable[[int, int], None] | None = None,
) -> None:
    """Generate an animated GIF from text.

    Args:
        text: Text to render
        render_config: Base render configuration
        anim_config: Animation configuration
        gif_config: GIF output configuration
        output_path: Path to save the GIF
        font: Font dictionary (defaults to FONT_5X7)
        progress_callback: Optional callback(current_frame, total_frames)
    """
    try:
        from PIL import Image
        import cairosvg
    except ImportError as e:
        raise ImportError(
            "Animation requires 'pillow' and 'cairosvg' packages. "
            "Install with: uv pip install 'pixl-logo[animate]'"
        ) from e

    # Calculate number of frames
    total_frames = int(anim_config.duration * anim_config.fps)
    if total_frames < 2:
        total_frames = 2

    # Handle loop mode for frame generation
    if anim_config.loop_mode == LoopMode.BOUNCE:
        # Generate forward frames then reverse
        frame_times = []
        for i in range(total_frames):
            frame_times.append(i / (total_frames - 1))
        for i in range(total_frames - 2, 0, -1):
            frame_times.append(i / (total_frames - 1))
        total_frames = len(frame_times)
    else:
        frame_times = [i / max(1, total_frames - 1) for i in range(total_frames)]

    frames = []

    for i, t in enumerate(frame_times):
        if progress_callback:
            progress_callback(i + 1, total_frames)

        # Generate SVG frame
        svg_content = generate_frame(text, render_config, anim_config, t, font)

        # Convert SVG to PNG bytes
        png_bytes = cairosvg.svg2png(
            bytestring=svg_content.encode('utf-8'),
            scale=gif_config.scale,
        )

        # Load as PIL Image
        img = Image.open(io.BytesIO(png_bytes))

        # Convert to palette mode for GIF
        if img.mode == 'RGBA':
            # Handle transparency
            if gif_config.background_color:
                bg = Image.new('RGB', img.size, gif_config.background_color)
                bg.paste(img, mask=img.split()[3])
                img = bg
            else:
                img = img.convert('P', palette=Image.ADAPTIVE, colors=256)
        elif img.mode != 'P':
            img = img.convert('P', palette=Image.ADAPTIVE, colors=256)

        frames.append(img)

    # Calculate frame duration in milliseconds
    frame_duration = int(1000 / anim_config.fps)

    # Save as GIF
    frames[0].save(
        output_path,
        save_all=True,
        append_images=frames[1:],
        duration=frame_duration,
        loop=gif_config.loop_count,
        optimize=gif_config.optimize,
    )


def list_animation_presets() -> dict[str, str]:
    """Return a dictionary of animation preset names and descriptions."""
    return {
        "wave": "Sinusoidal wave pattern flowing through pixels",
        "pulse": "Gentle breathing/scaling effect on all pixels",
        "shimmer": "Random sparkle/twinkle effect across pixels",
        "cascade": "Letters appear one by one with bounce",
        "bounce": "Pixels bounce into place from above",
        "glitch": "Digital glitch/distortion effect",
        "rainbow_flow": "Animated rainbow gradient flowing through",
        "typewriter": "Characters type in sequentially like typing",
        "float": "Gentle floating/bobbing motion",
        "shake": "Rapid shake/vibration effect",
    }
