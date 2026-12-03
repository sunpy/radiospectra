import ndcube

from radiospectra.mixins import NonUniformImagePlotMixin, PcolormeshPlotMixin
from radiospectra.spectrogram.meta import SpectrogramMeta
from radiospectra.spectrogram.meta_factory import MetaFactory

__all__ = ["GenericSpectrogram"]


class GenericSpectrogram(PcolormeshPlotMixin, NonUniformImagePlotMixin, ndcube.NDCube):
    """
    Base spectrogram class backed by `ndcube.NDCube`.
    """

    _registry = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if hasattr(cls, "is_datasource_for"):
            cls._registry[cls] = cls.is_datasource_for

    def __init__(self, data, meta, wcs=None, **kwargs):
        if not isinstance(meta, SpectrogramMeta):
            meta = SpectrogramMeta(meta)
        if wcs is None:
            wcs = meta.wcs
        super().__init__(data, wcs=wcs, meta=meta, **kwargs)

    @classmethod
    def read(cls, *args, wcs=None, silence_errors=False, **kwargs):
        if "data" in kwargs and "meta" in kwargs:
            args = (kwargs.pop("data"), kwargs.pop("meta"), *args)

        if len(args) == 2 and isinstance(args[1], SpectrogramMeta):
            return cls(args[0], args[1], wcs=wcs, **kwargs)

        parsed = MetaFactory(*args, silence_errors=silence_errors, **kwargs)
        if isinstance(parsed, SpectrogramMeta):
            raise TypeError(
                "Cannot construct a Spectrogram from a standalone Header without data; use MetaFactory instead."
            )
        if isinstance(parsed, tuple):
            data, meta = parsed
            return cls(data, meta, wcs=wcs)
        return [cls(data, meta, wcs=wcs) for data, meta in parsed]

    @property
    def observatory(self):
        """
        The name of the observatory which recorded the spectrogram.
        """
        return self.meta["observatory"].upper()

    @property
    def instrument(self):
        """
        The name of the instrument which recorded the spectrogram.
        """
        return self.meta["instrument"].upper()

    @property
    def detector(self):
        """
        The detector which recorded the spectrogram.
        """
        return self.meta["detector"].upper()

    @property
    def receiver(self):
        val = self.meta.receiver
        return val.upper() if val else None

    @property
    def background(self):
        return self.meta.get("background")

    @property
    def start_time(self):
        """
        The start time of the spectrogram.
        """
        return self.meta["start_time"]

    @property
    def end_time(self):
        """
        The end time of the spectrogram.
        """
        return self.meta["end_time"]

    @property
    def wavelength(self):
        """
        The wavelength range of the spectrogram.
        """
        return self.meta["wavelength"]

    @property
    def times(self):
        """
        The times of the spectrogram.
        """
        return self.axis_world_coords("time")[0]

    @property
    def frequencies(self):
        """
        The frequencies of the spectrogram.
        """
        return self.axis_world_coords("em.freq")[0]

    def __repr__(self):
        freq_range = self.meta.frequency_range
        freq_str = (
            f" {freq_range.min} - {freq_range.max},"
            if freq_range is not None
            else f" {self.frequencies.min()} - {self.frequencies.max()},"
        )
        return (
            f"<{self.__class__.__name__} {self.observatory}, {self.instrument}, {self.detector}"
            f"{freq_str}"
            f" {self.meta.date_start.isot} to {self.meta.date_end.isot}>"
        )
