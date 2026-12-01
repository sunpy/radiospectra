import numpy as np

import astropy.units as u
from astropy.time import Time

from sunpy.net import attrs as a

from radiospectra.spectrogram.meta import SpectrogramMeta
from radiospectra.utils import subband_to_freq

__all__ = ["ILOFARMeta"]

_MODE_SUBBANDS = {
    3: np.arange(54, 454, 2),
    5: np.arange(54, 454, 2),
    7: np.arange(54, 230, 2),
}


class ILOFARMeta(SpectrogramMeta):
    """Metadata for Irish LOFAR Station (IE613) spectrograms."""

    @property
    def mode(self) -> tuple[int, ...]:
        if "channel_modes" in self:
            return tuple(dict.fromkeys(int(m) for m in np.atleast_1d(self["channel_modes"])))
        return ()

    @classmethod
    def is_datasource_for(cls, data, header, **kwargs):
        if not hasattr(header, "get"):
            return False
        return header.get("instrument") == "ILOFAR"

    @classmethod
    def from_header(cls, header):
        if isinstance(header, cls):
            return header

        file = header["file_path"]
        modes = header.get("modes", header.get("mode", (3, 5, 7)))
        if isinstance(modes, int):
            modes = (modes,)
        modes = tuple(modes)
        num_times = header["num_times"]

        polarisation = header.get("polarisation") or file.stem[-1]
        start_time = header.get("start_time") or Time.strptime(file.name.split("_bst")[0], "%Y%m%d_%H%M%S")
        times = start_time + np.arange(num_times) * 1 * u.s

        mode_freqs = [subband_to_freq(_MODE_SUBBANDS[m], m) for m in modes]
        freqs = np.concatenate(mode_freqs)
        channel_modes = np.concatenate([np.full(len(_MODE_SUBBANDS[m]), m, dtype=int) for m in modes])

        return cls(
            {
                "instrument": "ILOFAR",
                "observatory": "Birr (IE613)",
                "detector": "ILOFAR",
                "source_filename": file.name,
                "channel_modes": channel_modes,
                "polarisation": polarisation,
                "start_time": times[0],
                "end_time": times[-1],
                "wavelength": a.Wavelength(freqs[0], freqs[-1]),
                "freqs": freqs,
                "times": times,
            },
            axes={
                "freqs": (0,),
                "channel_modes": (0,),
                "times": (1,),
            },
        )
