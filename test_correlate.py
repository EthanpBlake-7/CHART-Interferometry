from correlate import xcorr_brute, load_iq_files, xcorr_fft, rotation_correction, acquire, align
import numpy as np
import time

def noise(n, rng):
    return (rng.normal(size=n) + 1j*rng.normal(size=n)).astype(np.complex64)

def test_impulse_delayed_3():
    a = np.zeros(16, dtype=complex); a[4] = 1
    b = np.concatenate((np.zeros(3, dtype=complex), a[:-3]))
    lags, brute = xcorr_brute(a, b, maxlag=5)
    lags_f, fft = xcorr_fft(a, b, maxlag=5)
    assert np.array_equal(lags, lags_f)
    assert np.allclose(brute, fft, atol=1e-6)
    assert lags[np.argmax(np.abs(brute))] == 3

def test_impulse_delayed_0():
    a = np.zeros(16, dtype=complex); a[4] = 1
    b = np.concatenate((np.zeros(0, dtype = np.complex64) , a))[:len(a)]
    lags, brute = xcorr_brute(a, b, maxlag=5)
    lags_f, fft = xcorr_fft(a, b, maxlag=5)
    assert np.array_equal(lags, lags_f)
    assert np.allclose(brute, fft, atol=1e-6)
    assert lags[np.argmax(np.abs(brute))] == 0

def test_impulse_delayed_neg_3():
    b = np.zeros(16, dtype=complex); b[4] = 1
    a = np.concatenate((np.zeros(3, dtype=complex), b[:-3]))
    lags, brute = xcorr_brute(a, b, maxlag=5)
    lags_f, fft = xcorr_fft(a, b, maxlag=5)
    assert np.array_equal(lags, lags_f)
    assert np.allclose(brute, fft, atol=1e-6)
    assert lags[np.argmax(np.abs(brute))] == -3

def test_rotation_correction():
    a = np.zeros(16, dtype = complex); a[4] = 1
    b_rotate = a * np.exp(1j * 0.7)
    theta, b_fixed = rotation_correction(a, b_rotate, maxlag=5)
    assert np.isclose(theta, -0.7)
    lags, scores = xcorr_fft(a, b_fixed, maxlag = 5)
    assert abs(np.angle(scores[np.argmax(np.abs(scores))])) < 1e-9

# align() trims two streams onto a common time axis. Each test asserts WHICH
# stream each output came from, not just that the residual lag is 0 -- lag 0 is
# symmetric under swapping a and b, so a lag-only assert passes on a swapped
# align and catches nothing.

def test_align_positive_lag():
    rng = np.random.default_rng(1)
    a, b = noise(64, rng), noise(64, rng)
    a_al, b_al = align(a, b, 7)
    assert np.array_equal(a_al, a[:-7])
    assert np.array_equal(b_al, b[7:])
    assert len(a_al) == len(b_al) == 57

def test_align_negative_lag():
    rng = np.random.default_rng(2)
    a, b = noise(64, rng), noise(64, rng)
    a_al, b_al = align(a, b, -7)
    assert np.array_equal(a_al, a[7:])
    assert np.array_equal(b_al, b[:-7])
    assert len(a_al) == len(b_al) == 57

def test_align_zero_lag_keeps_everything():
    # the a[:-0] trap: an unguarded negative-branch slice empties the array
    rng = np.random.default_rng(3)
    a, b = noise(64, rng), noise(64, rng)
    a_al, b_al = align(a, b, 0)
    assert np.array_equal(a_al, a)
    assert np.array_equal(b_al, b)
    assert len(a_al) == len(b_al) == 64

def test_acquire_align_roundtrip():
    # shared sky in both streams, b leads a by 37; independent receiver noise
    # keeps a and b distinguishable so the slice asserts below have teeth.
    rng = np.random.default_rng(4)
    N, L = 4096, 37
    sky = noise(N + 2*L, rng)
    a = sky[L:L+N] + 0.3*noise(N, rng)
    b = sky[2*L:2*L+N] + 0.3*noise(N, rng)

    lag, ratio = acquire(a, b)
    assert lag == -L
    assert ratio > 5

    a_al, b_al = align(a, b, lag)
    assert acquire(a_al, b_al)[0] == 0          # necessary...
    assert np.array_equal(a_al, a[L:])          # ...and these two are sufficient:
    assert np.array_equal(b_al, b[:-L])         # they pin which stream is which
