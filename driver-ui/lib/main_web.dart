import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';

import 'app.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  print('🚀 Navigate Driver UI - Web Mode Starting...');

  try {
    // Initialize storage
    print('📦 Initializing storage...');
    await initStorage();
    print('✅ Storage initialized');

    // Create config for web
    print('⚙️ Creating config...');
    final config = AppConfig(
      apiBaseUrl: 'http://localhost:8006/api/v1',
      negotiatorBaseUrl: 'http://localhost:8006',
      supportServiceBaseUrl: 'http://localhost:8020',
      mapApiKey: 'test_key',
      envType: EnvType.dev,
    );
    print('✅ Config created');

    print('🎨 Starting app...');
    runApp(
      ProviderScope(
        overrides: [
          appConfigProvider.overrideWithValue(config),
        ],
        child: const App(),
      ),
    );
    print('✅ App started successfully');
  } catch (e, stackTrace) {
    print('❌ ERROR during startup: $e');
    print('Stack trace: $stackTrace');
    
    // Show error screen
    runApp(
      MaterialApp(
        home: Scaffold(
          backgroundColor: Colors.black,
          body: Center(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(Icons.error, color: Colors.red, size: 64),
                const SizedBox(height: 16),
                const Text(
                  'Failed to start Navigate Driver',
                  style: TextStyle(color: Colors.white, fontSize: 24),
                ),
                const SizedBox(height: 8),
                Text(
                  'Error: $e',
                  style: const TextStyle(color: Colors.red, fontSize: 14),
                  textAlign: TextAlign.center,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
