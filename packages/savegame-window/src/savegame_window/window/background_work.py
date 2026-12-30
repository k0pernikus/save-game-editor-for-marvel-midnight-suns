import threading
from collections.abc import Callable
from functools import partial

import wx

from savegame_editor.foundation.editor_error import EditorError

type Work[Result] = Callable[[], Result]
type Receiver[Value] = Callable[
    [
        Value,
    ],
    None,
]


def _next_step[Result](
    work: Work[Result], when_done: Receiver[Result], when_failed: Receiver[str]
) -> Work[None]:
    try:
        result = work()
    except (EditorError, OSError) as error:
        return partial(when_failed, str(error))

    return partial(when_done, result)


def run_in_background[Result](
    work: Work[Result], when_done: Receiver[Result], when_failed: Receiver[str]
) -> None:
    def run() -> None:
        wx.CallAfter(_next_step(work, when_done, when_failed))

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
