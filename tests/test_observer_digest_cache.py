import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from labenv.observer_digest_cache import DigestCache


class ObserverDigestTests(unittest.TestCase):
    def test_same_length_edit_with_restored_mtime_cannot_reuse_prior_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'evidence';p.write_bytes(b'valid science');cache=DigestCache()
            before=p.stat();old=cache.sha256(p);self.assertEqual(old,cache.sha256(p));self.assertEqual(cache.metrics()['reads'],1)
            p.write_bytes(b'false science');os.utime(p,ns=(before.st_atime_ns,before.st_mtime_ns))
            self.assertNotEqual(old,cache.sha256(p));self.assertEqual(cache.sha256(p),hashlib.sha256(b'false science').hexdigest())

    def test_atomic_replacement_symlink_retarget_and_deletion_are_rechecked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'evidence';q=root/'replacement';link=root/'link';p.write_bytes(b'first');q.write_bytes(b'other');link.symlink_to(p);cache=DigestCache()
            old=cache.sha256(p);self.assertEqual(old,cache.sha256(link));stamp=p.stat()
            os.utime(q,ns=(stamp.st_atime_ns,stamp.st_mtime_ns));q.replace(p)
            self.assertNotEqual(old,cache.sha256(p));self.assertEqual(cache.sha256(p),cache.sha256(link))
            q.write_bytes(b'third');link.unlink();link.symlink_to(q);self.assertEqual(cache.sha256(link),hashlib.sha256(b'third').hexdigest())
            p.unlink()
            with self.assertRaises(FileNotFoundError):cache.sha256(p)

    def test_mutation_during_read_is_retried_and_never_cached_as_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'evidence';p.write_bytes(b'before');cache=DigestCache();original=Path.read_bytes;calls=[]
            def racing_read(path):
                if path!=p:return original(path)
                raw=original(path);calls.append(path)
                if len(calls)==1:path.write_bytes(b'after!')
                return raw
            with patch.object(Path,'read_bytes',racing_read):result=cache.sha256(p)
            self.assertEqual(len(calls),2);self.assertEqual(result,hashlib.sha256(b'after!').hexdigest());self.assertEqual(result,cache.sha256(p))


if __name__=='__main__':unittest.main()
