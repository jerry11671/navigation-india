import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_ui/navigate_ui.dart';

import 'core/router/router.dart';

class App extends ConsumerWidget {
  const App({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final router = ref.watch(routerProvider);

    return MaterialApp.router(
      title: 'Navigate Pilot',
      theme: driverTheme(),
      darkTheme: driverTheme(),
      themeMode: ThemeMode.light,
      routerConfig: router,
    );
  }
}
