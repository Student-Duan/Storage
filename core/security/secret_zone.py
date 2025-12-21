import base64
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Optional, Tuple

from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


# 64MB 分片用于大文件
LARGE_FILE_THRESHOLD = 1 * 1024 * 1024 * 1024
DEFAULT_CHUNK_SIZE = 8 * 1024 * 1024
LARGE_CHUNK_SIZE = 64 * 1024 * 1024
PBKDF2_ITERATIONS = 200_000


@dataclass
class EncryptResult:
    source: Path
    output: Path
    kept_original: bool
    recovery_key: str


class SecretZoneCrypto:
    """提供 AES-256-GCM 文件级加解密能力"""

    def __init__(self, password: str):
        if not password:
            raise ValueError("密码不能为空")
        self.password = password

    def _derive_key(self, salt: bytes) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=PBKDF2_ITERATIONS,
            backend=default_backend(),
        )
        return kdf.derive(self.password.encode("utf-8"))

    def encrypt_file(
        self,
        src: Path,
        *,
        keep_original: bool = True,
        recycle_dir: Optional[Path] = None,
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> EncryptResult:
        if not src.exists() or not src.is_file():
            raise FileNotFoundError(f"源文件不存在: {src}")

        size = src.stat().st_size
        chunk_size = LARGE_CHUNK_SIZE if size >= LARGE_FILE_THRESHOLD else DEFAULT_CHUNK_SIZE

        salt = os.urandom(16)
        iv = os.urandom(12)
        key = self._derive_key(salt)
        cipher = Cipher(algorithms.AES(key), modes.GCM(iv), backend=default_backend())
        encryptor = cipher.encryptor()

        dest = src.with_suffix(src.suffix + ".sec")
        header = {
            "version": 1,
            "alg": "AES-256-GCM",
            "salt": base64.b64encode(salt).decode("utf-8"),
            "iv": base64.b64encode(iv).decode("utf-8"),
            "orig_name": src.name,
            "chunk_size": chunk_size,
        }
        header_bytes = json.dumps(header).encode("utf-8")

        with open(src, "rb") as fin, open(dest, "wb") as fout:
            fout.write(len(header_bytes).to_bytes(4, byteorder="big"))
            fout.write(header_bytes)
            while True:
                chunk = fin.read(chunk_size)
                if not chunk:
                    break
                data = encryptor.update(chunk)
                if data:
                    fout.write(data)
                if progress_cb:
                    progress_cb(f"加密中 {fin.tell() / max(size, 1) * 100:.2f}%")
            fout.write(encryptor.finalize())
            fout.write(encryptor.tag)

        recovery_key = base64.b64encode(salt + iv).decode("utf-8")
        if not keep_original:
            if recycle_dir:
                recycle_dir.mkdir(parents=True, exist_ok=True)
                target = recycle_dir / src.name
                src.rename(target)
            else:
                src.unlink(missing_ok=True)

        return EncryptResult(source=src, output=dest, kept_original=keep_original, recovery_key=recovery_key)

    def decrypt_file(
        self,
        encrypted: Path,
        *,
        output_dir: Optional[Path] = None,
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> Path:
        if not encrypted.exists() or not encrypted.is_file():
            raise FileNotFoundError(f"加密文件不存在: {encrypted}")

        total_size = encrypted.stat().st_size
        with open(encrypted, "rb") as fin:
            header_len = int.from_bytes(fin.read(4), byteorder="big")
            header = json.loads(fin.read(header_len))
            salt = base64.b64decode(header["salt"])
            iv = base64.b64decode(header["iv"])
            chunk_size = int(header.get("chunk_size", DEFAULT_CHUNK_SIZE))
            orig_name = header.get("orig_name") or encrypted.stem
            cipher = Cipher(
                algorithms.AES(self._derive_key(salt)),
                modes.GCM(iv),
                backend=default_backend(),
            )
            decryptor = cipher.decryptor()

            remaining = total_size - 4 - header_len - 16  # 16字节TAG
            if remaining < 0:
                raise ValueError("加密文件格式损坏")
            dest_dir = output_dir or encrypted.parent
            dest_dir.mkdir(parents=True, exist_ok=True)
            output = dest_dir / orig_name

            with open(output, "wb") as fout:
                processed = 0
                while remaining > 0:
                    to_read = min(chunk_size, remaining)
                    chunk = fin.read(to_read)
                    processed += len(chunk)
                    remaining -= len(chunk)
                    data = decryptor.update(chunk)
                    if data:
                        fout.write(data)
                    if progress_cb and total_size:
                        progress_cb(f"解密中 {processed / total_size * 100:.2f}%")
                tag = fin.read(16)
                decryptor.finalize_with_tag(tag)

        return output


def validate_password_strength(password: str) -> Tuple[bool, str]:
    if len(password) < 8:
        return False, "密码长度需至少8位"
    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(not c.isalnum() for c in password)
    if not (has_upper and has_lower and has_digit and has_special):
        return False, "需包含大小写、数字和特殊字符"
    return True, "OK"


def read_recovery_key(key: str) -> Tuple[bytes, bytes]:
    raw = base64.b64decode(key.encode("utf-8"))
    if len(raw) < 28:
        raise ValueError("恢复密钥格式不正确")
    return raw[:16], raw[16:28]





