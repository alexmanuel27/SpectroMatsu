"""Check the passive A4 filter and headroom. Run from any directory with ngspice."""
from itertools import product
from math import isclose, log10, pi, sqrt
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent


def gain(frequency, inductance, resistance, capacitance, esr, esl):
    s = 2j*pi*frequency
    impedance = esr + s*esl + 1/(s*capacitance)
    return 20*log10(abs(impedance/(impedance + resistance + s*inductance)))


def spice():
    run = subprocess.run(['ngspice', '-b', 'filter.cir'], cwd=ROOT, check=True,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if re.search(r'error|warning|failed', run.stdout, re.I):
        raise RuntimeError(run.stdout)
    values = {k: float(v) for k, v in re.findall(
        r'^(\w+)\s+=\s+([-+.\deE]+)', run.stdout, re.M)}
    for k, f in [('at10k', 10e3), ('at100k', 100e3), ('at1200k', 1.2e6)]:
        expected = gain(f, 1e-6, 1.1, 6e-6, .010, 1e-9)
        assert isclose(values[k], expected, abs_tol=.005), (k, values[k], expected)
    assert isclose(values['peak_a'], 6.6*6e-6/.001, abs_tol=.0001)
    assert isclose(values['final_v'], 6.6 - .051*1.1, abs_tol=.0001)
    assert values['rail_v'] >= 6.5
    return values


def limits():
    yield 'Initial tolerance estimates at nominal temperature, before bias and aging'
    yield 'R 1%, C4 5%, C5/C6/C7/C16 10%. RC poles assume ideal parts and source.'
    for stage, r, c, tol, unit, scale in [
            ('Video R1/C4', 33, 100e-12, .05, 'MHz', 1e6),
            ('ADC R18/C5+C6+C16', 1, 11.1e-6, .10, 'kHz', 1e3),
            ('Logic R21/C7', 1, 1e-6, .10, 'kHz', 1e3)]:
        poles = [1/(2*pi*r*(1+sign*.01)*c*(1+sign*tol))/scale for sign in (1, -1)]
        yield f'{stage:20} {poles[0]:6.2f} to {poles[1]:6.2f} {unit}'
    yield 'The video RC pole alone does not establish ADC settling or amplifier bandwidth.'
    # The specified current multiplier is typical, not a min/max limit.
    lamp = [100e3*v/r for v, r in [(1.17, 6262), (1.20, 6200), (1.23, 6138)]]
    yield f'Lamp at typical 100x gain, RSET corners {lamp[0]:.2f} to {lamp[2]:.2f} mA.'
    yield f'Nominal {lamp[1]:.2f} mA. Driver gain variation and LED headroom are excluded.'
    yield ''
    rate = 48e6/232
    yield f'Bench clock {rate/1000:.3f} kHz, period {1e6/rate:.3f} us.'
    yield f'Timer source must stay above {200e3*232/1e6:.1f} MHz for the 200 kHz lower limit.'
    assert 200e3 <= rate <= 500e3
    # Delays at specified loads, static 8 MHz clock and an assumed 20 pF load on R19.
    rc_edge = 2.2*101*20e-3
    left = 62.5 - 8.5 - 20 - 6.4 - rc_edge
    yield f'SPI example, 62.5 ns half-cycle minus 8.5 ns U3, 20 ns U2, 6.4 ns U4 and'
    yield f'{rc_edge:.2f} ns R19 edge allowance leaves {left:.2f} ns before MCU setup, skew,'
    yield 'clock distortion and routing delays. Verify at D8/D9 with the actual board.'
    yield 'R19 assumes 20 pF and a 10 to 90 percent edge. This is a timing estimate.'
    assert left > 0


def report():
    # 50 nA magnitude times the high R15 bound, allowed in either direction.
    fb_error = 50e-9*20200
    low = .588*(1 + 19800/2020) - fb_error
    high = .612*(1 + 20200/1980) + fb_error
    load, ground = .050, .0009
    # Max listed L2 DCR and 1% high R20. Temperature rise and copper excluded.
    vmin = low - (load+ground)*(1.01+.13)
    # Legacy A-grade limits at 50 mA, used for a margin check.
    max_out, dropout = 5*1.025, .225
    reserve = vmin - max_out - dropout
    assert reserve > 0 and vmin > 6 and high < 16
    yield 'Astra A4  /  Calculated supply margins and passive network simulation'
    yield 'For design review only. Values below are estimates, with no board measurements.'
    yield ''
    yield 'DC at 50 mA total AV5 load, including the 2.5 mA nominal R22 load'
    yield 'MT3608L FB 588 to 612 mV, divider 20k / 2k at 1%, 50 nA bias allowance.'
    yield f'BOOST {low:.3f} to {high:.3f} V, before dynamic ripple and overshoot.'
    yield f'Minimum LDO_IN {vmin:.3f} V including 0.9 mA ground current and 1.14 ohms.'
    yield f'Margin above {max_out:.3f} V plus {dropout:.3f} V dropout is {reserve:.3f} V.'
    yield f'U8 dissipation at high BOOST and 4.875 V out, ignoring series loss, is at most'
    yield f'{1000*((high-4.875)*load+high*ground):.1f} mW in this DC scenario.'
    yield 'Component heating, copper loss, inrush and USB source limits require measurement.'
    yield ''
    yield from limits()
    yield ''
    # An AC voltage source at C12 makes this a local transfer function.
    # Damping uses the ideal series RLC denominator. Corner gains include C15 ESR/ESL.
    corners = list(product((.8e-6, 1.2e-6), (.99, 1.14), (2.5e-6, 6e-6, 11e-6),
                           (.005, .030), (.4e-9, 2e-9)))
    zmin = min(.5*r*sqrt(c/l) for l, r, c, _, _ in corners)
    assert zmin >= sqrt(.5)
    yield 'BOOST to LDO_IN only, ideal upstream source with fixed AC load current.'
    yield 'R20 + L2 DCR 0.99 or 1.14 ohms. L2 0.8 or 1.2 uH.'
    yield 'Assumed C15 after bias 2.5, 6 or 11 uF, ESR 5 or 30 mohm, ESL 0.4 or 2 nH.'
    yield f'{len(corners)} combinations. Minimum ideal damping ratio {zmin:.3f}.'
    yield 'Gain in dB. The example uses 1 uH, 1.10 ohms, 6 uF, 10 mohm and 1 nH.'
    yield 'Frequency       Example     Lowest    Highest'
    for f in [1e3, 10e3, 50e3, 100e3, 206.9e3, 1.2e6]:
        gains = [gain(f, *case) for case in corners]
        example = gain(f, 1e-6, 1.1, 6e-6, .010, 1e-9)
        yield f'{f/1000:7.1f} kHz {example:11.2f} {min(gains):10.2f} {max(gains):10.2f}'
    values = spice()
    yield ''
    yield 'ngspice cross-check of the example  /  filter.cir'
    yield 'Analytic and simulated gains agree within 0.005 dB at 10, 100 and 1200 kHz.'
    yield f'0 to 6.6 V in 1 ms unloaded, simulated peak L2 current {1000*values["peak_a"]:.1f} mA.'
    yield f'5 to 51 mA sink in 1 us, minimum LDO_IN {values["rail_v"]:.4f} V.'
    yield 'The ramp and sink are prescribed stimuli. Actual startup may be much faster.'
    yield 'No model of the boost loop, light-load bursts, inductor saturation, regulator,'
    yield 'D2, coupling, ADC or head. These results cannot predict dark-frame improvement.'


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O so validation is enabled.')
    out = '\n'.join(report()) + '\n'
    (ROOT/'review/power.txt').write_text(out)
    print(out, end='')
