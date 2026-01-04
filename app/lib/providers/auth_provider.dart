// Stub file for single-user mode - Firebase auth removed
// This file exists only to prevent compile errors in files that haven't been updated yet

import 'package:flutter/material.dart';

class FakeUser {
  bool get isAnonymous => false; // Single-user mode: never anonymous
}

class AuthenticationProvider extends ChangeNotifier {
  FakeUser? user = FakeUser(); // Single-user mode: always have a "user"

  bool isSignedIn() => true; // Single-user mode: always "signed in"

  Future<void> signOut() async {}

  Future<void> signInWithGoogle() async {}

  Future<void> signInWithApple() async {}
}
