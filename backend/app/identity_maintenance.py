"""Operator commands for an explicitly configured, offline managed workspace."""
import argparse

from .identity import managed, retry_deletions, revoke_account, validate_configuration


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    retry = commands.add_parser('retry-deletions')
    retry.add_argument('--server-stopped', action='store_true', required=True)
    disable = commands.add_parser('disable')
    disable.add_argument('internal_id')
    args = parser.parse_args()
    if not managed():
        parser.error('Managed identity must be explicitly enabled for this workspace.')
    validate_configuration()
    if args.action == 'retry-deletions':
        retry_deletions()
    else:
        revoke_account(args.internal_id, 'disabled')


if __name__ == '__main__':
    main()
