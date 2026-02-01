from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeAlias, override

from gunicorn.app.base import Application

if TYPE_CHECKING:
    from fastapi import FastAPI

PathToConfigLikeStr: TypeAlias = str
PathToApp: TypeAlias = str


class GunicornApplication(Application):
    def __init__(self, app: FastAPI | PathToApp, **config: Any) -> None:
        self.app = app
        self.config = config  # See documentation
        super().__init__()

    @override
    def load_config(self):
        config = {key: value for key, value in self.config.items() if key in self.cfg.settings and value is not None}
        for key, value in config.items():
            self.cfg.set(key.lower(), value)

    @override
    def load(self) -> FastAPI:
        return self.app
