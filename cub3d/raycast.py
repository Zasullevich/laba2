from dataclasses import dataclass
from math import floor, inf

from cub3d.errors import CubError
from cub3d.player import Player
from cub3d.scene import Facing, Scene


@dataclass(frozen=True, slots=True)
class RayHit:
    distance: float
    side: int
    facing: Facing
    wall_x: float


def camera_x(column: int, width: int) -> float:
    return 2 * column / width - 1


def ray_direction(player: Player, camera: float) -> tuple[float, float]:
    return (
        player.dir_x + player.plane_x * camera,
        player.dir_y + player.plane_y * camera,
    )


def wall_facing(side: int, ray_x: float, ray_y: float) -> Facing:
    if side == 0:
        return "EA" if ray_x > 0 else "WE"
    return "SO" if ray_y > 0 else "NO"


def cast_ray(
    scene: Scene, pos_x: float, pos_y: float, ray_x: float, ray_y: float
) -> RayHit:
    if ray_x == 0 and ray_y == 0:
        raise CubError("направление луча не может быть нулевым")

    cell_x, cell_y = floor(pos_x), floor(pos_y)
    delta_x = abs(1 / ray_x) if ray_x else inf
    delta_y = abs(1 / ray_y) if ray_y else inf
    step_x = -1 if ray_x < 0 else 1
    step_y = -1 if ray_y < 0 else 1
    side_x = (pos_x - cell_x if step_x < 0 else cell_x + 1 - pos_x) * delta_x
    side_y = (pos_y - cell_y if step_y < 0 else cell_y + 1 - pos_y) * delta_y

    grid, width, height = scene.grid, scene.width, scene.height
    for _ in range(2 * (width + height)):
        if side_x < side_y:
            side, distance = 0, side_x
            side_x += delta_x
            cell_x += step_x
        else:
            side, distance = 1, side_y
            side_y += delta_y
            cell_y += step_y

        if not (0 <= cell_x < width and 0 <= cell_y < height):
            break
        cell = grid[cell_y][cell_x]
        if cell == "1":
            # distance уже содержит sideDist до прибавления очередного deltaDist.
            hit = pos_y + distance * ray_y if side == 0 else pos_x + distance * ray_x
            return RayHit(
                distance, side, wall_facing(side, ray_x, ray_y), hit - floor(hit)
            )
        if cell == " ":
            break

    raise CubError("карта не замкнута: луч не встретил стену")


def wall_height(screen_height: int, distance: float) -> float:
    return screen_height / max(distance, 1e-9)


def texture_x(wall_x: float, texture_width: int, facing: Facing) -> int:
    column = min(int(wall_x * texture_width), texture_width - 1)
    return texture_width - 1 - column if facing in ("SO", "WE") else column
