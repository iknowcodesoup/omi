// Stub file for single-user mode - Auth screen removed
// This file exists only to prevent compile errors in files that haven't been updated yet

import 'package:flutter/material.dart';

class AuthComponent extends StatelessWidget {
  final VoidCallback goNext;

  const AuthComponent({super.key, required this.goNext});

  @override
  Widget build(BuildContext context) {
    // Single-user mode: Skip auth, go directly to next step
    WidgetsBinding.instance.addPostFrameCallback((_) {
      goNext();
    });
    return const SizedBox.shrink();
  }
}
