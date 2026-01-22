import 'dart:typed_data';

import 'package:flutter_riverpod/flutter_riverpod.dart';

class KyberKeypair {
  const KyberKeypair({
    required this.publicKey,
    required this.secretKey,
  });

  final Uint8List publicKey;
  final Uint8List secretKey;
}

class KyberEncapsulated {
  const KyberEncapsulated({
    required this.ciphertext,
    required this.sharedSecret,
  });

  final Uint8List ciphertext;
  final Uint8List sharedSecret;
}

abstract class MapsRustBridge {
  const MapsRustBridge();

  Future<Uint8List> echoZeroCopy(Uint8List input);

  Future<Uint8List> encryptBidFfi({
    required Uint8List serverPubKey,
    required Uint8List data,
  });

  Future<KyberKeypair> kyber512Keypair();

  Future<KyberEncapsulated> kyber512Encapsulate(Uint8List publicKey);

  Future<Uint8List> kyber512Decapsulate({
    required Uint8List secretKey,
    required Uint8List ciphertext,
  });
}

class MapsRustBridgeStub extends MapsRustBridge {
  const MapsRustBridgeStub();

  @override
  Future<Uint8List> echoZeroCopy(Uint8List input) async {
    return input;
  }

  @override
  Future<Uint8List> encryptBidFfi({
    required Uint8List serverPubKey,
    required Uint8List data,
  }) {
    throw UnimplementedError('Rust bridge not configured');
  }

  @override
  Future<KyberKeypair> kyber512Keypair() {
    throw UnimplementedError('Rust bridge not configured');
  }

  @override
  Future<KyberEncapsulated> kyber512Encapsulate(Uint8List publicKey) {
    throw UnimplementedError('Rust bridge not configured');
  }

  @override
  Future<Uint8List> kyber512Decapsulate({
    required Uint8List secretKey,
    required Uint8List ciphertext,
  }) {
    throw UnimplementedError('Rust bridge not configured');
  }
}

final mapsRustBridgeProvider = Provider<MapsRustBridge>((ref) {
  return const MapsRustBridgeStub();
});
