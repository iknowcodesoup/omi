import 'package:flutter/material.dart';
import 'package:omi/pages/onboarding/wrapper.dart';
import 'package:omi/pages/home/page.dart';
import 'package:omi/backend/preferences.dart';

class MobileApp extends StatelessWidget {
  const MobileApp({super.key});

  @override
  Widget build(BuildContext context) {
    // Single-user mode: skip authentication, go directly to home or onboarding
    if (SharedPreferencesUtil().onboardingCompleted) {
      return const HomePageWrapper();
    } else {
      return const OnboardingWrapper();
    }
  }
}
