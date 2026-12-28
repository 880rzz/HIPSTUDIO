#!/usr/bin/env python3
"""Fail-closed, redacted high-confidence privacy lint for source/artifact.

Not a legal clearance or proof every possible confidential item is detected.
Run before publishing any commit; public CI cannot undo an already public push.
Only standard-library inspection; no network, no credential validation, no
matched values or source text in output.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import gzip
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import struct
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / 'content/public-source-privacy-policy.json'
MAX_FILE = 64 * 1024 * 1024
MAX_GZIP = 32 * 1024 * 1024
# SHA-256 of the three exact legacy web variants from the explicitly held
# commercial-30 manifest record; digest only, no original or derivative bytes.
HELD_DIGESTS = frozenset({
    'bd73c70808afd43efb8740515a4038b8b2dbccb3520beeed687f84df4475c3e1',
    'dcb0aac75e05b7645503b17792751a98bcb81ce2582407c3e7c8c0685e218dfa',
    '0097ad1fca040b89680c01e78e26e46c984b2e90eeb4ca26d6d4f9ea76ffaa90',
})
HELD_ID = re.compile(r'(?i)(?:^|[/_.-])commercial-30(?=$|[/_.-])')
KNOWN_GZIP = frozenset({
    'content/full-reference-de.json.gz','content/full-reference-en.json.gz',
    'content/full-reference-hu.json.gz','content/partner-reference-index.json.gz',
})
TEXT_EXT = frozenset({
    '.py','.js','.mjs','.cjs','.ts','.tsx','.html','.css','.md','.txt','.json',
    '.jsonl','.yml','.yaml','.xml','.svg','.ini','.cfg','.toml','.gs','.sh',
    '.example','.gitignore','.gitattributes','.htaccess','.webmanifest',
})
IMAGE_EXT = frozenset({'.webp','.jpg','.jpeg','.png','.gif','.ico'})
BINARY_EXT = IMAGE_EXT | frozenset({'.woff','.woff2','.mp4','.webm','.mp3','.wav','.ogg'})
PUBLIC_DOC_EXT = frozenset({'.pdf','.docx','.xlsx','.xls','.csv','.tsv','.vcf','.ics'})
FORBIDDEN_EXT = frozenset({
    '.eml','.mbox','.pst','.ost','.msg','.db','.sqlite','.sqlite3','.dump','.sql',
    '.bak','.backup','.old','.log','.p12','.pfx','.pem','.key','.jks','.keystore',
    '.zip','.rar','.7z','.tar','.tgz','.bz2','.xz',
})
PRIVATE_SEGMENTS = frozenset({
    'private','private-build','private-review','mailbox','mail-export','inbox-export',
    'gmail-export','crm-export','customer-export','client-export','backup','backups',
    'secrets','credentials','raw-inbox','private-evidence',
})
ARTIFACT_SOURCE_DIRS = frozenset({'.git','.github','tools','audit','apps-script','workers','content','ops','private-build','node_modules'})
SAFE_EXTENSIONLESS = frozenset({'CNAME','.nojekyll','LICENSE','COPYING','README','.gitignore','.gitattributes','.htaccess'})
SHA256 = re.compile(r'^[a-f0-9]{64}$')
EMAIL_RE = re.compile(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b')
# Narrow provider secret shapes. Construct synthetic test tokens at runtime.
SECRET_RULES = {
    'private-key': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----'),
    'aws-access-key': re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    'github-token': re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,255}|github_pat_[A-Za-z0-9_]{40,255})\b'),
    'google-api-key': re.compile(r'\bAIza[A-Za-z0-9_-]{35}\b'),
    'google-oauth-token': re.compile(r'\bya29\.[A-Za-z0-9_.-]{25,}\b'),
    'slack-token': re.compile(r'\bxox[baprs]-[A-Za-z0-9-]{15,}\b'),
    'stripe-secret-key': re.compile(r'\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}\b'),
    'openai-key': re.compile(r'\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{35,}\b'),
    'jwt': re.compile(r'\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{15,}\b'),
    'credential-uri': re.compile(r'(?i)\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp|ftp|sftp)://[^\s:@/]+:[^\s@/]{4,}@[\w.-]+'),
    'bearer-literal': re.compile(r'(?i)\bBearer\s+[A-Za-z0-9._~+/-]{25,}'),
}
SECRET_ASSIGNMENT = re.compile(
    r'''(?ix)(?:["']?(?:password|passwd|secret|client_secret|api[_-]?key|access[_-]?token|refresh[_-]?token|auth[_-]?token|private[_-]?key|signing[_-]?key|turnstile[_-]?secret|webhook[_-]?secret|smtp[_-]?password)["']?\s*[:=]\s*["'])([^"'\r\n]{20,250})(?=["'])'''
)
MAIL_HEADER = re.compile(r'(?im)^\s*(From|To|Cc|Bcc|Subject|Message-ID|Reply-To|X-Gmail-Labels):\s+\S')
PRIVATE_URL = re.compile(r'(?i)https?://(?:mail\.google\.com/mail|outlook\.(?:live|office)\.com/mail)/[^\s"<>]+')
DRIVE_URL = re.compile(r'https?://(?:drive\.google\.com|docs\.google\.com)/(?:drive/)?(?:file/d/|folders/|document/d/|spreadsheets/d/|presentation/d/|open\?id=)[A-Za-z0-9_-]{10,}',re.I)
SIGNED_URL = re.compile(r'(?i)https?://[^\s"<>]{1,500}[?&](?:access_token|auth_token|X-Amz-Signature|signature|sig|SAS)=[A-Za-z0-9%_-]{12,}')
# Actual records, not field definitions, variable names or public business contact metadata.
PRIVATE_FIELDS = frozenset({
    'gmailmessageid','gmailthreadid','gmailid','mailboxexport','inboxexport','crmexport',
    'emailbody','mailbody','privateemailbody','privatecorrespondence','rawmail',
    'privateemail','personalemail','privatephone','personalphone','privateaddress',
    'clientemail','customeremail','customerphone','clientphone','clientaddress','customeraddress',
    'recipientlist','bccaddresses','privateattachmentid','gmailattachmentid',
    'drivefileid','drivefolderid','privatefileid','passportnumber','socialsecuritynumber',
    'medicalrecord','healthinsurancenumber','bankaccountnumber','creditcardnumber',
})
SENSITIVE_XMP = re.compile(rb'(?i)\b(?:GPSLatitude|GPSLongitude|GPSAltitude|CreatorContactInfo|CiEmailWork|CiTelWork|CameraOwnerName|BodySerialNumber|LensSerialNumber)\b')
SENSITIVE_EXIF = {0x8825,0xa430,0xa431,0xa435}  # GPS pointer, owner/serial/lens serial


@dataclass(frozen=True)
class Finding:
    code: str
    path: str
    line: int = 0


def safe_path(path: str) -> str:
    """Never emit an email or credential-like opaque string from a filename."""
    s=EMAIL_RE.sub('<redacted-email>',path)
    return re.sub(r'(?<![a-zA-Z0-9])[A-Za-z0-9_-]{32,}(?![a-zA-Z0-9])','<redacted-id>',s)


def safe_private_path(path: str) -> str:
    # Private filenames may themselves contain client data; expose only type.
    suffix=PurePosixPath(path).suffix.lower()
    return '<redacted-private-path>' + (suffix if re.fullmatch(r'\.[a-z0-9]{1,10}',suffix) else '')


def fail(code,path,line=0,private=False):
    return Finding(code,safe_private_path(path) if private else safe_path(path),line)


def read_policy(path=POLICY_PATH):
    d=json.loads(path.read_text(encoding='utf-8'))
    if d.get('version')!='hipstudio-public-source-privacy-v1' or set(d.get('knownPublicGzipJson',[]))!=KNOWN_GZIP:
        raise ValueError('invalid privacy policy structure')
    docs={}
    for e in d.get('approvedPublicDocuments',[]):
        if not isinstance(e,dict) or set(e)!={'path','sha256','sourceUrl','basis','reviewedPublicSource'}:
            raise ValueError('invalid exact public document exception')
        p=e['path']; u=urlsplit(e['sourceUrl'])
        if (not isinstance(p,str) or not valid_relative(p) or PurePosixPath(p).suffix.lower() not in PUBLIC_DOC_EXT
            or p in docs or not SHA256.fullmatch(e['sha256']) or u.scheme!='https' or not u.hostname
            or PRIVATE_URL.search(e['sourceUrl']) or SIGNED_URL.search(e['sourceUrl'])
            or e['reviewedPublicSource'] is not True or not isinstance(e['basis'],str) or not e['basis'].strip()):
            raise ValueError('invalid exact public document exception')
        docs[p]=e
    return docs


def valid_relative(path):
    p=PurePosixPath(path)
    return not p.is_absolute() and '\\' not in path and all(x not in ('','..','.') for x in p.parts)


def private_path(path):
    p=PurePosixPath(path);parts={x.lower() for x in p.parts};name=p.name.lower()
    return (bool(parts&PRIVATE_SEGMENTS) or name in ('.git-credentials','.netrc','id_rsa','id_ed25519','credentials.json')
            or name.startswith('.env') and name!='.env.example'
            or bool(re.fullmatch(r'client[_-]?secret.*\.json',name))
            or p.suffix.lower() in FORBIDDEN_EXT)


def line_at(text,offset):
    return text.count('\n',0,offset)+1


def entropy(v):
    return -sum((v.count(c)/len(v))*math.log2(v.count(c)/len(v)) for c in set(v)) if v else 0


def walk_records(value,path,findings):
    if isinstance(value,dict):
        for k,v in value.items():
            key=re.sub(r'[^a-z0-9]','',k.lower())
            # Schema definitions can use field names; actual nonempty scalar/list/dict records are denied.
            if key in PRIVATE_FIELDS and isinstance(v,(str,list,dict)) and bool(v):
                if not (isinstance(v,dict) and set(v)<= {'type','description','title','format','pattern','required','properties','items','default','enum'}):
                    findings.append(fail('private-record-field',path))
            walk_records(v,path,findings)
    elif isinstance(value,list):
        for v in value:walk_records(v,path,findings)


def inspect_text(text,path,docs,structured=False):
    out=[]
    for code,rx in SECRET_RULES.items():
        for m in rx.finditer(text):out.append(fail(code,path,line_at(text,m.start())))
    for m in SECRET_ASSIGNMENT.finditer(text):
        v=m.group(1)
        if entropy(v)>=3.4:
            out.append(fail('secret-literal',path,line_at(text,m.start())))
    headers={m.group(1).lower() for m in MAIL_HEADER.finditer(text)}
    if 'message-id' in headers or 'x-gmail-labels' in headers or {'from','to','subject'}<=headers:
        out.append(fail('raw-mail-headers',path))
    for code,rx in [('private-mail-url',PRIVATE_URL),('signed-access-url',SIGNED_URL),('private-share-url',DRIVE_URL)]:
        for m in rx.finditer(text):
            # A public sharing-link exception must match a reviewed exact document source.
            if code=='private-share-url' and any(e['sourceUrl']==m.group() for e in docs.values()):continue
            out.append(fail(code,path,line_at(text,m.start())))
    if structured:
        try: d=json.loads(text)
        except (ValueError,TypeError):return out+[fail('unparseable-structured-data',path)]
        walk_records(d,path,out)
    return out


def tiff_has_sensitive(data):
    """Bounded TIFF IFD inspection (EXIF metadata only, never pixels/values)."""
    try:
        if data.startswith(b'Exif\x00\x00'):data=data[6:]
        if len(data)<8 or data[:2] not in (b'II',b'MM'):return False
        end='<' if data[:2]==b'II' else '>'
        u16=lambda at:struct.unpack_from(end+'H',data,at)[0]
        u32=lambda at:struct.unpack_from(end+'I',data,at)[0]
        if u16(2)!=42:return False
        todo=[u32(4)];seen=set()
        while todo and len(seen)<20:
            off=todo.pop()
            if off in seen or off<8 or off+2>len(data):continue
            seen.add(off);n=u16(off)
            if n>4096 or off+2+12*n+4>len(data):continue
            for i in range(n):
                e=off+2+12*i;tag=u16(e)
                if tag in SENSITIVE_EXIF and u32(e+4)>0:return True
                if tag in (0x8769,0xa005):todo.append(u32(e+8))
            nxt=u32(off+2+12*n)
            if nxt:todo.append(nxt)
        return False
    except (ValueError,struct.error,OverflowError):return False


def image_metadata_sensitive(data,suffix):
    """Detect high-confidence GPS/serial/contact markers in recognized metadata."""
    if suffix=='.webp' and data.startswith(b'RIFF') and data[8:12]==b'WEBP':
        i=12
        while i+8<=len(data):
            tag=data[i:i+4];n=int.from_bytes(data[i+4:i+8],'little');i+=8
            if n>len(data)-i:break
            chunk=data[i:i+n]
            if tag==b'EXIF' and tiff_has_sensitive(chunk):return True
            if tag==b'XMP ' and SENSITIVE_XMP.search(chunk):return True
            i+=n+(n&1)
    if suffix in ('.jpg','.jpeg') and data.startswith(b'\xff\xd8'):
        i=2
        while i+4<=len(data) and data[i]==255:
            marker=data[i+1];i+=2
            if marker in (0xda,0xd9):break
            if marker==0xff: i-=1;continue
            if marker in (0x01,*range(0xd0,0xd8)):continue
            n=int.from_bytes(data[i:i+2],'big')
            if n<2 or i+n>len(data):break
            chunk=data[i+2:i+n]
            if marker==0xe1 and (tiff_has_sensitive(chunk) or SENSITIVE_XMP.search(chunk)):return True
            i+=n
    if suffix=='.png' and data.startswith(b'\x89PNG\r\n\x1a\n'):
        i=8
        while i+12<=len(data):
            n=int.from_bytes(data[i:i+4],'big');tag=data[i+4:i+8];i+=8
            if n>len(data)-i-4:break
            chunk=data[i:i+n]
            if tag==b'eXIf' and tiff_has_sensitive(chunk):return True
            if tag in (b'iTXt',b'tEXt') and SENSITIVE_XMP.search(chunk):return True
            i+=n+4
    return False


def inspect_blob(path,raw,docs,*,artifact=False):
    findings=[]
    if not valid_relative(path):return [fail('unsafe-path',path,private=True)]
    p=PurePosixPath(path);suffix=p.suffix.lower();name=p.name
    if artifact and p.parts[0].lower() in ARTIFACT_SOURCE_DIRS:return [fail('source-directory-in-artifact',path,private=True)]
    if private_path(path):return [fail('private-or-backup-file',path,private=True)]
    if HELD_ID.search(path) or hashlib.sha256(raw).hexdigest() in HELD_DIGESTS:
        return [fail('held-media-reimport',path)]
    if len(raw)>MAX_FILE:return [fail('file-size-limit',path)]
    if suffix in PUBLIC_DOC_EXT:
        e=docs.get(path)
        # Exact filename and bytes with reviewed public-source URL; no blanket exception.
        if not e or hashlib.sha256(raw).hexdigest()!=e['sha256']:
            return [fail('unapproved-document-import',path,private=True)]
        # Text public documents remain scanned; do not extract arbitrary private PDFs/Office containers.
        if suffix in ('.csv','.tsv','.vcf','.ics'):
            try:return inspect_text(raw.decode('utf-8'),path,docs)
            except UnicodeDecodeError:return [fail('unparseable-text',path)]
        return []
    if suffix=='.gz':
        if artifact or path not in KNOWN_GZIP:return [fail('unapproved-compressed-import',path,private=True)]
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:payload=gz.read(MAX_GZIP+1)
            if len(payload)>MAX_GZIP:return [fail('compressed-size-limit',path)]
            return inspect_text(payload.decode('utf-8'),path,docs,structured=True)
        except (OSError,ValueError,EOFError,UnicodeDecodeError):return [fail('unparseable-compressed-data',path)]
    if suffix in IMAGE_EXT:
        return [fail('sensitive-image-metadata',path)] if image_metadata_sensitive(raw,suffix) else []
    if suffix in BINARY_EXT:return []
    if suffix in TEXT_EXT or name in SAFE_EXTENSIONLESS or name=='.env.example':
        try:return inspect_text(raw.decode('utf-8'),path,docs,structured=suffix=='.json')
        except UnicodeDecodeError:return [fail('unparseable-text',path)]
    return [fail('unknown-file-type',path,private=True)]


def git_tree(ref):
    # Scan immutable Git bytes; no working-tree or untracked file assumptions.
    root=subprocess.check_output(['git','rev-parse','--show-toplevel'],cwd=ROOT,text=True).strip()
    rows=subprocess.check_output(['git','ls-tree','-r','-z',ref],cwd=root).split(b'\x00')
    proc=subprocess.Popen(['git','cat-file','--batch'],cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for entry in rows:
            if not entry:continue
            meta,p=entry.decode('utf-8','surrogateescape').split('\t',1)
            mode,typ,sha=meta.split()
            if typ!='blob' or mode=='120000':
                yield p,None,'symlink-or-nonblob';continue
            proc.stdin.write((sha+'\n').encode());proc.stdin.flush()
            h=proc.stdout.readline().decode().strip().split()
            if len(h)!=3 or h[1]!='blob':yield p,None,'missing-git-blob';continue
            n=int(h[2])
            if n>MAX_FILE:
                # Drain the oversized response without retaining it.
                left=n
                while left:
                    b=proc.stdout.read(min(left,65536))
                    if not b:break
                    left-=len(b)
                proc.stdout.read(1);yield p,None,'file-size-limit';continue
            data=proc.stdout.read(n);proc.stdout.read(1)
            yield p,data,None if len(data)==n else 'incomplete-git-blob'
    finally:
        proc.stdin.close();proc.wait()


def working_tree():
    rows=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).split(b'\x00')
    for raw in rows:
        if not raw:continue
        p=raw.decode('utf-8','surrogateescape');f=ROOT/p
        if not f.exists() or f.is_symlink() or not f.is_file():yield p,None,'missing-or-symlink';continue
        if f.stat().st_size>MAX_FILE:yield p,None,'file-size-limit';continue
        yield p,f.read_bytes(),None


def artifact_tree(root):
    if root.is_symlink():raise ValueError('artifact root symlink')
    root=root.resolve()
    if not root.is_dir():raise ValueError('artifact directory missing')
    for f in sorted(root.rglob('*')):
        p=f.relative_to(root).as_posix()
        if f.is_symlink():yield p,None,'artifact-symlink'
        elif f.is_file():
            if f.stat().st_size>MAX_FILE:yield p,None,'file-size-limit'
            else:yield p,f.read_bytes(),None
        elif not f.is_dir():yield p,None,'unsupported-artifact-entry'


def scan(entries,docs,*,artifact=False):
    findings=[];count=0
    for p,data,error in entries:
        count+=1
        if error:findings.append(fail(error,p,private=True))
        else:findings.extend(inspect_blob(p,data,docs,artifact=artifact))
    return count,findings


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--source',action='store_true',help='scan immutable Git HEAD (or --git-ref)')
    modes.add_argument('--working-tree',action='store_true',help='scan currently tracked/staged working-tree files')
    modes.add_argument('--artifact',type=Path,help='scan actual built artifact recursively')
    parser.add_argument('--git-ref',default='HEAD',help='exact commit/ref for --source')
    args=parser.parse_args()
    try:
        docs=read_policy()
        entries=git_tree(args.git_ref) if args.source else working_tree() if args.working_tree else artifact_tree(args.artifact)
        count,findings=scan(entries,docs,artifact=bool(args.artifact))
    except Exception:
        print('PRIVACY GUARD FAIL: inspection or policy error (details withheld to avoid data exposure)',file=sys.stderr)
        return 2
    if findings:
        for r in sorted(set(findings),key=lambda x:(x.path,x.code,x.line))[:200]:
            print(f'PRIVACY BLOCK {r.code}: {r.path}'+(f':{r.line}' if r.line else ''),file=sys.stderr)
        print(f'PRIVACY GUARD FAIL: {len(findings)} finding(s), {count} files inspected; matched values suppressed.',file=sys.stderr)
        return 1
    print(f'PRIVACY GUARD PASS: {count} files inspected; no targeted high-confidence findings.')
    return 0


if __name__=='__main__':sys.exit(main())
