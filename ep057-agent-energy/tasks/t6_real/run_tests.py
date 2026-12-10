import subprocess, sys
sys.exit(subprocess.call([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-q"]))
