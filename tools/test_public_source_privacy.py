#!/usr/bin/env python3
"""Synthetic-only tests: no real confidential data or held media bytes."""
import gzip
import hashlib
import json
import struct
import unittest
from unittest.mock import patch
import check_public_source_privacy as guard

class PrivacyGuardTests(unittest.TestCase):
    def codes(self,path,data,docs=None,artifact=False):
        if isinstance(data,str):data=data.encode()
        return {f.code for f in guard.inspect_blob(path,data,docs or {},artifact=artifact)}

    def test_held_id_and_digest(self):
        for p in ('assets/photos/commercial-30-480.webp','assets/alias/commercial-30-copy.webp'):
            self.assertIn('held-media-reimport',self.codes(p,b'synthetic'))
        data=b'not an actual image'
        with patch.object(guard,'HELD_DIGESTS',{hashlib.sha256(data).hexdigest()}):
            self.assertIn('held-media-reimport',self.codes('assets/renamed.webp',data))
        self.assertEqual(len(guard.HELD_DIGESTS),3)

    def test_private_paths(self):
        for p in ('data/inbox.eml','old/backup/archive.json','data/contacts.sqlite','keys/demo.pem','.env.local'):
            self.assertIn('private-or-backup-file',self.codes(p,b'dummy'))
        self.assertIn('source-directory-in-artifact',self.codes('tools/demo.py','print(1)',artifact=True))
        self.assertEqual(set(),self.codes('.gitignore','node_modules/'))

    def test_public_doc_exact_exception(self):
        p='assets/public-demo.pdf';data=b'%PDF-1.4 synthetic document'
        self.assertIn('unapproved-document-import',self.codes(p,data))
        d={p:{'sha256':hashlib.sha256(data).hexdigest(),'sourceUrl':'https://example.invalid/demo.pdf'}}
        self.assertEqual(set(),self.codes(p,data,d))
        self.assertIn('unapproved-document-import',self.codes(p,data+b'changed',d))

    def test_public_business_contact_not_private_client_record(self):
        self.assertEqual(set(),self.codes('contact.json',json.dumps({'email':'info@example.invalid','telephone':'+0 000 000','company':'Example'})))
        self.assertIn('private-record-field',self.codes('records.json',json.dumps({'customerEmail':'synthetic@example.invalid'})))

    def test_secret_and_mail(self):
        token='gh'+'p_'+'aB1cD2eF3gH4iJ5kL6mN7pQ8rS9tU0vW'
        self.assertIn('github-token',self.codes('demo.txt',token))
        raw='\n'.join(['Fr'+'om: x@example.invalid','T'+'o: y@example.invalid','Sub'+'ject: dummy'])
        self.assertIn('raw-mail-headers',self.codes('demo.txt',raw))
        self.assertIn('private-share-url',self.codes('demo.txt','https://'+'drive.google.com/folders/'+'examplefictional1234'))
        self.assertNotIn(token,repr(guard.inspect_blob('demo.txt',token.encode(),{})))

    def test_known_compressed_json_and_unknown_archive(self):
        payload=gzip.compress(b'{"public":"example"}')
        self.assertEqual(set(),self.codes('content/full-reference-hu.json.gz',payload))
        self.assertIn('unapproved-compressed-import',self.codes('data/example.json.gz',payload))
        self.assertIn('source-directory-in-artifact',self.codes('content/full-reference-hu.json.gz',payload,artifact=True))
        bad=gzip.compress(json.dumps({'clientEmail':'fake@example.invalid'}).encode())
        self.assertIn('private-record-field',self.codes('content/full-reference-hu.json.gz',bad))

    def test_metadata(self):
        def webp(xmp):
            chunk=b'XMP '+struct.pack('<I',len(xmp))+xmp+(b'\0' if len(xmp)%2 else b'')
            return b'RIFF'+struct.pack('<I',len(chunk)+4)+b'WEBP'+chunk
        self.assertEqual(set(),self.codes('assets/public.webp',webp(b'<credit>Example</credit>')))
        self.assertIn('sensitive-image-metadata',self.codes('assets/dummy.webp',webp(b'<GPSLatitude>dummy</GPSLatitude>')))

    def test_redact_path(self):
        self.assertNotIn('fake@example.invalid',guard.safe_path('data/fake@example.invalid.txt'))
        self.assertNotIn('client-name',guard.safe_private_path('data/client-name.eml'))
        self.assertIn('unknown-file-type',self.codes('unknown.xyz',b'example'))

if __name__=='__main__':unittest.main()
