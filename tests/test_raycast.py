from dataclasses import replace

import pytest

from cub3d.errors import CubError
from cub3d.player import CAMERA_LENGTH, Player
from cub3d.raycast import camera_x, cast_ray, ray_direction, texture_x, wall_height
from cub3d.scene import Facing, Scene

ROOM = Scene(
    ("11111", "10001", "10001", "10001", "11111"), 2, 2, "N", {}, (0, 0, 0), (0, 0, 0)
)


@pytest.mark.parametrize(
    ("ray", "side", "facing"),
    [((1, 0), 0, "EA"), ((-1, 0), 0, "WE"), ((0, 1), 1, "SO"), ((0, -1), 1, "NO")],
)
def test_axis_rays(ray: tuple[int, int], side: int, facing: Facing) -> None:
    hit = cast_ray(ROOM, 2.5, 2.5, *ray)
    assert hit.distance == pytest.approx(1.5)
    assert hit.side == side
    assert hit.facing == facing
    assert hit.wall_x == pytest.approx(0.5)


def test_slanted_ray_returns_perpendicular_distance() -> None:
    hit = cast_ray(ROOM, 2.5, 2.5, 0.4, -1)
    assert hit.distance == pytest.approx(1.5)
    assert hit.facing == "NO"
    assert hit.wall_x == pytest.approx(0.1)


def test_camera_rays_keep_a_straight_wall_at_constant_height() -> None:
    player = Player.from_scene(ROOM)
    assert camera_x(0, 960) == -1
    assert camera_x(480, 960) == 0
    assert ray_direction(player, -1) == (-CAMERA_LENGTH, -1)
    for column in (0, 240, 480, 720, 959):
        ray = ray_direction(player, camera_x(column, 960))
        hit = cast_ray(ROOM, player.x, player.y, *ray)
        assert wall_height(600, hit.distance) == pytest.approx(400)


@pytest.mark.parametrize(
    ("facing", "column"), [("NO", 16), ("EA", 16), ("WE", 47), ("SO", 47)]
)
def test_texture_column_orientation(facing: Facing, column: int) -> None:
    assert texture_x(0.25, 64, facing) == column


def test_open_grid_does_not_leave_ray_loop_running() -> None:
    scene = replace(ROOM, grid=("11111", "10001", "10000", "10001", "11111"))
    with pytest.raises(CubError, match="луч не встретил стену"):
        cast_ray(scene, 2.5, 2.5, 1, 0)
