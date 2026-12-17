from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Color = tuple[int, int, int]
Facing = Literal["NO", "SO", "WE", "EA"]


@dataclass(frozen=True)
class Scene:
    grid: tuple[str, ...]
    start_x: int
    start_y: int
    start_dir: str
    textures: dict[Facing, Path]
    floor_color: Color
    ceiling_color: Color

    @property
    def width(self) -> int:
        return len(self.grid[0])

    @property
    def height(self) -> int:
        return len(self.grid)

    def is_walkable(self, x: int, y: int) -> bool:
        return 0 <= y < self.height and 0 <= x < self.width and self.grid[y][x] == "0"
