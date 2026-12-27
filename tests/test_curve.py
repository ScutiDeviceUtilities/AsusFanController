import pytest

from asusfancontrol.curve import FanCurve, CurveController


class TestFanCurveInterpolate:
    def test_exact_breakpoint_returns_its_value(self):
        curve = FanCurve([(30, 20), (50, 50), (70, 100)])
        assert curve.interpolate(50) == 50

    def test_interpolates_linearly_between_breakpoints(self):
        curve = FanCurve([(30, 20), (50, 60)])
        assert curve.interpolate(40) == 40

    def test_below_lowest_breakpoint_clamps_to_first_value(self):
        curve = FanCurve([(30, 20), (70, 100)])
        assert curve.interpolate(10) == 20

    def test_above_highest_breakpoint_clamps_to_last_value(self):
        curve = FanCurve([(30, 20), (70, 100)])
        assert curve.interpolate(90) == 100

    def test_unsorted_input_points_are_sorted_by_temp(self):
        curve = FanCurve([(70, 100), (30, 20)])
        assert curve.interpolate(30) == 20
        assert curve.interpolate(70) == 100

    def test_single_point_curve_returns_constant(self):
        curve = FanCurve([(50, 40)])
        assert curve.interpolate(0) == 40
        assert curve.interpolate(100) == 40


def run(points, temps, every=1.0, **options):
    """The speed after each reading."""
    controller, speed, seen = CurveController(FanCurve(points), **options), None, []
    for number, temp in enumerate(temps):
        new = controller.next_speed(temp, number * every)
        speed = speed if new is None else new
        seen.append(speed)
    return seen


def changes(seen):
    return sum(a != b for a, b in zip(seen, seen[1:], strict=False))


class TestCurveController:
    def test_never_below_the_floor(self):
        assert run([(30, 0), (70, 10)], [30, 70]) == [20, 20]
        assert run([(30, 50)], [30]) == [50]

    def test_small_changes_are_not_worth_it(self):
        assert changes(run([(0, 0), (100, 100)], [50, 53] * 100)) == 0

    def test_lasting_heat_raises_the_speed_within_seconds(self):
        seen = run([(40, 20), (80, 100)], [40] * 10 + [80] * 10)
        assert seen[9] == 20 and seen[11] > 20 and seen[15] >= 95

    @pytest.mark.parametrize("every", [0.5, 2, 5])
    def test_a_higher_speed_stays_30_seconds_whatever_the_read_interval(self, every):
        hot = int(20 / every)
        seen = run([(40, 30), (80, 80)], [80] * hot + [40] * int(120 / every), every)
        first_fall = next(at for at, speed in enumerate(seen) if speed < 80)
        assert 30 <= (first_fall - (hot - 1)) * every <= 40
        assert all(0 <= a - b <= 10 for a, b in zip(seen, seen[1:], strict=False)) and seen[-1] < 35

    def test_short_jumps_do_not_move_the_fans_up_and_down(self):
        temps = ([58, 62, 60, 92, 91, 64, 59, 61, 57, 63] + [60, 58, 61, 59, 62, 60, 57, 60, 61, 59]) * 30
        seen = run([(60, 30), (75, 50), (90, 80)], temps)
        assert changes(seen) <= 4 and max(seen) < 80

    def test_lasting_critical_heat_gives_full_speed_despite_a_quiet_curve(self):
        assert run([(30, 20), (100, 20)], [89] * 10)[-1] == 20
        assert run([(30, 20), (100, 20)], [50] * 6 + [92] * 6)[-1] == 100

    def test_full_speed_is_reached_from_just_below(self):
        assert run([(30, 97), (100, 97)], [50] * 6 + [92] * 6)[-1] == 100
