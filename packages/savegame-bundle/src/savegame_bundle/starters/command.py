import os
import sys
import traceback

from savegame_editor.cli import cli

FAILED = 1

cli.add_help_option = False

try:
    cli(args=sys.orig_argv[1:], prog_name="savegame-editor")
finally:
    status = FAILED
    match sys.exception():
        case SystemExit(code=int(code)):
            status = code
        case error:
            traceback.print_exception(error)

    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(status)
