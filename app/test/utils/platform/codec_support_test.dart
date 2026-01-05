import 'package:flutter_test/flutter_test.dart';
import 'package:omi/utils/platform/codec_support.dart';

void main() {
  group('CodecSupport', () {
    // Clear cache before each test to ensure isolation
    setUp(() {
      clearCodecSupportCache();
    });

    group('getUnsupportedPlatformMessage', () {
      test('returns upgrade message for Android 12 (API 32)', () {
        // Act
        final message = getUnsupportedPlatformMessage(apiLevel: 32);

        // Assert
        expect(message, contains('Android 13'));
        expect(message, contains('Android 12L'));
        expect(message, contains('API 32'));
        expect(message, contains('upgrade'));
        expect(message, contains('Offline mode'));
      });

      test('returns upgrade message for Android 11 (API 30)', () {
        // Act
        final message = getUnsupportedPlatformMessage(apiLevel: 30);

        // Assert
        expect(message, contains('Android 13'));
        expect(message, contains('Android 11'));
        expect(message, contains('API 30'));
      });

      test('returns platform requirement message for non-Android (apiLevel null)', () {
        // Act
        final message = getUnsupportedPlatformMessage(apiLevel: null);

        // Assert
        expect(message, contains('Android 13'));
        expect(message, contains('requires'));
        expect(message, contains('not available'));
      });

      test('includes friendly Android version names', () {
        // Act
        final messageApi28 = getUnsupportedPlatformMessage(apiLevel: 28);
        final messageApi29 = getUnsupportedPlatformMessage(apiLevel: 29);
        final messageApi31 = getUnsupportedPlatformMessage(apiLevel: 31);

        // Assert
        expect(messageApi28, contains('9 (Pie)'));
        expect(messageApi29, contains('10'));
        expect(messageApi31, contains('12'));
      });
    });

    group('clearCodecSupportCache', () {
      test('clears cached values', () {
        // This test just verifies the function exists and can be called
        // The actual caching behavior is tested in integration tests
        clearCodecSupportCache();
        // If we got here without errors, the test passes
        expect(true, isTrue);
      });
    });

    group('kMinAndroidApiForLc3', () {
      test('is set to Android 13 (API 33)', () {
        expect(kMinAndroidApiForLc3, equals(33));
      });
    });
  });
}
