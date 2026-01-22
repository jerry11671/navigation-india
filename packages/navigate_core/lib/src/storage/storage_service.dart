import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:hive_flutter/hive_flutter.dart';

const authTokenStorageKey = 'auth.token';

abstract class StorageService {
  Future<String?> getString(String key);
  Future<void> setString(String key, String value);
  Future<void> clearAll();
}

class HiveStorageService implements StorageService {
  HiveStorageService({this.boxName = 'navigate_core'});

  final String boxName;

  Box<String> get _box {
    if (!Hive.isBoxOpen(boxName)) {
      throw StateError('Storage not initialized. Call initStorage() before use.');
    }

    return Hive.box<String>(boxName);
  }

  @override
  Future<String?> getString(String key) async {
    try {
      return _box.get(key);
    } catch (e) {
      return null;
    }
  }

  @override
  Future<void> setString(String key, String value) async {
    try {
      await _box.put(key, value);
    } catch (e) {
      rethrow;
    }
  }

  @override
  Future<void> clearAll() async {
    try {
      await _box.clear();
    } catch (e) {
      rethrow;
    }
  }
}

class InMemoryStorageService implements StorageService {
  final Map<String, String> _data = {};

  @override
  Future<String?> getString(String key) async {
    return _data[key];
  }

  @override
  Future<void> setString(String key, String value) async {
    _data[key] = value;
  }

  @override
  Future<void> clearAll() async {
    _data.clear();
  }
}

bool _hiveInitialized = false;

Future<void> initStorage({String? directory, String boxName = 'navigate_core'}) async {
  if (!Hive.isBoxOpen(boxName)) {
    if (!_hiveInitialized) {
      if (directory == null) {
        await Hive.initFlutter();
      } else {
        Hive.init(directory);
      }
      _hiveInitialized = true;
    }

    await Hive.openBox<String>(boxName);
  }
}

final storageServiceProvider = Provider<StorageService>((ref) {
  return HiveStorageService();
});
