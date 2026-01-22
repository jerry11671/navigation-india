import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';

import 'app.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  print('🚀 Navigate Driver UI - Web Fixed Version Starting...');

  try {
    print('📦 Step 1: Initializing storage (web-compatible)...');
    
    // For web: Use InMemoryStorage instead of Hive
    if (kIsWeb) {
      print('   Using InMemoryStorage for web platform');
    } else {
      await initStorage();
    }
    
    print('✅ Storage initialized');

    print('⚙️ Step 2: Creating config (hardcoded for web)...');
    final config = AppConfig(
      apiBaseUrl: 'http://localhost:8030/api/v1',  // identity-service
      negotiatorBaseUrl: 'http://localhost:8006',  // negotiator-engine
      supportServiceBaseUrl: 'http://localhost:8020',  // support-service
      mapApiKey: 'test_key',
      envType: EnvType.dev,
    );
    print('✅ Config created');

    print('🎨 Step 3: Starting app with web-compatible providers...');
    runApp(
      ProviderScope(
        overrides: [
          appConfigProvider.overrideWithValue(config),
          if (kIsWeb)
            storageServiceProvider.overrideWithValue(InMemoryStorageService()),
        ],
        child: const App(),
      ),
    );
    print('✅ App started successfully');
  } catch (e, stackTrace) {
    print('❌ FATAL ERROR: $e');
    print('Stack trace: $stackTrace');
    
    runApp(
      MaterialApp(
        home: Scaffold(
          backgroundColor: Colors.black,
          body: Center(
            child: Padding(
              padding: const EdgeInsets.all(24.0),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.error_outline, color: Colors.red, size: 80),
                  const SizedBox(height: 24),
                  const Text(
                    'Failed to Start Navigate Driver',
                    style: TextStyle(color: Colors.white, fontSize: 28, fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Error: $e',
                    style: const TextStyle(color: Colors.red, fontSize: 12),
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
