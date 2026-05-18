#!/usr/bin/env python3
import sys
from pathlib import Path
p = Path("data_lake/silver/2026-05-18/jobs_cleaned.parquet")


def hexdump(b, n=128):
    display = b[:n]
    hexs = ' '.join(f"{x:02x}" for x in display)
    ascii = ''.join(chr(x) if 32 <= x < 127 else '.' for x in display)
    return hexs, ascii


def main():
    if not p.exists():
        print(f"NOT FOUND: {p}")
        sys.exit(2)
    size = p.stat().st_size
    print(f"Path: {p}\nSize: {size} bytes\n")

    with p.open('rb') as f:
        head = f.read(512)
        f.seek(max(0, size - 512))
        tail = f.read(512)

    hhex, hascii = hexdump(head, 256)
    thex, tasscii = hexdump(tail, 256)

    print("--- First bytes (hex) ---")
    print(hhex)
    print("--- First bytes (ascii) ---")
    print(hascii)
    print("--- Last bytes (hex) ---")
    print(thex)
    print("--- Last bytes (ascii) ---")
    print(tasscii)

    # Check for Parquet magic
    if head.startswith(b'PAR1') and tail.endswith(b'PAR1'):
        print("\n✔ Parquet magic bytes (PAR1) found in header and footer.")
    else:
        print("\n✖ Parquet magic bytes not found in header/footer.")

    # Quick detection for Arrow IPC
    if b'ARROW' in head[:64] or b'ARROW' in tail[-64:]:
        print("ℹ Detected 'ARROW' marker (Arrow IPC format) in file bytes.")

    # Try pyarrow/parquet inspection
    try:
        import pyarrow.parquet as pq
        pf = pq.ParquetFile(str(p))
        print('\n--- pyarrow ParquetFile schema ---')
        print(pf.schema)
        print('num_row_groups:', pf.num_row_groups)
    except Exception as e:
        print('\npyarrow.parquet.ParquetFile error:')
        print(repr(e))

    # Try pandas read_parquet
    try:
        import pandas as pd
        df = pd.read_parquet(str(p))
        print('\n✔ pandas read_parquet succeeded')
        print('shape:', df.shape)
        print('\n--- dtypes ---')
        print(df.dtypes)
        print('\n--- null counts (first 20) ---')
        print(df.isnull().sum().head(20).to_dict())
        print('\n--- sample rows (first 5) ---')
        print(df.head(5).to_dict(orient='records'))
    except Exception as e:
        print('\nError reading with pandas.read_parquet:')
        print(repr(e))


if __name__ == '__main__':
    main()
