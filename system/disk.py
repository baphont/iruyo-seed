"""Minimal GPT image, 512-byte sectors, three independent raw boot bundles."""
import hashlib, json, os, struct, uuid, zlib
from pathlib import Path

SECTOR=512
SLOT=8*1024*1024
SIZE=3*SLOT+2*1024*1024
NAMES=('SYSTEM','BACKUP','FACTORY')
MAGIC=b'SEEDOS02'
KIND=uuid.UUID('fab8cc84-2143-4527-8bd1-c98d8e25e419')
LAST=SIZE//SECTOR-1


def offset(name):
    return 1048576+NAMES.index(name)*SLOT


def sync(f):
    f.flush()
    os.fsync(f.fileno())


def table(f):
    entries=bytearray(128*128)
    unique=uuid.uuid4().bytes_le
    for i,n in enumerate(NAMES):
        start=offset(n)//SECTOR
        attrs=(1<<60) if n=='FACTORY' else 0
        struct.pack_into('<16s16sQQQ72s',entries,i*128,KIND.bytes_le,uuid.uuid4().bytes_le,
                         start,start+SLOT//SECTOR-1,attrs,n.encode('utf-16le'))
    mbr=bytearray(512)
    struct.pack_into('<B3sB3sII',mbr,446,0,b'\x00\x02\x00',0xee,b'\xff'*3,1,LAST)
    mbr[510:]=b'\x55\xaa'
    f.write(mbr)
    for index,other,sector in [(1,LAST,2),(LAST,1,LAST-32)]:
        block=bytearray(struct.pack('<8sIIIIQQQQ16sQIII',b'EFI PART',0x10000,92,0,0,index,other,
                                    34,LAST-33,unique,sector,128,128,zlib.crc32(entries)))
        struct.pack_into('<I',block,16,zlib.crc32(block))
        f.seek(sector*SECTOR);f.write(entries)
        f.seek(index*SECTOR);f.write(block)


def verify_gpt(f):
    f.seek(0,2)
    if f.tell()!=SIZE:raise ValueError('Wrong disk size')
    for index,sector in [(1,2),(LAST,LAST-32)]:
        f.seek(index*512)
        h=bytearray(f.read(92))
        crc=struct.unpack_from('<I',h,16)[0]
        h[16:20]=bytes(4)
        f.seek(sector*512);raw=f.read(16384)
        if h[:8]!=b'EFI PART' or zlib.crc32(h)!=crc or zlib.crc32(raw)!=struct.unpack_from('<I',h,88)[0]:
            raise ValueError('GPT checksum mismatch')
        for i,n in enumerate(NAMES):
            kind,_,start,end,attrs,name=struct.unpack_from('<16s16sQQQ72s',raw,i*128)
            if (kind!=KIND.bytes_le or start*512!=offset(n) or (end+1-start)*512!=SLOT or
                name.decode('utf-16le').rstrip('\0')!=n or (n=='FACTORY' and not attrs&(1<<60))):
                raise ValueError('GPT layout invalid')


def encode(kernel,runtime,tree):
    body=json.dumps(tree,ensure_ascii=False,sort_keys=True).encode()
    content=struct.pack('<III',len(kernel),len(runtime),len(body))+kernel+runtime+body
    if len(content)+512>SLOT:raise ValueError('Image over slot size')
    return struct.pack('<8sI32s',MAGIC,len(content),hashlib.sha256(content).digest()).ljust(512,b'\0')+content


def decode(blob):
    magic,size,saved=struct.unpack_from('<8sI32s',blob)
    payload=memoryview(blob)[512:]
    if magic!=MAGIC or len(payload)!=size or hashlib.sha256(payload).digest()!=saved:
        raise ValueError('Damaged system bundle')
    a,b,c=struct.unpack_from('<III',payload)
    if 12+a+b+c!=size:raise ValueError('Bad bundle length')
    return bytes(payload[12:12+a]),bytes(payload[12+a:12+a+b]),json.loads(bytes(payload[12+a+b:]))


def _put(f,name,blob):
    decode(blob)
    # Commit the header last. An interrupted write cannot appear to be a good copy.
    pos=offset(name)
    f.seek(pos);f.write(bytes(512));sync(f)
    f.write(memoryview(blob)[512:]);sync(f)
    f.seek(pos);f.write(blob[:512]);sync(f)


class Disk:
    def __init__(self,folder=None):
        self.path=Path(folder)/'seed.gpt' if folder else Path('/dev/vda')
        self.device=folder is None

    def create(self,kernel,runtime,tree):
        if self.device:raise ValueError('image creation only on build machine')
        blob=encode(kernel,runtime,tree)
        with self.path.open('xb') as f:
            f.truncate(SIZE);table(f)
            for n in reversed(NAMES):_put(f,n,blob)
        for n in NAMES:self.read(n)

    def read(self,name):
        with self.path.open('rb') as f:
            verify_gpt(f)
            f.seek(offset(name))
            header=f.read(512)
            size=struct.unpack_from('<I',header,8)[0]
            if size>SLOT-512:raise ValueError('Size invalid')
            blob=header+f.read(size)
        decode(blob)
        return blob

    def write(self,name,blob):
        if name not in ('SYSTEM','BACKUP'):raise ValueError('Factory is read-only')
        with self.path.open('r+b') as f:
            verify_gpt(f);_put(f,name,blob)
        if self.read(name)!=blob:raise ValueError('Readback failed')

    def install(self,blob):
        decode(blob)
        old=self.read('SYSTEM')
        if old==blob:raise ValueError('Already active')
        self.write('BACKUP',old)
        self.write('SYSTEM',blob)

    def restore(self,name):
        if name not in ('BACKUP','FACTORY'):raise ValueError('Choose BACKUP or FACTORY')
        self.write('SYSTEM',self.read(name))
