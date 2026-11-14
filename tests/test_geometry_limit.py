from engine.geometry import target_intermediate_size


def test_geometry_is_limited_to_plus_minus_25_percent_per_axis():
    (iw, ih), warnings = target_intermediate_size((160, 80), (4, 3), (3, 3))
    assert 120 <= iw <= 200
    assert 60 <= ih <= 100
    assert warnings


def test_geometry_can_follow_target_when_within_limit():
    (iw, ih), warnings = target_intermediate_size((128, 128), (4, 3), (3, 3))
    assert iw == ih
    assert not warnings


def test_custom_geometry_limit_changes_intermediate_size():
    default_size, _ = target_intermediate_size((160, 80), (4, 3), (3, 3))
    tighter_size, _ = target_intermediate_size((160, 80), (4, 3), (3, 3), 0.10)
    assert default_size != tighter_size
    assert 144 <= tighter_size[0] <= 176
    assert 72 <= tighter_size[1] <= 88


def test_custom_geometry_limit_can_allow_more_than_default():
    default_size, default_warnings = target_intermediate_size((160, 80), (4, 3), (3, 3))
    expanded_size, expanded_warnings = target_intermediate_size((160, 80), (4, 3), (3, 3), 0.50)
    assert expanded_size != default_size
    assert expanded_size[0] < default_size[0]
    assert not expanded_warnings


def test_invalid_geometry_limit_is_rejected():
    import pytest
    with pytest.raises(ValueError):
        target_intermediate_size((160, 80), (4, 3), (3, 3), 1.1)
