import pytest
from name_assertions import assert_copy_name

from savegame_editor.save_folder.modified_names import (
    CopyName,
    modified_copy_name,
)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("title", "expected"),
    [
        pytest.param(
            "Day 17 - 2",
            CopyName(
                title="Day 17 - 2_modified_000",
                file_name="ManualSave_21__Day17-2_modified_000.sav",
            ),
            id="first-copy-keeps-the-title-and-tidies-the-file-name",
        ),
        pytest.param(
            "LETS_TRY",
            CopyName(
                title="LETS_TRY_modified_008",
                file_name="ManualSave_21__LETS_TRY_modified_008.sav",
            ),
            id="next-copy-counts-on-after-the-highest-number",
        ),
        pytest.param(
            "LETS_TRY_modified_003",
            CopyName(
                title="LETS_TRY_modified_008",
                file_name="ManualSave_21__LETS_TRY_modified_008.sav",
            ),
            id="copy-of-a-copy-counts-on-as-well",
        ),
        pytest.param(
            "LETS_TRY_modified_003_004",
            CopyName(
                title="LETS_TRY_modified_008",
                file_name="ManualSave_21__LETS_TRY_modified_008.sav",
            ),
            id="stacked-numbers-of-older-copies-are-dropped",
        ),
    ],
)
def test_a_modified_copy_gets_the_next_name(title: str, expected: CopyName) -> None:
    existing = [
        "AutoSave_0_.sav",
        "ManualSave_15__LETS_TRY.sav",
        "ManualSave_16__LETS_TRY_modified_003.sav",
        "ManualSave_19__LETS_TRY_modified_007.sav",
        "ManualSave_20__LETS_TRY_modified_003_004.sav",
    ]

    assert_copy_name(modified_copy_name(title, existing), expected)
