// Stub file for single-user mode - Desktop auth screen removed
// This file exists only to prevent compile errors in files that haven't been updated yet

import 'package:flutter/material.dart';

class DesktopAuthScreen extends StatelessWidget {
  final VoidCallback onSignIn;

  const DesktopAuthScreen({super.key, required this.onSignIn});

  @override
  Widget build(BuildContext context) {
    // Single-user mode: Skip auth, go directly to next step
    WidgetsBinding.instance.addPostFrameCallback((_) {
      onSignIn();
    });
    return const SizedBox.shrink();
  }
}
