"""Helper format angka Indonesia (Rupiah dan persen) untuk template dan PDF."""

from django import template

register = template.Library()


def format_rupiah(nilai):
    """Format bilangan bulat ke Rupiah dengan pemisah titik, contoh Rp550.000."""
    try:
        angka = int(nilai or 0)
    except (TypeError, ValueError):
        angka = 0
    tanda = "-" if angka < 0 else ""
    teks = f"{abs(angka):,}".replace(",", ".")
    return f"{tanda}Rp{teks}"


def format_persen(nilai):
    """Format persentase rapi tanpa .0 bila bulat, contoh 10% atau 33,3%."""
    try:
        angka = float(nilai or 0)
    except (TypeError, ValueError):
        angka = 0.0
    if angka.is_integer():
        return f"{int(angka)}%"
    return f"{angka:.1f}%".replace(".", ",")


@register.filter(name="rupiah")
def rupiah_filter(nilai):
    return format_rupiah(nilai)


@register.filter(name="persen")
def persen_filter(nilai):
    return format_persen(nilai)
