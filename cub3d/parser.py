import re
from pathlib import Path

from cub3d.errors import SceneFormatError
from cub3d.scene import Color, Facing, Scene

TEXTURE_KEYS: tuple[Facing, ...] = ("NO", "SO", "WE", "EA")
REQUIRED_KEYS = {*TEXTURE_KEYS, "F", "C"}
MAP_CHARS = frozenset("01NSEW ")


def parse_color(value: str) -> Color:
    parts = [part.strip() for part in value.split(",")]
    if len(parts) != 3 or any(
        re.fullmatch(r"[+-]?[0-9]+", part) is None for part in parts
    ):
        raise SceneFormatError("цвет должен состоять из трёх целых чисел через запятую")
    try:
        red, green, blue = map(int, parts)
    except ValueError as error:
        raise SceneFormatError(
            "компоненты цвета должны быть в диапазоне 0–255"
        ) from error
    if not all(0 <= component <= 255 for component in (red, green, blue)):
        raise SceneFormatError("компоненты цвета должны быть в диапазоне 0–255")
    return red, green, blue


def _texture_path(value: str, scene_path: Path) -> Path:
    path = Path(value)
    if path.suffix.lower() != ".png":
        raise SceneFormatError(f"текстура должна быть файлом PNG: {value}")
    for candidate in (path, scene_path.parent / path):
        if candidate.is_file():
            return candidate.resolve()
    raise SceneFormatError(f"файл текстуры не найден: {value}")


def _split_scene(lines: list[str]) -> tuple[dict[str, tuple[int, str]], int]:
    elements: dict[str, tuple[int, str]] = {}
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue

        parts = stripped.split(maxsplit=1)
        key = parts[0]
        if key in REQUIRED_KEYS:
            if key in elements:
                raise SceneFormatError(
                    f"строка {index + 1}: элемент {key} задан повторно"
                )
            if len(parts) != 2:
                raise SceneFormatError(
                    f"строка {index + 1}: отсутствует значение {key}"
                )
            elements[key] = index + 1, parts[1]
        elif elements.keys() == REQUIRED_KEYS:
            # Дальше разбираем строки как карту, чтобы сообщить колонку ошибки.
            return elements, index
        elif set(line) <= MAP_CHARS:
            missing = ", ".join(sorted(REQUIRED_KEYS - elements.keys()))
            raise SceneFormatError(
                f"строка {index + 1}: перед картой не заданы {missing}"
            )
        else:
            raise SceneFormatError(f"строка {index + 1}: неизвестный элемент {key!r}")

    missing = ", ".join(sorted(REQUIRED_KEYS - elements.keys()))
    if missing:
        raise SceneFormatError(f"не заданы обязательные элементы: {missing}")
    raise SceneFormatError("карта отсутствует")


def _validate_enclosure(grid: tuple[str, ...], first_line: int) -> None:
    height, width = len(grid), len(grid[0])
    for y, row in enumerate(grid):
        for x, cell in enumerate(row):
            if cell != "0":
                continue
            on_edge = x in (0, width - 1) or y in (0, height - 1)
            if on_edge or any(
                " " in grid[near_y][x - 1 : x + 2] for near_y in range(y - 1, y + 2)
            ):
                raise SceneFormatError(
                    f"карта не замкнута: клетка в строке {first_line + y}, "
                    f"колонке {x + 1} граничит с пустотой"
                )


def _parse_map(
    lines: list[str], first_line: int
) -> tuple[tuple[str, ...], int, int, str]:
    while lines and not lines[-1].strip():
        lines.pop()
    width = max(map(len, lines))
    player: tuple[int, int, str] | None = None
    grid: list[str] = []
    for y, row in enumerate(lines):
        if not row.strip():
            raise SceneFormatError(
                f"строка {first_line + y}: пустая строка внутри карты"
            )
        for x, char in enumerate(row):
            location = f"строка {first_line + y}, колонка {x + 1}"
            if char not in MAP_CHARS:
                raise SceneFormatError(
                    f"{location}: недопустимый символ {char!r} в карте"
                )
            if char in "NSEW":
                if player is not None:
                    raise SceneFormatError(
                        f"{location}: игрок задан больше одного раза"
                    )
                player = x, y, char
        grid.append(row.translate(str.maketrans("NSEW", "0000")).ljust(width))

    if player is None:
        raise SceneFormatError("стартовая клетка игрока отсутствует")
    result = tuple(grid)
    _validate_enclosure(result, first_line)
    return result, *player


def parse_scene(path: str | Path) -> Scene:
    scene_path = Path(path)
    if scene_path.suffix != ".cub":
        raise SceneFormatError("файл сцены должен иметь расширение .cub")
    try:
        lines = scene_path.read_text(encoding="utf-8-sig").split("\n")
    except UnicodeDecodeError as error:
        raise SceneFormatError("файл сцены должен быть в кодировке UTF-8") from error

    elements, map_start = _split_scene(lines)
    textures: dict[Facing, Path] = {}
    for facing in TEXTURE_KEYS:
        line, value = elements[facing]
        try:
            textures[facing] = _texture_path(value, scene_path)
        except SceneFormatError as error:
            raise SceneFormatError(f"строка {line}: {error}") from error

    colors: dict[str, Color] = {}
    for key in ("F", "C"):
        line, value = elements[key]
        try:
            colors[key] = parse_color(value)
        except SceneFormatError as error:
            raise SceneFormatError(f"строка {line}: {error}") from error

    grid, x, y, direction = _parse_map(lines[map_start:], map_start + 1)
    return Scene(grid, x, y, direction, textures, colors["F"], colors["C"])
