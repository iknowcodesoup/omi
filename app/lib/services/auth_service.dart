// Stub file for single-user mode - Firebase auth removed
// This file exists only to prevent compile errors in files that haven't been updated yet

class AuthService {
  static final AuthService _instance = AuthService._();
  static AuthService get instance => _instance;

  AuthService._();

  bool isSignedIn() => true; // Single-user mode: always "signed in"

  dynamic getFirebaseUser() => null;

  Future<void> signInAnonymously() async {}

  Future<void> signOut() async {}

  Future<void> updateGivenName(String name) async {
    // Name is stored in SharedPreferences instead
  }
}
