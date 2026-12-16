#!/usr/bin/env python3
"""Export static assets from an already-plain P3TF theme; never execute resources.

The supported GIM subset is big-endian, linear, single-frame RGBA8888. Other
layouts fail closed. Format references (independent implementation):
https://github.com/hoshsadiq/ps3theme-p3t-extract/blob/master/src/P3TExtractor/Gim.php
https://github.com/jeffangelion/gimconv_v/blob/master/README.md
No encrypted packages, animation scripts or console operations are supported.
Requires Pillow. SPDX-License-Identifier: GPL-3.0-or-later
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import time
import zlib

from PIL import Image, ImageDraw, ImageFont

MAX_INPUT = 128 * 1024 * 1024
MAX_IMAGE = 16 * 1024 * 1024
MAX_REFERENCED = 128 * 1024 * 1024
MAX_DECODED = 64 * 1024 * 1024
MAX_ICONS = 256


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def string(table: bytes, offset: int) -> str:
    require(0 <= offset < len(table), 'string offset outside table')
    end = table.find(b'\0', offset, min(offset + 4097, len(table)))
    require(end >= 0, 'unterminated or oversized string')
    return table[offset:end].decode('utf-8', 'strict')


def parse_p3t(data: bytes) -> list[dict]:
    require(64 <= len(data) <= MAX_INPUT, 'P3T input size outside bounds')
    header = struct.unpack_from('>16I', data)
    require(data[:4] == b'P3TF' and header[1] == 0x110, 'unsupported plain P3TF version')
    require(header[14:] == (0, 0), 'unsupported header extension')
    tables = {}
    end = 64
    for n, name in enumerate(('tree', 'id', 'string', 'int', 'float', 'file')):
        start, size = header[2+n*2:4+n*2]
        require(start % 16 == 0 and end <= start <= len(data) and size <= len(data)-start,
                'overlapping or out-of-bounds P3T section')
        require(not any(data[end:start]), 'nonzero section padding')
        tables[name] = data[start:start+size]
        end = start+size
    require(end == len(data), 'trailing P3T bytes')
    tree = tables['tree']
    offset = 0
    nodes = []
    referenced_bytes = 0
    total_attributes = 0
    while offset < len(tree):
        require(len(nodes) < 2048 and offset+28 <= len(tree), 'invalid tree extent')
        row = struct.unpack_from('>7I', tree, offset)
        count = row[1]
        require(count <= 1024 and 28+16*count <= len(tree)-offset, 'invalid attribute extent')
        total_attributes += count
        require(total_attributes <= 16384, 'too many attributes')
        tag = string(tables['string'], row[0])
        attrs = {}
        for i in range(count):
            nameoff, kind, start, size = struct.unpack_from('>4I', tree, offset+28+i*16)
            name = string(tables['string'], nameoff)
            require(name not in attrs and 1 <= kind <= 8, 'duplicate or unsupported attribute')
            if kind == 3:
                value = string(tables['string'], start)
                require(len(value.encode('utf-8')) == size, 'declared string length mismatch')
            elif kind == 6:
                require(start <= len(tables['file']) and size <= len(tables['file'])-start,
                        'resource range outside file section')
                referenced_bytes += size
                require(referenced_bytes <= MAX_REFERENCED, 'aggregate resource references exceed limit')
                value = {'offset': header[12]+start, 'bytes': size,
                         'data': tables['file'][start:start+size]}
            elif kind == 7:
                require(start+4 < len(tables['id']), 'identifier outside table')
                require(struct.unpack_from('>I', tables['id'], start)[0] == offset,
                        'identifier owner mismatch')
                value = string(tables['id'], start+4)
            else:
                value = {'type': kind, 'offset_or_value': start, 'size': size}
            attrs[name] = value
        nodes.append({'tag': tag, 'attributes': attrs, 'tree_offset': offset})
        offset += 28+16*count
    require(nodes and nodes[0]['tag'] == 'theme', 'missing theme root')
    return nodes


def inflate_icon(data: bytes, limit: int | None = None) -> bytes:
    require(0 < len(data) <= MAX_IMAGE, 'compressed icon size outside bounds')
    limit = min(MAX_IMAGE, MAX_IMAGE if limit is None else limit)
    require(limit > 0, 'decoded resource budget exhausted')
    decoder = zlib.decompressobj()
    output = decoder.decompress(data, limit+1)
    require(len(output) <= limit and decoder.eof and not decoder.unused_data
            and not decoder.unconsumed_tail, 'invalid, trailing or oversized icon zlib stream')
    return output


def decode_gim(data: bytes) -> tuple[Image.Image, dict]:
    require(128 <= len(data) <= MAX_IMAGE, 'GIM length outside bounds')
    require(data[:16] == b'.GIM1.00\0PSP\0\0\0\0', 'unsupported GIM signature/endian')
    # This subset has exactly one root, picture and image block; no palette or mipmaps.
    for offset, kind in ((16, 2), (32, 3), (48, 4)):
        block_type, pad, size, following, payload = struct.unpack_from('>HHIII', data, offset)
        require(block_type == kind and pad == 0 and payload == 16, 'unsupported GIM block layout')
        require(size == len(data)-offset, 'GIM block extent mismatch')
        require(following == (16 if kind != 4 else size), 'unsupported sibling GIM blocks')
    fields = struct.unpack_from('>12H6I4H', data, 64)
    header_size, reserved, fmt, order, width, height, bpp, pitch, height_align, *rest = fields
    require((header_size, reserved, fmt, order, bpp) == (48, 0, 3, 0, 32),
            'only linear RGBA8888 GIM images are supported')
    require(0 < width <= 2048 and 0 < height <= 2048 and pitch == 16 and height_align == 1,
            'unsupported GIM dimensions/alignment')
    index, frame_start, frame_end, mask = struct.unpack_from('>4I', data, 88)
    level_type, levels, frame_type, frames = struct.unpack_from('>4H', data, 104)
    require((index, frame_start, mask, level_type, levels, frame_type, frames) == (48, 64, 0, 1, 1, 3, 1),
            'unsupported GIM frame/index layout')
    require(struct.unpack_from('>I', data, 112)[0] == frame_start, 'GIM frame index mismatch')
    require(not any(data[116:128]), 'unsupported GIM header tail')
    stride = ((width*4+15)//16)*16
    require(frame_end-frame_start == stride*height and 64+frame_end == len(data),
            'GIM pixel extent mismatch')
    rgba = b''.join(data[128+y*stride:128+y*stride+width*4] for y in range(height))
    image = Image.frombytes('RGBA', (width, height), rgba)
    return image, {'width': width, 'height': height, 'stride_bytes': stride,
                   'format': 'RGBA8888', 'pixel_order': 'linear', 'rgba_sha256': sha(rgba)}


def put(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive create also refuses dangling symlinks and a competing creator.
    with path.open('xb') as stream:
        stream.write(data)
    require(path.read_bytes() == data, 'output readback mismatch')


def export(source: Path, expected: str, output: Path, manifest_path: Path,
           *, sample: bool = False, originals: Path | None = None) -> dict:
    started = time.perf_counter()
    require(source.is_file() and source.stat().st_size <= MAX_INPUT, 'invalid source file')
    data = source.read_bytes()
    require(sha(data) == expected.lower(), 'source SHA256 mismatch')
    nodes = parse_p3t(data)
    require(not any('anim' in n['attributes'] for n in nodes if n['tag'] == 'bgimage'),
            'animated backgrounds are outside this static exporter')
    icons = [n for n in nodes if n['tag'] == 'icon']
    require(len(icons) <= MAX_ICONS, 'too many icons')
    names = [n['attributes'].get('id') for n in icons]
    require(all(isinstance(n, str) and re.fullmatch(r'[a-z][a-z0-9_]{0,79}', n) for n in names),
            'unsafe or missing semantic icon ID')
    require(len(set(names)) == len(names), 'duplicate semantic icon IDs')
    hd = [n['attributes']['hd'] for n in nodes if n['tag'] == 'bgimage' and 'hd' in n['attributes']]
    require(len(hd) == 1 and isinstance(hd[0], dict), 'expected one HD wallpaper')
    wallpaper = hd[0]
    require(wallpaper['bytes'] <= MAX_IMAGE, 'oversized wallpaper')
    with Image.open(io.BytesIO(wallpaper['data'])) as im:
        require(im.format == 'JPEG' and 0 < im.width <= 4096 and 0 < im.height <= 4096, 'unsupported wallpaper')
        im.load()
        dimensions = list(im.size)
    # Decode every selected item before writing, so unsupported formats do not create partial sets.
    decoded = []
    decoded_bytes = 0
    for node in icons[:1] if sample else icons:
        attrs = node['attributes']; ref = attrs.get('src')
        require(isinstance(ref, dict) and 'data' in ref, 'missing icon resource')
        gim = inflate_icon(ref['data'], MAX_DECODED-decoded_bytes); im, meta = decode_gim(gim)
        buf = io.BytesIO(); im.save(buf, format='PNG'); png = buf.getvalue()
        decoded_bytes += len(gim)+len(png)
        require(decoded_bytes <= MAX_DECODED, 'aggregate decoded assets exceed limit')
        with Image.open(io.BytesIO(png)) as reread:
            require(reread.mode == 'RGBA' and reread.tobytes() == im.tobytes(), 'PNG pixels changed')
        decoded.append((attrs['id'], ref, gim, png, meta))
    require(not output.exists() or not any(output.iterdir()), 'output directory is not empty')
    require(not manifest_path.exists(), 'manifest already exists')
    entries = []
    put(output/'wallpaper.jpg', wallpaper['data'])
    for name, ref, gim, png, meta in decoded:
        relative = 'icons/'+name+'.png'; put(output/relative, png)
        if originals is not None: put(originals/(name+'.gim'), gim)
        entries.append(dict(id=name, file=relative, bytes=len(png), sha256=sha(png),
                            source_resource_offset=ref['offset'], source_compressed_bytes=ref['bytes'],
                            source_compressed_sha256=sha(ref['data']), gim_bytes=len(gim), gim_sha256=sha(gim), **meta))
    result = {'schema_version': 1, 'kind': 'offline-static-P3TF-assets',
              'source': {'path':str(source.resolve()),'bytes':len(data),'sha256':sha(data)},
              'sample_only':sample, 'available_icon_count':len(icons), 'exported_icon_count':len(entries),
              'wallpaper':{'file':'wallpaper.jpg','bytes':wallpaper['bytes'],'sha256':sha(wallpaper['data']),
                           'dimensions':dimensions,'source_resource_offset':wallpaper['offset'],'copied_without_reencoding':True},
              'icons':entries, 'source_unchanged':source.read_bytes()==data,
              'elapsed_seconds':round(time.perf_counter()-started,6),
              'limits':['Static JPEG and observed big-endian linear RGBA GIM only','No theme resources executed','No console access'],
              'format_references':__doc__.splitlines()[4:6]}
    require(result['source_unchanged'], 'source changed during export')
    put(manifest_path, (json.dumps(result,indent=2)+'\n').encode())
    return result


def contact_sheet(assets: Path, manifest: dict, destination: Path) -> None:
    columns, cell_w, cell_h = 9, 160, 170
    count = len(manifest['icons']); rows = (count+columns-1)//columns
    canvas = Image.new('RGB', (columns*cell_w, rows*cell_h), '#242832')
    draw = ImageDraw.Draw(canvas)
    try: font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 11)
    except OSError: font = ImageFont.load_default()
    for i, item in enumerate(manifest['icons']):
        x,y=(i%columns)*cell_w,(i//columns)*cell_h
        with Image.open(assets/item['file']) as im:
            preview=im.copy();preview.thumbnail((128,128))
            canvas.paste(preview,(x+(cell_w-preview.width)//2,y+4),preview)
        label=item['id'];draw.text((x+4,y+136),label[:24],fill='white',font=font)
        draw.text((x+4,y+150),label[24:] or f"{item['width']} x {item['height']}",fill='#bec4d0',font=font)
    buf=io.BytesIO();canvas.save(buf,format='PNG');put(destination,buf.getvalue())


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('--sha256',required=True);parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--sample',action='store_true');parser.add_argument('--originals',type=Path)
    parser.add_argument('--contact-sheet',type=Path)
    args=parser.parse_args()
    result=export(args.source,args.sha256,args.output,args.manifest,sample=args.sample,originals=args.originals)
    if args.contact_sheet:contact_sheet(args.output,result,args.contact_sheet)
    print(json.dumps({'icons':result['exported_icon_count'],'seconds':result['elapsed_seconds'],
                      'source_unchanged':result['source_unchanged'],'manifest':str(args.manifest)}))
