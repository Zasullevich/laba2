import sys
from collections.abc import Sequence
from io import TextIOWrapper

from cub3d.errors import CubError
from cub3d.parser import parse_scene


def main(args: Sequence[str] | None = None) -> int:
    if args is None:
        args = sys.argv[1:]
    if len(args) != 1:
        print("Использование: python main.py <файл.cub>", file=sys.stderr)
        return 2

    try:
        scene = parse_scene(args[0])
        from cub3d.render import run

        run(scene)
    except (CubError, OSError) as error:
        print(f"Error\n{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    if isinstance(sys.stderr, TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
