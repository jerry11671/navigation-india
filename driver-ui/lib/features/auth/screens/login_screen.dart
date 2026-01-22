import 'package:flutter/material.dart';
import 'package:flutter_hooks/flutter_hooks.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:navigate_core/navigate_core.dart';
import 'package:navigate_ui/navigate_ui.dart';

class LoginScreen extends HookWidget {
  const LoginScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final emailController = useTextEditingController();
    final passwordController = useTextEditingController();

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 460),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: GlassCard(
                child: Consumer(
                  builder: (context, ref, _) {
                    final status = ref.watch(authStatusProvider);
                    final busy = status == AuthStatus.loading;

                    Future<void> handleLogin() async {
                      if (busy) return;

                      final messenger = ScaffoldMessenger.of(context);

                      final email = emailController.text.trim();
                      final password = passwordController.text;

                      if (email.isEmpty || password.isEmpty) {
                        messenger.showSnackBar(
                          const SnackBar(
                            content: Text('Email and password are required.'),
                          ),
                        );
                        return;
                      }

                      FocusScope.of(context).unfocus();

                      try {
                        await ref.read(authRepositoryProvider).login(
                              email: email,
                              password: password,
                            );
                      } catch (e) {
                        if (!context.mounted) return;
                        messenger.showSnackBar(
                          SnackBar(content: Text(e.toString())),
                        );
                      }
                    }

                    return Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          'Pilot Login',
                          style: Theme.of(context)
                              .textTheme
                              .headlineSmall
                              ?.copyWith(fontWeight: FontWeight.w700),
                        ),
                        const SizedBox(height: 16),
                        NeonInput(
                          controller: emailController,
                          hintText: 'Email',
                          keyboardType: TextInputType.emailAddress,
                          textInputAction: TextInputAction.next,
                        ),
                        const SizedBox(height: 14),
                        NeonInput(
                          controller: passwordController,
                          hintText: 'Password',
                          obscureText: true,
                          textInputAction: TextInputAction.done,
                        ),
                        const SizedBox(height: 18),
                        PrimaryButton(
                          label: busy ? 'Signing In...' : 'Sign In',
                          onPressed: busy
                              ? null
                              : () {
                                  handleLogin();
                                },
                        ),
                      ],
                    );
                  },
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
