"""Run a TMRL relay with its listener restricted to this host."""

import sys
from functools import partial
from runpy import run_module

from twisted.internet import reactor

if __name__ == "__main__":
    reactor.listenTCP = partial(reactor.listenTCP, interface="127.0.0.1")
    sys.argv[1:] = ["--server"]
    run_module("tmrl", run_name="__main__")
