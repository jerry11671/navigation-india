use alloc::vec::Vec;

use chacha20poly1305::aead::{Aead, KeyInit};
use chacha20poly1305::{ChaCha20Poly1305, Key, Nonce};
use kyberlib::kex::Encapsulated;
use rand_core::{CryptoRng, RngCore};
use thiserror_no_std::Error;
use zeroize::Zeroizing;

const KYBER768_PUBLIC_KEY_BYTES: usize = 1184;
const KYBER768_CIPHERTEXT_BYTES: usize = 1088;
const SHARED_SECRET_BYTES: usize = 32;
const NONCE_BYTES: usize = 12;
const AEAD_TAG_BYTES: usize = 16;

#[derive(Debug, Error)]
pub enum CryptoError {
    #[error("invalid server public key length (expected {expected}, got {actual})")]
    InvalidServerPublicKeyLength { expected: usize, actual: usize },

    #[error("kyber encapsulate failed: {0}")]
    Kyber(kyberlib::KyberLibError),

    #[error("rng failure: {0}")]
    Rng(rand_core::Error),

    #[error("invalid shared secret length (expected {expected}, got {actual})")]
    InvalidSharedSecretLength { expected: usize, actual: usize },

    #[error("invalid nonce length (expected {expected}, got {actual})")]
    InvalidNonceLength { expected: usize, actual: usize },

    #[error("plaintext too large")]
    PlaintextTooLarge,

    #[error("envelope too large")]
    EnvelopeTooLarge,

    #[error("aead encryption failed")]
    EncryptFailed,
}

pub fn encrypt_bid<R: CryptoRng + RngCore>(
    rng: &mut R,
    server_pub_key: &[u8],
    data: &[u8],
) -> Result<Vec<u8>, CryptoError> {
    if server_pub_key.len() != KYBER768_PUBLIC_KEY_BYTES {
        return Err(CryptoError::InvalidServerPublicKeyLength {
            expected: KYBER768_PUBLIC_KEY_BYTES,
            actual: server_pub_key.len(),
        });
    }

    data.len()
        .checked_add(AEAD_TAG_BYTES)
        .ok_or(CryptoError::PlaintextTooLarge)?;

    let (kem_ciphertext, shared_secret) = match kyberlib::api::encapsulate(server_pub_key, rng) {
        Encapsulated::Ok((ct, ss)) => (ct, ss),
        Encapsulated::Err(err) => return Err(CryptoError::Kyber(err)),
    };

    let shared_secret = Zeroizing::new(shared_secret);
    let key_bytes: &[u8] = shared_secret.as_ref();

    if key_bytes.len() != SHARED_SECRET_BYTES {
        return Err(CryptoError::InvalidSharedSecretLength {
            expected: SHARED_SECRET_BYTES,
            actual: key_bytes.len(),
        });
    }

    let key = Key::from_slice(key_bytes);
    let cipher = ChaCha20Poly1305::new(key);

    let mut nonce_bytes = [0u8; NONCE_BYTES];
    rng.try_fill_bytes(&mut nonce_bytes)
        .map_err(CryptoError::Rng)?;

    if nonce_bytes.len() != NONCE_BYTES {
        return Err(CryptoError::InvalidNonceLength {
            expected: NONCE_BYTES,
            actual: nonce_bytes.len(),
        });
    }

    let nonce = Nonce::from_slice(&nonce_bytes);
    let encrypted = cipher
        .encrypt(nonce, data)
        .map_err(|_| CryptoError::EncryptFailed)?;

    let capacity = KYBER768_CIPHERTEXT_BYTES
        .checked_add(NONCE_BYTES)
        .and_then(|v| v.checked_add(encrypted.len()))
        .ok_or(CryptoError::EnvelopeTooLarge)?;

    let mut out = Vec::with_capacity(capacity);
    out.extend_from_slice(&kem_ciphertext);
    out.extend_from_slice(&nonce_bytes);
    out.extend_from_slice(&encrypted);
    Ok(out)
}
