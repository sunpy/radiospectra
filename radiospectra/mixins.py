import numpy as np
from matplotlib import colors
from matplotlib import pyplot as plt
from matplotlib.image import NonUniformImage

from astropy.visualization import quantity_support, time_support

__all__ = ["PcolormeshPlotMixin", "NonUniformImagePlotMixin"]


def _get_axis_converter(axis):
    """
    Safe method to get axis converter for older and newer MPL versions.

    ``axis.get_converter()`` / ``axis.set_converter()`` were added in
    Matplotlib 3.9.  Once the minimum supported Matplotlib version is
    >= 3.9 these helpers can be replaced by direct get/set calls.
    """
    try:
        return axis.get_converter()
    except AttributeError:
        try:
            return axis.converter
        except AttributeError:
            return None


def _set_axis_converter(axis, converter):
    """
    Safe method to set axis converter for older and newer MPL versions.

    See `_get_axis_converter` for version notes.
    """
    try:
        axis.set_converter(converter)
    except AttributeError:
        try:
            axis._set_converter(converter)
            axis._converter_is_explicit = True
        except AttributeError:
            axis.converter = converter


def _frequency_band_slices(frequencies):
    """
    Return slices, separating disjoint frequency bands when large inter-band
    gaps exist, while keeping continuous linear or logarithmic sweeps intact.
    """
    freqs = np.asarray(frequencies.value, dtype=float)
    if freqs.size < 2:
        return [slice(None)]

    lin_diffs = np.abs(np.diff(freqs))
    lin_med = np.median(lin_diffs)
    if lin_med == 0:
        return [slice(None)]

    is_gap = lin_diffs > 5 * lin_med  # randomly chose 5
    if np.all(freqs > 0):
        log_diffs = np.abs(np.diff(np.log10(freqs)))
        log_med = np.median(log_diffs)
        if log_med > 0:
            is_gap &= log_diffs > 5 * log_med  # randomly chose 5

    gap_indices = np.where(is_gap)[0] + 1
    if gap_indices.size == 0:
        return [slice(None)]

    boundaries = np.concatenate(([0], gap_indices, [freqs.size]))
    return [slice(start, stop) for start, stop in zip(boundaries[:-1], boundaries[1:])]


class PcolormeshPlotMixin:
    """
    Class provides plotting functions using `~matplotlib.pyplot.pcolormesh`.
    """

    def plot(self, axes=None, **kwargs):
        """
        Plot the spectrogram.

        Parameters
        ----------
        axes : `matplotlib.axes.Axes`, optional
            The axes where the plot will be added.
        kwargs :
            Arguments pass to the plot call `~matplotlib.pyplot.pcolormesh`.

        Returns
        -------
        `matplotlib.collections.QuadMesh`
        """

        if axes is None:
            fig, axes = plt.subplots()
        else:
            fig = axes.get_figure()

        if hasattr(self.data, "value"):
            data = self.data.value
        else:
            data = self.data

        title = f"{self.observatory}, {self.instrument}"
        if self.instrument != self.detector:
            title = f"{title}, {self.detector}"

        axes.set_title(title)

        with time_support(), quantity_support():
            # Pin existing converters to avoid warnings when re-plotting on shared axes.
            converter_y = _get_axis_converter(axes.yaxis)
            if converter_y is not None and not getattr(axes.yaxis, "_converter_is_explicit", False):
                _set_axis_converter(axes.yaxis, converter_y)

            converter_x = _get_axis_converter(axes.xaxis)
            if converter_x is not None and not getattr(axes.xaxis, "_converter_is_explicit", False):
                _set_axis_converter(axes.xaxis, converter_x)

            band_slices = _frequency_band_slices(self.frequencies)
            if len(band_slices) > 1:
                norm = kwargs.pop("norm", None)
                if norm is None:
                    norm = colors.Normalize(vmin=kwargs.pop("vmin", None), vmax=kwargs.pop("vmax", None))
                norm.autoscale_None(data)
                kwargs["norm"] = norm

            axes.plot(self.times[[0, -1]], self.frequencies[[0, -1]], linestyle="None", marker="None")
            for band_slice in band_slices:
                band_freqs = self.frequencies[band_slice]
                band_data = data[band_slice]
                if band_freqs.shape[0] == band_data.shape[0] and self.times.shape[0] == band_data.shape[1]:
                    ret = axes.pcolormesh(self.times, band_freqs, band_data, shading="auto", **kwargs)
                else:
                    ret = axes.pcolormesh(self.times, band_freqs, band_data[:-1, :-1], shading="auto", **kwargs)
            axes.set_xlim(self.times[0], self.times[-1])
            fig.autofmt_xdate()

        # Set current axes/image if pyplot is being used (makes colorbar work)
        for i in plt.get_fignums():
            if axes in plt.figure(i).axes:
                plt.sca(axes)
                plt.sci(ret)
        return ret


class NonUniformImagePlotMixin:
    """
    Class provides plotting functions using `~matplotlib.image.NonUniformImage`.

    Parameters
    ----------
    axes : `matplotlib.axes.Axes`, optional
        The axes where the plot will be added.
    kwargs :
        Arguments pass to the plot call `~matplotlib.image.NonUniformImage`.
    """

    def plotim(self, fig=None, axes=None, **kwargs):

        if axes is None:
            fig, axes = plt.subplots()

        with time_support(), quantity_support():
            # Pin existing converters to avoid warnings when re-plotting on shared axes.
            converter_y = _get_axis_converter(axes.yaxis)
            if converter_y is not None and not getattr(axes.yaxis, "_converter_is_explicit", False):
                _set_axis_converter(axes.yaxis, converter_y)

            converter_x = _get_axis_converter(axes.xaxis)
            if converter_x is not None and not getattr(axes.xaxis, "_converter_is_explicit", False):
                _set_axis_converter(axes.xaxis, converter_x)

            axes.yaxis.update_units(self.frequencies)
            frequencies = axes.yaxis.convert_units(self.frequencies)

            axes.plot(self.times[[0, -1]], self.frequencies[[0, -1]], linestyle="None", marker="None")
            im = NonUniformImage(axes, interpolation="none", **kwargs)
            im.set_data(axes.convert_xunits(self.times), frequencies, self.data)
            axes.add_image(im)
            axes.set_xlim(self.times[0], self.times[-1])
            axes.set_ylim(frequencies[0], frequencies[-1])
