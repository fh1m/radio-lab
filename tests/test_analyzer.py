import numpy as np
from analyzer.allocations import label_at
from analyzer.dsp import iq_from_bytes, process_block
from analyzer.models import DeviceConfig

def test_silence_sits_between_two_numbers():
    """A byte can't say 127.5, so nothing at all is halfway between 127 and 128."""
    v = iq_from_bytes(bytes([127, 128, 255, 0]))
    np.testing.assert_allclose(v.real, [-0.5, 127.5]); np.testing.assert_allclose(v.imag, [0.5, -127.5])

def test_a_block_comes_out_the_right_size():
    f = process_block(np.ones(512, np.complex64), DeviceConfig(center_hz=100_000_000, sample_rate=1_024_000, fft_size=256))
    assert len(f.power_dbfs) == 256 and f.metrics.rms == 1.0

def test_it_knows_whos_next_door():
    assert label_at(100_000_000) == "FM broadcast"; assert label_at(2_450_000_000) == "2.4 GHz ISM"
