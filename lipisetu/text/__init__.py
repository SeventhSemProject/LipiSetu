"""Shared Nepali text processing. Everyone imports the normalizer from here."""

from lipisetu.text.normalize import Change, fold, fold_with_log, normalize, normalize_with_log

__all__ = ["Change", "fold", "fold_with_log", "normalize", "normalize_with_log"]
