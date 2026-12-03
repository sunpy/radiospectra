from ndcube.meta import NDMeta

import astropy.units as u
from astropy.coordinates import SkyCoord
from astropy.time import Time
from astropy.units import Quantity

from sunpy.util.exceptions import warn_user

from radiospectra.exceptions import SpectraMetaValidationError
from radiospectra.utils import build_spectrogram_wcs

__all__ = ["SpectrogramMeta"]


class SpectrogramMeta(NDMeta):
    """
    Base class for radio spectrogram metadata.
    Backed by `ndcube.meta.NDMeta` (a `dict` subclass).
    """

    _registry = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if hasattr(cls, "is_datasource_for"):
            cls._registry[cls] = cls.is_datasource_for

    @classmethod
    def from_header(cls, header):
        """
        Construct a normalized metadata object from a raw file header.
        Override in subclasses when raw headers require parsing.
        """
        if isinstance(header, cls):
            return header
        return cls(header)

    @property
    def wcs(self):
        """
        Build the WCS object for this metadata source.
        Override in subclasses for custom or non-uniform WCS axes.
        """
        self._validate_meta()
        wcs = build_spectrogram_wcs(self._time_axis_from_meta(), self["freqs"]).wcs
        for get_transform in (lambda: wcs.forward_transform, lambda: wcs.backward_transform):
            try:
                transform = get_transform()
            except NotImplementedError:
                warn_user(
                    "Could not construct a backward_transform for this spectrogram's WCS "
                    "(likely due to non-monotonic time or frequency axes); "
                    "world-to-pixel operations such as .crop() will not work until this "
                    "source defines a custom .wcs on its SpectrogramMeta subclass."
                )
                continue
            if transform is not None:
                for submodel in transform.traverse_postorder():
                    if hasattr(submodel, "bounds_error"):
                        submodel.bounds_error = False
                    if hasattr(submodel, "fill_value"):
                        submodel.fill_value = None
        return wcs

    def _validate_meta(self):
        missing = [ax for ax in ("times", "freqs") if self.get(ax) is None]
        if missing:
            raise SpectraMetaValidationError(
                "\n".join(f"Spectrogram coordinate units for {ax} axis not present in metadata." for ax in missing)
            )

    def _time_axis_from_meta(self):
        times = self["times"]
        if isinstance(times, Time):
            return times
        if "start_time" in self:
            dt = times if isinstance(times, u.Quantity) else times * u.s
            return self.date_start + dt
        return Time(times)

    @property
    def instrument(self) -> str:
        return self["instrument"]

    @property
    def observatory(self) -> str:
        return self["observatory"]

    @property
    def detector(self) -> str:
        return self["detector"]

    @property
    def receiver(self) -> str | None:
        return self.get("receiver") or self.get("detector")

    @property
    def processing_level(self) -> str | None:
        return self.get("processing_level")

    @property
    def version(self) -> str | None:
        return self.get("version")

    @property
    def source_filename(self) -> str | None:
        return self.get("source_filename")

    @property
    def date_start(self) -> Time:
        return Time(self["start_time"])

    @property
    def date_end(self) -> Time:
        return Time(self["end_time"])

    @property
    def temporal_resolution(self) -> Quantity | None:
        return self.get("temporal_resolution")

    @property
    def frequency_range(self) -> Quantity | None:
        return self.get("wavelength")

    @property
    def frequency_resolution(self) -> Quantity | None:
        return self.get("frequency_resolution")

    @property
    def calibration_state(self) -> str | None:
        return self.get("calibration_state")

    @property
    def polarisation(self) -> str | None:
        return self.get("polarisation")

    @property
    def data_mask(self):
        return self.get("data_mask")

    @property
    def observer_coordinate(self) -> SkyCoord | None:
        return self.get("observer_coordinate")

    @property
    def background(self):
        return self.get("background")
