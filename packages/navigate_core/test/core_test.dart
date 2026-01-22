import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:navigate_core/navigate_core.dart';

class FakeConnectivityService implements ConnectivityService {
  FakeConnectivityService(this.results);

  final List<ConnectivityResult> results;

  @override
  Future<List<ConnectivityResult>> checkConnectivity() async {
    return results;
  }
}

void main() {
  test('apiClientProvider builds with overrides', () {
    final container = ProviderContainer(
      overrides: [
        appConfigProvider.overrideWithValue(
          const AppConfig(
            apiBaseUrl: 'https://example.invalid',
            negotiatorBaseUrl: 'https://example.invalid',
            mapApiKey: '',
            envType: EnvType.dev,
          ),
        ),
        storageServiceProvider.overrideWithValue(InMemoryStorageService()),
        connectivityServiceProvider.overrideWithValue(
          FakeConnectivityService(const [ConnectivityResult.wifi]),
        ),
      ],
    );

    addTearDown(container.dispose);

    final client = container.read(apiClientProvider);
    expect(client.dio.options.baseUrl, 'https://example.invalid/');
  });
}
