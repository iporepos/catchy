"""
Synthetic Module
================

Small tools for the ``make_data.py`` scripts of schematic figures, so that the curves of one
figure agree with each other (same storms, same volumes).

Key functions
-------------
:func:`cascade`
    Unit response of equal linear reservoirs in series.
:func:`respond`
    Response to an input, by convolution.
:func:`storms`
    Pulses of a ``.toml`` as a time series.
:func:`get_saver`
    Function that writes tables to the figure's derived data.

Dependencies
------------
    ``numpy``, ``pandas``.
"""

from math import gamma

import numpy as np
import pandas as pd

from . import io


def cascade(t, k, n=1):
    """
    Unit response (area 1) of ``n`` linear reservoirs in series.

    :param t: Regular times from 0.
    :type t: numpy.ndarray
    :param k: Storage time of each reservoir.
    :type k: float
    :param n: Number of reservoirs, at least 1; may be fractional.
    :type n: float
    :returns: The response.
    :rtype: numpy.ndarray
    """
    u = (t / k) ** (n - 1) * np.exp(-t / k) / (k * gamma(n))
    return u / (u.sum() * (t[1] - t[0]))


def respond(x, u, dt, periodic=False):
    """
    Convolves an input with a unit response.

    :param x: Input series.
    :type x: numpy.ndarray
    :param u: Unit response, at the same time step.
    :type u: numpy.ndarray
    :param dt: Time step.
    :type dt: float
    :param periodic: Whether the series repeats itself, so that it has no start-up.
    :type periodic: bool
    :returns: The output, as long as the input.
    :rtype: numpy.ndarray
    """
    if periodic:
        return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(u), len(x)) * dt
    return np.convolve(x, u)[: len(x)] * dt


def storms(t, pulses, width):
    """Returns pulses ``[position, height]`` of one width as a series over ``t``."""
    x = np.zeros_like(t)
    for at, height in pulses:
        x[np.abs(t - at) <= width / 2] += height
    return x


def get_saver(config):
    """Returns a function ``save(name, table)`` that writes a table to the derived data."""

    def save(name, table):
        out = io.data_path({"file": name, "source": "derived"}, config, config["figure"]["id"])
        out.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(table).round(5).to_csv(out, index=False)

    return save
