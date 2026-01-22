import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';

import 'app.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  print('🚀 Navigate Customer UI - Web Fixed Version Starting...');

  try {
    print('📦 Step 1: Initializing storage (web-compatible)...');
    
    // For web: Use InMemoryStorage instead of Hive
    if (kIsWeb) {
      print('   Using InMemoryStorage for web platform');
      // Don't call initStorage() - it uses Hive which fails on web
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
          // CRITICAL: Use InMemoryStorage for web
          if (kIsWeb)
            storageServiceProvider.overrideWithValue(InMemoryStorageService()),
        ],
        child: const App(),
      ),
    );
    print('✅ App started successfully');
  } catch (e, stackTrace) {
    print('❌ FATAL ERROR during startup: $e');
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
                    'Failed to Start Navigate',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 28,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 16),
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: Colors.red.withOpacity(0.1),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: Colors.red.withOpacity(0.3)),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Error Details:',
                          style: TextStyle(
                            color: Colors.red,
                            fontSize: 14,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          e.toString(),
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 12,
                            fontFamily: 'monospace',
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 16),
                  const Text(
                    'Check browser console (F12) for full stack trace',
                    style: TextStyle(color: Colors.grey, fontSize: 12),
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
