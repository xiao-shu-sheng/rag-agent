from collections.abc import Iterator
from contextlib import contextmanager

from langgraph.checkpoint.postgres import PostgresSaver
from sqlalchemy.engine import make_url

from app.config import get_settings


@contextmanager
def checkpoint_store() -> Iterator[PostgresSaver]:
    url = make_url(get_settings().postgres_uri).set(drivername="postgresql")
    conninfo = url.render_as_string(hide_password=False)
    with PostgresSaver.from_conn_string(conninfo) as saver:
        yield saver
