"""Three encryption approaches: AES, AES+RSA, ECC (ECDH + AES-GCM)."""

import base64
import os
import time
from typing import Tuple

from Crypto.Cipher import AES, PKCS1_OAEP
from Crypto.PublicKey import RSA
from Crypto.Random import get_random_bytes
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from services.decision_engine import ALGORITHM_AES, ALGORITHM_AES_RSA, ALGORITHM_ECC

# Static RSA key pair for demo (AES+RSA hybrid)
_rsa_key = RSA.generate(2048)
_rsa_public = _rsa_key.publickey()
_rsa_private = _rsa_key

# Static ECC keys for demo
_ecc_private = ec.generate_private_key(ec.SECP256R1())
_ecc_public = _ecc_private.public_key()
_ecc_peer_private = ec.generate_private_key(ec.SECP256R1())
_ecc_peer_public = _ecc_peer_private.public_key()


def _pad(data: bytes) -> bytes:
    pad_len = 16 - (len(data) % 16)
    return data + bytes([pad_len] * pad_len)


def _unpad(data: bytes) -> bytes:
    pad_len = data[-1]
    return data[:-pad_len]


class EncryptionService:
    """Encrypt/decrypt payloads with measurable timing."""

    def encrypt(self, plaintext: bytes, algorithm: str) -> Tuple[dict, float]:
        start = time.perf_counter()
        if algorithm == ALGORITHM_AES:
            result = self._encrypt_aes(plaintext)
        elif algorithm == ALGORITHM_AES_RSA:
            result = self._encrypt_aes_rsa(plaintext)
        elif algorithm == ALGORITHM_ECC:
            result = self._encrypt_ecc(plaintext)
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")
        elapsed_ms = (time.perf_counter() - start) * 1000
        return result, round(elapsed_ms, 3)

    def decrypt(self, payload: dict, algorithm: str) -> Tuple[bytes, float]:
        start = time.perf_counter()
        if algorithm == ALGORITHM_AES:
            data = self._decrypt_aes(payload)
        elif algorithm == ALGORITHM_AES_RSA:
            data = self._decrypt_aes_rsa(payload)
        elif algorithm == ALGORITHM_ECC:
            data = self._decrypt_ecc(payload)
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")
        elapsed_ms = (time.perf_counter() - start) * 1000
        return data, round(elapsed_ms, 3)

    def _encrypt_aes(self, plaintext: bytes) -> dict:
        key = get_random_bytes(32)
        iv = get_random_bytes(16)
        cipher = AES.new(key, AES.MODE_CBC, iv)
        ct = cipher.encrypt(_pad(plaintext))
        return {
            "ciphertext": base64.b64encode(ct).decode(),
            "key": base64.b64encode(key).decode(),
            "iv": base64.b64encode(iv).decode(),
        }

    def _decrypt_aes(self, payload: dict) -> bytes:
        key = base64.b64decode(payload["key"])
        iv = base64.b64decode(payload["iv"])
        ct = base64.b64decode(payload["ciphertext"])
        cipher = AES.new(key, AES.MODE_CBC, iv)
        return _unpad(cipher.decrypt(ct))

    def _encrypt_aes_rsa(self, plaintext: bytes) -> dict:
        aes_payload = self._encrypt_aes(plaintext)
        cipher_rsa = PKCS1_OAEP.new(_rsa_public)
        enc_key = cipher_rsa.encrypt(base64.b64decode(aes_payload["key"]))
        return {
            "ciphertext": aes_payload["ciphertext"],
            "iv": aes_payload["iv"],
            "encrypted_key": base64.b64encode(enc_key).decode(),
        }

    def _decrypt_aes_rsa(self, payload: dict) -> bytes:
        cipher_rsa = PKCS1_OAEP.new(_rsa_private)
        key = cipher_rsa.decrypt(base64.b64decode(payload["encrypted_key"]))
        return self._decrypt_aes({
            "ciphertext": payload["ciphertext"],
            "key": base64.b64encode(key).decode(),
            "iv": payload["iv"],
        })

    def _ecc_shared_secret(self) -> bytes:
        shared = _ecc_private.exchange(ec.ECDH(), _ecc_peer_public)
        return HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=b"cns-ecc-session",
        ).derive(shared)

    def _encrypt_ecc(self, plaintext: bytes) -> dict:
        key = self._ecc_shared_secret()
        nonce = os.urandom(12)
        aesgcm = AESGCM(key)
        ct = aesgcm.encrypt(nonce, plaintext, None)
        pub_bytes = _ecc_public.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        return {
            "ciphertext": base64.b64encode(ct).decode(),
            "nonce": base64.b64encode(nonce).decode(),
            "ephemeral_pub": base64.b64encode(pub_bytes).decode(),
        }

    def _decrypt_ecc(self, payload: dict) -> bytes:
        key = self._ecc_shared_secret()
        nonce = base64.b64decode(payload["nonce"])
        ct = base64.b64decode(payload["ciphertext"])
        aesgcm = AESGCM(key)
        return aesgcm.decrypt(nonce, ct, None)


encryption_service = EncryptionService()
