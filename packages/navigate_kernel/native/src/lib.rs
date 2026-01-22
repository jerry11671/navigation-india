use flutter_rust_bridge::ZeroCopyBuffer;
use rand::rngs::OsRng;

pub fn echo_zero_copy(input: ZeroCopyBuffer<Vec<u8>>) -> ZeroCopyBuffer<Vec<u8>> {
    ZeroCopyBuffer(input.0)
}

pub fn encrypt_bid_ffi(server_pub_key: Vec<u8>, data: Vec<u8>) -> Result<Vec<u8>, String> {
    let mut rng = OsRng;
    navigate_core::encrypt_bid(&mut rng, &server_pub_key, &data).map_err(|e| e.to_string())
}
