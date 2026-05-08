import 'dart:io';

Future<void> main(List<String> args) async {
  final appDir = _resolveAppDir();
  final envFile = File('${appDir.path}${Platform.pathSeparator}.env');
  final env = envFile.existsSync() ? _readEnvFile(envFile) : <String, String>{};

  String? device;
  String? apiBaseUrl;
  String? apiHost;
  var apiPort = env['API_PORT'] ?? '8000';
  var runMode = _RunMode.debug;
  final passthroughArgs = <String>[];

  for (var index = 0; index < args.length; index++) {
    final arg = args[index];

    if (arg == '--') {
      passthroughArgs.addAll(args.skip(index + 1));
      break;
    }

    if (arg == '--help' || arg == '-h') {
      _printUsage();
      return;
    }

    if (arg == '--device' && index + 1 < args.length) {
      device = args[++index];
      continue;
    }
    if (arg.startsWith('--device=')) {
      device = arg.substring('--device='.length);
      continue;
    }

    if (arg == '--api-base-url' && index + 1 < args.length) {
      apiBaseUrl = args[++index];
      continue;
    }
    if (arg.startsWith('--api-base-url=')) {
      apiBaseUrl = arg.substring('--api-base-url='.length);
      continue;
    }

    if (arg == '--api-host' && index + 1 < args.length) {
      apiHost = args[++index];
      continue;
    }
    if (arg.startsWith('--api-host=')) {
      apiHost = arg.substring('--api-host='.length);
      continue;
    }

    if (arg == '--api-port' && index + 1 < args.length) {
      apiPort = args[++index];
      continue;
    }
    if (arg.startsWith('--api-port=')) {
      apiPort = arg.substring('--api-port='.length);
      continue;
    }

    if (arg == '--release') {
      runMode = _RunMode.release;
      continue;
    }
    if (arg == '--profile') {
      runMode = _RunMode.profile;
      continue;
    }

    passthroughArgs.add(arg);
  }

  apiBaseUrl ??= env['API_BASE_URL'];
  apiHost ??= env['API_HOST'];

  if ((apiBaseUrl == null || apiBaseUrl.trim().isEmpty) &&
      apiHost != null &&
      apiHost.trim().isNotEmpty) {
    apiBaseUrl = 'http://${apiHost.trim()}:$apiPort/api';
  }

  final flutterArgs = <String>['run'];
  if (device != null && device.trim().isNotEmpty) {
    flutterArgs
      ..add('-d')
      ..add(device.trim());
  }

  switch (runMode) {
    case _RunMode.release:
      flutterArgs.add('--release');
      break;
    case _RunMode.profile:
      flutterArgs.add('--profile');
      break;
    case _RunMode.debug:
      break;
  }

  if (apiBaseUrl != null && apiBaseUrl.trim().isNotEmpty) {
    final normalizedBaseUrl = _normalizeBaseUrl(apiBaseUrl);
    flutterArgs.add('--dart-define=API_BASE_URL=$normalizedBaseUrl');
    stdout.writeln('Using API base URL: $normalizedBaseUrl');
  } else {
    stdout.writeln(
      'Using app defaults for API base URL. '
      'Set flutter_app/.env or pass --api-host/--api-base-url for remote devices.',
    );
  }

  flutterArgs.addAll(passthroughArgs);
  stdout.writeln('Running: flutter ${flutterArgs.join(' ')}');

  final process = await Process.start(
    'flutter',
    flutterArgs,
    workingDirectory: appDir.path,
    mode: ProcessStartMode.inheritStdio,
  );

  exit(await process.exitCode);
}

Directory _resolveAppDir() {
  final scriptFile = File.fromUri(Platform.script);
  return scriptFile.parent.parent;
}

Map<String, String> _readEnvFile(File file) {
  final values = <String, String>{};

  for (final rawLine in file.readAsLinesSync()) {
    final line = rawLine.trim();
    if (line.isEmpty || line.startsWith('#')) {
      continue;
    }

    final separatorIndex = line.indexOf('=');
    if (separatorIndex <= 0) {
      continue;
    }

    final key = line.substring(0, separatorIndex).trim();
    final value = line.substring(separatorIndex + 1).trim();
    if (key.isNotEmpty) {
      values[key] = value;
    }
  }

  return values;
}

String _normalizeBaseUrl(String raw) {
  final trimmed = raw.trim().replaceAll(RegExp(r'/+$'), '');
  if (trimmed.toLowerCase().endsWith('/api')) {
    return trimmed;
  }
  return '$trimmed/api';
}

void _printUsage() {
  stdout.writeln(
      'Usage: dart run tool/run_frontend.dart [options] [-- extra flutter args]');
  stdout.writeln('');
  stdout.writeln('Options:');
  stdout.writeln(
      '  --device <id>           Flutter device id, for example macos or emulator-5554');
  stdout.writeln(
      '  --api-host <host>       Backend host, for example 192.168.1.50');
  stdout.writeln('  --api-port <port>       Backend port, default 8000');
  stdout.writeln(
      '  --api-base-url <url>    Full API base URL, for example http://192.168.1.50:8000/api');
  stdout.writeln('  --profile               Run in profile mode');
  stdout.writeln('  --release               Run in release mode');
  stdout.writeln('');
  stdout.writeln('The script also reads flutter_app/.env when present.');
}

enum _RunMode { debug, profile, release }
