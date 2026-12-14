from decimal import Decimal

from llm.evaluation import results_match


def test_same_result_matches():
    assert results_match([(41155786,)], [(41155786,)])


def test_different_count_does_not_match():
    assert not results_match([(41155786,)], [(41155785,)])


def test_row_order_is_ignored():
    expected = [("2024-01", 10), ("2024-02", 20)]
    actual = [("2024-02", 20), ("2024-01", 10)]
    assert results_match(expected, actual)


def test_extra_and_reordered_columns_are_allowed():
    expected = [(18,)]
    actual = [(2958000, 18)]
    assert results_match(expected, actual)


def test_rounding_differences_are_tolerated():
    assert results_match([(15.96,)], [(16.0,)])
    assert results_match([(Decimal("21.94"),)], [(22,)])


def test_real_numeric_difference_is_not_tolerated():
    assert not results_match([(21.9,)], [(17.4,)])


def test_text_ignores_case_and_spaces():
    assert results_match([("Thursday",)], [(" thursday",)])


def test_different_number_of_rows_does_not_match():
    assert not results_match([(18,)], [(18,), (17,)])


def test_missing_column_does_not_match():
    assert not results_match([("JFK Airport", 1989281)], [("JFK Airport",)])

def test_tolerance_can_be_tightened():
    assert not results_match([(15.96,)], [(16.0,)], rel_tol=0.0, abs_tol=0.0)

def test_close_values_in_different_order_match():
    expected = [(10.04, "x"), (10.02, "y")]
    actual = [(10.0, "y"), (10.0, "x")]
    assert results_match(expected, actual)


def test_rows_are_paired_when_tolerance_allows_several_matches():
    expected = [(1.04,), (1.0,)]
    actual = [(1.02,), (1.08,)]
    assert results_match(expected, actual)


def test_one_actual_row_cannot_match_two_expected_rows():
    expected = [(1.0,), (1.02,)]
    actual = [(1.01,), (5.0,)]
    assert not results_match(expected, actual)