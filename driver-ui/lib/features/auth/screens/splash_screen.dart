import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';
import 'package:navigate_core/navigate_core.dart';

class SplashScreen extends ConsumerStatefulWidget {
  const SplashScreen({super.key});

  @override
  ConsumerState<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends ConsumerState<SplashScreen>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();

    print('🎬 DriverUI SplashScreen: initState called');

    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 900),
    )..repeat(reverse: true);

    print('✅ DriverUI SplashScreen: Animation controller created');

    // Force navigation after 3 seconds if stuck
    Future.delayed(const Duration(seconds: 3), () {
      if (!mounted) return;
      
      final currentStatus = ref.read(authStatusProvider);
      print('⏰ DriverUI SplashScreen: Timeout - forcing navigation (status: $currentStatus)');
      
      if (currentStatus == AuthStatus.loading || currentStatus == AuthStatus.unauthenticated) {
        print('⚠️ DriverUI SplashScreen: Forcing navigation to login');
        if (mounted) {
          context.go('/login');
          print('✅ DriverUI Navigation to /login executed');
        }
      }
    });
  }

  void _handleAuthStatusChange(AuthStatus? previous, AuthStatus next) {
    print('🔄 DriverUI SplashScreen: Auth status changed from $previous to $next');
    
    if (!mounted) {
      print('⚠️ DriverUI SplashScreen: Widget not mounted, skipping navigation');
      return;
    }
    
    switch (next) {
      case AuthStatus.authenticated:
        print('✅ DriverUI SplashScreen: Authenticated, navigating to /home');
        context.go('/home');
        break;
      case AuthStatus.unauthenticated:
        print('✅ DriverUI SplashScreen: Unauthenticated, navigating to /login');
        context.go('/login');
        break;
      case AuthStatus.loading:
        print('⏳ DriverUI SplashScreen: Still loading auth status...');
        break;
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final accent = Theme.of(context).colorScheme.primary;

    // ref.listen must be called in build(), not initState()
    ref.listen<AuthStatus>(authStatusProvider, _handleAuthStatusChange);
    
    ref.watch(authStatusProvider);

    return Scaffold(
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ScaleTransition(
              scale: Tween<double>(begin: 0.92, end: 1.04).animate(
                CurvedAnimation(parent: _controller, curve: Curves.easeInOut),
              ),
              child: Container(
                width: 120,
                height: 120,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  boxShadow: [
                    BoxShadow(
                      color: accent.withValues(alpha: 0.55),
                      blurRadius: 34,
                      spreadRadius: 2,
                    ),
                  ],
                ),
                child: SvgPicture.asset(
                  'assets/images/navigate-logo.svg',
                  width: 120,
                  height: 120,
                  fit: BoxFit.contain,
                  placeholderBuilder: (context) => Icon(
                    Icons.navigation,
                    color: accent.withValues(alpha: 0.95),
                    size: 46,
                  ),
                ),
              ),
            ),
            const SizedBox(height: 16),
            Text(
              'Navigate Pilot',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
            ),
          ],
        ),
      ),
    );
  }
}
