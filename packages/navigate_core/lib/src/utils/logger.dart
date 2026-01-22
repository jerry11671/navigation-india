import 'dart:developer' as developer;

/// Production-safe logger to replace print statements
class NavigateLogger {
  static void log(String message, {String? name, Object? error, StackTrace? stackTrace}) {
    developer.log(
      message,
      name: name ?? 'Navigate',
      error: error,
      stackTrace: stackTrace,
    );
  }

  static void info(String message) {
    developer.log(message, name: 'Navigate:INFO');
  }

  static void warning(String message) {
    developer.log(message, name: 'Navigate:WARNING');
  }

  static void error(String message, {Object? error, StackTrace? stackTrace}) {
    developer.log(
      message,
      name: 'Navigate:ERROR',
      error: error,
      stackTrace: stackTrace,
    );
  }

  static void debug(String message) {
    developer.log(message, name: 'Navigate:DEBUG');
  }
}
