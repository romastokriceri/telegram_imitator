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

  static String get origin {
    if (_apiBaseUrlFromEnv.trim().isNotEmpty) {
      final parsed = Uri.parse(_normalizeBaseUrl(_apiBaseUrlFromEnv));
      return '${parsed.scheme}://${parsed.host}${parsed.hasPort ? ':${parsed.port}' : ''}';
    }

    final host = _apiHostFromEnv.trim().isNotEmpty
        ? _apiHostFromEnv.trim()
        : _defaultHostForCurrentPlatform;
    return '$_apiSchemeFromEnv://$host:$_apiPortFromEnv';
  }

  static String get baseUrl {
    if (_apiBaseUrlFromEnv.trim().isNotEmpty) {
      return _normalizeBaseUrl(_apiBaseUrlFromEnv);
    }

    final host = _apiHostFromEnv.trim().isNotEmpty
        ? _apiHostFromEnv.trim()
        : _defaultHostForCurrentPlatform;
    return _normalizeBaseUrl('$_apiSchemeFromEnv://$host:$_apiPortFromEnv/api');
  }

  static String resolveUrl(String? pathOrUrl) {
    if (pathOrUrl == null || pathOrUrl.trim().isEmpty) {
      return '';
    }

    final raw = pathOrUrl.trim();
    final uri = Uri.tryParse(raw);
    if (uri != null && uri.hasScheme) {
      return raw;
    }
    if (raw.startsWith('/')) {
      return '$origin$raw';
    }
    return '$origin/$raw';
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

  static String emojiUrl(int? emojiId) {
    if (emojiId == null || emojiId == 0) {
      return '';
    }
    return '$origin/media/emoji/$emojiId.tgs';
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
