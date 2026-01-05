import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:omi/backend/schema/bt_device/bt_device.dart';
import 'package:omi/utils/audio/wav_bytes.dart';

abstract class IAudioTranscoder {
  Uint8List transcode(Uint8List audioData);
  Uint8List transcodeFrames(List<Uint8List> frames);
  String get outputFormat;
  String get mimeType;
  String get fileExtension;
}

class PassThroughTranscoder implements IAudioTranscoder {
  final String format;

  PassThroughTranscoder({this.format = 'wav'});

  @override
  Uint8List transcode(Uint8List data) => data;

  @override
  Uint8List transcodeFrames(List<Uint8List> frames) {
    final totalLength = frames.fold<int>(0, (sum, frame) => sum + frame.length);
    final result = Uint8List(totalLength);
    int offset = 0;
    for (final frame in frames) {
      result.setRange(offset, offset + frame.length, frame);
      offset += frame.length;
    }
    return result;
  }

  @override
  String get outputFormat => format;

  @override
  String get mimeType => 'audio/$format';

  @override
  String get fileExtension => format;
}

class PcmToWavTranscoder implements IAudioTranscoder {
  final int sampleRate;
  final int bitsPerSample;
  final int channels;

  PcmToWavTranscoder({
    this.sampleRate = 16000,
    this.bitsPerSample = 16,
    this.channels = 1,
  });

  @override
  Uint8List transcode(Uint8List pcmData) {
    return WavBytes.fromPcm(
      pcmData,
      sampleRate: sampleRate,
      numChannels: channels,
    ).asBytes();
  }

  @override
  Uint8List transcodeFrames(List<Uint8List> frames) {
    final totalLength = frames.fold<int>(0, (sum, frame) => sum + frame.length);
    final pcmData = Uint8List(totalLength);
    int offset = 0;
    for (final frame in frames) {
      pcmData.setRange(offset, offset + frame.length, frame);
      offset += frame.length;
    }
    return transcode(pcmData);
  }

  @override
  String get outputFormat => 'wav';

  @override
  String get mimeType => 'audio/wav';

  @override
  String get fileExtension => 'wav';
}

// OpusToWavTranscoder removed - LC3-only support (Spec 002)
// Use Lc3ToWavTranscoder for offline mode on Android 13+

/// Transcoder that outputs raw PCM bytes (no WAV header)
/// Used for streaming WebSocket APIs that expect raw audio
class RawPcmTranscoder implements IAudioTranscoder {
  final int sampleRate;
  final int channels;

  RawPcmTranscoder({
    this.sampleRate = 16000,
    this.channels = 1,
  });

  @override
  Uint8List transcode(Uint8List pcmData) => pcmData;

  @override
  Uint8List transcodeFrames(List<Uint8List> frames) {
    final totalLength = frames.fold<int>(0, (sum, frame) => sum + frame.length);
    final result = Uint8List(totalLength);
    int offset = 0;
    for (final frame in frames) {
      result.setRange(offset, offset + frame.length, frame);
      offset += frame.length;
    }
    return result;
  }

  @override
  String get outputFormat => 'pcm';

  @override
  String get mimeType => 'audio/pcm';

  @override
  String get fileExtension => 'pcm';
}

// OpusToRawPcmTranscoder removed - LC3-only support (Spec 002)

// OpusFramesToWavTranscoder removed - LC3-only support (Spec 002)

/// LC3 to raw PCM transcoder using Android native MediaCodec
/// LC3 codec parameters: 30 bytes per frame, 10ms frame duration, 16kHz sample rate
class Lc3ToRawPcmTranscoder implements IAudioTranscoder {
  static const platform = MethodChannel('com.friend.ios/lc3decoder');
  final int sampleRate;
  final int channels;
  final int frameSizeBytes;
  Uint8List? _lastResult;
  bool _isDecoding = false;

  Lc3ToRawPcmTranscoder({
    this.sampleRate = 16000,
    this.channels = 1,
    this.frameSizeBytes = 30, // LC3 frame size: 30 bytes for 10ms @ 16kHz
  });

  @override
  Uint8List transcode(Uint8List lc3Data) {
    return transcodeFrames([lc3Data]);
  }

  @override
  Uint8List transcodeFrames(List<Uint8List> frames) {
    try {
      // Combine all frames into a single buffer
      final totalLength = frames.fold<int>(0, (sum, frame) => sum + frame.length);
      final combined = Uint8List(totalLength);
      int offset = 0;
      for (final frame in frames) {
        combined.setRange(offset, offset + frame.length, frame);
        offset += frame.length;
      }

      return _decodeLc3Native(combined);
    } catch (e) {
      debugPrint('[LC3ToRawPcm] Transcoding error: $e');
      return Uint8List(0);
    }
  }

  /// Native Android LC3 to PCM decoding using MediaCodec
  /// Uses a busy-wait pattern to handle platform channel async calls synchronously
  Uint8List _decodeLc3Native(Uint8List lc3Data) {
    if (!Platform.isAndroid) {
      debugPrint('[LC3ToRawPcm] Native LC3 decoding only supported on Android');
      return Uint8List(0);
    }

    try {
      // Reset state
      _lastResult = null;
      _isDecoding = true;

      // Initiate async decode
      platform.invokeMethod<Uint8List>('decode', {
        'data': lc3Data,
        'sampleRate': sampleRate,
        'channels': channels,
      }).then((value) {
        _lastResult = value ?? Uint8List(0);
        _isDecoding = false;
      }).catchError((error) {
        debugPrint('[LC3ToRawPcm] Platform decode error: $error');
        _lastResult = Uint8List(0);
        _isDecoding = false;
      });

      // Busy-wait for result (not ideal, but required for sync interface)
      final timeout = DateTime.now().add(const Duration(seconds: 1));
      while (_isDecoding && DateTime.now().isBefore(timeout)) {
        // Spin wait - allows event loop to process
      }

      if (_isDecoding) {
        debugPrint('[LC3ToRawPcm] Decode timeout after 1 second');
        _isDecoding = false;
        return Uint8List(0);
      }

      return _lastResult ?? Uint8List(0);
    } catch (e) {
      debugPrint('[LC3ToRawPcm] Native decode error: $e');
      _isDecoding = false;
      return Uint8List(0);
    }
  }

  Future<void> release() async {
    try {
      await platform.invokeMethod('release');
    } catch (e) {
      debugPrint('[LC3ToRawPcm] Release error: $e');
    }
  }

  @override
  String get outputFormat => 'pcm';

  @override
  String get mimeType => 'audio/pcm';

  @override
  String get fileExtension => 'pcm';
}

/// LC3 to WAV transcoder using Android native MediaCodec
class Lc3ToWavTranscoder implements IAudioTranscoder {
  final Lc3ToRawPcmTranscoder _pcmTranscoder;
  final int sampleRate;
  final int channels;

  Lc3ToWavTranscoder({
    this.sampleRate = 16000,
    this.channels = 1,
  }) : _pcmTranscoder = Lc3ToRawPcmTranscoder(sampleRate: sampleRate, channels: channels);

  @override
  Uint8List transcode(Uint8List lc3Data) {
    // Decode LC3 to raw PCM first
    final pcmData = _pcmTranscoder.transcode(lc3Data);

    // Wrap PCM data in WAV header
    return WavBytes.fromPcm(
      pcmData,
      sampleRate: sampleRate,
      numChannels: channels,
    ).asBytes();
  }

  @override
  Uint8List transcodeFrames(List<Uint8List> frames) {
    // Decode LC3 to raw PCM first
    final pcmData = _pcmTranscoder.transcodeFrames(frames);

    // Wrap PCM data in WAV header
    return WavBytes.fromPcm(
      pcmData,
      sampleRate: sampleRate,
      numChannels: channels,
    ).asBytes();
  }

  @override
  String get outputFormat => 'wav';

  @override
  String get mimeType => 'audio/wav';

  @override
  String get fileExtension => 'wav';
}

class AudioTranscoderFactory {
  /// Creates transcoder for WAV output (LC3-only support for offline mode)
  ///
  /// **IMPORTANT**: Offline mode requires Android 13+ for LC3 codec support.
  /// Use [supportsNativeLc3()] to check platform compatibility before calling.
  ///
  /// Supported codecs:
  /// - LC3 (lc3FS1030): Requires Android 13+ (API 33)
  /// - PCM (pcm8, pcm16): Fallback for raw audio
  static IAudioTranscoder createToWav({
    required BleAudioCodec sourceCodec,
    required int sampleRate,
    int channels = 1,
  }) {
    switch (sourceCodec) {
      case BleAudioCodec.pcm8:
        return PcmToWavTranscoder(sampleRate: 8000, channels: channels);
      case BleAudioCodec.pcm16:
        return PcmToWavTranscoder(sampleRate: sampleRate, channels: channels);
      case BleAudioCodec.lc3FS1030:
        return Lc3ToWavTranscoder(sampleRate: sampleRate, channels: channels);
      default:
        // Unsupported codec - use PCM passthrough as fallback
        debugPrint('[AudioTranscoderFactory] Unsupported codec: $sourceCodec, using PCM fallback');
        return PcmToWavTranscoder(sampleRate: sampleRate, channels: channels);
    }
  }

  /// Creates transcoder that outputs raw PCM bytes (no WAV header)
  /// Used for streaming WebSocket APIs that expect raw audio
  ///
  /// **IMPORTANT**: Offline mode requires Android 13+ for LC3 codec support.
  static IAudioTranscoder createToRawPcm({
    required BleAudioCodec sourceCodec,
    required int sampleRate,
    int channels = 1,
  }) {
    switch (sourceCodec) {
      case BleAudioCodec.pcm8:
      case BleAudioCodec.pcm16:
        return RawPcmTranscoder(sampleRate: sampleRate, channels: channels);
      case BleAudioCodec.lc3FS1030:
        return Lc3ToRawPcmTranscoder(sampleRate: sampleRate, channels: channels);
      default:
        // Unsupported codec - use raw PCM passthrough as fallback
        debugPrint('[AudioTranscoderFactory] Unsupported codec: $sourceCodec, using raw PCM fallback');
        return RawPcmTranscoder(sampleRate: sampleRate, channels: channels);
    }
  }
}
