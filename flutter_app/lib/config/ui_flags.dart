import 'package:flutter/foundation.dart';

const bool kSimulateIOSChrome =
    bool.fromEnvironment('SIMULATE_IOS_CHROME', defaultValue: false);

const bool kForceSimulatedIOSChrome =
    bool.fromEnvironment('FORCE_SIMULATED_IOS_CHROME', defaultValue: false);

bool get useSimulatedIOSChrome {
  if (kForceSimulatedIOSChrome) {
    return true;
  }
  if (!kSimulateIOSChrome) {
    return false;
  }
  return defaultTargetPlatform == TargetPlatform.iOS ||
      defaultTargetPlatform == TargetPlatform.android;
}

