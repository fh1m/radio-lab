import pytest
from pilot import find, listen, read
from pretend_station import station

@pytest.mark.parametrize("ppm", [0, 25, -40])
def test_it_catches_a_clock_thats_wrong(tmp_path, ppm):
    station(6, ppm).tofile(tmp_path / "a.i8")
    r = find(*listen(read(tmp_path / "a.i8"), 1_024_000))
    assert r["above_hiss_db"] > 15
    assert -(r["hz"] - 19_000) / 19_000 * 1e6 == pytest.approx(ppm, abs=1.5)

def test_it_doesnt_hear_what_isnt_there(tmp_path):
    station(6, tone=False).tofile(tmp_path / "a.i8")
    assert find(*listen(read(tmp_path / "a.i8"), 1_024_000))["above_hiss_db"] < 8
