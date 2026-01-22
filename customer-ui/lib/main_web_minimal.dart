import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  print('🚀 MINIMAL WEB TEST - Starting...');

  try {
    print('📦 Step 1: Initializing storage...');
    
    // Use InMemoryStorage for web (Hive may not work on web)
    await initStorage();
    
    print('✅ Storage initialized');

    print('⚙️ Step 2: Creating config...');
    final config = AppConfig(
      apiBaseUrl: 'http://localhost:8006/api/v1',
      negotiatorBaseUrl: 'http://localhost:8006',
      supportServiceBaseUrl: 'http://localhost:8020',
      mapApiKey: 'test_key',
      envType: EnvType.dev,
    );
    print('✅ Config created');

    print('🎨 Step 3: Starting minimal app...');
    runApp(
      ProviderScope(
        overrides: [
          appConfigProvider.overrideWithValue(config),
          // Use InMemoryStorage for web
          storageServiceProvider.overrideWithValue(InMemoryStorageService()),
        ],
        child: MaterialApp(
          title: 'Navigate Customer',
          theme: ThemeData.dark(),
          home: Scaffold(
            body: Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.check_circle, color: Colors.green, size: 64),
                  const SizedBox(height: 16),
                  const Text(
                    'Navigate Customer UI',
                    style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 8),
                  const Text('Web mode active'),
                  const SizedBox(height: 32),
                  ElevatedButton(
                    onPressed: () {
                      print('✅ Button clicked - app is interactive!');
                    },
                    child: const Text('Test Button'),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
    print('✅ Minimal app started successfully');
  } catch (e, stackTrace) {
    print('❌ FATAL ERROR: $e');
    print('Stack trace: $stackTrace');
    
    runApp(
      MaterialApp(
        home: Scaffold(
          backgroundColor: Colors.black,
          body: Center(
            child: Padding(
              padding: const EdgeInsets.all(16.0),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.error, color: Colors.red, size: 64),
                  const SizedBox(height: 16),
                  const Text(
                    'Initialization Failed',
                    style: TextStyle(color: Colors.white, fontSize: 24),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Error: $e',
                    style: const TextStyle(color: Colors.red, fontSize: 12),
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Check browser console for details',
                    style: const TextStyle(color: Colors.grey, fontSize: 10),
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
