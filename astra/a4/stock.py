"""Read-only public JLCPCB part checks. No account, order, or project upload."""
import argparse
import csv
from decimal import Decimal
import json
from pathlib import Path
import re
import sys
import time
from urllib.request import urlopen


def lookup(html, part, mpn):
    # The public part page currently embeds its pricing record in React data.
    # Require the identifier on that record, not an adjacent recommended part.
    chunks = re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', html)
    data = ''.join(json.loads(chunk) for chunk in chunks)
    for match in re.finditer(r'\{"componentCode":"' + re.escape(part) + r'"', data):
        try:
            item, _ = json.JSONDecoder().raw_decode(data[match.start():])
        except ValueError:
            continue
        if 'overseasStockCount' not in item:
            continue
        if item['componentModelEn'] != mpn:
            raise ValueError(f"MPN changed to {item['componentModelEn']}")
        return (int(item['overseasStockCount']), int(item['canPresaleNumber']),
                Decimal(str(item['initialPrice'])))
    raise ValueError('No matching stock record. Check the URL manually.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--boards', type=int, default=5)
    opts = parser.parse_args()
    if opts.boards < 1:
        parser.error('Choose at least one board.')
    ok = True
    with Path(__file__).with_name('parts.csv').open() as stream:
        for i, row in enumerate(csv.DictReader(stream)):
            code = row['Part']
            if re.fullmatch('C[0-9]+', code) is None:
                raise ValueError(code)
            if i:
                time.sleep(1)
            need = int(row['Quantity']) * opts.boards
            try:
                for attempt in range(2):
                    try:
                        with urlopen('https://jlcpcb.com/partdetail/' + code, timeout=30) as page:
                            data = page.read().decode()
                        break
                    except OSError as err:
                        if attempt or not isinstance(getattr(err, 'reason', err), TimeoutError):
                            raise
                        time.sleep(2)
                stock, presale, usd = lookup(data, code, row['MPN'])
                status = 'OK' if min(stock, presale) >= need else 'LOW'
                ok &= status == 'OK'
                print(f'{status:3} {code:10} {row["MPN"]:27} {need:4} needed   '
                      f'{stock:9} stock   {presale:9} presale   USD {usd}', flush=True)
            except (OSError, KeyError, TypeError, ValueError, ArithmeticError) as err:
                print(f'UNKNOWN {code} {err}  {row["URL"]}', file=sys.stderr)
                ok = False
    print('Counts exclude attrition and order minimums. Check the final JLCPCB quote.')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
