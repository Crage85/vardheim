set -o pipefail; cd "$(dirname "$0")"; ../../v/bin/python build.py 2>&1 | grep -vE 'INFO|^$' | tail -12 && ../../v/bin/python ../../kit/compare.py . | tr -d '\n '
