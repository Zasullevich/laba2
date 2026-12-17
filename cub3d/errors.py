class CubError(Exception):
    """Ошибка приложения, которую можно показать пользователю."""


class SceneFormatError(CubError):
    """Файл сцены нарушает формат .cub."""
