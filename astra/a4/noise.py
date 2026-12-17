"""Measure temporal noise from repeated DC or RAW rows from the Astra bench firmware."""
import argparse
import csv
from math import sqrt
from statistics import fmean, median, stdev


def read_scans(stream):
    scans = []
    kind = None
    for line, row in enumerate(csv.reader(stream), 1):
        if not row or not any(field.strip() for field in row):
            continue
        tag = row[0].strip()
        if tag in ('OFF', 'ON') or tag.startswith('ON '):
            if scans:
                raise ValueError(f'line {line} starts or ends a power cycle. Supply one uninterrupted run.')
            continue
        if tag not in ('RAW', 'DC') or (kind and tag != kind):
            raise ValueError(f'line {line} is not a matching scan. Check for faults or mixed modes.')
        if len(row) != 289:
            raise ValueError(f'line {line} must have one mode and 288 counts')
        kind = tag
        values = list(map(int, row[1:]))
        if min(values) < 0 or max(values) > 4095:
            raise ValueError(f'line {line} has a count outside the 12-bit range')
        scans.append(values)
    if len(scans) < 2:
        raise ValueError('Need at least two scans. Use 128 or more for averaging comparisons.')
    return kind, scans


def stats(scans, group):
    # Average the same pixel in disjoint groups. Never smooth adjacent wavelengths.
    n = len(scans) // group
    if n < 2:
        raise ValueError('Need two complete groups')
    frames = [list(map(fmean, zip(*scans[i:i+group]))) for i in range(0, n*group, group)]
    sigma = [stdev(p) for p in zip(*frames)]
    # Removing a separate mean for each pixel excludes fixed pattern and spectral shape.
    rms = sqrt(fmean(s*s for s in sigma))
    return n, rms, median(sigma), stdev(map(fmean, frames)), sigma


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=argparse.FileType('r'))
    parser.add_argument('--va', type=float, default=5.0, help='Measured VA_ADC in volts (default 5.0)')
    args = parser.parse_args()
    if not 2.7 <= args.va <= 5.25:
        parser.error('Supply must be within the ADC operating range')
    try:
        mode, scans = read_scans(args.log)
    except ValueError as exc:
        parser.error(str(exc))
    scale = args.va * 1000 / 4096
    rails = sum(x in (0, 4095) for scan in scans for x in scan)
    print(f'{len(scans)} {mode} scans, 288 pixels, {scale:.4f} mV/count at {args.va:.4f} V')
    if rails:
        print(f'WARNING  {rails} rail codes. Check for clipping, which can hide noise.')
    if len(scans) < 128:
        print('Short run. Use at least 128 scans to compare 16-frame averaging.')
    print('Group   Blocks   RMS counts   RMS mV   Median SD mV   Frame mean SD mV')
    for group in (1, 4, 16):
        if group > 1 and len(scans) < group*8:
            continue
        n, rms, med, common, sigma = stats(scans, group)
        print(f'{group:5} {n:8} {rms:12.4f} {rms*scale:8.4f} {med*scale:14.4f} {common*scale:18.4f}')
        if group == 1:
            worst = max(range(len(sigma)), key=sigma.__getitem__)
            detail = f'Highest single-pixel SD at pixel {worst+1} ({sigma[worst]*scale:.4f} mV).'
    print(detail)
    if mode == 'DC':
        pattern = stdev(map(fmean, zip(*scans))) * scale
        print(f'Spread across the 288 DC position means (sample SD) {pattern:.4f} mV.')


if __name__ == '__main__':
    main()
