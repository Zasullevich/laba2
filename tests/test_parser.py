from pathlib import Path

import pytest

from cub3d.errors import SceneFormatError
from cub3d.parser import parse_color, parse_scene
from main import main

ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT / "maps"
BAD_SCENES = {
    "open_edge": "строке 10, колонке 5 граничит с пустотой",
    "open_space": "строке 11, колонке 3 граничит с пустотой",
    "invalid_char": "строка 10, колонка 4: недопустимый символ '2'",
    "empty_row": "строка 11: пустая строка внутри карты",
    "multiple_players": "строка 10, колонка 4: игрок задан больше одного раза",
    "no_player": "стартовая клетка игрока отсутствует",
    "duplicate_element": "строка 7: элемент F задан повторно",
    "missing_element": "строка 8: перед картой не заданы C",
    "invalid_color": "строка 6: компоненты цвета должны быть в диапазоне 0–255",
    "missing_texture": "строка 1: файл текстуры не найден: textures/missing.png",
    "unknown_element": "строка 1: неизвестный элемент 'ZZ'",
    "no_map": "карта отсутствует",
}


def test_simple_scene() -> None:
    scene = parse_scene(MAPS / "simple.cub")
    assert (scene.width, scene.height) == (10, 8)
    assert (scene.start_x, scene.start_y, scene.start_dir) == (4, 3, "N")
    assert scene.grid[3][4] == "0"
    assert scene.floor_color == (60, 60, 70)
    assert scene.ceiling_color == (150, 190, 230)
    assert scene.textures == {
        "NO": ROOT / "textures/north.png",
        "SO": ROOT / "textures/south.png",
        "WE": ROOT / "textures/west.png",
        "EA": ROOT / "textures/east.png",
    }


def test_irregular_map_keeps_spaces_and_pads_rows() -> None:
    scene = parse_scene(MAPS / "irregular.cub")
    assert scene.grid[0] == "   1111111"
    assert scene.grid[-1] == "111111    "
    assert scene.start_dir == "W"
    assert not scene.is_walkable(0, 0)


def test_unordered_elements_and_texture_search(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    working = tmp_path / "working"
    working.mkdir()
    monkeypatch.chdir(working)
    (working / "south.png").touch()
    (tmp_path / "south.png").touch()
    (tmp_path / "north wall.png").touch()
    scene_path = tmp_path / "map.cub"
    scene_path.write_text(
        "C 0, 1, 2\nSO south.png\n\nEA south.png\nF 3,4,5\n"
        "WE south.png\nNO north wall.png\n\n111\n1E1\n111\n\n \n",
        encoding="utf-8",
    )
    scene = parse_scene(scene_path)
    assert scene.textures["SO"] == working / "south.png"
    assert scene.textures["NO"] == tmp_path / "north wall.png"
    assert scene.height == 3
    assert scene.ceiling_color == (0, 1, 2)


@pytest.mark.parametrize(("name", "message"), BAD_SCENES.items())
def test_bad_map(name: str, message: str, capsys: pytest.CaptureFixture[str]) -> None:
    path = MAPS / "bad" / f"{name}.cub"
    with pytest.raises(SceneFormatError) as result:
        parse_scene(path)
    assert message in str(result.value)
    assert main([str(path)]) == 1
    assert capsys.readouterr().err == f"Error\n{result.value}\n"


@pytest.mark.parametrize(
    ("value", "expected"), [("1,2,3", (1, 2, 3)), (" 0, 255 ,4 ", (0, 255, 4))]
)
def test_color(value: str, expected: tuple[int, int, int]) -> None:
    assert parse_color(value) == expected


@pytest.mark.parametrize(
    "value", ["1,2", "-1,0,0", "0,0,256", "0,0,1.5", "1,,2", "1_0,2,3"]
)
def test_invalid_color(value: str) -> None:
    with pytest.raises(SceneFormatError, match="цвет"):
        parse_color(value)


def test_missing_scene_and_usage(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "missing.cub"
    with pytest.raises(OSError):
        parse_scene(path)
    assert main([str(path)]) == 1
    assert capsys.readouterr().err.startswith("Error\n")
    assert main([]) == 2
    assert "python main.py <файл.cub>" in capsys.readouterr().err
