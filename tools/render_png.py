import argparse
from pathlib import Path

from cub3d.parser import parse_scene
from cub3d.render import render_png


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Сохранить кадр cub3D и замерить отрисовку."
    )
    parser.add_argument("scene", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--frames", type=int, default=1, help="число кадров за полный поворот"
    )
    args = parser.parse_args()
    if args.frames < 1:
        parser.error("--frames должно быть положительным числом")

    elapsed = render_png(parse_scene(args.scene), args.output, args.frames)
    print(
        f"{args.frames} frames | {elapsed * 1000:.2f} ms/frame | {1 / elapsed:.1f} FPS"
    )


if __name__ == "__main__":
    main()
