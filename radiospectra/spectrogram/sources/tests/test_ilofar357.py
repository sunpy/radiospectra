from pathlib import Path
from unittest import mock

import numpy as np
import pytest

import astropy.units as u
from astropy.tests.helper import assert_quantity_allclose

from radiospectra.spectrogram import Spectrogram
from radiospectra.spectrogram.sources.ilofar357 import ILOFARMeta
from radiospectra.spectrogram.spectrogrambase import GenericSpectrogram


@mock.patch("numpy.fromfile")
@mock.patch("sunpy.util.io.is_file")
def test_ilofar(mock_is_file, mock_fromfile):
    mock_fromfile.return_value = np.ones(10117216)
    mock_is_file.return_value = True

    spec = Spectrogram(Path("20180602_063247_bst_00X.dat"))
    # One spectrogram, with the three bands joined along the frequency axis
    assert isinstance(spec, GenericSpectrogram)
    assert isinstance(spec.meta, ILOFARMeta)
    assert spec.data.shape == (488, 20732)
    assert spec.meta.polarisation == "X"
    assert spec.start_time.iso == "2018-06-02 06:32:47.000"
    assert spec.end_time.iso == "2018-06-02 12:18:18.000"
    assert spec.meta.mode == (3, 5, 7)

    freqs = spec.frequencies.to_value("MHz")
    assert_quantity_allclose(freqs[[0, 199]], [10.546875, 88.28125])  # mode 3
    assert_quantity_allclose(freqs[[200, 399]], [110.546875, 188.28125])  # mode 5
    assert_quantity_allclose(freqs[[400, 487]], [210.546875, 244.53125])  # mode 7
    assert np.all(np.diff(freqs) > 0)  # monotonic, with a gap between bands


@mock.patch("numpy.fromfile")
@mock.patch("sunpy.util.io.is_file")
def test_ilofar_band_slicing(mock_is_file, mock_fromfile):
    mock_fromfile.return_value = np.ones(10117216)
    mock_is_file.return_value = True

    spec = Spectrogram(Path("20180602_063247_bst_00X.dat"))
    # Selecting one band's channels keeps only that band's mode in the metadata
    mode5 = spec[200:400]
    assert mode5.data.shape == (200, 20732)
    assert isinstance(mode5.meta, ILOFARMeta)
    assert mode5.meta.mode == (5,)
    assert_quantity_allclose(mode5.frequencies[[0, -1]].to_value("MHz"), [110.546875, 188.28125])


@mock.patch("numpy.fromfile")
@mock.patch("sunpy.util.io.is_file")
def test_ilofar_incomplete_file(mock_is_file, mock_fromfile):
    mock_fromfile.return_value = np.ones(488 * 10 + 7)  # 7 stray samples
    mock_is_file.return_value = True

    spec = Spectrogram(Path("20180602_063247_bst_00X.dat"))
    assert spec.data.shape == (488, 10)


@pytest.mark.remote_data
def test_ilofar_spectrogram_online():
    spec = Spectrogram("https://data.lofar.ie/2018/06/01/bst/kbt/rcu357_1beam/20180601_100041_bst_00X.dat")
    assert isinstance(spec.meta, ILOFARMeta)
    assert spec.instrument == "ILOFAR"
    assert spec.times[0].isot == "2018-06-01T10:00:41.000"
    assert spec.times[-1].isot == "2018-06-01T10:26:20.000"
    assert_quantity_allclose(spec.frequencies[0], 10.547 * u.MHz, rtol=1e-3)
    assert_quantity_allclose(spec.frequencies[199], 88.281 * u.MHz, rtol=1e-3)
    assert spec.data.shape == (488, 1540)
