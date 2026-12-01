"""Lossless, independently checked durable JSON frames with a pinned dictionary.

Each record is one complete zlib stream, length/CRC checked and fsynced before
in-memory visibility. The immutable shared dictionary is identified by SHA256.
A partial final frame is reported. Detected complete-frame corruption fails;
a damaged length prefix may look like truncation and requires inspection.
"""
import copy,hashlib,json,os,struct,threading,zlib
from pathlib import Path
from .evidence import DurableRecords,encode
MAGIC=b'GPRZ1\x00'
HEADER_SIZE=len(MAGIC)+32
FRAME=struct.Struct('>III')
MAX_RAW=8*1024*1024

class DictionaryDurableRecords(DurableRecords):
    def __init__(self,path,dictionary,records=()):
        list.__init__(self);self.path=Path(path);self.dictionary=bytes(dictionary)
        if not 1<=len(self.dictionary)<=32768:raise ValueError('dictionary must contain1..32768bytes')
        self.stream=self.path.open('xb');self.lock=threading.Lock();self.poisoned=False
        try:
            self.stream.write(MAGIC+hashlib.sha256(self.dictionary).digest());self.stream.flush();os.fsync(self.stream.fileno())
            for record in records:self.append(record)
        except BaseException:
            self.poisoned=True;self.stream.close();raise
    def append(self,record):
        snapshot=copy.deepcopy(record);raw=encode(snapshot).encode('utf-8')
        if len(raw)>MAX_RAW:raise ValueError('evidence record exceeds8MiB bound')
        compressor=zlib.compressobj(level=6,wbits=zlib.MAX_WBITS,zdict=self.dictionary)
        compressed=compressor.compress(raw)+compressor.flush()
        frame=FRAME.pack(len(compressed),len(raw),zlib.crc32(raw))+compressed
        with self.lock:
            if self.poisoned:raise RuntimeError('uncertain evidence write; retain file and inspect before further use')
            try:self.stream.write(frame);self.stream.flush();os.fsync(self.stream.fileno())
            except BaseException:
                self.poisoned=True;raise
            list.append(self,snapshot)


def recover_dictionary(path,dictionary):
    dictionary=bytes(dictionary);expected=MAGIC+hashlib.sha256(dictionary).digest();records=[];complete=0
    with Path(path).open('rb') as stream:
        header=stream.read(HEADER_SIZE)
        if len(header)<HEADER_SIZE:
            if header!=expected[:len(header)]:raise ValueError('invalid dictionary-frame header')
            return {'records':[],'complete_frames':0,'complete_bytes':0,'truncated_tail_bytes':len(header),'status':'requires_inspection'}
        if header!=expected:raise ValueError('dictionary identity/header mismatch')
        complete=HEADER_SIZE
        while True:
            prefix=stream.read(FRAME.size)
            if not prefix:break
            if len(prefix)<FRAME.size:break
            length,raw_length,checksum=FRAME.unpack(prefix)
            if length>MAX_RAW+65536 or not 1<=raw_length<=MAX_RAW:raise ValueError('invalid bounded frame length')
            payload=stream.read(length)
            if len(payload)<length:break
            try:
                inflater=zlib.decompressobj(wbits=zlib.MAX_WBITS,zdict=dictionary);raw=inflater.decompress(payload,MAX_RAW+1)
                if not inflater.eof or inflater.unused_data or inflater.unconsumed_tail:raise ValueError('incomplete/extra compressed frame')
            except zlib.error as error:raise ValueError('corrupt complete evidence frame') from error
            if len(raw)!=raw_length or zlib.crc32(raw)!=checksum:raise ValueError('evidence frame length/checksum mismatch')
            if not raw.endswith(b'\n') or len(raw.splitlines())!=1:raise ValueError('frame must contain one JSON line')
            records.append(json.loads(raw));complete+=FRAME.size+length
        size=stream.seek(0,2)
    tail=size-complete
    return {'records':records,'complete_frames':len(records),'complete_bytes':complete,'truncated_tail_bytes':tail,'status':'requires_inspection' if tail else 'complete_records_only'}
