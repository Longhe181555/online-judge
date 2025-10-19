"""Small starter script used by the docker worker container to ensure
pymysql is installed as MySQLdb before Celery/Django import paths execute.

This script is deliberately tiny and simply forwards all arguments to
`celery` after preloading the shim.
"""
import sys

# Preload pymysql shim so modules importing MySQLdb will succeed.
try:
    import MySQLdb  # pragma: no cover
except Exception:
    # Import local shim which calls pymysql.install_as_MySQLdb()
    import dmoj_install_pymysql  # pragma: no cover

# Now run Celery's CLI with the same arguments provided to this script.
# We use execv so the process name and PID are the worker's Celery process.
"""Run Celery's CLI in-process after preloading the pymysql shim.

Running Celery in-process guarantees the shim is present for any imports
that happen during Celery/Django initialization. We import Celery's
command-line entry point and invoke it with the same argv.
"""
import os

# Emulate the celery CLI entrypoint by importing its main() and calling it.
try:
    # celery's CLI exposes a `main` entry point in celery.__main__
    from celery.__main__ import main as celery_main
except Exception:
    # Fall back to spawning the binary if the module isn't available.
    from shutil import which

    celery_bin = which("celery")
    if not celery_bin:
        print("ERROR: celery binary not found in PATH", file=sys.stderr)
        sys.exit(1)
    os.execv(celery_bin, [celery_bin] + sys.argv[1:])

# Replace sys.argv and run Celery's CLI main
sys.argv = ["celery"] + sys.argv[1:]
celery_main()
