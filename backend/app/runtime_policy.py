"""Keep managed pilot teaching scripted unless the live launcher opts in."""

import os


def scripted_teaching(managed=False):
    return (os.getenv('DEMO_MODE', 'true').lower() == 'true'
            or bool(managed) and os.getenv('LESSA_MANAGED_LIVE') != 'true')
