import pyroscope

from src.config import EnvType, settings


def init_pyroscope(
    application_name: str = settings.app.name,
    host: str = settings.observability.pyroscope.host,
    port: int = settings.observability.pyroscope.port,
    secure: bool = False,
    env: EnvType = settings.env,
):
    scheme = "https" if secure else "http"
    server_address = f"{scheme}://{host}:{port}"
    pyroscope.configure(
        application_name=application_name,
        server_address=server_address,
        sample_rate=100,
        detect_subprocesses=True,
        oncpu=True,
        gil_only=True,
        enable_logging=True,
        tags={
            "env": env,
        },
    )
