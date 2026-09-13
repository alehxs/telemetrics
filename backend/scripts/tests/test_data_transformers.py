import pandas as pd
import pytest

from data_transformers import DataTransformer


@pytest.fixture
def transformer():
    return DataTransformer(None)


class TestNormalizeTeamName:
    def test_current_team_passthrough(self, transformer):
        assert transformer._normalize_team_name('Ferrari') == 'Ferrari'

    def test_historical_team_remapped(self, transformer):
        assert transformer._normalize_team_name('Renault') == 'Alpine'
        assert transformer._normalize_team_name('Toro Rosso') == 'Racing Bulls'

    def test_unknown_team_passthrough(self, transformer):
        assert transformer._normalize_team_name('Some New Team') == 'Some New Team'


class TestFormatGapTime:
    def test_formats_positive_gap(self, transformer):
        td = pd.Timedelta(seconds=4.705)
        assert transformer._format_gap_time(td) == '+4.705'

    def test_nat_returns_dnf(self, transformer):
        assert transformer._format_gap_time(pd.NaT) == 'DNF'


class TestFormatLapTime:
    def test_sub_hour(self, transformer):
        td = pd.Timedelta(seconds=78.336)
        assert transformer._format_lap_time(td) == '01:18.336'

    def test_over_one_hour(self, transformer):
        td = pd.Timedelta(hours=1, minutes=32, seconds=18.336)
        assert transformer._format_lap_time(td) == '1:32:18.336'

    def test_nat_returns_dnf(self, transformer):
        assert transformer._format_lap_time(pd.NaT) == 'DNF'


class TestGetCompoundName:
    @pytest.mark.parametrize('raw,expected', [
        ('SOFT', 'SOFT'),
        ('medium', 'MEDIUM'),
        ('HARD', 'HARD'),
        ('INTERMEDIATE', 'INTERMEDIATE'),
        ('WET', 'WET'),
        ('C3', 'UNKNOWN'),
    ])
    def test_known_and_unknown_compounds(self, transformer, raw, expected):
        assert transformer._get_compound_name(raw) == expected

    def test_nan_returns_unknown(self, transformer):
        assert transformer._get_compound_name(float('nan')) == 'UNKNOWN'


class TestNormalizeStatus:
    def test_disqualified(self, transformer):
        row = {'ClassifiedPosition': 'D', 'Status': 'Disqualified'}
        assert transformer._normalize_status(row, leader_laps=50, driver_laps=50) == 'DSQ'

    def test_retirement_with_reason(self, transformer):
        row = {'ClassifiedPosition': 'R', 'Status': 'Engine'}
        assert transformer._normalize_status(row, leader_laps=50, driver_laps=20) == 'Engine'

    def test_retirement_without_reason_defaults_to_dnf(self, transformer):
        row = {'ClassifiedPosition': 'R', 'Status': 'Unknown'}
        assert transformer._normalize_status(row, leader_laps=50, driver_laps=20) == 'DNF'

    def test_lapped_finisher(self, transformer):
        row = {'ClassifiedPosition': '5', 'Status': 'Finished'}
        assert transformer._normalize_status(row, leader_laps=50, driver_laps=48) == '+2 Laps'

    def test_race_winner(self, transformer):
        row = {'ClassifiedPosition': '1', 'Status': 'Finished'}
        assert transformer._normalize_status(row, leader_laps=50, driver_laps=50) == 'Finished'


class TestGetBestQualifyingTime:
    def test_prefers_q3_over_q2_q1(self, transformer):
        row = {
            'Q1': pd.Timedelta(seconds=80),
            'Q2': pd.Timedelta(seconds=79),
            'Q3': pd.Timedelta(seconds=78),
        }
        assert transformer._get_best_qualifying_time(row) == '01:18.000'

    def test_falls_back_when_q2_q3_missing(self, transformer):
        row = {'Q1': pd.Timedelta(seconds=80), 'Q2': None, 'Q3': None}
        assert transformer._get_best_qualifying_time(row) == '01:20.000'

    def test_no_times_returns_dnf(self, transformer):
        row = {'Q1': None, 'Q2': None, 'Q3': None}
        assert transformer._get_best_qualifying_time(row) == 'DNF'
