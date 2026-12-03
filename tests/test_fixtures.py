def test_sine_fixture_exists(sine_wav):
    assert sine_wav.stat().st_size > 1000


def test_noise_fixture_exists(noise_wav):
    assert noise_wav.stat().st_size > 1000
