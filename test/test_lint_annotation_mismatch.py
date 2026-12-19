"""Regression test for annotations in intentionally skipped files."""

import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from clang.cindex import CursorKind  # noqa: E402
import lint  # noqa: E402


class _Location:
    def __init__(self, filename: str, line: int):
        self.file = SimpleNamespace(name=filename)
        self.line = line
        self.column = 1


class _Extent:
    def __contains__(self, _location: object) -> bool:
        return True


class _Cursor:
    def __init__(self, filename: str, line: int, annotations: list[str]):
        self.kind = CursorKind.FUNCTION_DECL
        self.spelling = "rz_pvector_find_index"
        self.location = _Location(filename, line)
        self.extent = _Extent()
        self._children = [
            SimpleNamespace(
                kind=CursorKind.ANNOTATE_ATTR,
                spelling=annotation,
                location=self.location,
            )
            for annotation in annotations
        ]

    def get_children(self):
        return iter(self._children)

    def get_arguments(self):
        return []


class _TranslationUnit:
    diagnostics = []

    def __init__(self, cursors):
        self.cursor = SimpleNamespace(get_children=lambda: iter(cursors))


class AnnotationMismatchTest(unittest.TestCase):
    def test_annotation_only_paths_compare_function_annotations(self):
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), "fixture"))
        declaration = os.path.join(root, "librz", "include", "rz_vector.h")
        definition = os.path.join(root, "librz", "util", "vector.c")
        translation_unit = _TranslationUnit(
            [
                _Cursor(declaration, 318, ["RZ_API"]),
                _Cursor(definition, 472, ["RZ_API", "RZ_BORROW"]),
            ]
        )

        lint.warnings.clear()
        lint.check_translation_unit(
            translation_unit,
            skipped_paths={declaration, definition},
            annotation_only_paths={declaration, definition},
            rizin_path=root,
        )

        self.assertTrue(
            any(
                "Mismatched function annotation" in warning for warning in lint.warnings
            )
        )
        self.assertTrue(any("RZ_BORROW" in warning for warning in lint.warnings))

    def test_other_skipped_paths_remain_skipped(self):
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), "fixture"))
        skipped = os.path.join(root, "librz", "util", "other.c")
        translation_unit = _TranslationUnit(
            [
                _Cursor(skipped, 1, ["RZ_API"]),
                _Cursor(skipped, 2, ["RZ_API", "RZ_BORROW"]),
            ]
        )

        lint.warnings.clear()
        lint.check_translation_unit(
            translation_unit,
            skipped_paths={skipped},
            annotation_only_paths=set(),
            rizin_path=root,
        )

        self.assertFalse(lint.warnings)


if __name__ == "__main__":
    unittest.main()
