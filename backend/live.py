"""Explicit live deployment using the shared authenticated HTTPS release setup."""

from pilot import application as release_application


def application():
    return release_application(live=True)
