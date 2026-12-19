from dataclasses import replace
from pathlib import Path

import pytest

from cub3d.errors import CubError
from cub3d.player import Player
from cub3d.render import Renderer, WallTexture, pygame
from cub3d.scene import Facing, Scene


@pytest.fixture
def scene(tmp_path: Path) -> Scene:
    texture = pygame.Surface((64, 64))
    for y in range(64):
        texture.fill((150, y, 100), (0, y, 64, 1))
    path = tmp_path / "stripes.png"
    pygame.image.save(texture, path)
    return Scene(
        ("11111", "10001", "10001", "10001", "11111"),
        2,
        2,
        "N",
        {"NO": path, "SO": path, "WE": path, "EA": path},
        (10, 20, 30),
        (90, 80, 70),
    )


def test_frame_colors_and_wall_height_without_window(scene: Scene) -> None:
    frame = pygame.Surface((120, 90))
    Renderer(scene).render(frame, Player.from_scene(scene))
    assert frame.get_at((60, 14))[:3] == scene.ceiling_color
    assert frame.get_at((60, 15))[:3] == (150, 0, 100)
    assert frame.get_at((60, 74))[0] == 150
    assert frame.get_at((60, 75))[:3] == scene.floor_color


def test_close_wall_uses_middle_rows_of_texture(scene: Scene) -> None:
    frame = pygame.Surface((120, 90))
    player = Player.from_scene(scene)
    player.y = 1.5
    Renderer(scene).render(frame, player)
    assert frame.get_at((60, 0))[:3] == (150, 16, 100)
    assert frame.get_at((60, 45))[:3] == (150, 32, 100)
    assert frame.get_at((60, 89))[:3] == (150, 47, 100)


def test_render_selects_texture_for_each_facing(scene: Scene, tmp_path: Path) -> None:
    facings: tuple[Facing, ...] = ("NO", "SO", "WE", "EA")
    textures: dict[Facing, Path] = {}
    for index, facing in enumerate(facings):
        path = tmp_path / f"{facing}.png"
        texture = pygame.Surface((64, 64))
        texture.fill((100, index * 60, 200))
        pygame.image.save(texture, path)
        textures[facing] = path

    scene = replace(scene, textures=textures)
    renderer = Renderer(scene)
    frame = pygame.Surface((120, 90))
    for index, facing in enumerate(facings):
        player = Player.from_scene(replace(scene, start_dir=facing[0]))
        renderer.render(frame, player)
        assert frame.get_at((60, 45))[:3] == (100, index * 60, 200)


def test_invalid_png_reports_texture_error(tmp_path: Path) -> None:
    path = tmp_path / "fake.png"
    path.write_text("not an image", encoding="utf-8")
    with pytest.raises(CubError, match="текстура не является читаемым файлом PNG"):
        WallTexture.load(path)
