"""Command-line interface for pixl-logo."""

import random as rand
from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.panel import Panel

from .renderer import (
    ColorScheme,
    GradientType,
    PixelStyle,
    RenderConfig,
    Style,
    render_text,
    render_to_file,
)

# Import animation types (always available for type hints)
from .animation import AnimationPreset, LoopMode

app = typer.Typer(
    name="pixl",
    help="Generate beautiful pixel-art rendered logos in SVG format.",
    add_completion=False,
)

console = Console()


# Predefined color themes
THEMES = {
    "default": ColorScheme(),
    "claude": ColorScheme(
        primary="#D97706",  # Warm orange
        secondary="#F59E0B",
        shadow="#1F2937",
        background="#0F172A",
    ),
    "ocean": ColorScheme(
        primary="#06B6D4",
        secondary="#0EA5E9",
        shadow="#164E63",
        background="#0C4A6E",
    ),
    "forest": ColorScheme(
        primary="#22C55E",
        secondary="#10B981",
        shadow="#14532D",
        background="#052E16",
    ),
    "sunset": ColorScheme(
        primary="#F43F5E",
        secondary="#FB923C",
        shadow="#4C1D35",
        background="#1C1917",
        rainbow_colors=["#F43F5E", "#FB7185", "#FB923C", "#FBBF24", "#FDE047"],
    ),
    "neon": ColorScheme(
        primary="#A855F7",
        secondary="#EC4899",
        shadow="#581C87",
        background="#0F0F23",
        rainbow_colors=["#EC4899", "#A855F7", "#6366F1", "#06B6D4", "#22D3EE"],
    ),
    "mono": ColorScheme(
        primary="#E5E7EB",
        secondary="#9CA3AF",
        shadow="#374151",
        background="#111827",
    ),
    "retro": ColorScheme(
        primary="#FBBF24",
        secondary="#F59E0B",
        shadow="#78350F",
        background="#1C1917",
        rainbow_colors=["#FBBF24", "#FB923C", "#F97316", "#EF4444", "#DC2626"],
    ),
    "cyberpunk": ColorScheme(
        primary="#22D3EE",
        secondary="#F0ABFC",
        shadow="#164E63",
        background="#020617",
        rainbow_colors=["#22D3EE", "#818CF8", "#C084FC", "#F0ABFC", "#FB7185"],
    ),
    "matrix": ColorScheme(
        primary="#22C55E",
        secondary="#4ADE80",
        shadow="#052E16",
        background="#000000",
    ),
    "fire": ColorScheme(
        primary="#EF4444",
        secondary="#FBBF24",
        shadow="#450A0A",
        background="#0C0A09",
        rainbow_colors=["#FBBF24", "#F97316", "#EF4444", "#DC2626", "#991B1B"],
    ),
}


def parse_color_list(colors: str) -> list[str]:
    """Parse comma-separated color list."""
    return [c.strip() for c in colors.split(",") if c.strip()]


@app.command()
def generate(
    text: Annotated[str, typer.Argument(help="Text to render as pixel logo")],
    output: Annotated[
        Optional[Path],
        typer.Option(
            "-o",
            "--output",
            help="Output file path (defaults to stdout if not specified)",
        ),
    ] = None,
    size: Annotated[
        int, typer.Option("--size", "-s", help="Size of each pixel block")
    ] = 8,
    gap: Annotated[
        int, typer.Option("--gap", "-g", help="Gap between pixels")
    ] = 2,
    letter_spacing: Annotated[
        int,
        typer.Option("--letter-spacing", "-l", help="Extra spacing between letters"),
    ] = 1,
    shadows: Annotated[
        int, typer.Option("--shadows", help="Number of shadow layers (0-5)")
    ] = 2,
    shadow_offset: Annotated[
        int, typer.Option("--shadow-offset", help="Offset for each shadow layer")
    ] = 4,
    style: Annotated[
        Style, typer.Option("--style", help="Rendering style")
    ] = Style.BLOCK,
    gradient: Annotated[
        GradientType, typer.Option("--gradient", help="Gradient type")
    ] = GradientType.NONE,
    theme: Annotated[
        str,
        typer.Option(
            "--theme",
            "-t",
            help=f"Color theme: {', '.join(THEMES.keys())}",
        ),
    ] = "default",
    primary: Annotated[
        Optional[str],
        typer.Option("--primary", "-p", help="Primary color (hex)"),
    ] = None,
    secondary: Annotated[
        Optional[str],
        typer.Option("--secondary", help="Secondary color for linear gradient (hex)"),
    ] = None,
    shadow_color: Annotated[
        Optional[str],
        typer.Option("--shadow-color", help="Shadow color (hex)"),
    ] = None,
    background: Annotated[
        Optional[str],
        typer.Option("--background", "-b", help="Background color (hex, or 'none')"),
    ] = None,
    rainbow_colors: Annotated[
        Optional[str],
        typer.Option(
            "--rainbow-colors",
            help="Comma-separated list of colors for rainbow gradient",
        ),
    ] = None,
    stroke_width: Annotated[
        float, typer.Option("--stroke-width", help="Width of outline stroke")
    ] = 1.0,
    border_radius: Annotated[
        float, typer.Option("--border-radius", "-r", help="Corner radius for pixels (ignored if smart-shapes enabled)")
    ] = 0.0,
    padding: Annotated[
        int, typer.Option("--padding", help="Padding around the logo")
    ] = 20,
    smart_shapes: Annotated[
        bool, typer.Option("--smart-shapes/--no-smart-shapes", help="Enable smart shape detection (corners, end caps, etc.)")
    ] = True,
    pixel_style: Annotated[
        PixelStyle, typer.Option("--pixel-style", "-ps", help="Visual style for pixels: rounded, diamond, organic, isometric, neon, dots, slash, brick, circuit, pixel")
    ] = PixelStyle.ROUNDED,
) -> None:
    """Generate a pixel-art logo from text.

    Examples:
        pixl generate "HELLO"
        pixl generate "VIBE" -o logo.svg --theme neon --gradient rainbow
        pixl generate "CODE" --shadows 3 --style outline --theme matrix
        pixl generate "COOL" --pixel-style diamond --gradient rainbow
    """
    # Start with theme colors
    colors = THEMES.get(theme, THEMES["default"])

    # Override with custom colors if provided
    if primary:
        colors = ColorScheme(
            primary=primary,
            secondary=colors.secondary,
            shadow=colors.shadow,
            background=colors.background,
            rainbow_colors=colors.rainbow_colors,
        )
    if secondary:
        colors = ColorScheme(
            primary=colors.primary,
            secondary=secondary,
            shadow=colors.shadow,
            background=colors.background,
            rainbow_colors=colors.rainbow_colors,
        )
    if shadow_color:
        colors = ColorScheme(
            primary=colors.primary,
            secondary=colors.secondary,
            shadow=shadow_color,
            background=colors.background,
            rainbow_colors=colors.rainbow_colors,
        )
    if background is not None:
        bg = None if background.lower() == "none" else background
        colors = ColorScheme(
            primary=colors.primary,
            secondary=colors.secondary,
            shadow=colors.shadow,
            background=bg,
            rainbow_colors=colors.rainbow_colors,
        )
    if rainbow_colors:
        colors = ColorScheme(
            primary=colors.primary,
            secondary=colors.secondary,
            shadow=colors.shadow,
            background=colors.background,
            rainbow_colors=parse_color_list(rainbow_colors),
        )

    # Create render config
    config = RenderConfig(
        pixel_size=size,
        gap=gap,
        letter_spacing=letter_spacing,
        shadows=shadows,
        shadow_offset=shadow_offset,
        style=style,
        gradient=gradient,
        colors=colors,
        stroke_width=stroke_width,
        border_radius=border_radius,
        padding=padding,
        smart_shapes=smart_shapes,
        pixel_style=pixel_style,
    )

    # Generate SVG
    svg_content = render_text(text, config)

    if output:
        render_to_file(text, str(output), config)
        console.print(f"[green]Logo saved to:[/green] {output}")
    else:
        # Output to stdout
        print(svg_content)


@app.command()
def themes() -> None:
    """List available color themes."""
    console.print(Panel("[bold]Available Themes[/bold]", expand=False))
    for name, scheme in THEMES.items():
        console.print(f"\n[bold cyan]{name}[/bold cyan]")
        console.print(f"  Primary:    [bold]{scheme.primary}[/bold]")
        console.print(f"  Secondary:  {scheme.secondary}")
        console.print(f"  Shadow:     {scheme.shadow}")
        console.print(f"  Background: {scheme.background or 'none'}")


@app.command()
def styles() -> None:
    """List available pixel styles."""
    console.print(Panel("[bold]Available Pixel Styles[/bold]", expand=False))

    style_info = {
        "rounded": "Smooth rounded corners based on pixel context (default)",
        "diamond": "Rhombus/diamond shapes with pointed ends",
        "organic": "Blob-like shapes with wavy, organic curves",
        "isometric": "3D isometric cubes with lighting",
        "neon": "Thin glowing lines like neon signs",
        "dots": "Circular dots varying by context",
        "slash": "Diagonal slash marks",
        "brick": "Offset brick pattern with mortar gaps",
        "circuit": "Circuit board traces with nodes",
        "pixel": "Classic sharp-edged squares (no smart shapes)",
    }

    for name, description in style_info.items():
        console.print(f"\n[bold cyan]{name}[/bold cyan]")
        console.print(f"  {description}")


@app.command()
def preview(
    text: Annotated[str, typer.Argument(help="Text to preview")] = "PIXL",
    theme: Annotated[str, typer.Option("--theme", "-t", help="Theme to preview")] = "default",
) -> None:
    """Preview a logo in the terminal (ASCII approximation).

    Note: This is a rough preview. The actual SVG output will look much better.
    """
    from .fonts import get_char_map, get_font_dimensions

    char_width, char_height = get_font_dimensions()

    console.print(f"\n[bold]Preview: {text}[/bold] (theme: {theme})\n")

    colors = THEMES.get(theme, THEMES["default"])
    block_char = "█"

    for row in range(char_height):
        line = ""
        for char in text:
            char_map = get_char_map(char)
            if char_map:
                for col in range(char_width):
                    if char_map[row][col]:
                        line += block_char + block_char
                    else:
                        line += "  "
                line += "  "  # Letter spacing
            else:
                line += "  " * (char_width + 1)
        console.print(f"[{colors.primary}]{line}[/]")

    console.print()


@app.command()
def demo(
    output_dir: Annotated[
        Path,
        typer.Argument(help="Directory to save demo files"),
    ] = Path("."),
) -> None:
    """Generate demo logos showcasing different styles and themes."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Classic theme demos (text, theme, gradient, style, shadows, pixel_style)
    demos = [
        ("CLAUDE", "claude", GradientType.LINEAR, Style.BLOCK, 2, PixelStyle.ROUNDED),
        ("VIBE", "neon", GradientType.RAINBOW, Style.BLOCK, 3, PixelStyle.ROUNDED),
        ("CODE", "matrix", GradientType.NONE, Style.BLOCK, 2, PixelStyle.ROUNDED),
        ("PIXL", "cyberpunk", GradientType.RAINBOW, Style.HYBRID, 2, PixelStyle.ROUNDED),
        ("RETRO", "retro", GradientType.LINEAR, Style.BLOCK, 3, PixelStyle.ROUNDED),
        ("FIRE", "fire", GradientType.RAINBOW, Style.BLOCK, 2, PixelStyle.ROUNDED),
    ]

    # Pixel style showcase demos
    style_demos = [
        ("DIAMOND", "sunset", GradientType.RAINBOW, Style.BLOCK, 2, PixelStyle.DIAMOND),
        ("ORGANIC", "ocean", GradientType.RAINBOW, Style.BLOCK, 2, PixelStyle.ORGANIC),
        ("3D", "claude", GradientType.LINEAR, Style.BLOCK, 0, PixelStyle.ISOMETRIC),
        ("NEON", "neon", GradientType.RAINBOW, Style.BLOCK, 2, PixelStyle.NEON),
        ("DOTS", "cyberpunk", GradientType.RAINBOW, Style.BLOCK, 2, PixelStyle.DOTS),
        ("SLASH", "fire", GradientType.RAINBOW, Style.BLOCK, 1, PixelStyle.SLASH),
        ("BRICK", "retro", GradientType.LINEAR, Style.BLOCK, 2, PixelStyle.BRICK),
        ("CIRCUIT", "matrix", GradientType.NONE, Style.BLOCK, 1, PixelStyle.CIRCUIT),
        ("PIXEL", "mono", GradientType.NONE, Style.BLOCK, 2, PixelStyle.PIXEL),
    ]

    console.print("[bold]Generating demo logos...[/bold]\n")

    console.print("[dim]Theme demos:[/dim]")
    for text, theme, gradient, style, shadows, pixel_style in demos:
        colors = THEMES[theme]
        config = RenderConfig(
            pixel_size=10,
            gap=2,
            letter_spacing=1,
            shadows=shadows,
            shadow_offset=5,
            style=style,
            gradient=gradient,
            colors=colors,
            border_radius=1,
            padding=30,
            smart_shapes=True,
            pixel_style=pixel_style,
        )

        filename = f"demo_{text.lower()}_{theme}.svg"
        filepath = output_dir / filename
        render_to_file(text, str(filepath), config)
        console.print(f"  [green]✓[/green] {filename}")

    console.print("\n[dim]Pixel style demos:[/dim]")
    for text, theme, gradient, style, shadows, pixel_style in style_demos:
        colors = THEMES[theme]
        config = RenderConfig(
            pixel_size=12,
            gap=2,
            letter_spacing=1,
            shadows=shadows,
            shadow_offset=5,
            style=style,
            gradient=gradient,
            colors=colors,
            border_radius=1,
            padding=30,
            smart_shapes=True,
            pixel_style=pixel_style,
        )

        filename = f"style_{pixel_style.value}_{text.lower()}.svg"
        filepath = output_dir / filename
        render_to_file(text, str(filepath), config)
        console.print(f"  [green]✓[/green] {filename}")

    console.print(f"\n[bold green]Demo files saved to {output_dir}[/bold green]")


def _parse_svg_metadata(svg_path: Path) -> dict:
    """Parse metadata from a pixl-logo SVG file."""
    import re

    content = svg_path.read_text()

    # Extract the CLI command from <desc> tag
    desc_match = re.search(r'<desc>pixl-logo \| [^|]+ \| (.+?)</desc>', content)
    if not desc_match:
        raise ValueError("SVG does not contain pixl-logo metadata")

    cli_cmd = desc_match.group(1)

    # Parse the CLI command into a dict
    params = {}

    # Extract text (first quoted argument after 'generate')
    text_match = re.search(r'generate\s+"([^"]+)"', cli_cmd)
    if text_match:
        params['text'] = text_match.group(1)

    # Extract other parameters
    param_patterns = {
        'size': r'--size\s+(\d+)',
        'gap': r'--gap\s+(\d+)',
        'letter_spacing': r'--letter-spacing\s+(\d+)',
        'shadows': r'--shadows\s+(\d+)',
        'shadow_offset': r'--shadow-offset\s+(\d+)',
        'style': r'--style\s+(\w+)',
        'gradient': r'--gradient\s+(\w+)',
        'padding': r'--padding\s+(\d+)',
        'stroke_width': r'--stroke-width\s+([\d.]+)',
        'border_radius': r'--border-radius\s+([\d.]+)',
        'pixel_style': r'--pixel-style\s+(\w+)',
        'primary': r'--primary\s+([#\w]+)',
        'secondary': r'--secondary\s+([#\w]+)',
        'shadow_color': r'--shadow-color\s+([#\w]+)',
        'background': r'--background\s+([#\w]+|none)',
        'rainbow_colors': r'--rainbow-colors\s+"([^"]+)"',
    }

    for key, pattern in param_patterns.items():
        match = re.search(pattern, cli_cmd)
        if match:
            params[key] = match.group(1)

    # Check for --no-smart-shapes
    params['smart_shapes'] = '--no-smart-shapes' not in cli_cmd

    return params


@app.command()
def animate_svg(
    svg_file: Annotated[Path, typer.Argument(help="Source SVG file with pixl-logo metadata")],
    output: Annotated[
        Path,
        typer.Option("-o", "--output", help="Output GIF file path"),
    ],
    preset: Annotated[
        AnimationPreset,
        typer.Option("--preset", "-p", help="Animation preset to use"),
    ] = AnimationPreset.WAVE,
    duration: Annotated[
        float,
        typer.Option("--duration", "-d", help="Animation duration in seconds"),
    ] = 2.0,
    fps: Annotated[
        int,
        typer.Option("--fps", help="Frames per second (10-30 recommended)"),
    ] = 15,
    loop_mode: Annotated[
        LoopMode,
        typer.Option("--loop-mode", help="How animation should loop"),
    ] = LoopMode.LOOP,
    intensity: Annotated[
        float,
        typer.Option("--intensity", "-i", help="Animation intensity (0.5=subtle, 2.0=dramatic)"),
    ] = 1.0,
    scale: Annotated[
        float,
        typer.Option("--scale", help="Scale factor for output (1.0=original)"),
    ] = 1.0,
    quality: Annotated[
        int,
        typer.Option("--quality", "-q", help="GIF quality (1-100)"),
    ] = 85,
) -> None:
    """Generate an animated GIF from an existing pixl-logo SVG.

    Reads the generation parameters from the SVG's embedded metadata and
    creates an animation with the same styling.

    Examples:
        pixl animate-svg logo.svg -o logo.gif
        pixl animate-svg logo.svg -o logo.gif --preset cascade --duration 3
        pixl animate-svg logo.svg -o logo.gif --preset pulse --intensity 1.5
    """
    try:
        from .animation import AnimationConfig, GifConfig, generate_gif
    except ImportError:
        console.print("[red]Error: Animation requires optional dependencies.[/red]")
        console.print("Install with: [cyan]uv pip install 'pixl-logo[animate]'[/cyan]")
        raise typer.Exit(1)

    if not svg_file.exists():
        console.print(f"[red]Error: File not found: {svg_file}[/red]")
        raise typer.Exit(1)

    try:
        params = _parse_svg_metadata(svg_file)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)

    console.print(f"[dim]Loaded settings from:[/dim] {svg_file}")
    console.print(f"[dim]Text:[/dim] {params.get('text', 'UNKNOWN')}")

    # Build color scheme from parsed params
    colors = ColorScheme()
    if 'primary' in params:
        colors = ColorScheme(
            primary=params['primary'],
            secondary=params.get('secondary', colors.secondary),
            shadow=params.get('shadow_color', colors.shadow),
            background=params.get('background') if params.get('background') != 'none' else None,
            rainbow_colors=params.get('rainbow_colors', '').split(',') if params.get('rainbow_colors') else colors.rainbow_colors,
        )

    # Create render config from parsed params
    render_config = RenderConfig(
        pixel_size=int(params.get('size', 8)),
        gap=int(params.get('gap', 2)),
        letter_spacing=int(params.get('letter_spacing', 1)),
        shadows=int(params.get('shadows', 2)),
        shadow_offset=int(params.get('shadow_offset', 4)),
        style=Style(params.get('style', 'block')),
        gradient=GradientType(params.get('gradient', 'none')),
        colors=colors,
        stroke_width=float(params.get('stroke_width', 1.0)),
        border_radius=float(params.get('border_radius', 0.0)),
        padding=int(params.get('padding', 20)),
        smart_shapes=params.get('smart_shapes', True),
        pixel_style=PixelStyle(params.get('pixel_style', 'rounded')),
    )

    # Create animation config
    anim_config = AnimationConfig(
        preset=preset,
        duration=duration,
        fps=fps,
        loop_mode=loop_mode,
        intensity=intensity,
    )

    # Create GIF config
    gif_config = GifConfig(
        scale=scale,
        quality=quality,
    )

    text = params.get('text', 'PIXL')

    # Calculate total frames for progress
    total_frames = int(duration * fps)
    if loop_mode == LoopMode.BOUNCE:
        total_frames = total_frames * 2 - 2

    console.print(f"\n[bold]Generating animated GIF...[/bold]")
    console.print(f"  Preset: [cyan]{preset.value}[/cyan]")
    console.print(f"  Duration: [cyan]{duration}s[/cyan] @ [cyan]{fps}fps[/cyan]")
    console.print(f"  Frames: [cyan]{total_frames}[/cyan]")

    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    ) as progress:
        task = progress.add_task("Rendering frames...", total=total_frames)

        def update_progress(current: int, total: int) -> None:
            progress.update(task, completed=current)

        try:
            generate_gif(
                text=text,
                render_config=render_config,
                anim_config=anim_config,
                gif_config=gif_config,
                output_path=str(output),
                progress_callback=update_progress,
            )
        except ImportError as e:
            console.print(f"\n[red]Error: {e}[/red]")
            raise typer.Exit(1)

    console.print(f"\n[green]Animation saved to:[/green] {output}")


@app.command()
def animations() -> None:
    """List available animation presets."""
    from .animation import list_animation_presets

    console.print(Panel("[bold]Available Animation Presets[/bold]", expand=False))

    presets = list_animation_presets()
    for name, description in presets.items():
        console.print(f"\n[bold cyan]{name}[/bold cyan]")
        console.print(f"  {description}")

    console.print("\n[dim]Use with: pixl animate TEXT --preset <name>[/dim]")
    console.print("[dim]Or from SVG: pixl animate-svg logo.svg -o logo.gif --preset <name>[/dim]")


@app.command()
def animate(
    text: Annotated[str, typer.Argument(help="Text to animate")],
    output: Annotated[
        Path,
        typer.Option(
            "-o",
            "--output",
            help="Output GIF file path",
        ),
    ],
    preset: Annotated[
        AnimationPreset,
        typer.Option("--preset", "-p", help="Animation preset to use"),
    ] = AnimationPreset.WAVE,
    duration: Annotated[
        float,
        typer.Option("--duration", "-d", help="Animation duration in seconds"),
    ] = 2.0,
    fps: Annotated[
        int,
        typer.Option("--fps", help="Frames per second (10-30 recommended)"),
    ] = 15,
    loop_mode: Annotated[
        LoopMode,
        typer.Option("--loop-mode", help="How animation should loop"),
    ] = LoopMode.LOOP,
    intensity: Annotated[
        float,
        typer.Option("--intensity", "-i", help="Animation intensity (0.5=subtle, 2.0=dramatic)"),
    ] = 1.0,
    scale: Annotated[
        float,
        typer.Option("--scale", help="Scale factor for output (1.0=original)"),
    ] = 1.0,
    quality: Annotated[
        int,
        typer.Option("--quality", "-q", help="GIF quality (1-100)"),
    ] = 85,
    size: Annotated[
        int, typer.Option("--size", "-s", help="Size of each pixel block")
    ] = 8,
    gap: Annotated[
        int, typer.Option("--gap", "-g", help="Gap between pixels")
    ] = 2,
    letter_spacing: Annotated[
        int,
        typer.Option("--letter-spacing", "-l", help="Extra spacing between letters"),
    ] = 1,
    shadows: Annotated[
        int, typer.Option("--shadows", help="Number of shadow layers (0-5)")
    ] = 2,
    shadow_offset: Annotated[
        int, typer.Option("--shadow-offset", help="Offset for each shadow layer")
    ] = 4,
    style: Annotated[
        Style, typer.Option("--style", help="Rendering style")
    ] = Style.BLOCK,
    gradient: Annotated[
        GradientType, typer.Option("--gradient", help="Gradient type")
    ] = GradientType.NONE,
    theme: Annotated[
        str,
        typer.Option(
            "--theme",
            "-t",
            help=f"Color theme: {', '.join(THEMES.keys())}",
        ),
    ] = "default",
    primary: Annotated[
        Optional[str],
        typer.Option("--primary", help="Primary color (hex)"),
    ] = None,
    secondary: Annotated[
        Optional[str],
        typer.Option("--secondary", help="Secondary color for linear gradient (hex)"),
    ] = None,
    shadow_color: Annotated[
        Optional[str],
        typer.Option("--shadow-color", help="Shadow color (hex)"),
    ] = None,
    background: Annotated[
        Optional[str],
        typer.Option("--background", "-b", help="Background color (hex, or 'none')"),
    ] = None,
    rainbow_colors: Annotated[
        Optional[str],
        typer.Option(
            "--rainbow-colors",
            help="Comma-separated list of colors for rainbow gradient",
        ),
    ] = None,
    pixel_style: Annotated[
        PixelStyle, typer.Option("--pixel-style", "-ps", help="Visual style for pixels")
    ] = PixelStyle.ROUNDED,
    padding: Annotated[
        int, typer.Option("--padding", help="Padding around the logo")
    ] = 20,
) -> None:
    """Generate an animated GIF logo.

    Requires the 'animate' optional dependencies:
        uv pip install 'pixl-logo[animate]'

    Examples:
        pixl animate "HELLO" -o hello.gif
        pixl animate "WAVE" -o wave.gif --preset wave --theme neon --gradient rainbow
        pixl animate "PULSE" -o pulse.gif --preset pulse --intensity 1.5
        pixl animate "CASCADE" -o cascade.gif --preset cascade --duration 3
        pixl animate "GLITCH" -o glitch.gif --preset glitch --theme cyberpunk
    """
    try:
        from .animation import AnimationConfig, GifConfig, generate_gif
    except ImportError:
        console.print("[red]Error: Animation requires optional dependencies.[/red]")
        console.print("Install with: [cyan]uv pip install 'pixl-logo[animate]'[/cyan]")
        raise typer.Exit(1)

    # Build color scheme
    colors = THEMES.get(theme, THEMES["default"])
    if primary:
        colors = ColorScheme(
            primary=primary,
            secondary=colors.secondary,
            shadow=colors.shadow,
            background=colors.background,
            rainbow_colors=colors.rainbow_colors,
        )
    if secondary:
        colors = ColorScheme(
            primary=colors.primary,
            secondary=secondary,
            shadow=colors.shadow,
            background=colors.background,
            rainbow_colors=colors.rainbow_colors,
        )
    if shadow_color:
        colors = ColorScheme(
            primary=colors.primary,
            secondary=colors.secondary,
            shadow=shadow_color,
            background=colors.background,
            rainbow_colors=colors.rainbow_colors,
        )
    if background is not None:
        bg = None if background.lower() == "none" else background
        colors = ColorScheme(
            primary=colors.primary,
            secondary=colors.secondary,
            shadow=colors.shadow,
            background=bg,
            rainbow_colors=colors.rainbow_colors,
        )
    if rainbow_colors:
        colors = ColorScheme(
            primary=colors.primary,
            secondary=colors.secondary,
            shadow=colors.shadow,
            background=colors.background,
            rainbow_colors=parse_color_list(rainbow_colors),
        )

    # Create render config
    render_config = RenderConfig(
        pixel_size=size,
        gap=gap,
        letter_spacing=letter_spacing,
        shadows=shadows,
        shadow_offset=shadow_offset,
        style=style,
        gradient=gradient,
        colors=colors,
        padding=padding,
        pixel_style=pixel_style,
    )

    # Create animation config
    anim_config = AnimationConfig(
        preset=preset,
        duration=duration,
        fps=fps,
        loop_mode=loop_mode,
        intensity=intensity,
    )

    # Create GIF config
    gif_config = GifConfig(
        scale=scale,
        quality=quality,
    )

    # Calculate total frames for progress
    total_frames = int(duration * fps)
    if loop_mode == LoopMode.BOUNCE:
        total_frames = total_frames * 2 - 2

    console.print(f"[bold]Generating animated GIF...[/bold]")
    console.print(f"  Preset: [cyan]{preset.value}[/cyan]")
    console.print(f"  Duration: [cyan]{duration}s[/cyan] @ [cyan]{fps}fps[/cyan]")
    console.print(f"  Frames: [cyan]{total_frames}[/cyan]")

    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    ) as progress:
        task = progress.add_task("Rendering frames...", total=total_frames)

        def update_progress(current: int, total: int) -> None:
            progress.update(task, completed=current)

        try:
            generate_gif(
                text=text,
                render_config=render_config,
                anim_config=anim_config,
                gif_config=gif_config,
                output_path=str(output),
                progress_callback=update_progress,
            )
        except ImportError as e:
            console.print(f"\n[red]Error: {e}[/red]")
            console.print("Install animation dependencies: [cyan]uv pip install 'pixl-logo[animate]'[/cyan]")
            raise typer.Exit(1)

    console.print(f"\n[green]Animation saved to:[/green] {output}")


@app.command()
def random(
    text: Annotated[str, typer.Argument(help="Text to render as pixel logo")],
    output: Annotated[
        Optional[Path],
        typer.Option(
            "-o",
            "--output",
            help="Output file path (defaults to stdout if not specified)",
        ),
    ] = None,
    seed: Annotated[
        Optional[int],
        typer.Option("--seed", "-s", help="Random seed for reproducibility"),
    ] = None,
    size_range: Annotated[
        str,
        typer.Option("--size-range", help="Pixel size range as 'min-max' (default: 6-14)"),
    ] = "6-14",
    quiet: Annotated[
        bool,
        typer.Option("--quiet", "-q", help="Don't print configuration details"),
    ] = False,
) -> None:
    """Generate a logo with random style configuration.

    Great for exploring different looks quickly. Check the SVG metadata
    to see the exact configuration used.

    Examples:
        pixl random "HELLO"
        pixl random "VIBE" -o random_logo.svg
        pixl random "TEST" --seed 42
        pixl random "BIG" --size-range 10-20
    """
    # Set seed if provided
    if seed is not None:
        rand.seed(seed)

    # Parse size range
    try:
        min_size, max_size = map(int, size_range.split("-"))
    except ValueError:
        console.print("[red]Error: size-range must be in format 'min-max' (e.g., '6-14')[/red]")
        raise typer.Exit(1)

    # Random selections
    theme_name = rand.choice(list(THEMES.keys()))
    colors = THEMES[theme_name]

    gradient = rand.choice(list(GradientType))
    style = rand.choice(list(Style))
    pixel_style = rand.choice(list(PixelStyle))

    # Random numeric values
    pixel_size = rand.randint(min_size, max_size)
    gap = rand.randint(1, 4)
    letter_spacing = rand.randint(0, 3)
    shadows = rand.randint(0, 4)
    shadow_offset = rand.randint(2, 8)
    padding = rand.randint(15, 40)

    # Smart shapes - usually on, but occasionally off
    smart_shapes = rand.random() > 0.15

    # Create config
    config = RenderConfig(
        pixel_size=pixel_size,
        gap=gap,
        letter_spacing=letter_spacing,
        shadows=shadows,
        shadow_offset=shadow_offset,
        style=style,
        gradient=gradient,
        colors=colors,
        border_radius=0,
        padding=padding,
        smart_shapes=smart_shapes,
        pixel_style=pixel_style,
    )

    # Generate SVG
    svg_content = render_text(text, config)

    if not quiet:
        console.print(Panel("[bold]Random Configuration[/bold]", expand=False))
        console.print(f"  [cyan]Theme:[/cyan]       {theme_name}")
        console.print(f"  [cyan]Pixel Style:[/cyan] {pixel_style.value}")
        console.print(f"  [cyan]Gradient:[/cyan]    {gradient.value}")
        console.print(f"  [cyan]Style:[/cyan]       {style.value}")
        console.print(f"  [cyan]Pixel Size:[/cyan]  {pixel_size}")
        console.print(f"  [cyan]Gap:[/cyan]         {gap}")
        console.print(f"  [cyan]Shadows:[/cyan]     {shadows}")
        console.print(f"  [cyan]Smart Shapes:[/cyan] {smart_shapes}")
        if seed is not None:
            console.print(f"  [cyan]Seed:[/cyan]        {seed}")
        console.print()

    if output:
        render_to_file(text, str(output), config)
        console.print(f"[green]Logo saved to:[/green] {output}")
        if not quiet:
            console.print("[dim]Check the SVG file for full metadata and regeneration command.[/dim]")
    else:
        # Output to stdout
        print(svg_content)


@app.command()
def serve(
    port: Annotated[
        int, typer.Option("--port", "-p", help="Port to run server on")
    ] = 8765,
    host: Annotated[
        str, typer.Option("--host", "-h", help="Host to bind to")
    ] = "127.0.0.1",
    no_browser: Annotated[
        bool, typer.Option("--no-browser", help="Don't auto-open browser")
    ] = False,
    reload: Annotated[
        bool, typer.Option("--reload", help="Enable auto-reload for development")
    ] = False,
) -> None:
    """Launch the web-based editor.

    Opens a browser-based GUI for creating and editing pixl logos
    with real-time preview and export capabilities.

    Examples:
        pixl serve
        pixl serve --port 9000
        pixl serve --no-browser --reload
    """
    try:
        import uvicorn
    except ImportError:
        console.print("[red]Error: Server requires optional dependencies.[/red]")
        console.print("Install with: [cyan]uv tool install -e '.[serve]' --force[/cyan]")
        console.print("Or install all: [cyan]uv tool install -e '.[all]' --force[/cyan]")
        raise typer.Exit(1)

    url = f"http://{host}:{port}"

    if not no_browser:
        import threading
        import webbrowser

        def open_browser():
            import time
            time.sleep(1.0)  # Wait for server to start
            webbrowser.open(url)

        threading.Thread(target=open_browser, daemon=True).start()

    console.print(f"[bold green]Starting Pixl Editor[/bold green]")
    console.print(f"[dim]URL:[/dim] {url}")
    console.print(f"[dim]Press Ctrl+C to stop[/dim]\n")

    uvicorn.run(
        "pixl_logo.server:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )


if __name__ == "__main__":
    app()
