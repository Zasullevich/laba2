from math import hypot, pi

import pytest

from cub3d.player import CAMERA_LENGTH, PLAYER_RADIUS, Player
from cub3d.scene import Scene

ROOM = ("11111", "10001", "10001", "10001", "11111")


def make_scene(direction: str) -> Scene:
    return Scene(ROOM, 2, 2, direction, {}, (0, 0, 0), (255, 255, 255))


@pytest.mark.parametrize(
    ("direction", "expected"),
    [("N", (0, -1)), ("S", (0, 1)), ("E", (1, 0)), ("W", (-1, 0))],
)
def test_start_vectors(direction: str, expected: tuple[int, int]) -> None:
    player = Player.from_scene(make_scene(direction))
    assert (player.x, player.y) == (2.5, 2.5)
    assert (player.dir_x, player.dir_y) == expected
    assert (player.plane_x, player.plane_y) == (
        -expected[1] * CAMERA_LENGTH,
        expected[0] * CAMERA_LENGTH,
    )
    assert player.dir_x * player.plane_x + player.dir_y * player.plane_y == 0
    assert hypot(player.plane_x, player.plane_y) == pytest.approx(CAMERA_LENGTH)


@pytest.mark.parametrize(("angle", "direction"), [(pi / 2, (1, 0)), (2 * pi, (0, -1))])
def test_rotate(angle: float, direction: tuple[int, int]) -> None:
    player = Player.from_scene(make_scene("N"))
    player.rotate(angle)
    assert (player.dir_x, player.dir_y) == pytest.approx(direction)
    assert (player.plane_x, player.plane_y) == pytest.approx(
        (-direction[1] * CAMERA_LENGTH, direction[0] * CAMERA_LENGTH)
    )


@pytest.mark.parametrize("frame_count", [1, 30, 144])
def test_movement_uses_elapsed_time(frame_count: int) -> None:
    scene = make_scene("N")
    player = Player.from_scene(scene)
    for _ in range(frame_count):
        player.move(scene, 1, 0, 0.25 / frame_count)
    for _ in range(frame_count):
        player.move(scene, 0, 1, 0.25 / frame_count)
    assert (player.x, player.y) == pytest.approx((3.25, 1.75))


def test_player_slides_along_wall() -> None:
    scene = make_scene("E")
    player = Player.from_scene(scene)
    player.x = 4 - PLAYER_RADIUS - 0.01
    player.move(scene, 1, 1, 0.2)
    assert player.x == pytest.approx(4 - PLAYER_RADIUS - 0.01)
    assert player.y > 2.5


def test_player_cannot_skip_internal_wall_on_long_frame() -> None:
    scene = Scene(
        ("1111111", "1001001", "1111111"), 1, 1, "E", {}, (0, 0, 0), (0, 0, 0)
    )
    player = Player.from_scene(scene)
    player.move(scene, 1, 0, 2.0)
    assert 2 < player.x <= 3 - PLAYER_RADIUS
    assert player.y == 1.5
