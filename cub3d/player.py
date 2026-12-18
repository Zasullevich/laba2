from dataclasses import dataclass
from math import ceil, cos, floor, hypot, radians, sin, tan

from cub3d.scene import Scene

CAMERA_LENGTH = tan(radians(66) / 2)
PLAYER_RADIUS = 0.2
MOVE_SPEED = 3.0
TURN_SPEED = radians(120)
START_DIRECTIONS = {
    "N": (0.0, -1.0),
    "S": (0.0, 1.0),
    "E": (1.0, 0.0),
    "W": (-1.0, 0.0),
}


@dataclass
class Player:
    x: float
    y: float
    dir_x: float
    dir_y: float
    plane_x: float
    plane_y: float

    @classmethod
    def from_scene(cls, scene: Scene) -> "Player":
        dir_x, dir_y = START_DIRECTIONS[scene.start_dir]
        return cls(
            scene.start_x + 0.5,
            scene.start_y + 0.5,
            dir_x,
            dir_y,
            -dir_y * CAMERA_LENGTH,
            dir_x * CAMERA_LENGTH,
        )

    def rotate(self, angle: float) -> None:
        cosine, sine = cos(angle), sin(angle)
        self.dir_x, self.dir_y = (
            self.dir_x * cosine - self.dir_y * sine,
            self.dir_x * sine + self.dir_y * cosine,
        )
        self.plane_x, self.plane_y = (
            self.plane_x * cosine - self.plane_y * sine,
            self.plane_x * sine + self.plane_y * cosine,
        )

    def move(self, scene: Scene, forward: float, strafe: float, dt: float) -> None:
        if (forward == 0 and strafe == 0) or dt == 0:
            return

        # Две одновременно нажатые клавиши не увеличивают скорость.
        distance = MOVE_SPEED * dt / max(1.0, hypot(forward, strafe))
        dx = (self.dir_x * forward - self.dir_y * strafe) * distance
        dy = (self.dir_y * forward + self.dir_x * strafe) * distance

        # Небольшие шаги не позволяют перескочить стену после долгого кадра.
        steps = max(1, ceil(max(abs(dx), abs(dy)) / PLAYER_RADIUS))
        dx, dy = dx / steps, dy / steps
        for _ in range(steps):
            next_x = self.x + dx
            left, right = floor(next_x - PLAYER_RADIUS), floor(next_x + PLAYER_RADIUS)
            top, bottom = floor(self.y - PLAYER_RADIUS), floor(self.y + PLAYER_RADIUS)
            if dx and _corners_walkable(scene, left, right, top, bottom):
                self.x = next_x

            next_y = self.y + dy
            left, right = floor(self.x - PLAYER_RADIUS), floor(self.x + PLAYER_RADIUS)
            top, bottom = floor(next_y - PLAYER_RADIUS), floor(next_y + PLAYER_RADIUS)
            if dy and _corners_walkable(scene, left, right, top, bottom):
                self.y = next_y


def _corners_walkable(
    scene: Scene, left: int, right: int, top: int, bottom: int
) -> bool:
    return all(scene.is_walkable(x, y) for x in (left, right) for y in (top, bottom))
