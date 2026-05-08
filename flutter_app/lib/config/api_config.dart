import 'package:flutter/foundation.dart';

class ApiConfig {
  static const String _apiBaseUrlFromEnv = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: '',
  );
  static const String _apiHostFromEnv = String.fromEnvironment(
    'API_HOST',
    defaultValue: '',
  );
  static const String _apiSchemeFromEnv = String.fromEnvironment(
    'API_SCHEME',
    defaultValue: 'http',
  );
  static const int _apiPortFromEnv = int.fromEnvironment(
    'API_PORT',
    defaultValue: 8000,
  );

  static String get baseUrl {
    if (_apiBaseUrlFromEnv.trim().isNotEmpty) {
      return _normalizeBaseUrl(_apiBaseUrlFromEnv);
    }

    final host = _apiHostFromEnv.trim().isNotEmpty
        ? _apiHostFromEnv.trim()
        : _defaultHostForCurrentPlatform;
    return _normalizeBaseUrl(
      '$_apiSchemeFromEnv://$host:$_apiPortFromEnv/api',
    );
  }

  static String avatarUrl(String? avatarPath) {
    if (avatarPath == null || avatarPath.trim().isEmpty) {
      return '';
    }
    final filename = Uri.encodeComponent(
      avatarPath.split('/').last.split('\\').last,
    );
    return '$baseUrl/avatars/$filename';
  }

  static String get _defaultHostForCurrentPlatform {
    if (kIsWeb) {
      return '127.0.0.1';
    }

    switch (defaultTargetPlatform) {
      case TargetPlatform.android:
        return '10.0.2.2';
      default:
        return '127.0.0.1';
    }
  }

  static String _normalizeBaseUrl(String raw) {
    final trimmed = raw.trim().replaceAll(RegExp(r'/+$'), '');
    if (trimmed.isEmpty) {
      return trimmed;
    }
    if (trimmed.toLowerCase().endsWith('/api')) {
      return trimmed;
    }
    return '$trimmed/api';
  }
}
