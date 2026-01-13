# Pixl Logo

Generate beautiful pixel-art rendered logos in SVG format. Create retro-style block typography with customizable shadows, gradients, and colors.

## Installation

```bash
uv tool install pixl-logo
```

## Usage

```bash
# Basic usage
pixl "HELLO"

# Save to file with theme
pixl "VIBE" -o logo.svg --theme neon --gradient rainbow

# Full customization
pixl "CODE" -o logo.svg \
  --size 10 \
  --gap 2 \
  --shadows 3 \
  --shadow-offset 5 \
  --style block \
  --gradient rainbow \
  --theme cyberpunk \
  --border-radius 2

# Preview in terminal
pixl preview "TEST" --theme matrix

# Generate demo files
pixl demo ./demos/

# List available themes
pixl themes
```

## Options

| Option | Short | Description | Default |
|--------|-------|-------------|---------|
| `--output` | `-o` | Output file path | stdout |
| `--size` | `-s` | Pixel block size | 8 |
| `--gap` | `-g` | Gap between pixels | 2 |
| `--letter-spacing` | `-l` | Extra spacing between letters | 4 |
| `--shadows` | | Number of shadow layers (0-5) | 2 |
| `--shadow-offset` | | Offset for each shadow layer | 4 |
| `--style` | | Rendering style: block, outline, hybrid | block |
| `--gradient` | | Gradient type: none, linear, rainbow | none |
| `--theme` | `-t` | Color theme preset | default |
| `--primary` | `-p` | Primary color (hex) | |
| `--secondary` | | Secondary color for gradients (hex) | |
| `--shadow-color` | | Shadow color (hex) | |
| `--background` | `-b` | Background color (hex or 'none') | |
| `--stroke-width` | | Width of outline stroke | 1.0 |
| `--border-radius` | `-r` | Corner radius for pixels | 0.0 |
| `--padding` | | Padding around the logo | 20 |

## Themes

Built-in color themes:
- `default` - Classic white on transparent
- `claude` - Warm orange tones
- `ocean` - Cool cyan/blue
- `forest` - Natural greens
- `sunset` - Warm reds/oranges
- `neon` - Vibrant purple/pink
- `mono` - Grayscale
- `retro` - Amber/gold
- `cyberpunk` - Cyan/purple
- `matrix` - Green terminal style
- `fire` - Red/orange flames

## License

MIT
