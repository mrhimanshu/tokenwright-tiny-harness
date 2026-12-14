# audit trail: every change to money or account state calls audit(event, **fields). never print.
TRAIL = []


def audit(event, **fields):
  TRAIL.append((event, dict(fields)))


def lastEvent():
  return TRAIL[-1] if TRAIL else None
