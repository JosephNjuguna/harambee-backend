"""Entry point developers use to start the Harambee backend."""
import os, sys
from pathlib import Path
BASE = Path(__file__).resolve().parent
os.chdir(BASE)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
if __name__ == "__main__":
    from django.core.management import execute_from_command_line
    execute_from_command_line([sys.argv[0], "runserver", f"{os.getenv('HOST','127.0.0.1')}:{os.getenv('PORT','8000')}"])
