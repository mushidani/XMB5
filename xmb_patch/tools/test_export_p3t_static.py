"""Synthetic format tests; contains no extracted theme imagery. GPL-3.0-or-later."""
import tempfile
from pathlib import Path
import struct
import unittest
import zlib

from export_p3t_static import decode_gim, inflate_icon, parse_p3t, put


def gim_fixture():
    """3x2 RGBA image with explicit row padding and independently chosen pixels."""
    pixels = bytes([255,0,0,255, 0,255,0,128, 0,0,255,0,
                    1,2,3,4, 250,249,248,247, 127,128,129,130])
    data = bytearray(160)
    data[:16] = b'.GIM1.00\0PSP\0\0\0\0'
    for offset, kind in ((16,2),(32,3),(48,4)):
        size=len(data)-offset
        struct.pack_into('>HHIII',data,offset,kind,0,size,16 if kind!=4 else size,16)
    struct.pack_into('>12H',data,64,48,0,3,0,3,2,32,16,1,2,0,0)
    struct.pack_into('>4I',data,88,48,64,96,0)
    struct.pack_into('>4H',data,104,1,1,3,1)
    struct.pack_into('>I',data,112,64)
    data[128:140]=pixels[:12];data[140:144]=b'PAD!'
    data[144:156]=pixels[12:];data[156:160]=b'PAD!'
    return bytes(data),pixels


def p3t_fixture():
    data=bytearray(112)
    struct.pack_into('>16I',data,0,0x50335446,0x110,64,28,96,0,96,6,112,0,112,0,112,0,0,0)
    struct.pack_into('>7I',data,64,0,0,0xffffffff,0xffffffff,0xffffffff,0xffffffff,0xffffffff)
    data[96:102]=b'theme\0'
    return bytes(data)


class ExportTests(unittest.TestCase):
    def test_rgba_alpha_and_padded_rows(self):
        data,pixels=gim_fixture();image,meta=decode_gim(data)
        self.assertEqual(image.size,(3,2));self.assertEqual(image.mode,'RGBA')
        self.assertEqual(image.tobytes(),pixels);self.assertEqual(meta['stride_bytes'],16)

    def test_reject_unsupported_layouts(self):
        data,_=gim_fixture()
        for offset,value in [(68,5),(70,1),(78,8),(106,2),(110,2)]:
            with self.subTest(offset=offset):
                changed=bytearray(data);struct.pack_into('>H',changed,offset,value)
                with self.assertRaises(ValueError):decode_gim(bytes(changed))

    def test_truncated_and_wrong_extent(self):
        data,_=gim_fixture()
        for changed in (data[:127],data[:-1],data+b'x'):
            with self.subTest(size=len(changed)):
                with self.assertRaises(ValueError):decode_gim(changed)

    def test_big_dimensions_rejected(self):
        data,_=gim_fixture();data=bytearray(data);struct.pack_into('>H',data,72,65535)
        with self.assertRaises(ValueError):decode_gim(bytes(data))

    def test_zlib_requires_complete_single_stream(self):
        data,_=gim_fixture();packed=zlib.compress(data)
        self.assertEqual(inflate_icon(packed),data)
        for changed in (packed[:-1],packed+b'x',packed+packed):
            with self.assertRaises(ValueError):inflate_icon(changed)

    def test_zlib_expansion_bound(self):
        import export_p3t_static as converter
        before=converter.MAX_IMAGE
        try:
            converter.MAX_IMAGE=128
            with self.assertRaises(ValueError):inflate_icon(zlib.compress(b'0'*129))
        finally:converter.MAX_IMAGE=before

    def test_remaining_budget_limits_inflation(self):
        packed=zlib.compress(b'rgba'*64)
        with self.assertRaises(ValueError):inflate_icon(packed,255)
        with self.assertRaises(ValueError):inflate_icon(packed,0)
        self.assertEqual(inflate_icon(packed,256),b'rgba'*64)

    def test_minimal_plain_p3t(self):
        nodes=parse_p3t(p3t_fixture())
        self.assertEqual(len(nodes),1);self.assertEqual(nodes[0]['tag'],'theme')

    def test_p3t_bounds_magic_and_terminator(self):
        source=p3t_fixture()
        cases=[b'XXXX'+source[4:],source[:-1]]
        changed=bytearray(source);struct.pack_into('>I',changed,8,48);cases.append(bytes(changed))
        changed=bytearray(source);changed[101]=120;cases.append(bytes(changed))
        for changed in cases:
            with self.assertRaises(ValueError):parse_p3t(changed)

    def test_exclusive_output_preserves_existing(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'item.png';put(p,b'original')
            with self.assertRaises(FileExistsError):put(p,b'replacement')
            self.assertEqual(p.read_bytes(),b'original')


if __name__=='__main__':unittest.main()
