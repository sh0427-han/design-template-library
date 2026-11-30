"""Assemble browser captures for the CI evidence archive."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('screens', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()

    screenshots = sorted(args.screens.glob('*x*.png'))[:8]
    if not screenshots:
        print(f'No viewport captures in {args.screens}')
        return

    from PIL import Image, ImageDraw

    sheet = Image.new('RGB', (1600, 2040), 'white')
    draw = ImageDraw.Draw(sheet)
    for index, path in enumerate(screenshots):
        row, column = divmod(index, 2)
        x, y = column * 800, row * 510
        with Image.open(path) as screenshot:
            screenshot.thumbnail((790, 475))
            sheet.paste(screenshot, (x, y + 25))
        draw.text((x + 8, y + 5), path.stem, fill='black')

    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output, quality=92)


if __name__ == '__main__':
    main()
