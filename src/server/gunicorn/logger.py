import logging

from gunicorn.glogging import Logger as GLogger


class GunicornLogger(GLogger):
    def setup(self, cfg) -> None:
        super().setup(cfg)
        self.error_log = logging.getLogger("system")
