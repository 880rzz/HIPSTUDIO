"""Exact owner-brand social preview asset contract, not photographic evidence.

Original abstract profile/lens/audio line-art composition in HIPStudio's existing
wordmark and palette, localized in HU/EN/DE. No customer imagery, stock or external
runtime. JPEGs checked against the approved generated master bytes.
"""
from pathlib import Path
import hashlib,struct

DIGESTS={
    'hu':'e5fc9720ad84b4e9c9cde1faa0d57e404f2df16ca28a7db1b7b57d22c99b81b3',
    'en':'03f4d21b87472cd6ef696951e02a4e45417b5bb9481b29741eb36837bd3bf8f6',
    'de':'80f2ba93663929a99611326635c955e3459f3ca14c53db0eaeff6ca2d97300c8',
}

def dimensions(data):
    assert data[:2]==b'\xff\xd8' and data[-2:]==b'\xff\xd9','not a complete JPEG'
    i=2
    while i<len(data):
        assert data[i]==255
        while data[i]==255:i+=1
        marker=data[i];i+=1
        size=int.from_bytes(data[i:i+2],'big')
        if marker in (0xc0,0xc1,0xc2,0xc3):
            assert data[i+2]==8
            height,width=struct.unpack('>HH',data[i+3:i+7])
            return width,height
        assert size>=2 and i+size<=len(data) and marker!=0xda
        i+=size
    raise AssertionError('No JPEG size marker')

def verify_asset(root,lang):
    name=f'assets/focus-home-illustrations/social-20261230-{lang}.jpg'
    data=(Path(root)/name).read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    assert digest==DIGESTS[lang] and dimensions(data)==(1200,630)
    assert len(data)<100000
    return name,digest
