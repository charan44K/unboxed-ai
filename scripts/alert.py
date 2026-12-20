"""Tell the owner something went wrong (opens a GitHub issue). Usage: python scripts/alert.py "message" """
import sys

from common import notify

if __name__ == "__main__":
    msg = " ".join(sys.argv[1:])
    notify(msg, title=msg.split(".")[0][:80])
