package com.friend.ios

import android.media.MediaCodec
import android.media.MediaCodecInfo
import android.media.MediaFormat
import android.os.Build
import android.util.Log
import java.nio.ByteBuffer

class Lc3Decoder(
    private val sampleRate: Int = 16000,
    private val channels: Int = 1,
    private val frameDurationUs: Int = 10000 // 10ms in microseconds
) {
    private var codec: MediaCodec? = null
    private val TAG = "Lc3Decoder"

    companion object {
        // LC3 MIME type constant for Android 13+ (API 33)
        // Using string literal as MediaFormat.MIMETYPE_AUDIO_LC3 may not be available at compile time
        private const val MIMETYPE_AUDIO_LC3 = "audio/lc3"
    }

    init {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            try {
                setupDecoder()
            } catch (e: Exception) {
                Log.e(TAG, "Failed to initialize LC3 decoder: ${e.message}")
                throw IllegalStateException("LC3 decoding requires Android 13+", e)
            }
        } else {
            throw IllegalStateException("LC3 decoding requires Android 13+ (API 33+)")
        }
    }

    private fun setupDecoder() {
        val format = MediaFormat.createAudioFormat(MIMETYPE_AUDIO_LC3, sampleRate, channels)
        format.setInteger(MediaFormat.KEY_PCM_ENCODING, MediaCodecInfo.CodecCapabilities.COLOR_FormatSurface)

        codec = MediaCodec.createDecoderByType(MIMETYPE_AUDIO_LC3)
        codec?.configure(format, null, null, 0)
        codec?.start()
    }

    fun decode(lc3Data: ByteArray): ByteArray {
        val codec = this.codec ?: throw IllegalStateException("Codec not initialized")

        try {
            val inputBufferIndex = codec.dequeueInputBuffer(10000)
            if (inputBufferIndex >= 0) {
                val inputBuffer = codec.getInputBuffer(inputBufferIndex)
                inputBuffer?.clear()
                inputBuffer?.put(lc3Data)
                codec.queueInputBuffer(inputBufferIndex, 0, lc3Data.size, 0, 0)
            }

            val bufferInfo = MediaCodec.BufferInfo()
            val outputBufferIndex = codec.dequeueOutputBuffer(bufferInfo, 10000)

            if (outputBufferIndex >= 0) {
                val outputBuffer = codec.getOutputBuffer(outputBufferIndex)
                val pcmData = ByteArray(bufferInfo.size)
                outputBuffer?.get(pcmData)
                codec.releaseOutputBuffer(outputBufferIndex, false)
                return pcmData
            }

            return ByteArray(0)
        } catch (e: Exception) {
            Log.e(TAG, "Decode error: ${e.message}")
            return ByteArray(0)
        }
    }

    fun release() {
        try {
            codec?.stop()
            codec?.release()
            codec = null
        } catch (e: Exception) {
            Log.e(TAG, "Error releasing codec: ${e.message}")
        }
    }
}
