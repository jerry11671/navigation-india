class NoInternetException implements Exception {
  const NoInternetException();

  @override
  String toString() => 'No internet connection';
}
