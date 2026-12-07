"""Human-readable byte sizes."""

IEC_UNITS = ("B", "KiB", "MiB", "GiB", "TiB")


def format_size(num_bytes: int) -> str:
    """Format a byte count with IEC binary units, e.g. ``1.5 MiB``."""
    value = float(num_bytes)
    for unit in IEC_UNITS[:-1]:
        if abs(value) < 1024:
            return f"{int(value)} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} {IEC_UNITS[-1]}"
