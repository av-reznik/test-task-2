"""Точка входа для запуска через python -m."""

from avito_parser.cli import build_argument_parser, run


def main() -> int:
    """Разбирает аргументы и запускает приложение."""
    parser = build_argument_parser()
    return run(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
