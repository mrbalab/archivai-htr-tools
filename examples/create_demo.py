# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 mrbalab
"""Generate synthetic fixtures, never historical scans. Does not run OCR."""
import hashlib
import json
import struct
import zlib
from pathlib import Path


def png_fixture(color):
    def chunk(kind, payload):
        return struct.pack('!I', len(payload))+kind+payload+struct.pack('!I',zlib.crc32(kind+payload)&0xffffffff)
    width, height = 120, 24
    pixels = b''.join(b'\x00' + bytes(color)*width for _ in range(height))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(pixels))+chunk(b'IEND',b'')


def create_demo(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    (output/'images').mkdir()
    texts = ['Synthetic training label', 'Synthetic validation label', 'Synthetic test label']
    for index, (split, text) in enumerate(zip(['train','validation','test'],texts)):
        image=f'images/{split}.png'
        content=png_fixture((240,index*60,200))
        (output/image).write_bytes(content)
        row=dict(image=image,text=text,document=f'synthetic-document-{index}',page_id=index+1,
                 line_id='line-1',source_sha256=hashlib.sha256(content).hexdigest(),state='reviewed')
        (output/f'{split}.jsonl').write_text(json.dumps(row)+'\n',encoding='utf-8')
    (output/'SYNTHETIC.txt').write_text('Solid-color synthetic fixtures only. Labels are arbitrary test strings; these are not recognition training examples or evidence of model quality.\n',encoding='utf-8')


if __name__ == '__main__':
    create_demo(Path(__file__).resolve().parents[1]/'.demo')
    print('Created .demo with synthetic bookkeeping fixtures. No historical material copied.')
