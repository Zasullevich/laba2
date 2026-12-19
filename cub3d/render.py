import os
from dataclasses import dataclass
from math import pi
from pathlib import Path
from time import perf_counter

from PIL import Image, UnidentifiedImageError

from cub3d.errors import CubError
from cub3d.player import TURN_SPEED, Player
from cub3d.raycast import camera_x, cast_ray, ray_direction, texture_x, wall_height
from cub3d.scene import Scene

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

WINDOW_SIZE = (960, 600)


@dataclass(frozen=True)
class WallTexture:
    columns: tuple[pygame.Surface, ...]
    colors: tuple[tuple[pygame.Color, ...], ...]
    height: int

    @classmethod
    def load(cls, path: Path) -> "WallTexture":
        try:
            with Image.open(path, formats=["PNG"]) as png:
                pixels = png.convert("RGB")
                image = pygame.image.frombytes(pixels.tobytes(), pixels.size, "RGB")
        except UnidentifiedImageError as error:
            raise CubError(
                f"текстура не является читаемым файлом PNG: {path}"
            ) from error
        except (
            OSError,
            ValueError,
            Image.DecompressionBombError,
            pygame.error,
        ) as error:
            raise CubError(f"не удалось загрузить текстуру {path}: {error}") from error

        width, height = image.get_size()
        columns = tuple(image.subsurface((x, 0, 1, height)) for x in range(width))
        colors = tuple(
            tuple(column.get_at((0, y)) for y in range(height)) for column in columns
        )
        return cls(columns, colors, height)


class Renderer:
    def __init__(self, scene: Scene) -> None:
        self.scene = scene
        self.textures = {
            facing: WallTexture.load(path) for facing, path in scene.textures.items()
        }

    def render(self, frame: pygame.Surface, player: Player) -> None:
        width, height = frame.get_size()
        horizon = height // 2
        frame.fill(self.scene.ceiling_color, (0, 0, width, horizon))
        frame.fill(self.scene.floor_color, (0, horizon, width, height - horizon))

        for column in range(width):
            ray_x, ray_y = ray_direction(player, camera_x(column, width))
            hit = cast_ray(self.scene, player.x, player.y, ray_x, ray_y)
            texture = self.textures[hit.facing]
            tex_x = texture_x(hit.wall_x, len(texture.columns), hit.facing)
            self._draw_wall(frame, column, hit.distance, texture, tex_x)

    @staticmethod
    def _draw_wall(
        frame: pygame.Surface,
        column: int,
        distance: float,
        texture: WallTexture,
        tex_x: int,
    ) -> None:
        screen_height = frame.get_height()
        height = max(1, round(wall_height(screen_height, distance)))
        top = (screen_height - height) // 2
        if height <= screen_height:
            strip = pygame.transform.scale(texture.columns[tex_x], (1, height))
            frame.blit(strip, (column, top))
            return

        # Границы полос считаются от верха полной стены, даже если он за экраном.
        # Один вызов fill закрашивает все строки, приходящиеся на один тексель.
        colors, texture_height = texture.colors[tex_x], texture.height
        y = 0
        while y < screen_height:
            tex_y = (y - top) * texture_height // height
            next_y = top + ((tex_y + 1) * height + texture_height - 1) // texture_height
            end = min(next_y, screen_height)
            frame.fill(colors[tex_y], (column, y, 1, end - y))
            y = end


def render_png(
    scene: Scene, output: Path, frames: int, size: tuple[int, int] = WINDOW_SIZE
) -> float:
    renderer = Renderer(scene)
    player = Player.from_scene(scene)
    frame = pygame.Surface(size)
    renderer.render(frame, player)  # Прогрев перед замером.
    elapsed = 0.0
    for _ in range(frames):
        start = perf_counter()
        renderer.render(frame, player)
        elapsed += perf_counter() - start
        player.rotate(2 * pi / frames)
    pygame.image.save(frame, output)
    return elapsed / frames


def run(scene: Scene, size: tuple[int, int] = WINDOW_SIZE) -> None:
    try:
        renderer = Renderer(scene)
        pygame.display.init()
        screen = pygame.display.set_mode(size)
        pygame.display.set_caption("cub3D")
        player = Player.from_scene(scene)
        clock = pygame.time.Clock()
        caption_time = 0.0

        while True:
            dt = clock.tick(120) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                ):
                    return

            keys = pygame.key.get_pressed()
            turn = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
            if turn:
                player.rotate(turn * TURN_SPEED * dt)
            forward = keys[pygame.K_w] - keys[pygame.K_s]
            strafe = keys[pygame.K_d] - keys[pygame.K_a]
            player.move(scene, forward, strafe, dt)

            renderer.render(screen, player)
            pygame.display.flip()
            caption_time += dt
            if caption_time >= 0.5:
                pygame.display.set_caption(f"cub3D | {clock.get_fps():.0f} FPS")
                caption_time = 0.0
    except pygame.error as error:
        raise CubError(f"ошибка pygame: {error}") from error
    finally:
        pygame.quit()
